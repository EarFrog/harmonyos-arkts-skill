import { BuilderNode, curves, FrameNode, NodeController, typeNode, UIContext } from '@kit.ArkUI'
import { BoxPx, CardPose, cardPose } from './CardGeometry'
import { ClipSurface } from './ClipSurface'

const RADIUS = 8
const SPRING = curves.interpolatingSpring(0, 1, 342, 37)
const EASE = curves.cubicBezierCurve(0.2, 0, 0.2, 1)

// 两个容器分别持有可修改的父节点。只有一个视频节点。
class Slot extends NodeController {
  root?: typeNode.Stack

  makeNode(ui: UIContext): FrameNode {
    if (!this.root) {
      this.root = typeNode.createNode(ui, 'Stack')
      this.root.attribute.width('100%').height('100%')
    }
    return this.root
  }
}

interface ClipParams {
  controller: ClipSurface
}

@Builder
function createClipNode(params: ClipParams) {
  XComponent({ type: XComponentType.SURFACE, controller: params.controller })
    .width('100%').height('100%').renderFit(RenderFit.RESIZE_CONTAIN)
}

enum Phase { Card, Waiting, Opening, Detail, Closing }

@Entry
@Component
struct CardTransition {
  private stack: NavPathStack = new NavPathStack()
  private source: Slot = new Slot()
  private target: Slot = new Slot()
  private surface?: ClipSurface
  private builder?: BuilderNode<[ClipParams]>
  private phase: Phase = Phase.Card
  private sequence: number = 0
  private wait: number = -1
  private foreground: boolean = true

  @State private inlinePlay: boolean = false
  @State private frameReady: boolean = false
  @State private failed: boolean = false
  @State private pressing: boolean = false
  @State private barsHidden: boolean = false
  @State private visible: boolean = false
  @State private moved: boolean = false
  @State private controls: boolean = false
  @State private pose?: CardPose = undefined
  @State private pageWidth: number = 0
  @State private pageHeight: number = 0

  aboutToAppear(): void {
    const ui = this.getUIContext()
    const context = ui.getHostContext()
    if (!context) return
    this.surface = new ClipSurface(context.resourceManager, (ready, failed) => {
      this.frameReady = ready
      this.failed = failed
    })
    try {
      this.builder = new BuilderNode<[ClipParams]>(ui)
      this.builder.build(wrapBuilder<[ClipParams]>(createClipNode), { controller: this.surface })
      const node = this.builder.getFrameNode()
      if (node) this.source.makeNode(ui).appendChild(node)
      this.updatePlayback()
    } catch {
      this.failed = true
    }
  }

  aboutToDisappear(): void {
    this.sequence++
    clearTimeout(this.wait)
    this.surface?.dispose()
    this.builder?.dispose()
  }

  onPageHide(): void {
    this.foreground = false
    this.updatePlayback()
  }

  onPageShow(): void {
    this.foreground = true
    this.updatePlayback()
  }

  private updatePlayback(): void {
    this.surface?.setPlaying(this.foreground && (this.inlinePlay || this.moved))
  }

  private move(slot: Slot): boolean {
    const node = this.builder?.getFrameNode()
    if (!node || !slot.root) return false
    try {
      node.moveTo(slot.root)
      return true
    } catch {
      return false
    }
  }

  private rect(id: string): BoxPx {
    try {
      const info = this.getUIContext().getComponentUtils().getRectangleById(id)
      return { x: info.windowOffset.x, y: info.windowOffset.y, w: info.size.width, h: info.size.height }
    } catch {
      return { x: 0, y: 0, w: 0, h: 0 }
    }
  }

  private measure(): CardPose | undefined {
    const page = this.rect('demo-page')
    if (page.w >= page.h) return undefined
    return cardPose(this.rect('demo-card'), this.rect('demo-list'), this.rect('demo-video'), page)
  }

  private vp(px: number): number {
    return this.getUIContext().px2vp(px)
  }

  private current(ticket: number): boolean {
    return this.sequence === ticket && this.stack.size() === 1 && this.stack.getParamByIndex(0) === ticket
  }

