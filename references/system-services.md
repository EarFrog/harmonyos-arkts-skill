# 系统服务、推送与实况窗

[日历、联系人与公共文件](#日历联系人与公共文件) · [系统拨号、短信和应用内通话](#系统拨号短信和应用内通话) · [Health Service Kit](#health-service-kit) · [Wallet Kit](#wallet-kit) · [推送与实况窗](#推送与实况窗)

区分系统 UI 接管和本应用直接管理。优先在目标工程核对 Kit 导入、可用设备、调用签名、服务资格及权限。把“打开界面”“用户确认”和“服务实际完成”分开记录，取消或拒绝时保留当前编辑内容。

## 日历、联系人与公共文件

| 用户意图 | 最小接入点与状态核对 |
| --- | --- |
| 使用已有日历或创建专属日历 | 取得 `calendarManager.getCalendarManager(context)`。按需要核对日历读写授权与可见范围。先查目标账户，确实不存在才调用 `createCalendar`，用返回的 Calendar 设置显示配置。删除本应用创建的日程不应顺便删除用户日历 |
| 写入或编辑日程 | 把业务记录映射到日历及 `addEvent` 返回的事件 ID。校验毫秒时间戳、时区、全天边界、提醒和重复规则。优先按 ID 回查，重试前确认是否已经创建。编辑前区分单次、系列和排除日期，删除时限定明确 ID。回测跨日、夏令时切换、重复提交及用户在系统日历先删除 |
| 新建联系人或追加到现有联系人 | API 15+ 核对 `contact.addContactViaUI` 与 `saveToExistingContactViaUI`，使用当前上下文预填选定字段，由用户在系统界面确认。按实际返回的联系人 ID 处理，不为一次 UI 操作额外拉取整本通讯录 |
| 文件列表图标 | 按后缀或统一类型标识选择图标。优先 `fileManagerService.getFileIcon` 异步读取，按类型缓存并按需失效，处理 string 与 Resource 两类结果。列表快速复用时校验当前文件标识，缺失用占位。图标只表示展示类型 |
| .hlink 或移到回收站 | 用 `parseShortcut`（API 23+）解析快捷方式后另查目标 URI 可读性。用户明确要求移除受支持的公共文件时，核实 URI 授权并逐个 `deleteToTrash`，记录返回的回收站 URI 和单项失败。不能自动改成永久删除 |

## 系统拨号、短信和应用内通话

- **拨号**。先查 `call.hasVoiceCapability()`，按 SDK 选择 `makeCall` 的前台拨号重载。无语音能力提供可用的替代入口。打开拨号界面不等于通话接通。仅在业务需观察通话时订阅系统事件，离开时注销。
- **短信**。检查 `sms.hasSmsCapability()` 与当前设备支持。普通应用使用系统编辑界面或受支持的 sms URI，正确编码号码和正文。用户选择卡槽并确认发送。编辑器返回不代表已经送达，不在取消后自行重发。
- **VoIP**。远程来电先查[推送与通知](#推送与实况窗)。系统通话界面由 Call Service Kit 协调，业务信令、媒体和音频路由仍由各自模块负责。

以 callId 管理一通会话。先订阅 `voipCallUiEvent`，再分别用 `voipCall.reportIncomingCall` 或 `reportOutgoingCall` 报告来电或去电。两者返回的 Promise 成功后还要检查 `ErrorReason.ERROR_NONE`，已有蜂窝通话或其他网络通话时按结果处理冲突。

- 来电确认接听后启动信令和媒体，拒接、对方撤销和超时统一进入终止处理。来电上报异常按契约判断是否还需 `reportIncomingCallError`。
- 去电的拨号、对端接听和业务连接分别记录。真实状态变化后再调用 `reportCallStateChange`。静音和音频事件核对本地实际状态，按需 `reportCallAudioEventChange`，避免系统回调和业务事件互相重复触发。
- 挂断只结算一次，停止媒体、释放音频会话与画面。确认无其他通话消费者后解绑监听。验证拨出即挂断、重复来电、锁屏接听和拒绝时对端同时取消。

## Health Service Kit

按用户想读写的记录选择服务。先确认设备、服务范围和能力，使用有效上下文完成 `healthStore.init`。通过 `getAuthorizations` 核对各数据类型的读写范围，按需 `requestAuthorizations`。只有用户明确撤销时才执行 `cancelAuthorizations`。部分拒绝时呈现可用部分，不把无授权、无记录和真实的零值合并。

| 数据 | 读写边界 |
| --- | --- |
| 单项采样点 | 用 `SamplePointReadRequest` 配置类型和时间范围，调用 `healthStore.readData`。核实单位、来源、时间顺序和查询边界。长时段分段读取，按稳定标识消除重叠，不将未返回的数据补零 |
| 睡眠等健康记录 | 用 HealthSequence 表达整体区间与内部片段，校验数据源、跨午夜和片段边界。先核实是否已写入，再 `saveData` 和按类型回查。删除单条优先使用具体记录，批量条件先核对命中范围 |
| 跑步等锻炼记录 | 使用匹配运动类型的 ExerciseSequence 模型和读取请求，区分整次锻炼摘要与附属采样点。核实起止、数据源和实际写入结果。删除时核对实际记录归属与 ID，避免以模糊时间段重复写删 |
| 当日活动三环 | 核实 DAILY_ACTIVITIES 授权和设备支持，用 `healthService.workout.readActivityReport()` 读取当日快照。目标字段可能缺失，分母不为正时只展示有效当前值。保持页面可见时按需更新，隐藏后停止刷新，跨日重新查询，不持久化三环快照 |

## Wallet Kit

先区分测试与正式环境、目标设备及已开通的服务。将服务端订单与授权材料留在对应可信流程，日志不记录钥匙凭证、个人卡号和敏感载荷。

- **车钥匙**。先用 `WalletPassClient.queryPass` 回查已有状态，再按实际分支检查 `canAddPass`、初始化环境并执行 `addPass`。上述三个接口在 SDK 26 均返回 Promise<string>，解析并核实本次调用的业务结果，不能把非空字符串当作成功。已开通应展示原车钥匙。车控另查 ICCE 连接与用户授权，核实目标车辆、设备和监听归属。超时只回查实际状态，不自动重放控制操作。退出时注销监听。
- **交通卡**。按目标设备查询 `getCardMetadataInDevice`。新卡在环境可用后检查 `canAddTransitCard`，过期凭证重新获取。开卡、充值、更新和删卡按卡串行，复用原订单号核实结果。取消、断网或应用重启后先回查业务订单与设备卡状态，不以 UI 返回成功判定到账。

## 推送与实况窗

先确认任务需要用户看到通知、后台同步数据、接听来电，还是持续展示同一业务的进度。仅在端侧创建实况窗时直接检查 Live View Kit。涉及远端投递时，先核对服务、环境和目标实例，再改 UI。

### 按失败位置收集证据

| 可观察的结果 | 下一项检查 |
| --- | --- |
| 无法取得 Token | 实际构建的 bundleName、应用标识、签名证书、云项目是否一致，服务是否已开通。读取错误码，配置错误不要无限重试 |
| 服务器接受发送，设备无表现 | 核对发送环境、目标实例当前绑定、前后台状态、通知开关和消息类别权益。服务端受理不能证明设备已显示 |
| 只有前台收不到或显示两次 | 对照前台展示策略、接收注册时机、系统通知与应用内提示是否同时处理 |
| 通知已显示，点击后空白或重复跳转 | 分别重放冷启动和已有实例复用，记录 Want 到达、导航栈就绪、登录恢复和消费次数 |
| 实况窗首次创建正常，更新失败 | 检查该业务事件是否允许本地更新、活动实例 id、版本号和是否已经结束 |

同一条测试消息用脱敏业务标识关联服务端受理、客户端接收、展示与点击。不要在日志中打印 Token、推送正文或来电号码。用已有脱敏样本或测试环境复现，不以真实用户广播验证接入。

### Token 与接收入口

1. 在模块的 `module.json5`、入口 UIAbility 和现有推送封装中查找 `action.ohos.push.listener`、`getToken`、`receiveMessage`。先识别项目实际使用的 Ability 或扩展机制，避免新旧接收路径重复注册。
2. 通过 `@kit.PushKit` 的 `pushService.getToken()` 取得应用实例令牌，成功后上报现有服务端。按环境、实例和当前账号维护绑定。Token 不代表登录用户，同一账号可以有多台设备。API 18+ 可用 `pushService.on('tokenUpdate', ability, callback)` 更新，按原回调 `off`。处理回调早于旧请求返回的情况，防止旧令牌覆盖新值。
3. 退出或换号时解除旧账号映射，向新账号登记前使上一代异步上报失效。若服务端不可达，记录待同步的解绑状态，接收和点击时复核用户归属。设备端通知授权与取得 Token 分别验证。
4. 使用 UIAbility 接收消息时，只有一个 Ability 声明 `action.ohos.push.listener`，单列一个 skills 项，不给该项附加路由 URI。在该 Ability 的 `onCreate` 入口同步调用 `pushService.receiveMessage(type, this, callback)`，注册前不要等待数据库、网络或页面加载。多种消息共享入口，按需注册相应类型。注册异常与回调中的异步错误分开处理。

### 选择消息处理路径

#### 通知和点击

- 已有页面可交互时再请求通知授权，例如窗口加载成功后在用户开启提醒的操作中调用 `notificationManager.requestEnableNotification`。拒绝后保留页面内状态，避免每次启动反复弹窗。
- 需要前台静默处理时，核对服务端 `foregroundShow: false` 与客户端 `'DEFAULT'` 接收路径（API 14+）。为同一消息选定展示方，避免系统通知与本地重新发布叠加。后台系统已展示的通知不以触发前台回调为验收条件。
- 将 `onCreate` 与 `onNewWant` 交给同一解析器，只接受已知动作和类型正确的业务参数。导航未就绪或需登录时保留待办，恢复后检查账号、目标是否还有效，再按消息 ID 和动作去重。接收与点击是两种事件，不要在接收时提前消耗点击。

#### 后台数据

使用 `'BACKGROUND'` 接收数据。先决定需要最新状态还是逐条处理。若采用系统代理写库，核对以下链路，避免在接收回调中再插入同一份数据。

- `module.proxyData` 的 URI 为 `datashareproxy://{实际包名}/PushMessage`，`metadata.name` 为 `dataProperties`，`metadata.resource` 指向 `$profile:PushMessage`。
- `requiredWritePermission` 使用 `ohos.permission.WRITE_PRIVACY_PUSH_DATA`，核对服务侧资格。此字段描述代理写入要求，不要给客户端机械追加同名申请权限。
- `resources/base/profile/PushMessage.json` 的 `type` 为 `rdb`，检查 `scope` 和 `path` 是否匹配实际数据库和表，例如 `pushmessage/t_push_message` 对应 `pushmessage.db` 与 `t_push_message`。应用首次初始化时确认已建表，核实消息下发也启用了代理写入。用连续两条不同 ID、重复 ID、离线恢复验证条数和幂等消费。

#### VoIP 来电

UIAbility 方案中类型为 `'VoIP'`。沿用接收的 callId，使用 `@kit.CallServiceKit` 的 `voipCall.reportIncomingCall`，检查 Promise 的返回原因及异常。通过 `voipCallUiEvent` 处理接听或拒接，通过 `reportCallStateChange` 同步通话状态。视频接听需确认解锁后目标页可达。按 callId 处理重复来电、超时和远端先挂断，终态停止媒体、清理监听并忽略迟到回调。不要将普通消息走来电通道。

### 实况窗生命周期

- 先检查目标事件的服务权益和允许的操作，再用 `@kit.LiveViewKit` 的 `liveViewManager.isLiveViewEnabled()` 核实设备开关。事件值区分大小写，例如运动 `WORKOUT`、配送 `DELIVERY`。按具体业务确认端侧和推送侧各自能执行哪些操作，不能从存在 `updateLiveView` 推断所有事件都可在本地更新。
- 使用同一业务实例对应的 id 执行 `startLiveView`，按支持情况执行 `updateLiveView` 或 `stopLiveView`。端云混用时对应推送的 activityId。应用重启后用 `getActiveLiveView(id)` 核实活动状态，避免为一次刷新重新创建。
- 启用 `sequence` 时，更新和结束使用比当前更大的值，与推送侧 version 共用一条有序序列。SDK 26 有效范围为 0 到 2147483647。未启用版本校验时，查询可能返回 4294967295，不能把它递增回传。错误码 1003500011 优先检查乱序和重复提交。停止后丢弃旧事件。
- 按场景核对主视图、胶囊、可选外屏数据和点击目标。将高频进度合并，只发布显示值变化的版本，保留最终状态。测试设备关闭开关、旧版本晚到、重复停止和进程恢复。以界面显示的业务状态与最终点击目标验收。

### 按同一条消息验收

先在测试环境用唯一业务 ID 回放一次，再重放同一事件。对照客户端前台与后台、进程仍在与冷启动、打开或关闭通知、断网重连与账号切换。单独保留发送失败、平台限流、端侧未接收、未展示和点击未消费的证据。

- 数据代理开关分别验证。未启用时核对再次进入后的缓存消费，启用时核对实际表、写入时间和行数。数据库初始化与消息回调竞态不能变成静默丢消息。
- Token 重新下发与旧上报交错时，只允许当前实例和账号的最新版本生效。重试按错误性质退避，不能在每次渲染时重新取 Token。
- VoIP 将本机拒接、远端挂断、超时和媒体清理归到同一 callId。锁屏接听与未解锁时取消分别验证。实况窗核对事件支持的端侧操作，不能用重新创建掩盖更新被拒。
