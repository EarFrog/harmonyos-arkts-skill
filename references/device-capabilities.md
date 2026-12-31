# 多设备、输入与窗口适配

[从输入事件到一个业务动作](#从输入事件到一个业务动作) · [硬件与相机](#硬件与相机) · [Web 页面仅在某种形态错位](#web-页面仅在某种形态错位) · [沉浸式窗口与避让](#沉浸式窗口与避让) · [窗口尺寸与响应式布局](#窗口尺寸与响应式布局) · [折叠姿态与旋转](#折叠姿态与旋转)

先还原同一任务在正常和异常设备上的入口、形态、窗口和焦点。宽度变化见[响应式布局](#窗口尺寸与响应式布局)，折展或旋转见[姿态与方向](#折叠姿态与旋转)，系统遮挡见[窗口避让](#沉浸式窗口与避让)。

## 从输入事件到一个业务动作

- 点击、触控板、键盘确认和辅助操作复用同一业务命令。检查一次物理事件是否同时触发底层触摸和合成 click。区分重复分派与合法连续点击，不要用任意延时掩盖。
- 鼠标悬浮提供反馈，右键菜单按当前行定位。任务须有不依赖悬浮的触屏入口。拖出控件、取消、焦点离开时释放捕获状态。
- 键盘检查 Tab 正反顺序、方向键分组、Enter 确认、Escape 关闭和弹层退出后焦点恢复。编辑框组合输入期间不要截获文本快捷键。控件消失或折叠换列后把焦点转给可见的语义对应项。
- 手写笔区分悬停、接触、压力、轻捏和抬起。按 pointer ID 区分笔与手指。书写期间按业务决定是否允许滚动或缩放。按[输入事务](native-canvas-performance.md)验证压力缺失、Cancel 和多指切换。

### 手写笔轻捏唤起波轮

项目已使用 SubWinWaveWheel 时，先查本地 HAR、模块注册、图标资源、工具 ID 映射和控制器的创建/释放位置。若它已监听 Pen Kit，不再重复监听。自行接入时核对当前 SDK 的 `stylusInteraction` 与 `squeeze`，按页面可见性成对订阅和取消。轻捏时间戳不包含笔尖位置，用项目可用的最后输入坐标或安全区锚点定位，考虑左右手、窗口偏移与边缘裁切。

菜单项应调用当前工具命令，关闭后焦点回到画布，不把轻捏记为笔画。无笔或不支持时保留工具栏。已有 `testShow()` 只能验证菜单展示及回调，正式包不带调试按钮。真机再验轻捏、连续调用、退出和再次进入。

## 硬件与相机

系统能力、具体设备、权限、当前可用状态分开验证。先对照目标 SDK 的 SysCap，再枚举镜头或传感器，检查权限和会话占用。缺硬件时隐藏不可用动作或提供替代；权限被拒与暂时占用给不同恢复路径。

- 预览变形时查实际输出宽高、传感器方向、显示旋转、前置镜像与 Surface 的裁剪方式。横竖屏变换和绘制层不能各旋转一次。点击对焦按相反顺序还原裁剪、缩放、镜像和旋转。
- 花屏或逐行偏斜时，按平面区分宽度、每像素步长、行跨度和有效字节。按行访问 `base + row * rowStride + column * pixelStride` 前验证末字节与缓冲区长度。色度子采样按实际格式计算，不把 Y 平面的尺寸用于所有平面。
- 折展后镜头不可用时重新枚举，检查旧会话回调是否污染了新预览。退出、恢复和异常均释放图像与会话。验证前后置、镜像、快速切换和后台恢复。

## Web 页面仅在某种形态错位

先比较 ArkWeb 容器实际边界与网页 viewport。前者错误先修 ArkUI 约束和安全区。后者错误对照两种视口的 meta viewport、CSS 像素、缩放、媒体查询和溢出元素。每次对照保留相同内容、字体缩放和滚动位置。

1. 比较根节点 clientWidth 与 scrollWidth，再沿异常节点逐层看计算样式、min-width、子项固有宽度、固定定位和变换。外层网格已换列但子项仍用视口 vw 时，优先让子项按容器布局。
2. 两个尺寸都错时先修共用约束。只有一个区间出错时限制样式影响范围，在断点两侧回测。避免整页缩放、强制手机窄版或全局隐藏溢出来掩盖不可达内容。
3. 验证中间宽度、旋转后返回、软键盘弹起、最后一项可达及触摸落点。无网页控制权时记录可复现场景和需网页端处理的规则，不把临时调试样式当成交付。

## 沉浸式窗口与避让

先定位窗口所属的 UIAbility、主窗口或子窗口、当前窗口模式和页面根容器。列出当前系统栏策略和父容器已消费的边，确认效果只属于当前页还是整个窗口。按实际编译 SDK 和最低运行版本选择接口。

### 选择沉浸范围

| 目标 | 接入与排查 |
| --- | --- |
| 背景延伸，标题和按钮留在安全区 | 在贴合安全区边界的背景容器上按边设置 `expandSafeArea`。检查固定宽高、margin 和滚动父容器，必要时将背景扩展移至滚动容器自身 |
| 仅某页内容延伸 | API 20+ 可在接触非安全区边界的组件上使用 `ignoreLayoutSafeArea()` 配合 `LayoutPolicy.matchParent`，对可能被遮挡的交互区单独避让 |
| 整个窗口内容延伸 | 检查当前窗口配置及默认行为，按需设置 `setWindowLayoutFullScreen(true)`。系统栏显隐、图标明暗和布局避让分别处理。临时修改时在退出后恢复原策略 |

### 按症状选择处理步骤

- **背景到不了边缘**。确认背景容器接触目标安全区边界。只延伸顶部时可用 `.expandSafeArea([SafeAreaType.SYSTEM], [SafeAreaEdge.TOP])`。如果滚动子项无效，把策略放到滚动容器，核对裁剪。Video 背景延伸不会自动放大视频画面。检查 Navigation 或 Tabs 已经处理的底边。
- **视频进入全屏后系统栏仍可见**。只需隐藏系统栏时无需改变窗口布局范围。单独核对 `setSpecificSystemBarEnabled('status', false)` 和 `'navigationIndicator'` 等目标栏。非全屏模式下不要仅凭 Promise 成功判断效果。进入前保存应用原策略，记录每步成功状态，部分失败、返回或快速换页时仅由当前策略所有者恢复。处理异步错误，防止旧页回调覆盖新页。
- **状态栏高度为零**。先看系统栏可见性与窗口类型。需要在隐藏时保留空间且 API 22+ 支持该类型时，再用 `getWindowAvoidAreaIgnoringVisibility`。全局悬浮窗、模态窗或系统窗口还需核对 `setSystemAvoidAreaEnabled(true)` 和实际能力。
- **自由窗右上角遮挡**。内容加载生效后再按需调用 `setWindowDecorVisible(false)`。标题栏隐藏后仍要用 `getTitleButtonRect()` 与 `windowTitleButtonRectChange` 适配控制按钮。SDK 26 的 `TitleButtonRect` 已用 vp，先与工具栏求交，不再执行 px2vp。不要用底部系统三键的避让值代替标题按钮矩形。
- **输入框被盖住或抬起两次**。确认当前键盘策略是压缩视口、上移还是应用接管。测量焦点项和调整后的可视底边，只滚动仍被遮挡的部分。键盘收回后重新计算，保留用户滚动位置。

### 处理旋转、挖孔和三键导航

1. 为每个窗口保留独立状态，初始化时查询 `getWindowAvoidArea`。常用类型包括 `TYPE_SYSTEM`、`TYPE_CUTOUT` 和 `TYPE_NAVIGATION_INDICATOR`。Stage API 26+ 查询 `TYPE_FLOAT_NAVIGATION` 前先等待 `setFloatNavigationAvoidAreaEnabled(true)` 成功。能力不可用时保留普通系统避让。
2. `avoidAreaChange` 每次只更新命中的类型。按上、下、左、右缓存矩形，收到空区域时也要覆盖旧值。旋转或折叠时，可在 `windowSizeChange` 中重取当前启用的类型并成批提交，避免中间帧错位。仅尺寸未变的系统栏切换仍靠避让事件。
3. 对与目标控件相交、从同一边界开始的遮挡取最大覆盖深度。把 px 用当前窗口的 UIContext 转成 vp，再扣除已经消费的部分。不同边分别保留。例如顶部覆盖 90 px 和 105 px，右侧三键占 60 px，结果为上 105、右 60。顶部已由父级完全避让时子项额外留白为零。
4. 窗口更换或销毁时按原回调逐个 `off`，使旧窗口尚未完成的查询失效。避免误注销其他页面共享的监听。

### 验收

对照竖屏、横屏、手势与三键切换、键盘开合、自由窗缩放和连续进出全屏。检查各边值能回到零、标题与底部按钮可点击、退出后系统栏恢复。交付时说明修改的作用域、监听归属、已测窗口形态和未验证分支。

## 窗口尺寸与响应式布局

多端适配先按[栅格](ui-layout.md#栅格与内容列数)规划内容。仅需调整每行项数、宽度或间距时，直接配置栅格各档参数。需要切换整页导航、主从分栏等结构时，优先读取当前窗口的系统断点。分栏后，栏内卡片继续按局部栅格排布。例如屏幕宽 1280 vp，分屏后窗口宽 800 vp，右栏只剩 480 vp，窗口通常为 md，右栏可以按 sm 排版。

### 选择窗口断点接口

核对产品的编译 SDK、`targetSdkVersion`、`compatibleSdkVersion`、运行时 API 和设备能力。编译 SDK 必须声明所用接口。最低兼容版本低于接口起始版本时，在调用前判断设备 API。跨版本共用组件可沿用查询方案，避免在公共初始化路径提前访问新装饰器或枚举。不要为适配布局抬高最低版本。以下以 ArkTS Stage 应用为例。

| 条件 | 优先路径 | 更新时机 |
| --- | --- | --- |
| API 22+，页面结构随窗口断点切换 | 优先用 `@Env(SystemProperties.BREAK_POINT)` | 组件直接读取两个断点，框架随变化刷新 |
| API 22+，断点变化需触发业务动作 | 在 `ui.getUIObserver()` 上监听 `windowSizeLayoutBreakpointChange` | 主动查询初值，后续使用回调的 `widthBreakpoint`、`heightBreakpoint` |
| API 13+，主动查询或兼容 API 13–21 | 在当前 UIContext 调用 `getWindowWidthBreakpoint()`、`getWindowHeightBreakpoint()` | 查询只返回快照。需要持续响应时，在 `windowSizeChange` 中重读两项 |
| 无窗口断点接口，如 API 12 | 仅需换列时优先用声明式栅格。整页从 `win.getWindowProperties().windowRect` 取初值 | 监听 `windowSizeChange`，用[当前 UI 实例](ui-layout.md#px--vp-转换规则)将宽度从 px 转为 vp。高宽比使用同单位的高除以宽 |

- **声明式**。从 `@kit.ArkUI` 导入 `uiObserver`，在 `@Component` 或 `@ComponentV2` 内声明 `@Env(SystemProperties.BREAK_POINT) bp: uiObserver.WindowSizeLayoutBreakpointInfo`。在布局中直接读 `this.bp.widthBreakpoint` 和 `this.bp.heightBreakpoint`。该属性只读，不赋初值，不用它初始化其他字段，也无需再建手动监听。
- **手动监听**。用 `this.getUIContext()` 或 `loadContent` 成功后的 `win.getUIContext()`，先订阅再同步初值。窗口尺寸事件在 `win` 上订阅。依赖尺寸手动更新时，若显示缩放也影响布局，在 UIObserver 上监听 `densityUpdate`（API 12+）并重新查询。
- **清理**。每个窗口独立持有状态和订阅。初始化失败、换窗或退出时，用原对象和原回调 `off`，丢弃旧窗口迟到的更新。不要清除其他调用方的监听。

### 宽度和高宽比

系统返回 `WidthBreakpoint` 和 `HeightBreakpoint` 枚举。`WIDTH_XS` 和 `HEIGHT_SM` 的枚举值均为 0，不能用真假判断是否已获取。下表为典型默认区间，供排查、测试和低版本回退。部分设备可调整阈值，系统返回值优先。项目自定义的最小栏宽等约束另行判断。

| 宽度枚举 | 窗口宽 W（vp） | 常见窗口 |
| --- | --- | --- |
| `WIDTH_XS` | W < 320 | 极窄窗口 |
| `WIDTH_SM` | 320 ≤ W < 600 | 手机竖屏、折叠屏外屏 |
| `WIDTH_MD` | 600 ≤ W < 840 | 手机横屏、折叠屏展开、平板分屏 |
| `WIDTH_LG` | 840 ≤ W < 1440 | 平板横屏、三折叠全展开 |
| `WIDTH_XL` | W ≥ 1440 | 电脑大窗口 |

固定宽度只改高度，也可能触发重排。例如宽度同为 720 vp 时，下面三种窗口通常都为 `WIDTH_MD`。

| 高度枚举 | 高宽比 R = H/W | 窗口示例（宽 × 高，vp） | 可选处理 |
| --- | --- | --- | --- |
| `HEIGHT_SM` | R < 0.8 | 720 × 360 横向 | 缩短固定区，图文改为左右排布 |
| `HEIGHT_MD` | 0.8 ≤ R < 1.2 | 720 × 780 近方形 | 保留完整标题，按内容决定是否分栏 |
| `HEIGHT_LG` | R ≥ 1.2 | 720 × 1200 纵向 | 纵向延伸列表，保留阅读宽度 |

高度断点描述比例。键盘弹出后要测实际可见区才能判断还放得下多少内容。不能凭近方形窗口推断设备已展开或处于[悬停姿态](#折叠姿态与旋转)。

### 最低兼容 API 12 的示例

示例面向使用 API 13+ SDK 编译、最低兼容 API 12 的普通 Stage 应用。md 及以上可考虑分栏，横向窗口用紧凑标题。低版本路径无需访问新枚举。若编译 SDK 只有 API 12，只保留尺寸路径。

```typescript
import { BusinessError, deviceInfo } from '@kit.BasicServicesKit'
import { window } from '@kit.ArkUI'

interface PageLayout {
  canSplit: boolean
  compactHeader: boolean
}

function readPageLayout(win: window.Window): PageLayout | undefined {
  try {
    const ui = win.getUIContext()
    if (deviceInfo.sdkApiVersion >= 13) {
      const width = ui.getWindowWidthBreakpoint()
      return {
        canSplit: width === WidthBreakpoint.WIDTH_MD ||
          width === WidthBreakpoint.WIDTH_LG || width === WidthBreakpoint.WIDTH_XL,
        compactHeader: ui.getWindowHeightBreakpoint() === HeightBreakpoint.HEIGHT_SM
      }
    }
    const rect = win.getWindowProperties().windowRect
    if (rect.width <= 0 || rect.height <= 0) return undefined
    return {
      canSplit: ui.px2vp(rect.width) >= 600,
      compactHeader: rect.height / rect.width < 0.8
    }
  } catch (error) {
    console.warn(`读取窗口布局失败，错误码 ${(error as BusinessError).code}`)
    return undefined
  }
}
```

初始化和变化回调共用此函数。收到 `undefined` 时保留当前窗口已有布局，等待有效数据。

使用 API 26.0.0+ 编译工具链时，版本判断优先写成 `if (deviceInfo.apiAvailable(13))`、`if (deviceInfo.apiAvailable(22))` 或 `if (deviceInfo.apiAvailable('26.0.0'))`。旧工具链对上述 API 13、22 的底座接口使用 `deviceInfo.sdkApiVersion` 判断。仅检查 SysCap 无法区分同一能力下新增的接口。

### 确定改动范围

| 可观察问题 | 先检查 | 处理路径 |
| --- | --- | --- |
| 单行文字挤掉操作按钮 | 父容器有无宽度约束，固定子项和间距占用多少 | 优先给文字剩余宽度并按设计换行或省略。必要操作保留，次要项再考虑 displayPriority |
| 图片变形或截断 | 容器比例、图片原始比例和裁剪要求 | 分开调整容器 `aspectRatio` 和图片 `objectFit`。完整展示用 Contain，允许裁剪才选 Cover，不限制整页宽度 |
| 宽度足够但高度紧张 | 横屏、小方屏、键盘弹起时实际剩余高度 | 主内容允许滚动，底栏占位参与计算。优先验证短屏能到达最后一项 |
| 宽屏列表详情空白 | 现有 Navigation 栈、NavDestination 注册与选中状态 | 核对 Auto/Stack/Split 切换及空详情占位。明确是 EasyGo 平行视界时先查项目的 easy_go.json 和路由配置，避免叠加两种分栏 |
| 侧栏展开后卡片仍保持原列数 | 栅格实际宽度与窗口宽度是否不同 | 局部内容用容器断点。全局导航继续按窗口判定 |

### 分栏与断点

- 同一档内优先拉伸、等比缩放、延伸或折行。跨档后按内容选结构。列表与详情可分栏，卡片可重复排成多列，底部 Tab 可挪移到侧边，长文可缩进居中。
- 设计上可从 md（通常 600 vp）评估主从分栏，从 lg（通常 840 vp）评估侧边导航。先验证两栏最小宽度、间距与避让都能满足。底部导航移到侧边后，重新检查剩余内容区能排几列。
- 复用项目已有的[状态模型](arkui-state-migration.md)，从同一组断点派生列数、侧栏、底栏与间距。由宽回窄时恢复全部派生值，保留导航栈、列表位置、选中记录和输入内容。断点已变但界面没变时，核对写入方、订阅键和实际读取字段。不要在每次尺寸变化时重建页面。

### 容器断点示例

假设设计要求内容区至少 600 vp 才显示双列，可按以下方式配置卡片列表的栅格。数值取自示例设计，实际用两张卡片最小宽度、间距和边距确定断点。

```typescript
GridRow({
    columns: 12,
    breakpoints: {
        value: ['600vp'],
        reference: BreakpointsReference.ComponentSize
    }
}) {
    ForEach(this.items, (item: string) => {
        GridCol({ span: { xs: 12, sm: 6 } }) {
            Text(item)
        }
    }, (item: string) => item)
}
```

这里只设置一个阈值，容器的两档依次叫 `xs`、`sm`，600 vp 时进入 `sm`，与同宽窗口的 `WIDTH_MD` 可以同时成立。示例假设每个字符串唯一且稳定。实际列表使用业务 ID。测试 599、600、601 vp 三个容器宽度，并在外层窗口宽度不变时展开侧栏，检查内容区能独立退回单列。

### 验收

复测最低兼容版本和使用新接口的版本。记录“窄 → 宽 → 窄”每步的窗口尺寸、两项系统断点、内容区尺寸、实际列数和导航模式。覆盖阈值两侧和等号、只改高度、分屏拖动、折展旋转、显示缩放、大字号、深浅色和两个不同宽度的窗口。窗口与避让区同时变化时只扣一次已消费的空间。验证操作可达、状态保留、换窗后无旧回调和布局振荡。

## 折叠姿态与旋转

先分别记录物理折叠状态、显示模式、窗口矩形、页面方向请求和实测内容区。屏幕旋转角相对设备自然方向，同样的 0° 在不同设备上不一定代表竖屏。布局由可用空间决定。

### 是否进入上下分区

1. 支持 Stage API 26 时，用所属窗口的 `isInWindowPostureMode(window.WindowPostureMode.DESKTOP_MODE)` 读初值，成对使用 `onWindowPostureModeChange`、`offWindowPostureModeChange`。进入页面时已经悬停也要生效。
2. 对缺少接口的版本，结合可用的 `getFoldStatus()`、`foldStatusChange`、`foldDisplayModeChange` 和窗口变化判断。半折叠只是候选，还要检查横向折痕是否完整落在全屏或最大化窗口内、两侧是否够用。局部相交只处理遮挡。仅屏幕变宽不触发悬停逻辑。
3. 首选当前 Display 实例的 `getLiveCreaseRegion()`（API 20+，处理能力缺失和显示器失效），能力受限时核对 `getCurrentFoldCreaseRegion()`。多条折痕逐条求交。坐标未知或错屏时先回退正常布局，避免把屏幕中线当成实测折痕。

### 几何与方向

- 将显示器与窗口放在同一方向、同一坐标原点的 px 空间。横向折痕与窗口有横向重叠时，取上界 `max(0, creaseTop - windowTop)` 和下界 `min(windowHeight, creaseBottom - windowTop)`。下界不大于上界表示无交集。映射到实际内容容器时再减容器偏移，按当前 UIContext 转成 vp。纵向折痕交换轴。
- 例：窗口纵向范围为 300–1500 px，折痕 840–900 px，本地禁放区为 540–600 px。上区高度 540 px，下区剩余 600 px，另扣未消费的系统边距。分屏只截到折痕的一角时，处理实际遮挡，不强制上下分区。
- 上区取景或播放，下区让主操作优先可达。控件放不下时收起次要项或提供滚动。padding 无法保证超出内容被裁剪。
- 核对 `module.json5` 初始方向和各处 `setPreferredOrientation` 的最后写入者。检查前台全屏与分屏差异。跟随桌面用 FOLLOW_DESKTOP。需尊重用户旋转开关时核对 AUTO_ROTATION_RESTRICTED，AUTO_ROTATION 本身不受开关控制。智感旋转依赖设备与系统设置，排查固定方向覆盖，无需另起传感器监听。API 26 的 `setPreferredOrientationWithResult` 返回对象中检查 `executionResult`。忽略或待处理时等待真实窗口变化，不反复请求。退出临时全屏后恢复原策略，避免过期回调覆盖新页面。

### 拍摄、播放与回归

窗口调整只改变约束时保留播放器、播放位置、导航与编辑状态。折展导致可用镜头、输出配置或 Surface 改变时，先使旧代次无效，串行释放旧会话，再按实际设备能力重建预览。确认预览宽高比已按旋转方向换算，镜像只做一次。花屏优先查每个平面的 rowStride、pixelStride 和格式，不把像素宽度直接当字节数。

测冷启已半折、连续开合、锁定旋转、横屏进入多窗、窗口移离折痕、拍摄中切镜头和后台恢复。检查预览不倒置、操作区不跨折痕、播放不从头开始、退出后无遗留监听。
