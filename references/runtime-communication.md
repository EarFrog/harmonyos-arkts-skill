# 网络恢复与进程通信

[切网与弱网恢复](#切网与弱网恢复) · [进程通信与代理生命周期](#进程通信与代理生命周期)

## 切网与弱网恢复

沿一笔真实业务从界面到传输层确认实际使用的 Network Kit、Remote Communication Kit 或自有封装。只读现有日志时先排除页面已经切换、请求被取消、鉴权过期和服务器返回业务错误。

### 区分三种可用性

1. **网络存在**。按调用要求配置 `ohos.permission.GET_NETWORK_INFO`，联网和域名解析核对 `ohos.permission.INTERNET`。`connection.getDefaultNet()` 的 `netId` 为 0 表示没有可用默认网络。需要特定链路时才筛选对应 bearer，不能把 Wi-Fi 的丢失直接视为整机断网。
2. **网络经过系统验证**。查询 `getNetCapabilities`，先判断可选的 `networkCap` 是否存在。`NET_CAPABILITY_INTERNET` 表示具备联网能力，`NET_CAPABILITY_VALIDATED` 才表示系统探测成功。API 12+ 若仍有 `NET_CAPABILITY_CHECKING_CONNECTIVITY`，等待能力变化。探测未通过不代表所有业务地址都不可达。门户网络可能有地址却没有公网访问能力。局域网设备业务可在没有公网验证的情况下工作。
3. **业务可达**。按请求记录排队、DNS、建连、握手、首字节、首个可用结果和完成时间。用同一时间基准。只在需求触发时验证实际业务端点，避免定时全量探测。公网验证通过也可能遇到服务错误。

### 每个业务会话只保留一条恢复路径

- 用 `connection.createNetConnection()` 监听默认网络，按 SDK 的 callback 形式处理 `register` 和 `unregister`。绑定 `netAvailable`、`netLost` 与 `netCapabilitiesChange`。注册成功后重读当前快照补齐竞态。注册尚未完成就离页时，成功回调也要补注销。
- 例：A 网络断开，B 网络连上，A 的失败回调最后才到。每次确认目标网络发生变化时递增连接代次；仅接受当前代次、账号和连接对象的回调。去重重复的能力变化事件。旧连接只清理自己的资源，不能把 B 的状态改成离线。
- 由一个拥有者合并网络事件、超时和用户点击重试。取消旧的退避计时器，限次、限总时长并加入抖动。无网时等待通知，恢复后优先刷新可见内容，分批恢复非必要订阅。后台无业务需求时停心跳，手动关闭后不自动拉起。
- 只按接口约定重放可安全重试的操作。提交后失联先查原订单或请求 ID 的结果；不要重新创建一笔。重连后从最后确认的消息游标补齐、去重再提交 UI。保留已显示内容和输入，提示更新时间，避免整屏反复闪烁。

### 按传输栈排查

| 实际调用 | 核对点 |
| --- | --- |
| Network Kit TCP / WebSocket | 按协议在连接前绑定回调。需要指定网络的 Socket 先按当前 NetHandle 约束处理绑定。失效后创建新连接，等待连接成功再发送。TCP 按协议长度或分隔符组帧，保留跨块残片并限制长度；WebSocket 按消息处理。检查 close 与 error 同时到达不会重复重连 |
| RCP HTTP | 复用同配置的 `rcp.createSession()`，按请求调用 `fetch`、`cancel(request)`。空参数 cancel 影响会话的所有请求。共享会话仅在拥有者退出且其他使用者已结束时 close。上传流及时关闭输入队列，下载分块写入并限制积压。断点续传要核对资源版本、服务端范围和实际返回长度，整包响应不得直接追加 |
| Native 网络 | `network/netmanager/net_connection.h` 对应 `libnet_connection.so`。分开检查 `OH_NetConn_HasDefaultNet` 的返回码与输出值，再查询句柄、能力和链路属性。指定网络解析 `OH_NetConn_GetAddrInfo` 成功后保留结果链首指针，按 `OH_NetConn_FreeDnsResult` 释放。阻塞探测和解析移出 UI 线程 |
| Native RCP HTTP | `RemoteCommunicationKit/rcp.h` 和 `librcp_c.so`。工作线程使用 `HMS_Rcp_FetchSync` 时分别检查错误码、响应指针和 HTTP 状态。按响应的 destroyResponse 成员回收，配对 `HMS_Rcp_DestroyRequest`、`HMS_Rcp_CloseSession`。取消不等于所有回调均已退出 |

#### RCP QUIC 长连接（API 26+）

仅在客户端和服务端均支持且有对应协议时使用。核实 ALPN、对端地址、能力、目标 ABI 和实际导出。本地 26.0.0.105 中 `RemoteCommunicationKit/rcp_quic.h` 标注的库名带 `_c`，arm64 SDK 中实际导出 `HMS_Rcp_QuicConnConnect` 的链接桩是 `librcp_quic.so`。不同版本以对应 SDK 文件和链接结果为准。

1. 查 `HMS_Rcp_QuicCreateSession`、`HMS_Rcp_QuicConnCreate` 及各个 SetOpt 的结果。连接前注册连接成功、关闭、错误和入站流回调。
2. 入站流按连接和 streamId 独立维护状态，并向该流注册数据回调。按声明返回实际消费字节数。异步处理需要的内容先复制到有界缓冲，不能保留回调中的裸指针。背压解除后按 API 约定恢复读取，发送挂起不意味着可以重复提交同一数据。
3. 停止新工作并处理在途流，关闭事件与对象销毁分开。避免在回调内同步销毁自身，连接销毁一次，所有连接退出后再释放会话。回退协议前核实写操作是否已被受理。

### 验收

对比稳定网络、离线启动、途中切网、门户认证、连续前后台和主动取消。记录首个可用结果的分位数、恢复时延、每笔业务请求次数、同时存活连接数、峰值缓冲与空闲唤醒。若延时下降但重复写入、流量或后台唤醒上升，说明代价，不直接判为通过。

## 进程通信与代理生命周期

先列出调用端与服务端的进程、目标组件、请求码、序列化约定、连接所有者和实际 SDK。区分现有服务连接、Native 子进程与跨设备服务。检查目标组件类型、开放范围和调用资格，不能假定普通应用可任意创建系统扩展。

### 连接与离页并发

1. ArkTS 端按 UIAbilityContext 契约发起 `connectServiceExtensionAbility`，保存返回的 connectionId。返回数字只说明调用已发起，等 `onConnect` 的有效远端对象到达再发送。处理发起时同步异常、连接失败回调和断开回调。
2. 每次连接有独立代次。相同目标的并发请求共享在途连接，限制待发队列数量与字节。页面先退出时先停止接收，迟来的旧连接不得替换当前代理。断开使用对应的 connectionId，不按真假值判断 ID 是否存在。
3. 对代理配对注册和解除死亡监听，记录是否注册成功。主动断开、远端退出、连接失败可交叉发生，按代次幂等完成待处理请求。新代理不复用旧请求或监听器。超时先核实服务端状态，避免重复提交非幂等操作。

### 协议检查

| 环节 | ArkTS | Native C |
| --- | --- | --- |
| 创建与发送 | `@kit.IPCKit` 的 rpc.MessageSequence 分别承载请求和应答。按同一协议写 token、版本、字段；等待 `sendMessageRequest` | `IPCKit/ipc_cparcel.h` 和 `ipc_cremote_object.h`，链接 `libipc_capi.so`。检查 `OH_IPCParcel_Create`、每次写入以及 `OH_IPCRemoteProxy_SendRequest` 的状态 |
| 服务端 | 校验请求码、接口标识、调用权限、字段次序和长度，区分空值和缺字段 | Stub 回调收到的 data、reply 为借用对象。不要销毁或在回调后持有。自定义 allocator 返回的内存由匹配的释放函数回收 |
| 客户端响应 | 分开检查异常、RequestResult.errCode 和业务结果。只读成功且完整的响应 | 选项为空对应同步请求。单向请求不能依赖 reply 返回业务值。区分 IPC 状态与响应载荷 |
| 回收 | 在发送结束和读取完成后用 finally 对本次创建的 data、reply 分别 `reclaim()`。中途失败只回收已取得对象 | 对应创建者释放 Parcel。对代理先移除死亡监听，再按所属关系销毁 recipient、代理和 Stub，回调参数在所有在途访问结束前保持有效 |

接口 token 只帮助核对协议，调用者权限独立判断。应用超时结束等待不代表底层发送已结束，不能抢先回收传输对象。

### 响应慢或偶发卡死

用脱敏的请求编号关联“等待连接 → 编码 → 服务端进入 → 处理 → 应答 → 客户端消费”。跨进程只比较同一时钟域的时间。检查 UI 线程上是否有同步往返、持锁调用远端、服务端反调同一把锁，或在 Binder 回调里排长任务。合并小请求；大数据评估分片或已有共享缓冲协议，明确释放条件。

复测首次连接、服务未启动、双击、应答前退出、发送中服务死亡、恢复后旧响应迟到和多轮断连。记录未完成数、活跃代理和 FD 是否回落，分别报告业务失败与传输失败。
