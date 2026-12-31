import { media } from '@kit.MediaKit'
import { resourceManager } from '@kit.LocalizationKit'

const FILE = 'clip.mp4'

// 播放器属于整个示例页。切换父节点不改变 Surface，也不重新开播。
export class ClipSurface extends XComponentController {
  private resources: resourceManager.ResourceManager
  private report: (ready: boolean, failed: boolean) => void
  private player?: media.AVPlayer
  private surface: string = ''
  private active: boolean = false
  private disposed: boolean = false
  private serial: number = 0
  private pending: Promise<void> = Promise.resolve()

  constructor(resources: resourceManager.ResourceManager, report: (ready: boolean, failed: boolean) => void) {
    super()
    this.resources = resources
    this.report = report
  }

  onSurfaceCreated(id: string): void {
    this.bind(id)
  }

  onSurfaceDestroyed(id: string): void {
    if (id === this.surface) this.bind('')
  }

  setPlaying(value: boolean): void {
    if (this.disposed || this.active === value) return
    this.active = value
    if (this.player) this.sync(this.player)
  }

  dispose(): void {
    this.disposed = true
    this.bind('')
  }

  // 只在底层窗口确实重建时重建播放器。上一个文件关闭后再打开下一个。
  private bind(id: string): void {
    if (this.disposed && id) return
    this.surface = id
    const ticket = ++this.serial
    if (!this.disposed) this.report(false, false)
    this.pending = this.pending.then(async () => {
      const old = this.player
      this.player = undefined
      if (old) {
        try {
          await old.release()
        } finally {
          await this.resources.closeRawFd(FILE)
        }
      }
      if (!id || ticket !== this.serial) return
      if (!canIUse('SystemCapability.Multimedia.Media.Core') ||
        !canIUse('SystemCapability.Multimedia.Media.AVPlayer')) {
        this.report(false, true)
        return
      }
      const player = await media.createAVPlayer()
      if (ticket !== this.serial) {
        await player.release()
        return
      }
      try {
        this.listen(player, ticket, id)
        const fd = await this.resources.getRawFd(FILE)
        this.player = player
        if (ticket === this.serial) {
          player.fdSrc = { fd: fd.fd, offset: fd.offset, length: fd.length }
        }
      } catch {
        if (!this.player) await player.release()
        if (ticket === this.serial) this.report(false, true)
      }
    }).catch(() => {
      if (ticket === this.serial && !this.disposed) this.report(false, true)
    })
  }

  private listen(player: media.AVPlayer, ticket: number, id: string): void {
    const fail = (): void => {
      if (ticket === this.serial) this.report(false, true)
    }
    player.on('error', fail)
    player.on('startRenderFrame', () => {
      if (ticket === this.serial) this.report(true, false)
    })
    player.on('stateChange', (state: media.AVPlayerState) => {
      if (ticket !== this.serial) return
      try {
        if (state === 'initialized') {
          player.surfaceId = id
          player.prepare().catch(fail)
        } else if (state === 'prepared') {
          player.loop = true
          this.sync(player)
        } else if (state === 'playing' || state === 'paused') {
          this.sync(player)
        }
      } catch {
        fail()
      }
    })
  }

  private sync(player: media.AVPlayer): void {
    const fail = (): void => {
      if (player === this.player && !this.disposed) this.report(false, true)
    }
    if (this.active && (player.state === 'prepared' || player.state === 'paused')) {
      player.play().catch(fail)
    } else if (!this.active && player.state === 'playing') {
      player.pause().catch(fail)
    }
  }
}
