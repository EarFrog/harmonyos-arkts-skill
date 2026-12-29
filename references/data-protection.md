# 敏感数据、密钥与文件保护

先判定需要保存的是业务数据、受限资产还是不可导出的密钥。按目标 SDK、已配置的服务协议、授权环境和调用进程核对接口。示例文档中的证书、密钥、算法名和固定参数不能直接用作业务配置。

## 受限资产与设备认证

- **Asset Store Kit** 用别名和必要范围定位资产，按锁屏可用性、是否需要认证、是否允许同步选择属性。不要把敏感值放在可查询标签。重复 add 时先确认别名及作用域，区分新增和更新，不能直接删旧项重建。
- 需要认证时，将 `asset.preQuery` 产生的挑战交给[本机认证](account-payment-ads.md#系统认证与在线免密)。在同一查询中关联原挑战和本次认证结果。预查询成功后，即使取消、超时或查询失败也要在清理路径调用 `asset.postQuery`。SDK 26 的参数为含原挑战（`asset.Tag.AUTH_CHALLENGE`）的 AssetMap，不能直接传入 preQuery 返回的 Uint8Array。测试锁屏、重启未解锁、换账号和连续取消。
- **Confidential Space Kit** 在项目获准使用的环境核对数据应用、签名文件与路径。等待 `confidentialSpace.runApp` 返回 DataAppHandle，先绑定 `onReceiveData` 和 `onReceiveDataError`，再调用 `sendData`。发送完成不代表已收到处理结果。对齐会话与消息长度，限流在途消息，超时或退出时使旧回调失效、按原回调解绑并停止句柄。不要把内部数据写进诊断日志。

## 已有协议的互操作检查

| 症状 | 核对点 |
| --- | --- |
| Crypto Architecture Kit 的 ECDSA 验签返回 false | 对照双方已约定的密钥标识、曲线、摘要、签名编码和原始消息字节。区分 init、分段 update、末段处理和最终 verify，末段不能提交两遍 |
| RSA 跨端验证失败 | 先确认双方约定的签名方案是 PKCS#1 v1.5 还是 PSS，按协议核实参数及编码。将“验签不通过”和“接口执行失败”分开，不自动换算法试到成功 |
| HUKS 加解密跨会话失败 | 对照别名、密钥用途、模式和密文封装版本，确认本次所需的随机参数、认证标签和附加数据完整。按约定使用平台能力生成随机参数，不复用固定测试值。认证失败不消费输出 |
| HUKS 签名或外部密钥不可用 | 区分本地别名和外部提供方的资源标识，核实凭据授权状态、用途和输入语义。签名与验签用独立会话，私钥保留在提供方 |
| 证书已能解析但无法建立信任 | 区分 PEM 文本与 DER 字节。`cert.createX509Cert` 后核对主体、签发者、时间与用途。不要将大整数序列号转成有精度损失的 number。单张证书验证成功不足以证明整条链可信 |
| 网络不稳定时证书状态不确定 | 按应用现有信任锚、验证时刻和策略用证书链 validate 检查。记录 CRL 或在线状态来源及更新时间。区分过期、已吊销、信任链错误和暂时无法确认，不能把查询失败当成未吊销 |

使用 HUKS 时，按已有持久密钥生命周期检查 `hasKeyItem`，不能每次调用都生成或删除密钥。每个 `initSession` 成功后记录句柄，按协议更新、完成；异常或取消时对仍有效的会话执行 `abortSession`。清理错误不能吞掉原始错误。用非生产样本验证往返、错误输入、取消与重启。

## 受保护文件与隐私状态

- **DLP ArkTS**。用已授权 URI 打开文件，以 `dlpPermission.isDLPFile(fd)` 判断文件类型，以 `isInSandbox()` 判断进程环境。确认处于相应沙箱后再调 `getDLPPermissionInfo()`，根据当前权限决定查看、编辑、复制和导出入口。权限不足要给出可理解的原因，外部 URI 失效时重新走选择流程。每个打开的文件都要在异常路径关闭。
- **DLP C**。核对目标 `DataProtectionKit/dlp_permission_api.h`。先确定 `OH_DLP_IsInSandbox` 的结果，再检查 `OH_DLP_GetDlpPermissionInfo` 的返回码、访问类型和标志。使用 `OH_DLP_GetOriginalFileName` 前将输出指针初始化为空，成功后按 SDK 约定复制名称并释放返回的字符串。原文件名不能证明仍有读取权限。
- **超级隐私模式**。在 SDK 26 中，API 22+ 可用 `getSuperPrivacyMode` 和 `superPrivacyModeChange` 查整体模式；API 26+ 支持 `getSuperPrivacyPolicies` 和 `onSuperPrivacyModeOrPolicyChange` 观察具体器件策略。未取得策略时不要将其解释为所有器件可用。窗口恢复时重新取值，策略改变时停止受影响的采集和在途消费。恢复可用后再检查应用权限和用户意图，不能自动恢复敏感操作。解绑时匹配原订阅通道。
- **反诈选择器**。在有效 UIAbility 上下文按用户动作选择 `selectFraudMessage`、`selectFraudCallLog` 或 `selectFraudApp`。三者的选择器权限分别为 `USE_FRAUD_MESSAGES_PICKER`、`USE_FRAUD_CALL_LOG_PICKER`、`USE_FRAUD_APP_PICKER`（均带 `ohos.permission.` 前缀）。核实服务资格与对应权限，避免一次请求全部权限或重复拉起。明确区分取消、空结果与失败，只在当前授权目的内消费选择结果。不要把正文、号码或应用清单写入日志。