  private open(): void {
    if (this.phase !== Phase.Card || this.stack.size() !== 0) return
    const ticket = ++this.sequence
    this.phase = Phase.Waiting
    this.getUIContext().animateTo({ duration: 85, curve: EASE }, () => { this.pressing = true })
    this.stack.pushPathByName('detail', ticket, false)
    // 布局回调未到也要能退出，不能把超时当成视频首帧。
    this.wait = setTimeout(() => this.expand(ticket, false), 800)
  }

  private expand(ticket: number, animate: boolean): void {
    if (!this.current(ticket) || this.phase !== Phase.Waiting) return
    clearTimeout(this.wait)
    const start = animate ? this.measure() : undefined
    this.moved = this.move(this.target)
    this.updatePlayback()
    this.pressing = false
    this.visible = true
    if (!start) {
      this.phase = Phase.Detail
      this.controls = true
      return
    }
    this.phase = Phase.Opening
    this.pageWidth = this.vp(start.pageWidth)
    this.pageHeight = this.vp(start.pageHeight)
    this.pose = start
    const ui = this.getUIContext()
    ui.animateTo({ curve: SPRING, finishCallbackType: FinishCallbackType.LOGICALLY, onFinish: () => {
      if (!this.current(ticket) || this.phase !== Phase.Opening) return
      this.phase = Phase.Detail
      this.pageWidth = 0
      this.pageHeight = 0
    } }, () => {
      this.barsHidden = true
      this.pose = undefined
    })
    ui.animateTo({ delay: 65, duration: 260, curve: EASE }, () => { this.controls = true })
  }

  private close(ticket: number): void {
    if (!this.current(ticket) || this.phase === Phase.Closing) return
    clearTimeout(this.wait)
    // 略过尚未落稳的入场，直接归还。正常返回重测原卡。
    const end = this.phase === Phase.Detail && this.barsHidden ? this.measure() : undefined
    this.phase = Phase.Closing
    if (!end) {
      this.finish(ticket)
      return
    }
    this.pageWidth = this.vp(end.pageWidth)
    this.pageHeight = this.vp(end.pageHeight)
    const ui = this.getUIContext()
    ui.animateTo({ duration: 140, curve: EASE }, () => { this.controls = false })
    ui.animateTo({ curve: SPRING, finishCallbackType: FinishCallbackType.LOGICALLY,
      onFinish: () => this.finish(ticket) }, () => {
      this.barsHidden = false
      this.pose = end
    })
  }

  private finish(ticket: number): void {
    if (!this.current(ticket) || this.phase !== Phase.Closing) return
    ++this.sequence
    if (this.moved && !this.move(this.source)) this.failed = true
    this.stack.pop(false)
    this.moved = false
    this.updatePlayback()
    this.visible = false
    this.pressing = false
    this.controls = false
    this.barsHidden = false
    this.pose = undefined
    this.pageWidth = 0
    this.pageHeight = 0
    this.phase = Phase.Card
  }

  @Builder
  private windowContent(detail: boolean) {
    Stack() {
      NodeContainer(detail ? this.target : this.source)
        .width('100%').height('100%').hitTestBehavior(HitTestMode.None)
      if (!this.frameReady || this.failed || (detail && !this.moved)) {
        Image($rawfile('poster.png')).width('100%').height('100%')
          .objectFit(ImageFit.Contain).syncLoad(true).hitTestBehavior(HitTestMode.None)
      }
    }.width('100%').aspectRatio(16 / 9).backgroundColor('#081626')
  }

