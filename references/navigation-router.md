# 页面路由与导航

## 目录

1. [Router 路由](#router-路由)
2. [Navigation 导航组件](#navigation-导航组件)
3. [接收参数](#接收参数)
4. [Tab + Navigation 组合模式](#tab--navigation-组合模式)
5. [列表到详情页的智能预渲染](arkui-performance.md#列表详情预渲染)
6. [Navigation 与一镜到底转场](#导航转场与中断)
7. [页面恢复和接续](#任务恢复与跨设备接续)

---

## Router 路由

### 基础用法

先确认项目使用 Router 页面栈还是 Navigation。已有 Router 页面应使用所属窗口的 UIContext。Stage API 10+ 可通过 `ui.getRouter()` 获取实例。SDK 26 中旧的模块级 `router.pushUrl` 等方法已标为废弃，`router` 命名空间仍提供选项和枚举类型。

```typescript
import { router, UIContext } from '@kit.ArkUI'

interface DetailParams {
    id: number
    title: string
}

async function openDetail(ui: UIContext, id: number, title: string): Promise<boolean> {
    const params: DetailParams = { id, title }
    const options: router.RouterOptions = { url: 'pages/Detail', params }
    try {
        await ui.getRouter().pushUrl(options, router.RouterMode.Standard)
        return true
    } catch (failure) {
        return false
    }
}

function readDetail(ui: UIContext): DetailParams | undefined {
    const params = ui.getRouter().getParams() as DetailParams | undefined
    if (!params || !Number.isSafeInteger(params.id) || typeof params.title !== 'string') {
        return undefined
    }
    return params
}

function returnToIndex(ui: UIContext): void {
    const options: router.RouterOptions = { url: 'pages/Index' }
    ui.getRouter().back(options)
}
```

组件内从 `this.getUIContext()` 传入 ui。调用方等待 openDetail 的结果再结束加载，失败时留在当前页并给出重试入口。实际排障记录脱敏的错误阶段与错误码。不要把弹出栈顶、替换当前页和清除历史混用。

| 意图 | 处理方式 |
| --- | --- |
| 打开新实例或复用同路径页面 | `pushUrl` 默认 Standard。需要复用时考虑 `router.RouterMode.Single`，核对同路径不同业务 ID 是否应保留两份状态 |
| 替换栈顶 | 等待 `replaceUrl(options)` 的 Promise 并处理失败。它不会自动清除更早的所有页面 |
| 返回 | `back()` 或 `back(options)` 同步返回 void。目标 URL 不在栈中时不跳转；有多个同名页时回到最靠近栈顶的匹配页 |
| 离开未保存页面时确认 | 有改动时使用 `showAlertBeforeBackPage`，传入 `router.EnableAlertOptions`，保存或取消编辑后配对 `hideAlertBeforeBackPage()`。正常 loadContent 只加载页面，不执行路由拦截 |

### 接收参数

详情页以 readDetail 的结果决定是否发起加载。类型断言本身不做校验。缺少参数、ID 非法或数据失效时显示可操作的错误态。复用或返回原页面时核对新的业务 ID 与请求代次，不依赖重新创建组件。接收返回值时按单独的返回参数契约校验，不要套用入栈参数类型。

### 路由配置

按目标模块 `module.json5` 实际引用的页面配置注册 Router 页面。示例使用 `main_pages.json`。Navigation 的目标页单独核实路由表或目的页构造器。

```json
{
    "src": [
        "pages/Index",
        "pages/Detail",
        "pages/Login",
        "pages/Profile",
        "pages/Settings"
    ]
}
```

---

## Navigation 导航组件

ArkUI 承载 Compose 页面时，返回转场闪旧主题可按 [KMP/CMP 宿主排查步骤](cross-platform.md#kmp-与-cmp-迁移和转场)检查隐藏页刷新时机。列表点击后详情加载慢，先区分[首帧响应与页面完成](performance.md#点击响应与首个变化帧)，再评估[预渲染任务复用](arkui-performance.md#列表详情预渲染)。

先确认生效的栈与目标页注册。只改动画时保留原有路由契约。系统效果、页面级动画、整段交互与单次禁用分别见[导航转场](#导航转场与中断)。目的页集中创建导致掉帧时，检查[首屏与分帧提交](arkui-performance.md#arkui-首屏与刷新)。

### 基础用法

```typescript
@Entry
@Component
struct NavigationDemo {
    @State pathStack: NavPathStack = new NavPathStack()

    build() {
        Navigation(this.pathStack) {
            // 首页内容
            Column() {
                Button('跳转详情').onClick(() => {
                    this.pathStack.pushPathByName('Detail', 'Hello')
                })
            }
        }
        .title('首页')
        .navDestination(this.navDestinationBuilder)
    }

    @Builder
    navDestinationBuilder(name: string, param: Object) {
        if (name === 'Detail') {
            DetailPage({ pathStack: this.pathStack, content: param as string })
        }
    }
}
```

### 目标页面

```typescript
@Component
struct DetailPage {
    @State pathStack: NavPathStack = new NavPathStack()
    content: string = ''

    build() {
        NavDestination() {
            Column() {
                Text(this.content).fontSize(20)
                Button('返回').onClick(() => { this.pathStack.pop() })
            }
        }
        .title('详情页')
        .hideBackButton(false)
    }
}
```

### NavPathStack 常用方法

下列调用按场景单独选择。查询前先检查索引仍在当前栈内，连续点击、取消转场和深链直达时不要假定某个页面必然存在。

```typescript
let stack: NavPathStack = new NavPathStack()

// 入栈
stack.pushPath(new NavPathInfo('Detail', 'Hello'))
// 等价写法：stack.pushPathByName('Detail', 'Hello')

// 替换
stack.replacePath(new NavPathInfo('Login', ''))

// 出栈
stack.pop()          // 弹出栈顶
stack.popToName('Home')  // 弹出到指定页
stack.popToIndex(0)      // 弹出到指定位置
stack.clear()            // 清空栈

// 查询
stack.size()          // 栈大小
stack.getParamByIndex(0)  // 处理参数缺失并按路由契约检查类型
stack.getAllPathName()  // 所有路径名
```

### Navigation 样式

```typescript
Navigation(this.pathStack) {
    // 内容
}
.title('我的应用')
.titleMode(NavigationTitleMode.Mini)     // Mini / Full
.hideNavBar(false)                       // 显示导航栏
.hideToolBar(false)                      // 显示工具栏
.mode(NavigationMode.Stack)              // Stack（导航栈）/ Split（分栏）
```

---

## Tab + Navigation 组合模式

底部 Tab 与 Navigation 导航是实际项目中最常见的组合。按底栏是否保留和各页签是否需要独立历史来选择。

| 交互要求 | 栈与容器 | 易错点 |
| --- | --- | --- |
| 进入详情后隐藏底栏 | 外层 Navigation 持有共同的栈，Tabs 在根内容内。所有页签向同一栈提交目标 | 不要在每次点击时创建新栈。检查返回后选中的页签及列表位置 |
| 详情页仍能切换底栏，返回各自历史 | 每个页签持有自己的稳定 NavPathStack 与 Navigation。切换时保留各自状态 | 系统返回先交给活跃页签，避免多个监听同时 pop。为深链先切换目标页签，再交给该页签的栈 |
| 仅切换静态内容，没有子导航 | 直接用 Tabs 或现有自定义栏 | 条件分支移除组件可能销毁内部状态。明确草稿、选择和播放位置的持有者 |

多页签回归覆盖快速连点、详情页切换页签、手势返回取消、折叠展开及重新进入。若还需在进程回收后恢复，检查[任务恢复与接续](#任务恢复与跨设备接续)。

## 导航转场与中断

先追踪生效的 NavPathStack、Navigation 容器、来源页和目标 NavDestination。确认操作是 push、pop 还是 replace、要改变哪一侧、是否要随手势回退。传统 Router 页的 `pageTransition()` 和组件的 `transition` 有各自的生效范围。先检查现有委托，避免同一跳转被多处驱动。

### 按最小作用域选接口

| 需求 | 入口及软件版本 | 注意事项 |
| --- | --- | --- |
| 只对本次跳转关闭动画 | 核对栈方法的 animated 参数，如 `stack.pop(false)` | 不要永久改变所有后续跳转 |
| 对整个导航栈关闭动画 | `NavPathStack.disableAnimation(true)`，API 11+ | 临时策略由当前拥有者在退出时恢复，检查误关导致自定义转场不执行 |
| 标题、内容或某页系统效果 | `NavDestination.systemTransition`，API 14+ | `NONE`、`TITLE`、`CONTENT` 针对当前页面，`FADE`、`EXPLODE` 从 API 15 起支持。另一页仍可能有动画 |
| 只定制目标页进出 | `NavDestination.customTransition`，API 15+ | 用 operation 与 isEnter 两个参数决定起止状态，返回 `NavDestinationTransition` 数组。用 event 驱动属性变化，结束清理，不在 build 中重复启动 |
| 两页协同、自定义整段转场 | `Navigation.customNavContentTransition`，API 11+ | 委托接收 from、to、operation，返回 `NavigationAnimatedTransition`。只接管命中的路由对，未命中时返回原委托结果或 undefined |

### 手势中断与完成

- 交互式代理需 API 12+。先检查工程和设备支持，选择交互式委托时设置 `isInteractive`。从 `transition` 回调接收代理，每次导航只发起一次栈操作。用窗口与转场实例隔离当前代理。
- 按实时容器尺寸和手势方向计算进度，防止零宽与非有限值。更新前限制在 0 到 1。核实代理仍属于当前操作，再调用可选方法 `proxy.updateTransition?.(progress)`。
- 成功结束调用 `finishTransition()`。取消交互时调用 `cancelTransition?.()` 让框架恢复原栈，不再额外 pop 补偿。两个结束分支互斥。非交互式动画不能靠 cancel 回滚，正常结束也要明确通知完成。
- `onTransitionEnd(success)` 中清理快照、遮罩、输入拦截和代理。旧操作迟到时不得清除新操作的状态。手势取消、系统打断、页面销毁和超时都检查残留透明度、位移、缩放和不可点击区域。

### 卡片或图片连续展开

如果详情需要从半露出的卡片展开，或直播要在进出详情时连续显示，按[一镜到底的实测几何与画面交接](arkui-card-transition.md)处理。先核实这次跳转由谁驱动，避免系统位移和自定义裁剪同时执行。

1. 绑定稳定且唯一的源组件 ID，点击时记录当前业务 ID、源矩形、圆角和裁剪，确保源与目标的坐标系、单位和系统栏偏移一致。详情直接启动或无有效来源时走正常导航。
2. 使用已有转场实现。若工程已集成 `@hmanimations/ezcustomtransition`，核实 Stage 窗口初始化、配置变化转发和父 Navigation 的委托。源侧生成参数时区分卡片与图片模式，目标页按参数初始化会话、对齐目标并在尺寸变化时更新。仅在实际方案要求时调整默认标题栏、沉浸式和背景归属。
3. 等待目标区域测量完成再交接真实内容，保证交接前后只有一份可见主体。旋转、分窗、查看下一张图后返回时按当前记录重取位置。源项已删除、滚出屏幕或复用给其他记录时，退回普通转场，避免动画飞向另一行。

### 验收

覆盖进入、系统返回、手势完成与取消、连击、旋转、无来源直达和列表重排。逐帧观察首尾是否闪白、变形、双影，核对栈深度、列表位置、目标记录与焦点。若主要问题是进入阶段长帧，分别记录目的页首次构建和动画过程的帧耗时，避免仅缩短动效时长。

## 任务恢复与跨设备接续

先区分同机系统回收、普通冷启动、用户明确打开的新链接和另一设备接续。列出哪些页面可恢复、哪些必须重新鉴权、哪些操作不可重放。对支付、提交、删除等动作只恢复可查看状态，不自动重发命令。

### 共用的页面状态

以编辑草稿为例。保存版本、业务 ID、选中页签、滚动锚点和草稿版本。页面操作时持续更新小快照，较大内容走已有持久化通道。不要保存组件、句柄、闭包、凭据或整个对象图。按实际框架对路由参数和 Want 的序列化限制做往返测试。

恢复时验证版本、账号、内容是否仍存在和权限，按业务 ID 重新取数。失败时回到可用上级页并保留可取回的草稿。来源页和目标页各自保留一份恢复代次，防止旧请求覆盖用户刚选择的目标。

### 同机恢复

1. SDK 支持时在目标 UIAbility 初始化中调用 `this.context.setRestoreEnabled(true)`（API 14+），捕获失败。检查项目是否已有其他恢复管理逻辑。
2. 在 `onSaveState` 按 reason 同步写入已准备的快照，明确返回对应的 `AbilityConstant.OnSaveResult`。同意两类保存时可返回 `ALL_AGREE`。避免到同步保存回调才发起异步读盘。API 20+ 若已实现 `onSaveStateAsync`，优先进入异步回调，应修改实际生效的分支，避免双写。
3. 在接收端结合可用的 `ohos.ability.params.abilityRecoveryRestart` 标记、有效快照和显式启动目标判断，不能仅靠 `launchReason`。进入恢复分支时保护默认首页跳转、首次引导和默认状态写入。
4. 采用 Navigation 自动恢复时，核实目标版本的支持范围，配置稳定的 Navigation `.id()` 和容器、目标页的 `.recoverable(true)`。只对已能独立恢复数据的页面开放。不可序列化的路由参数和自定义 onPop 回调不能依赖自动恢复。参数缺失时在目标页检查并回退，避免系统恢复后又手动 push 同一栈。

### 跨设备接续

- 检查两端应用身份、版本、账号、目标 Ability、接续支持和 `module.json5` 中的 `continuable`。源端用 `onContinue(wantParam)` 写入可迁移状态，按是否允许继续返回 `OnContinueResult`。异步重载需核实 API 18+。不可接续的步骤明确拒绝。
- 小数据传版本化参数，较大数据走已配置的分布式对象或业务同步。文件名和源端私有 URI 不能证明目标设备能读取附件。传输资源要验证可访问性、完成状态和重试。
- 目标冷启动 `onCreate` 与热启动 `onNewWant` 共用接收逻辑。核对 `LaunchReason.CONTINUATION`，从新 Want 取数据。使用系统页面栈恢复时，在生命周期方法返回前于主线程同步调用 `this.context.restoreWindowStage(localStorage)` 并捕获异常。需要的窗口初始化在 `onWindowStageRestore` 复用，成功后避免再次 loadContent 覆盖已恢复的页面。
- 自管路由时明确由哪一处重建，校验参数后只消费一次。接续失败要有可见落点，保留源端数据，避免空页面或重复导航。

### 判定恢复是否真的发生

同机走“编辑 → Home 退后台 → 确认系统回收且进程已变化 → 桌面图标重入”。普通热切换、主动强停和命令行新启动不能单独证明系统恢复成功。跨设备分别测目标未启动和已在前台。核对内容、选中项、返回路径、失效账号、重复恢复和普通启动互不干扰。
