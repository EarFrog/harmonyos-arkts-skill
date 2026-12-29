# HTTP、文件传输与 WebSocket

先看项目实际使用的是 Network Kit、RCP 还是已有客户端，沿用现有会话、认证和错误约定。涉及首包慢、重试、断网与切换、RCP 原生接口或 QUIC，读[弱网恢复与诊断](runtime-communication.md#切网与弱网恢复)。

## 基础请求

在 `module.json5` 的模块级 `requestPermissions` 核对 `ohos.permission.INTERNET`。读取网络状态时额外核对 `ohos.permission.GET_NETWORK_INFO`。封装层区分传输异常、HTTP 状态、内容格式和业务状态，分别确定是否重试。

下面是 Network Kit 的单次请求示例，入口只接收已由业务层校验的服务地址。连接与读取时间由项目按场景给出，单位为毫秒。

```typescript
import { http } from '@kit.NetworkKit'

async function requestText(url: string, options: http.HttpRequestOptions): Promise<string> {
    const task = http.createHttp()
    try {
        const response = await task.request(url, options)
        const status = response.responseCode
        if (status < 200 || status >= 300) {
            throw new Error(`HTTP ${status}`)
        }
        if (status === 204) {
            return ''
        }
        if (typeof response.result !== 'string') {
            throw new Error('预期文本响应')
        }
        return response.result
    } catch (failure) {
        if (failure instanceof Error) {
            throw failure
        }
        throw new Error('请求失败')
    } finally {
        task.destroy()
    }
}

function getText(url: string, connectMs: number, readMs: number): Promise<string> {
    const options: http.HttpRequestOptions = {
        method: http.RequestMethod.GET,
        expectDataType: http.HttpDataType.STRING,
        connectTimeout: connectMs,
        readTimeout: readMs
    }
    return requestText(url, options)
}
```

调用方需要等待或处理 rejection。按接口约定处理 204、空响应、分页终点和非 JSON 错误页。解析后在运行时核对必填字段和类型，类型断言不承担校验。需要取消时由会话保留本次请求对象，取消和完成共用幂等释放路径，界面再按请求代次拒绝过期结果。

## 封装 HttpUtil

- GET 参数按键和值分别编码，合并已有 query，避免重复编码和把查询串拼到 fragment 后。POST/PUT 发送 JSON 时按服务端类型设置请求头并序列化一次；DELETE 是否带 body 取决于接口契约。
- 地址解析后核对实际 scheme、主机和端口，只有可信业务域可携带业务认证。三方下载、临时地址及跨域跳转不应自动继承该请求头。不要用字符串前缀判断来源。
- 将请求参数、解码器和返回类型分开。缓存与在途复用的键包含账号、资源、筛选条件及版本。若多个消费者共享请求，单个列表项销毁不能直接取消其他页面仍依赖的任务。
- 只在当前记录首次加载时显示整页占位。刷新时保留已有内容，局部提示失败。防止请求 A 在 B 之后返回并清空 B 的 loading 或覆盖 B 的数据，见[异步状态示例](arkts-syntax.md#promise-使用规范)。

## 拦截器模式

检查拦截器是否真正挂到正在执行的请求链。页面反复进出不能重复注册全局拦截器。建议将协议层结果传给业务层决定提示或跳转。

1. 在进入传输层前构造本次请求的独立配置，记录开始时间与匿名请求标识。
2. 多个请求同时返回认证失效时，共享一次刷新操作。排除刷新请求自身，等待结束后核对账号仍一致。只允许按契约可重放的请求有限重试。
3. 刷新失败时由会话管理层统一通知界面，不在每个失败回调同时压入登录页。错误不要携带原始响应正文、授权信息或完整查询串。
4. 在成功、失败、超时和取消路径释放同一批资源，复测并发 401、登录中换号和退出后回调。

## 上传下载

### 文件上传

Network Kit 的 `multiFormDataList`（API 11+）内每项使用 `http.MultiFormData`。以下延续前面的 requestText，仅适用于返回文本的上传接口。文件必须是应用仍有读取权限的路径，临时选取的 URI 需按文件模块能力处理。

```typescript
function uploadJpeg(url: string, path: string): Promise<string> {
    const part: http.MultiFormData = {
        name: 'file',
        contentType: 'image/jpeg',
        filePath: path,
        remoteFileName: 'photo.jpg'
    }
    const options: http.HttpRequestOptions = {
        method: http.RequestMethod.POST,
        header: { 'Content-Type': 'multipart/form-data' },
        multiFormDataList: [part],
        expectDataType: http.HttpDataType.STRING
    }
    return requestText(url, options)
}
```

字段名由服务端约定。按接口在 filePath 与 data 间选择一种来源。不要同时把路径对象作为 JSON extraData 发送。上传超时后先按原任务 ID 查询服务端，避免重复提交。

### 文件下载

- 单次小响应可以请求 `http.HttpDataType.ARRAY_BUFFER` 并核对返回类型。大文件使用项目现有下载任务或 `HttpRequest.requestInStream`，SDK 26 的 HttpRequest 没有 `downloadFile` 方法。
- 流式下载前注册 `headersReceive`、`dataReceive` 和 `dataEnd`。分块串行写临时文件，核对每次实际写入长度。状态码就绪与数据接收结束分别跟踪，等所有写入完成并验证长度或业务校验值后再提交。若生产速度持续超过写入，限制缓冲并按任务支持的暂停或取消路径处理。
- 续传前对照服务器版本标记与本地长度。只有返回的部分响应及范围与本地吻合才追加，资源变更或返回整包时从头写。失败时关闭文件、解除事件与销毁请求，保留此前有效文件。临时文件是否保留按重试策略决定。

## WebSocket

1. 用 `webSocket.createWebSocket()` 创建会话，先注册 open、message、close 和 error 再发起 connect。检查连接与发送的异步结果，收到 open 后再发送。持有消息订阅的业务会话负责关闭，避免在建立连接的同一段初始化代码末尾立即 close。
2. 消息按 string 或 ArrayBuffer 处理，按协议校验长度与结构。AI 文本流按会话分发后再传给[流式 Markdown 渲染器](ai-retrieval.md#流式对话与-markdown-渲染)。应用离线重放需要独立业务游标与确认，不能只看 send 成功。
3. SDK 26 客户端 close 监听接收错误和单个 CloseResult，从结果读取 code、reason。错误与关闭可能通知同一失败，只调度一次重连。手动退出先标记主动关闭，清理重连定时器和心跳，等待 close 结果，按原回调 off。旧代次的关闭事件不能清掉新会话。
