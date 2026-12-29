# 账号保护、设备管控与企业空间

仅按项目已有角色和真实授权接入。区分普通应用、已获用户许可的守护应用和企业管理员。界面可见、权限声明、管理角色生效和策略真正执行分别核实。以下是集成与排障清单，不自动实施管控、处置或清除数据。

## 未成年人模式与屏幕时间

1. **系统联动**。Account Kit 先核实 Stage、账号和设备支持，使用 `minorsProtection.supportMinorsMode` 与 `getMinorsProtectionInfoSync` 读取状态。区分不支持、尚未解锁、已关闭和应用内状态。未解锁时不能用默认值覆盖旧状态。只由明确的用户操作进入系统引导和监护凭据验证，返回后重新查询。事件订阅不能重复注册。
2. **对象选择**。核对 `ohos.permission.MANAGE_SCREEN_TIME_GUARD` 和 `guardService.getUserAuthStatus()`。需要授权时由用户发起 `requestUserAuth`，完成后重查。通过 `appPicker.startAppPicker` 取得本次选择的 token 数组，作为 `AppInfo.appTokens`。保留本次限制类型、范围和对象集合。取消、空选择、无效 token 分开处理。`TRUSTLIST_TYPE` 约束清单外应用，`BLOCKLIST_TYPE` 约束清单内应用。许可清单为空可能扩大作用范围，空选择不能自动下发。不能将 token 跨设备复用。
3. **限制与策略**。核对 `setAppsRestriction` 和 `releaseAppsRestriction` 使用的范围是否一致。即时限制与计时策略可能同时存在。用 `queryGuardStrategies` 查命名策略配置，核对 `startGuardStrategy` 的启动日期和实际启停。API 26+ 的 `queryGuardStrategyData` 仅适用于 `INCLUSIVE_DURATION_TYPE` 策略的用时查询。不要将其他类型的“不支持”当成已用零分钟。区分添加、更新和实际开始计时。不要只根据设置成功或单个策略停止断定总限制已变化。
4. **拦截页跳转**。在 `onCreate` 和 `onNewWant` 共用解析逻辑，按目标声明检查调用来源、token、strategyNames 和 isSetAppsRestriction。策略名列表可能为空或包含多个值。参数缺失或失效时回到安全说明页，不能把外部参数视为授权。恢复前台后重新查询，防止重复跳转。

验收采用授权测试账号，分别覆盖撤销授权、重启、旧状态晚到、范围变更、多个策略冲突和取消选择。检查提示文字、返回路径和焦点，避免反复弹出授权框。

## 企业受管设备

| 任务 | 先查什么 | 失败时保留的证据 |
| --- | --- | --- |
| MDM 管理扩展 | 核实 EnterpriseAdminExtensionAbility 的声明、角色和账号域。本管理员启用时核对 `onAdminEnabled`；超级管理员监听其他管理应用启用时核对 `onDeviceAdminEnabled`。回调只做必要处理，按事件标识去重，耗时上报移出回调 | 区分扩展未启动、事件未订阅、策略未生效和上报失败。不要依赖固定回调顺序 |
| 文件分类 | 核对 FileGuard 的账号与允许路径。`startFileScanTask` 通过回调交付批次，等 `onTaskCompleted` 后核对总数。通过 `queryFileTag` 复核标签，不用首批数据代表扫描完成 | 扫描范围、任务结束信号、分类和自定义标签差异。按所有权关闭文件，不输出原文 |
| 跨空间传输 | 区分策略方向、审批和实际传输。SDK 26 的 transactionNum 与 auditId 分别是 19 位和 9 位数字字符串，保留前导零。核对 `setAuditInfo` 返回码，并按原事务用 `getAuditInfo` 读回审批结果 | 区分请求已受理、审批完成和文件真正可访问，重试前查询原事务 |
| 工作空间 | 分别用 `isEnterpriseWorkspaceEnabled`、`queryWorkspace` 和无参 `isEnterpriseWorkspace()` 核实是否启用、是否已创建以及应用当前是否在工作空间。拿查询返回的真实标识关联配置 | 管理端设置和设备端生效可能异步。重查确认，不能以重建或删除工作空间代替状态同步 |
| 企业威胁防护 | 仅在已有防护产品中核对受管范围。`scanBundleFiles` 与 `queryIsolatedFiles` 分别回传扫描结果和隔离记录，各自等待 `onComplete`，账目分开 | 扫描命中与授权处置分开。保留可追溯标识，恢复冲突交由有权限的管理员处理，不自动删除、隔离或终止进程 |
