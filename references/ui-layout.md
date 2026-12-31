# ArkUI 布局最佳实践

## 目录

1. [布局容器概览](#布局容器概览)
2. [Column / Row](#column--row)
3. [List](#list)
4. [Grid](#grid)
5. [Scroll / Tabs](#scroll--tabs)
6. [弹窗与浮层](#弹窗与浮层)
7. [尺寸与间距规范](#尺寸与间距规范)
8. [动画系统](#动画系统)
9. [手势交互](#手势交互)
10. [性能优化](#性能优化)
11. [窗口沉浸式与响应式布局](#窗口沉浸式与响应式布局) · [栅格与内容列数](#栅格与内容列数)
12. [命令式节点](#命令式节点)

## 根据问题定位入口

- 设计还原、主题切换、可变字体和系统小窗见[页面体验](arkui-experience.md)。朗读、焦点和自绘语义见[无障碍](arkui-experience.md#屏幕朗读与焦点)。
- 页面能显示但数据不更新时，沿“谁写入 → 哪个字段可观察 → 哪个组件读取”排查，见[状态所有权与迁移](arkui-state-migration.md)。
- 编译失败时，先找首条错误及其实际接收者。声明式 DSL 对照目标 SDK 的 `ets/component`，Kit 导出对照 `ets/kits` 与 `ets/api`，Native 节点对照 `native/sysroot/usr/include/arkui`。XComponent 跨层问题须分别核实两端。检查重载、参数顺序、子节点类型、起始版本和废弃替代接口，使用同一产品与模块复编。

---

## 布局容器概览

| 容器 | 适用场景 | 核心属性 |
|------|---------|---------|
| `Column` | 垂直排列 | `.space()`, `.justifyContent()`, `.alignItems()` |
| `Row` | 水平排列 | 同上 |
| `Stack` | 层叠定位 | `.alignContent()` |
| `Flex` | 弹性布局 | `.direction()`, `.wrap()`, `.justifyContent()` |
| `List` | 滚动列表 | `LazyForEach`, `.cachedCount()` |
| `Grid` | 网格布局 | `.columnsTemplate()`, `.rowsTemplate()` |
| [`GridRow` / `GridCol`](#栅格与内容列数) | 按窗口或容器宽度分配栅格 | `breakpoints`、`columns`、`gutter`、`span` |
| `Scroll` | 可滚动区域 | `.scrollable()`, `.scrollBar()` |
| `Tabs` | 标签页 | `.tabBar()`, `.scrollable()` |
| `Swiper` | 轮播 | `.autoPlay()`, `.interval()` |
| `WaterFlow` | 瀑布流 | `.columnsTemplate()`, `.layoutDirection()` |

---

## Column / Row

### Column 垂直布局

```typescript
Column() {
    Text('标题').fontSize(20).fontWeight(FontWeight.Bold)
    Text('描述内容').fontSize(14).fontColor('#666666')
    Button('操作')
}
.width('100%')
.padding(16)
.backgroundColor('#FFFFFF')
.borderRadius(12)
```

### Row 水平布局

```typescript
Row() {
    Image($r('app.media.icon')).width(40).height(40).borderRadius(20)
    Column({ space: 4 }) {
        Text('用户名').fontSize(16).fontWeight(FontWeight.Medium)
        Text('一句话简介').fontSize(12).fontColor('#999999')
    }
    .alignItems(HorizontalAlign.Start)
    .layoutWeight(1)  // 占据剩余空间
    Blank()
    Image($r('app.media.arrow_right')).width(16).height(16)
}
.width('100%')
.padding(12)
.backgroundColor('#FFFFFF')
.borderRadius(8)
```

### 等分布局

```typescript
Row({ space: 12 }) {
    Text('左').layoutWeight(1).textAlign(TextAlign.Center).backgroundColor('#F0F0F0')
    Text('中').layoutWeight(1).textAlign(TextAlign.Center).backgroundColor('#F0F0F0')
    Text('右').layoutWeight(1).textAlign(TextAlign.Center).backgroundColor('#F0F0F0')
}
.width('100%')
.padding(16)

// 或者用 justifyContent
Row() {
    Text('左').width('30%')
    Text('中').width('30%')
    Text('右').width('30%')
}
.width('100%')
.justifyContent(FlexAlign.SpaceEvenly)
```

### space 间距

```typescript
// Column 内子元素间距
Column({ space: 8 }) {
    Text('A')
    Text('B')
    Text('C')
}

// Row 内子元素间距
Row({ space: 12 }) {
    Text('X')
    Text('Y')
    Text('Z')
}
```

---

## List

### 基础列表

下例字符串自身唯一且不变。实际数据按稳定业务 ID 生成 key，重排时不要拼接下标。

```typescript
@State dataList: string[] = ['项目A', '项目B', '项目C', '项目D']

build() {
    List({ space: 10 }) {
        ForEach(this.dataList, (item: string) => {
            ListItem() {
                Text(item).width('100%').padding(16).backgroundColor('#FFFFFF')
            }
            .borderRadius(8)
        }, (item: string) => item)
    }
    .width('100%')
    .layoutWeight(1)
    .padding({ left: 16, right: 16 })
    .divider({ strokeWidth: 0.5, color: '#EEEEEE' })
}
```

### 分组列表

```typescript
interface IGroup {
    title: string
    items: string[]
}

@State groups: IGroup[] = [
    { title: '分组一', items: ['A1', 'A2'] },
    { title: '分组二', items: ['B1', 'B2', 'B3'] }
]

build() {
    List() {
        ForEach(this.groups, (group: IGroup) => {
            ListItemGroup({ header: this.groupHeader(group.title) }) {
                ForEach(group.items, (item: string) => {
                    ListItem() {
                        Text(item).width('100%').padding(16).backgroundColor('#FFFFFF')
                    }
                }, (item: string) => item)
            }
        }, (group: IGroup) => group.title)
    }

    @Builder
    groupHeader(title: string) {
        Text(title).fontSize(14).fontColor('#666666').padding({ left: 16, top: 12, bottom: 4 })
    }
}
```

### 懒加载（大数据量）

```typescript
class MyDataSource implements IDataSource {
    private dataArray: string[] = []
    private listeners: DataChangeListener[] = []

    constructor(data: string[]) {
        this.dataArray = data
    }

    totalCount(): number {
        return this.dataArray.length
    }

    getData(index: number): string {
        return this.dataArray[index]
    }

    registerDataChangeListener(listener: DataChangeListener): void {
        this.listeners.push(listener)
    }

    unregisterDataChangeListener(listener: DataChangeListener): void {
        const pos = this.listeners.indexOf(listener)
        if (pos >= 0) {
            this.listeners.splice(pos, 1)
        }
    }
}

@Entry
@Component
struct LazyListDemo {
    private dataSource: MyDataSource = new MyDataSource(Array.from({ length: 1000 }, (_, i) => `Item ${i}`))

    build() {
        List() {
            LazyForEach(this.dataSource, (item: string) => {
                ListItem() {
                    Text(item).width('100%').height(60).textAlign(TextAlign.Center)
                }
            }, (item: string) => item)
        }
    }
}
```

### 下拉刷新 / 上拉加载

- 用 Refresh 表示刷新状态，`onRefreshing` 启动新请求代次。替换列表和重置分页游标时校验请求仍属于当前代次，成功、失败和取消均要收尾，旧请求不能提前关闭新刷新的指示器。
- `onReachEnd` 在内容不足一屏、布局变化或重复到达边界时可能再次触发。先检查是否正在刷新、已有翻页在途或已到末页，同一游标只请求一次。按记录 ID 合并结果，成功后推进游标，失败保留可重试入口。
- 列表刷新与分页交错时，复测“加载下一页 → 下拉刷新 → 上一代分页返回”。确认旧数据没有追加、记录没有重复、滚动位置与加载提示符合预期。

---

## Grid

### 基础网格

```typescript
Grid() {
    ForEach(this.items, (item: string) => {
        GridItem() {
            Text(item).width('100%').height(60).textAlign(TextAlign.Center)
                .backgroundColor('#FFFFFF').borderRadius(8)
        }
    })
}
.columnsTemplate('1fr 1fr 1fr')  // 三列等宽
.rowsGap(10)
.columnsGap(10)
.width('100%')
.padding(16)
```

### 自适应列数

```typescript
Grid() {
    ForEach(this.items, (item: string) => {
        GridItem() {
            Text(item).width('100%').height(100).backgroundColor('#F5F5F5')
        }
    })
}
.columnsGap(10)
.rowsGap(10)
.maxCount(3)    // 最大 3 列
.minCount(2)    // 最小 2 列
.layoutDirection(GridDirection.Row)
```

---

## Scroll / Tabs

### Scroll

```typescript
Scroll() {
    Column() {
        Text('长内容区域').width('100%').height(800).backgroundColor('#F0F0F0')
    }
}
.scrollable(ScrollDirection.Vertical)  // 垂直滚动
.scrollBar(BarState.Auto)              // 滚动条自动显隐
.edgeEffect(EdgeEffect.Spring)         // iOS 风格回弹
```

### Tabs

```typescript
@Entry
@Component
struct TabsDemo {
    @State currentIndex: number = 0

    build() {
        Tabs({ barPosition: BarPosition.Start, index: this.currentIndex }) {
            TabContent() { Text('首页内容') }.tabBar(this.tabBuilder('首页', 0))
            TabContent() { Text('分类内容') }.tabBar(this.tabBuilder('分类', 1))
            TabContent() { Text('我的内容') }.tabBar(this.tabBuilder('我的', 2))
        }
        .onChange((index: number) => { this.currentIndex = index })
    }

    @Builder
    tabBuilder(title: string, index: number) {
        Column() {
            Text(title)
                .fontSize(this.currentIndex === index ? 16 : 14)
                .fontWeight(this.currentIndex === index ? FontWeight.Bold : FontWeight.Normal)
                .fontColor(this.currentIndex === index ? '#007DFF' : '#999999')
        }
        .width('100%')
        .padding({ top: 8, bottom: 8 })
        .alignItems(HorizontalAlign.Center)
    }
}
```

---

## 弹窗与浮层

### CustomDialog

```typescript
@CustomDialog
struct ConfirmDialog {
    controller: CustomDialogController
    title: string = '提示'
    message: string = ''
    onConfirm?: () => void

    build() {
        Column({ space: 12 }) {
            Text(this.title).fontSize(18).fontWeight(FontWeight.Bold)
            Text(this.message).fontSize(14).fontColor('#666666')
            Row({ space: 12 }) {
                Button('取消').onClick(() => this.controller.close())
                    .backgroundColor('#F5F5F5').fontColor('#333333')
                Button('确定').onClick(() => {
                    this.onConfirm?.()
                    this.controller.close()
                })
            }
        }
        .padding(24)
        .backgroundColor('#FFFFFF')
        .borderRadius(16)
    }
}

// 控制器由宿主组件持有，用户点击后再打开
@Component
struct ConfirmationHost {
    @State confirmed: boolean = false
    private dialog: CustomDialogController = new CustomDialogController({
        builder: ConfirmDialog({
            title: '确认操作',
            message: '继续当前操作？',
            onConfirm: () => { this.confirmed = true }
        })
    })

    build() {
        Button(this.confirmed ? '已确认' : '继续')
            .onClick(() => { this.dialog.open() })
    }
}
```

### 半屏模态

```typescript
@Entry
@Component
struct SheetDemo {
    @State showSheet: boolean = false

    build() {
        Button('打开半屏').onClick(() => { this.showSheet = true })
            .bindSheet($$this.showSheet, this.sheetBuilder(), {
                height: SheetSize.MEDIUM,
                showClose: true,
                dragBar: true,
                backgroundColor: '#FFFFFF'
            })
    }

    @Builder
    sheetBuilder() {
        Column({ space: 16 }) {
            Text('选择操作').fontSize(18).fontWeight(FontWeight.Bold)
            // ...内容
        }
        .padding(24)
    }
}
```

---

## 尺寸与间距规范

### 推荐间距

| 场景 | 间距 |
|------|------|
| 页面内边距 | 16vp |
| 卡片内边距 | 16vp |
| 列表项间距 | 8-12vp |
| 元素内部间距 | 4-8vp |
| 按钮最小高度 | 44vp |
| 点击热区最小 | 44x44vp |
| 圆角 - 卡片 | 12vp |
| 圆角 - 按钮 | 8vp |
| 圆角 - 头像 | 半径 |
| 圆角 - 输入框 | 8vp |

### 响应式尺寸

多端页面优先按[栅格](#栅格与内容列数)分配内容宽度，格内用百分比、`layoutWeight` 和尺寸约束处理连续伸缩。页面分栏和导航形态优先看[系统窗口断点](device-capabilities.md#选择窗口断点接口)。`display.getDefaultDisplaySync().width` 是显示屏宽度（px），分屏、自由窗口和侧栏中的可用宽度可能小得多。

### px / vp 转换规则

- ArkUI 组件的数值型 `width`、`height`、`padding` 等布局参数通常使用 vp，文本字号 `fontSize` 默认使用 fp。同一条布局计算链路内应保持 vp，不要中途转 px 后再转回。
- 只有 Canvas 绘制缓冲、PixelMap、截图导出、屏幕物理尺寸、原生接口或明确标注为 px 的 SDK 参数才使用 px。
- px/vp 转换优先绑定当前 UI 实例，使用当前组件或当前窗口的 `UIContext`，例如 `this.getUIContext().px2vp(px)`、`this.getUIContext().vp2px(vp)`。不要在多窗口、分屏、卡片、弹窗或跨 UIAbility 场景中依赖脱离 UI 实例的全局转换。
- `onAreaChange`、窗口信息、屏幕信息、第三方 SDK 回调等返回的长度不要假设单位；先判断 `number`、`'12vp'`、`'12px'` 或 `Resource`，确认后再进入布局公式。
- 需要同时对齐两层 UI 时，先确定共同坐标系。字帖、列表、滚动偏移等视觉布局保持 vp；Canvas、图片导出等像素输出在最终边界再 `vp2px`，并只在像素尺寸处取整。
- 不要提前 `Math.floor()` / `Math.ceil()` 布局中的行高、单元格高度、滚动距离等小数 vp；提前取整会随行数累积误差。只在整数像素、数组索引、页码、行列数等离散边界取整。
- 对长画布或滚动 SDK 参数要区分“内容总高度”和“可滚动高度”。如果 SDK 参数表达可滚动范围，应以 `max(0, contentHeightVp - viewportHeightVp)` 为基准，不要直接传内容总高度；若 SDK 明确不接受 0，再在调用边界按文档要求夹到最小正值。

```typescript
private parseLengthAsVp(value: Length): number {
    if (typeof value === 'number') {
        return Number.isFinite(value) ? value : 0
    }
    if (typeof value !== 'string') {
        return 0
    }
    const text = value.trim()
    const parsed = parseFloat(text)
    if (!Number.isFinite(parsed)) {
        return 0
    }
    if (text.endsWith('px')) {
        return this.getUIContext().px2vp(parsed)
    }
    return parsed
}

private getScrollableHeightVp(contentHeightVp: number, viewportHeightVp: number): number {
    return Math.max(0, contentHeightVp - viewportHeightVp)
}
```

---

## 动画系统

### 显式动画 animateTo

以下为组件内部片段。状态成员与通用属性错开命名，动画绑定当前组件的 UIContext。

```typescript
@State zoomFactor: number = 1
@State cardAlpha: number = 1

// 修改状态时自动触发动画
Button('点击放大')
    .scale({ x: this.zoomFactor, y: this.zoomFactor })
    .opacity(this.cardAlpha)
    .onClick(() => {
        this.getUIContext().animateTo({ duration: 300, curve: Curve.EaseInOut }, () => {
            this.zoomFactor = this.zoomFactor === 1 ? 1.5 : 1
            this.cardAlpha = this.cardAlpha === 1 ? 0.5 : 1
        })
    })
```

### 属性动画 animation

```typescript
@State cardWidth: number = 100

// 状态变化时自动动画过渡
Column()
    .width(this.cardWidth)
    .height(100)
    .backgroundColor('#007DFF')
    .animation({ duration: 300, curve: Curve.EaseInOut })

Button('变宽').onClick(() => { this.cardWidth = 200 })
Button('恢复').onClick(() => { this.cardWidth = 100 })
```

### 组件转场 transition

以下用于组件插入和移除。整页切换或手势返回见 [Navigation 转场](navigation-router.md#导航转场与中断)。

```typescript
@State showTip: boolean = false

if (this.showTip) {
    Text('出现/消失动画')
        .transition(TransitionEffect.opacity(0).combine(TransitionEffect.translate({ y: -20 })))
}

Button('切换').onClick(() => {
    this.getUIContext().animateTo({ duration: 300 }, () => {
        this.showTip = !this.showTip
    })
})
```

### 常用动画曲线

| 曲线 | 效果 |
|------|------|
| `Curve.Linear` | 匀速 |
| `Curve.EaseIn` | 先慢后快 |
| `Curve.EaseOut` | 先快后慢 |
| `Curve.EaseInOut` | 慢→快→慢 |
| `Curve.FastOutSlowIn` | 快出慢入（Material） |
| `Curve.Smooth` | 平滑 |

---

## 手势交互

### 点击手势 TapGesture

```typescript
Text('双击点赞')
    .gesture(
        TapGesture({ count: 2 })
            .onAction(() => { console.info('双击') })
    )
```

### 长按手势 LongPressGesture

```typescript
Image($r('app.media.photo'))
    .gesture(
        LongPressGesture({ repeat: true })
            .onAction((event: GestureEvent) => {
                console.info(`长按中: ${event.timestamp}`)
            })
            .onActionEnd(() => { console.info('长按结束') })
    )
```

### 拖动手势 PanGesture

```typescript
@State offsetX: number = 0
@State offsetY: number = 0

Image($r('app.media.icon'))
    .width(60).height(60)
    .translate({ x: this.offsetX, y: this.offsetY })
    .gesture(
        PanGesture()
            .onActionStart(() => { console.info('开始拖动') })
            .onActionUpdate((event: GestureEvent) => {
                this.offsetX = event.offsetX
                this.offsetY = event.offsetY
            })
            .onActionEnd(() => { console.info('结束拖动') })
    )
```

### 捏合手势 PinchGesture

```typescript
@State pinchScale: number = 1

Image($r('app.media.photo'))
    .scale({ x: this.pinchScale, y: this.pinchScale })
    .gesture(
        PinchGesture()
            .onActionUpdate((event: GestureEvent) => {
                this.pinchScale = event.scale
            })
    )
```

### 旋转手势 RotationGesture

```typescript
@State angle: number = 0

Image($r('app.media.photo'))
    .rotate({ angle: this.angle })
    .gesture(
        RotationGesture()
            .onActionUpdate((event: GestureEvent) => {
                this.angle = event.angle
            })
    )
```

### 滑动手势 SwipeGesture

```typescript
Text('水平滑动')
    .gesture(
        SwipeGesture({ direction: SwipeDirection.Horizontal })
            .onAction(() => { console.info('水平滑动') })
    )
```

### 手势组合

```typescript
// 串行：按顺序识别
.gesture(
    GestureGroup(GestureMode.Sequence,
        TapGesture({ count: 2 }),
        LongPressGesture()
    )
)

// 并行：同时识别
.gesture(
    GestureGroup(GestureMode.Parallel,
        PinchGesture(),
        RotationGesture()
    )
)
```

---

## 性能优化

首屏、滑动、复用和动效掉帧见 [ArkUI 性能分析](arkui-performance.md#arkui-首屏与刷新)。点击抬手后反馈慢时另测[首个变化帧](performance.md#点击响应与首个变化帧)。

- 首次创建大量列表项时用 `LazyForEach` 和稳定业务键。按滚动速度、单项成本和内存预算调整 `cachedCount`，同时检查帧时间与峰值内存。详情加载慢时另查[详情页预取与预渲染](arkui-performance.md#列表详情预渲染)。
- 将耗时计算移出 `build()`，缩小状态更新范围。AI 回答只更新对应消息，避免整列重建，见[流式内容与复用](ai-retrieval.md#流式对话与-markdown-渲染)。
- 图片按展示尺寸解码，减少同步加载。频繁显隐时比较保留组件与销毁重建的成本，排查动画时单独关闭可疑效果做对照。

## 窗口沉浸式与响应式布局

先判断是系统区域遮挡，还是容器可用空间变化。旋转或折叠时两者可能同时出现。

- 若标题或操作被系统栏、挖孔、键盘遮住，按[沉浸式窗口与避让](device-capabilities.md#沉浸式窗口与避让)确认哪些边已由框架保护。
- 若去除遮挡后仍然截断、留白或分栏错误，按[窗口变化与响应式布局](device-capabilities.md#窗口尺寸与响应式布局)区分窗口和局部容器，复测窄宽往返。

### 栅格与内容列数

多端适配优先复用项目栅格规范。先确定参照区域和各档总格数，再分配每个内容块的跨度、边距和间距。缺少现成规范时可从下表的 4、8、12 格方案起步。用 `GridRow` / `GridCol`（API 9+）声明各档参数，让同一份内容自动换列，无需为每种设备复制布局或额外监听宽度。需要滚动的网格可用 [Grid / GridItem](#grid) 承载。

- **整页**。栅格跟窗口变化时用默认的 `BreakpointsReference.WindowSize`。需要与[系统窗口断点](device-capabilities.md#宽度和高宽比)严格同步时，从系统枚举统一派生 `columns`、`span` 和间距，避免两套阈值分别驱动同一布局。
- **局部**。侧栏旁的列表用 `BreakpointsReference.ComponentSize`。同时需要容器宽度和高宽比时，Stage API 26.0.0+ 可从 `@kit.ArkUI` 导入 `ContainerReader` 和 `Size`。双向绑定必填的 `size: this.containerSize!!`，按需绑定 `widthBreakpoint`、`heightBreakpoint`。状态字段避开组件已有的 `size` 方法。低版本仅换列用容器栅格，需要比例时用 `onAreaChange` 测量该容器。
- **断点名称**。`GridRow` 默认阈值为 `['320vp', '600vp', '840vp']`，只启用 xs 到 lg。需要 xl 时可在末尾增加 `'1440vp'`，最多五个递增阈值、六档至 xxl。`onBreakpointChange` 返回该栅格的档名字符串，不能与系统枚举直接比较。自定义阈值从 xs 开始依次分档，见[单阈值示例](device-capabilities.md#容器断点示例)。按自身宽度判断时，避免在回调中修改自身 padding 或 margin 造成反复跨档。

下面为常用设计取值，按项目规范调整。左右边距通过外层布局或 `padding`、`margin` 实现，`gutter` 控制相邻格间距。已扣除的边距和安全区不要再扣一次。

| 参照宽度 W（vp） | 总格数 N | 单侧边距（vp） | 水平间距 G（vp） | 每项跨 4 格时每行项数 |
| --- | --- | --- | --- | --- |
| W < 600 | 4 | 16 | 8 或 16 | 1 |
| 600 ≤ W < 840 | 8 | 24 | 12 | 2 |
| W ≥ 840 | 12 | 32 | 16 或 20 | 3 |

用扣完边距的内容宽度 C 计算，单格宽为 `(C - (N - 1) × G) / N`，跨 s 格的元素宽为 `s × 单格宽 + (s - 1) × G`。同一行的 `span` 与 `offset` 占用超过总格数会折行。12 格可以按 4 + 8 分栏，也可左右各留 2 格让正文占中间 8 格。

**跨版本显式配置**。`GridRow.columns` 在 API 20 之前默认 12，API 20 起按 xs 到 xxl 依次默认 2、4、8、12、12、12。`gutter` 默认 0。只配置部分档位时，列数和跨度的补全规则也有版本差异。对需要一致的布局显式设置全部启用档位，或用固定总格数配合不同跨度。以下片段按容器宽度采用表中的 4、8、12 格，外层已处理边距，示例数据为唯一字符串。

```typescript
GridRow({
  breakpoints: { reference: BreakpointsReference.ComponentSize },
  columns: { xs: 4, sm: 4, md: 8, lg: 12 },
  gutter: { x: { xs: 8, sm: 8, md: 12, lg: 16 }, y: 12 }
}) {
  ForEach(this.items, (item: string) => {
    GridCol({ span: 4 }) {
      Text(item).width('100%')
    }
  }, (item: string) => item)
}
```

迁移 JS 标签时区分旧 `grid-container` 的 `getSizeType`、`getColumns` 与 ArkTS 的 `GridRow`。原 JS 默认模板按 xs、sm、md、lg 对应 2、4、8、12 格，`autoDesignWidth` 下的 px 数值不能直接套作 ArkUI 的 vp 设计值。

## 命令式节点

已有声明式树能表达的显隐或排列先沿用原实现。动态挂载时先确认谁拥有节点、由哪个 UIContext 创建、哪个容器负责呈现。

| 需求 | 选择 | 生命周期重点 |
| --- | --- | --- |
| 预构建或动态挂载声明式子树 | BuilderNode 与 NodeController、NodeContainer | 通过 `wrapBuilder` 包装构建方法。先 `build` 再 `getFrameNode()`，处理空值。同构内容变化时核对 `update` 参数能否覆盖变化 |
| 自行控制节点层级、测量或布局 | FrameNode | 区分可修改的自建节点与借用的声明式节点，按目标 SDK 核对可修改性。仅在允许操作的父子关系上增删 |
| 只需自定义绘制或轻量渲染 | RenderNode | 关联绘制宿主，内容变化时请求重绘。布局、事件和可访问语义由宿主承担 |

一个节点同一时刻只挂到一个父容器。移动前先解除旧挂载，再绑定当前实例并触发宿主更新。持有 BuilderNode 本身，不能只缓存其返回的帧节点。节点对象不进入 JSON、路由序列化参数或后台计算任务。

排查空白或旧内容时，按创建上下文、构建成功、节点非空、唯一父节点、宿主有效尺寸、参数更新与提前释放依次验证。对复用池使用“同一节点从 A 切到 B，再销毁 A”回归，确保 A 的清理不会误释放 B 的节点。最终由所有者解除监听并按目标版本释放自建节点。涉及 C-API 混编时再查[跨语言挂载方向](cross-platform.md#taro-混编与原生节点)。
