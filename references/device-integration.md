# 设备互联、定位与外设

[配件选择、授权与连接](#配件选择授权与连接) · [外设驱动](#外设驱动) · [分布式设备与协同会话](#分布式设备与协同会话) · [手机与穿戴端互传](#手机与穿戴端互传) · [附近设备发现与连接](#附近设备发现与连接) · [定位与后台功耗](#定位与后台功耗)

先看用户想完成的动作。读写服务特征、发现蓝牙或星闪设备走[近场发现与连接](#附近设备发现与连接)。继续上次任务且恢复页面看[接续](navigation-router.md#任务恢复与跨设备接续)。只在需要系统管理的配件关系、硬件驱动、双端同时工作或穿戴应用互传时使用以下分支。

## 配件选择、授权与连接

1. 在目标设备检查 Accessory Kit、`ohos.permission.ALLOW_ACCESSORY_ACCESS`、服务开通情况与前台 UI 上下文。校验选择项图标及展示名，防止重复弹出选择框。
2. 用 `accessoryAccessManager.AccessManager` 的 `showAccessPicker` 接收用户选择。检查调用返回状态和后续回调，取消时保留原关联。已有关系先查 `queryAttachedService`，记录真实 attachId。改名不应改变业务标识。
3. 用 `ConnectManager` 按 attachId 调用 `registerConnectListener` 再发起连接。区分指令已受理与通道已可用。控制器持有监听，页面销毁时不要留下捕获页面实例的闭包。
4. 临时断连使用 `disconnect`，停止观察时 `unregisterConnectListener`。只有用户想解除已关联服务时才调用 `detachService`。以切页、掉线、拒绝接入和改名后重连验证，不能因短暂掉线移除配件。

## 外设驱动

- **服务端**。先核实目标系统、签名权限、`module.json5` 的 extensionAbilities、驱动类型和设备匹配元数据。由 DriverExtensionAbility 的 `onInit` 建立必要状态、`onConnect` 返回可用的 RPC 对象。长 I/O 从生命周期回调分离。按客户端和设备记录活动会话，`onDisconnect` 回收对应会话，`onRelease` 做最终幂等清理。
- **应用端**。用 DriverDevelopmentKit 的 `deviceManager.queryDevices` 枚举并按实际标识匹配。API 19+ 可核对 `bindDriverWithDeviceId` 与 `unbindDriverWithDeviceId`；旧的 `bindDeviceDriver` 对应 `unbindDevice`。断开回调发生后禁止再使用旧代理。多设备场景不要默认选下标 0。
- **通信**。双方固定请求码、输入字段顺序与长度、返回状态、版本和异常行为。检查 `sendMessageRequest` 调用错误后再解码 reply，结束时回收本次创建的 MessageSequence。验证热拔插、同类双设备、绑定期间退出、重复解绑和服务端中止。无匹配驱动时单独记录能力缺失。

## 分布式设备与协同会话

设备列表、已绑定关系、目标应用和协同会话分别有各自的状态。先核对分布式能力、组网及 `DISTRIBUTED_DATASYNC` 等必要条件。

- 由应用持有 `distributedDeviceManager.createDeviceManager(bundleName)` 的实例。先查 `getAvailableDeviceListSync`，确需发现时再监听、`startDiscovering` 和 `stopDiscovering`。用户选定目标后按需 `bindTarget`。监听在线变化，设备离线则使选择失效。无消费者时注销并 `releaseDeviceManager`，不要把离线直接视为用户要求解绑。
- 使用 `abilityConnectionManager`（API 18+）时，把目标设备、bundle、module、Ability 和服务名对应到本次业务。SDK 26 的 `createAbilityConnectionSession` 要求核对 INTERNET、GET_NETWORK_INFO、SET_NETWORK_INFO 与 DISTRIBUTED_DATASYNC 的组合。取得本端 sessionId 后，按该 ID 订阅 connect、disconnect 与接收事件。发起端 `connect`；接收端核实本次协同请求，使用请求自带 token 调用 `acceptConnect` 或明确拒绝。
- 连接建立后才发消息。普通应用先按 `sendMessage` 的短文本契约设计，SDK 26 对文本限制为 1 KB，按编码字节计。二进制等额外接口要核实应用是否具备对应资格。双方校验会话代次与消息序号，避免旧会话迟到结果写入新页面。
- 结束协同时按状态断开、解绑监听并 `destroyAbilityConnectionSession`。验证用户拒绝、前后台、双方同时退出和新设备加入。真正需要后台协同时单独检查合法的长时任务要求。

## 手机与穿戴端互传

1. 两端各自在自己的 Stage 上下文取得 `wearEngine.getDeviceClient`，用 `getConnectedDevices()` 查询当前对端。结果为空时区分未配对、未连接、未授权和平台不支持。按设备类型、系统及 `isWearEngineCapabilitySupported` 结果展示可用入口，不持续轮询列表。
2. 目标设备已连不代表目标应用已安装。核对 deviceRandomId、对端应用标识与签名参数，取得 P2P 客户端并执行 `isRemoteAppInstalled`。切换设备或重连时重新确认绑定。
3. 按 SDK 26 的 P2P 声明，短消息用 `sendMessage`，检查 Promise 返回的 P2pResult.code。文件用 `transferFile` 的回调接收错误与 progress，该重载返回 void。不能把函数返回或首个进度事件当作传输完成。异步传输结束前保持文件描述符有效，完成、失败或取消后按所有权关闭。区分发送受理、传输完成、对端实际应用三种结果。
4. 注册与注销接收器时使用匹配的设备、应用参数和原回调。多个页面共享同一接收器再分派，避免每次出现都叠加接收。回测离线重入、重复消息、传输中换设备及对端卸载。

## 附近设备发现与连接

先看设备协议。蓝牙相同外观的耳机、串口配件和低功耗传感器可能走三个不同入口。分别验证设备支持、开关、所需权限和对端是否进入可发现状态。当前能力不可用时保留手动重试、已有记录或替代入口。

### 把操作与状态分开

1. 页面显示先读当前状态。用一个拥有者管理一次扫描、一个超时和一组稳定回调。绑定监听后才发起扫描。启动返回成功仅代表指令受理。
2. 按协议可用的设备标识与服务信息合并结果。名字可能重复，地址可能变化。每次回调只更新变化字段，合并高频信号强度变化，用户触摸时暂缓列表重排，避免点到另一台设备。
3. 选定目标或扫描超时就停止扫描。进入连接阶段后观察实际连接、服务就绪和首个可信业务结果，分别记录耗时。仅配对成功不能显示“数据已同步”。
4. 用户取消或换设备时先让上一次操作代次失效。连接成功的迟到回调还需释放旧对象。返回页面先对照当前连接与目标，不重复注册。业务需要跨页保持连接时，由会话管理层持有，页面只解除自己的订阅。

### 按协议检查

#### BLE

- 核对 `ohos.permission.ACCESS_BLUETOOTH`。支持时用 `ble.createBleScanner()`（API 15+）管理自己的 `BLEDeviceFind` 监听、`startScan` 和 `stopScan`。按服务过滤，避免过滤过严导致已知设备不可见。实例回调从 `ScanReport.scanResult` 取数组，旧全局回调直接得到 `ScanResult[]`。等待 startScan 和 stopScan 的 Promise 并处理失败。若用户在启动完成前退出，启动成功后补停该实例。
- GATT 客户端用 `createGattClientDevice`，监听 `BLEConnectionStateChange` 后连接。进入连接态再执行 `getServices`，按完整服务与特征 UUID 核对读、写、通知属性，串行执行受限操作。先监听 `BLECharacteristicChange`，再按需启用特征通知。
- 重连要重新核对服务与订阅。结束时取消本次订阅、断开并释放客户端；对端突然掉线同样需要清理。若应用做外设，单独检查广播与 GATT Server，服务添加成功后再允许访问，按协议处理需要响应的读写请求，退出时停止广播并关闭服务。

#### 经典蓝牙与 SPP

先查 `connection.getPairedDevices()`，需要发现新设备时才执行 `startBluetoothDiscovery`，连接前停止发现。确认 `bondStateChange` 与远端 Profile 能力，音频或输入设备检查相应 Profile 的连接事件。串口业务另核对双方服务 UUID，区分服务端监听、accept 得到的客户端连接和主动连接。按 socketId 维护 `sppRead`，取消读监听后分别关闭客户端和监听端，避免旧 ID 写入新连接。

#### 星闪 NearLink

核对 `ohos.permission.ACCESS_NEARLINK` 和当前工程使用的 Kit 导出。注册 `deviceFound`，用 scan 过滤器启动发现，按长度校验广播字段再解码。停止扫描且用原回调解除监听。传输前区分底层逻辑连接、配对结果与端口通道。用 `dataTransfer.createPort` 注册唯一 UUID，监听 `connectionStateChanged` 和 `readData`，通道可用后才 `writeData`。按实际 MTU 分片、按协议重组，限制未完成消息的容量和保留时间。断开后解绑监听、`destroyPort`，避免二次进入注册冲突。

#### NFC 与 WLAN

- NFC 先核对 `ohos.permission.NFC_TAG`。前台读卡用 `tag.on('readerMode', ...)`，失去前台时按同一 Ability 和监听关系注销。标签分发启动另查模块中 `ohos.nfc.tag.action.TAG_FOUND` 动作和技术类型。先看 `TagInfo.technology`，仅 ISO_DEP 标签才走 `getIsoDep`。连接、交换和 `reset()` 配对；标签移走后不要把未完成的写操作自动发给下一张标签。
- WLAN 扫描结果可能有时效和字段权限限制，不能用猜测的 BSSID 补齐。候选网络按 SDK 调用 `addCandidateConfig`、`connectToCandidateConfig` 并等待系统确认及链路变化。P2P 另查发现、对端连接、群组与角色；局域网可达性与默认公网连通性分别验证。

### 回归

用同名双设备、取消后迟到、权限拒绝、开关关闭、外设远离、连续重进和后台恢复验证。对照首个结果时间、选中到首条数据时间、单位时间列表刷新次数和空闲扫描持续时间。退出后核对监听、连接、端口和定时器数量，避免高频记录广播原文和设备标识。

## 定位与后台功耗

先定业务服务范围。地址表单可以手选，附近推荐通常容许近似中心，导航跟随才需要连续更新。核对实际 API 版本、设备位置开关、模块权限与本次授权结果。将拒绝、只给近似位置、无可用缓存、超时和服务故障分开显示。

### 让用户先得到可用结果

| 用户意图 | 做法 | 结束条件 |
| --- | --- | --- |
| 看上次位置或附近列表 | 检查 `geoLocationManager.isLocationEnabled()` 与授权。根据时间戳和精度评估 `getLastLocation()`。可用时标注更新时间，必要时异步更新 | 用户切换城市或手选中心后，旧结果不再自动移动地图 |
| 只取一次当前位置 | 按场景和可接受等待时间配置 `getCurrentLocation`，显示重试和手选入口。检查过期、精度与坐标系 | 用户取消、离页或新请求开始后，旧回调不可覆盖当前选择 |
| 轨迹或导航 | 使用稳定的 `locationChange` 回调，API 12+ 再按需订阅 `locationError`。按真实移动需求配置时间、距离与精度。处理轨迹、重绘当前位置、远端上报使用不同频率 | 暂停或结束时按订阅方式 `off`。UI 隐藏但允许继续的业务只保留必要采样 |

精确位置核对 `APPROXIMATELY_LOCATION` 与 `LOCATION` 的组合及用户选择。进入后台还需按业务和目标版本判断后台定位资格、权限和长时任务要求。权限被收回后重新评估可用能力，不能靠更密集重试恢复。

#### 地理编码与围栏

- 使用 Location Kit 时先查 `isGeocoderAvailable()`。地址转坐标用 `getAddressesFromLocationName`，重名地点限定地区或边界，保留多个候选。坐标转地址用 `getAddressesFromLocation`。不要逐采样点请求文字地址，等用户停下、地图移动结束或确需展示时再查。相邻区域按业务可容忍误差、语言和坐标系复用结果。
- 只需进出提醒时先评估围栏，避免高频常驻定位。端侧 `addGnssGeofence`（API 12+）成功后保留返回 ID、业务归属、触发条件和过期时间。重复进出按状态转换去重；用户取消时 `removeGnssGeofence(id)`。删除与添加交错时也要回收迟到的 ID。
- 云侧策略另查服务开通、策略分发、目标应用和系统调度的 `FenceExtensionAbility`。不要手动实例化扩展或假设端侧添加能替代云侧配置。区分策略到达、位置触发、业务执行和通知展示失败。

### 长时任务与退出

核对 `module.json5` 中 `ohos.permission.KEEP_BACKGROUND_RUNNING`、实际 Ability 的 `backgroundModes`、用户可见的持续业务和通知返回动作 WantAgent。长时任务不自动授予其他权限，也不承诺进程永久驻留。

1. 业务开始且满足系统申请条件时，用 `backgroundTaskManager.startBackgroundRunning` 的适用重载，防止前后台反复切换导致重复申请。注册 `continuousTaskCancel`，支持时再监听 `continuousTaskSuspend`。系统取消后清理工作和 UI，不循环申请保活。
2. 按实际重载区分 API 12+ 的模式数组与 API 21+ 的 ContinuousTaskRequest。后者可用于同一 Ability 的多任务，返回通知及任务信息，检查返回的可选 continuousTaskId，存在时按会话保存。按该 ID 停止，不能用通知 ID 或误停同一 Ability 下的其他业务。旧的单任务重载按其配对方法停止。
3. 用户结束导航时同步关闭摄取、上报、通知和关联任务。申请结果晚到时执行补偿清理。被系统挂起后只有实际业务仍需、条件恢复且平台允许时才恢复。低频需求改用单次或围栏。

### 手机与车机导航

按项目声明核对 `carHopCapability`。手机向车机流转时区分碰一碰、上车、车内入口；下车续步行使用 `getOffCarNavi`，验证命令的导航类型为 WALKING，不能把行车路线原样当步行路线。核实 `ACCESS_SERVICE_NAVIGATION_INFO` 等目标能力。

使用 `navigationInfoMgr.getNavigationController()` 注册系统导航监听。查询 `onQueryNavigationInfo` 只返回当前可信状态，命令 `onReceiveNavigationCmd` 解析目的地、途经点及模式，去重同一次流转。确认目标可执行后再通过 `updateNavigationStatus` 反映真实状态。车机接收失败保留原目的地与继续导航入口。退出时按所有者注销，避免多页重复启动路线。

### 验收

同路线对比首个可用位置、精度达标时间、单位时间采样数、重绘和逆编码次数、耗电与轨迹空洞。覆盖近似授权、手选后定位晚到、锁屏、前后台、围栏过期、短时间连续流转、任务取消与停止。仅用模拟坐标时不能声称已验证物理定位精度、车机流转或真实功耗。