  @Builder
  private feed() {
    Column() {
      Row() {
        Text('连续画面').fontSize(23).fontWeight(FontWeight.Bold)
        Blank()
        Text(!this.inlinePlay || this.failed ? '仅预览' : (this.frameReady ? '播放中' : '加载中')).fontSize(14).fontColor('#436378')
      }.width('100%').height(64).padding({ left: 20, right: 20 })
        .translate({ y: this.barsHidden ? '-100%' : 0 }).opacity(this.barsHidden ? 0 : 1)
      Scroll() {
        Column({ space: 18 }) {
          Text('轻触画面，观察圆点轨迹和帧号').fontSize(15).fontColor('#436378')
          Stack() {
            this.windowContent(false)
          }.width('100%').aspectRatio(16 / 9).borderRadius(RADIUS).clip(true)
            .scale({ x: this.pressing ? 0.987 : 1, y: this.pressing ? 0.987 : 1 })
            .opacity(this.visible ? 0 : 1)
            .onClick(() => this.open())
            .accessibilityText('展开视频详情')
            .id('demo-card')
          Text('向上滚动，让卡片只露出一部分再打开。').fontSize(14).fontColor('#436378')
          Blank().height(800)
        }.width('100%').padding({ left: 18, right: 18, top: 32 })
      }.width('100%').layoutWeight(1).id('demo-list').clip(true)
      Row() {
        Text('在卡片中播放').fontSize(16)
        Blank()
        Toggle({ type: ToggleType.Switch, isOn: this.inlinePlay }).onChange((on: boolean) => {
          this.inlinePlay = on
          this.updatePlayback()
        })
      }.height(72).width('100%').backgroundColor(Color.White).padding({ left: 20, right: 20 })
        .translate({ y: this.barsHidden ? '100%' : 0 }).opacity(this.barsHidden ? 0 : 1)
    }.width('100%').height('100%').backgroundColor('#F1F6F8')
  }

  @Builder
  private destination(_name: string, ticket: number) {
    NavDestination() {
      Stack({ alignContent: Alignment.TopStart }) {
        // 外层裁列表可见范围，内层裁完整卡片，播放区独立缩放。
        Stack({ alignContent: Alignment.TopStart }) {
          Stack({ alignContent: Alignment.TopStart }) {
            Scroll() {
              Column() {
                Stack() {
                  this.windowContent(true)
                }.width('100%').aspectRatio(4 / 3).backgroundColor('#081626').id('demo-video')
                  .scale({ x: this.pose?.scale ?? 1, y: this.pose?.scale ?? 1 })
                Column({ space: 16 }) {
                  Text('视频详情').fontSize(24).fontWeight(FontWeight.Bold)
                  Text(this.failed || !this.moved ? '视频不可用，保留预览' : this.inlinePlay ? '返回后，画面应继续推进。' : '返回后，卡片应保留暂停帧。')
                    .fontSize(15).fontColor('#436378')
                  Button('收回卡片').backgroundColor('#125568').onClick(() => this.close(ticket))
                }.width('100%').padding(24).opacity(this.controls ? 1 : 0)
                  .translate({ y: this.controls ? 0 : 44 })
              }.width('100%')
            }.align(Alignment.TopStart).id('demo-page')
              .width(this.pageWidth || '100%').height(this.pageHeight || '100%')
              .backgroundColor(Color.White)
              .translate({ x: this.vp(this.pose?.pageX ?? 0), y: this.vp(this.pose?.pageY ?? 0) })
          }.width(this.pose ? this.vp(this.pose.cardWidth) : '100%')
            .height(this.pose ? this.vp(this.pose.cardHeight) : '100%')
            .borderRadius(this.pose ? RADIUS : 0).clip(true)
            .translate({ x: this.vp(this.pose?.cardX ?? 0), y: this.vp(this.pose?.cardY ?? 0) })
        }.width(this.pose ? this.vp(this.pose.clip.w) : '100%')
          .height(this.pose ? this.vp(this.pose.clip.h) : '100%').clip(true)
          .translate({ x: this.vp(this.pose?.clip.x ?? 0), y: this.vp(this.pose?.clip.y ?? 0) })
      }.width('100%').height('100%').opacity(this.visible ? 1 : 0)
    }
    .mode(NavDestinationMode.DIALOG).hideTitleBar(true)
    .onShown(() => this.expand(ticket, true))
    .onBackPressed(() => {
      this.close(ticket)
      return true
    })
  }

  build() {
    Navigation(this.stack) {
      this.feed()
    }.mode(NavigationMode.Stack).hideTitleBar(true).navDestination(this.destination)
  }
}
