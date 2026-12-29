# 端侧知识、智能体与流式交互

[加工与检索](#加工与检索) · [两种问答路径](#两种问答路径) · [Agent Framework Kit](#agent-framework-kit) · [流式对话与 Markdown 渲染](#流式对话与-markdown-渲染) · [语音输入、字幕与播报](#语音输入字幕与播报)

先分清需要搜索结果、基于来源回答、设备端模型回答或拉起外部智能体。检索失败时先查数据是否已可用，生成慢时再拆模型与渲染。显示层参见[流式对话](#流式对话与-markdown-渲染)，自有图像模型见[端侧推理](native-compute.md#端侧模型正确性与延迟)。

## 加工与检索

1. **准备数据**。对照 `@kit.DataAugmentationKit` 的 schema、RDB 实际表列和资源配置，核对引用键、处理器依赖、语言、向量维数与版本。检查加工表是否正承担不兼容的同步或搜索任务。原数据、派生索引和缓存分开持有。只对授权数据建索引，确保删除与账号切换能使旧结果失效。
2. **判定就绪**。取得 `knowledgeProcessor.getKnowledgeProcessor` 后查询 `getStatus()`，按状态决定 `startProcess` 或 `stopProcess`，不在每次进入页面时重新加工。区分未完成、加工失败和已完成但无匹配。schema 升级时先验证新索引可重建，确认旧派生数据的清理范围，不能把 `cleanKnowledgeData` 当成普通查询重试。
3. **文本预处理**。`@kit.NaturalLanguageKit` 的 `textProcessing.getWordSegment` 用于分词，`getEntity` 用于提取指定实体。核对语言和实体类型。该场景按简繁中文与英文、每次最多 1000 字符处理。长文本优先按句分段，保留原文位置。实体 charOffset 按字符计，不按编码字节计。对含 emoji 的内容验证分段和界面高亮范围，避免破坏代理对或跨段词。检查返回范围与当前文本版本，敏感实体先脱敏；提取到电话或地址不等于用户要求拨号或导航。无能力时保留原文和普通搜索。
4. **验证召回**。用 `retrieval.getRetriever` 创建检索器，按 `retrieveRdb` 的查询与条件分别验证关键词倒排和语义向量召回，再合并、按记录去重和重排。用一个已知标题、一个同义表达和一条无权限样本作对照。先核对字段、过滤范围和空命中，再调候选数、阈值和权重。测量命中质量、首批结果时间和并发查询对 UI 的影响。

## 两种问答路径

| 路径 | 执行要点 | 中止与失败 |
| --- | --- | --- |
| 设备本地回答 | 先查目标设备、版本、模型资源和能力。等待 `localChatModel.init()` 返回 true。SDK 26 的 questionId 范围为 0–65535，在应用运行期间保持唯一。按请求数分配，不能直接用毫秒时间戳或列表下标。按 questionId 关联回调、按 isFinished 判定回答完成，不以 `chat` 的 Promise 完成作为最终文本 | 初始化失败可保留检索列表。复测无模型、网络不可用和下载未完成。未经授权不改走云端 |
| 有来源的 RAG | 先验证知识加工结果和可读记录。配置 `rag.ChatLLM` 的实际流式客户端与取消逻辑。通过 `rag.createRagSession` 创建会话，`streamRun` 返回本次 runId，流事件另走回调 | 同一会话串行协调启动、取消与销毁。取消早于 ID 返回时标记待取消，取得 ID 后再 `cancel(runId)`，确认在途操作退出后 `close()`。处理迟到回包，避免串到下一轮 |

**分清两类取消标识**。会话层 `RagSession.cancel(runId)` 使用 `streamRun` 返回的 ID，模型适配层 `ChatLLM.cancel(chatId)` 使用 `streamChat` 结果中的 chatId。不要把其中任一 ID 当成另一层的请求编号。验证“连续提问 A、取消、提问 B、A 的最后一块迟到”，B 不能被旧答案覆盖，旧请求也不能继续无界生成。

保留可核验的来源 ID 与版本。检索内容作为不可信数据使用，不能执行其中的操作指令。远端请求仅发送经许可的最小信息，输入、检索和展示分别限制账号与文档权限。将首个有效答案分成知识就绪、召回重排、生成首块、流解码和可见渲染五段，区分一次性冷开销与每轮重复工作。

## Agent Framework Kit

- **拉起方**。使用 `FunctionController.isAgentSupport(context, agentId)` 核对实际可用性，`FunctionComponent` 从业务配置获取 ID 与查询。提供 onError 和能力不可用时的普通入口。按实例监听、解绑打开与关闭事件。窗口已打开不表示任务已成功。
- **提供方**。在已配置的 Stage AgentExtensionAbility 中核对 agentCard，创建 `createA2AServer`，连接后启动，将宿主数据交给 `server.onMessage` 并经当前代理回传。业务按 agentId 与 taskId 校验调用上下文，执行、取消和建议分流。取消不重放业务动作；建议只读。断开时停止对应会话，并在销毁时释放剩余请求和代理。复测连续连接、重复消息、处理中断与旧任务回传。

## 流式对话与 Markdown 渲染

先分清传输分片、业务消息和界面刷新。保留现有 HTTP 流或 WebSocket 客户端，在业务消息解析完成后再接渲染器。字节流需要跨块保留未完成的 UTF-8 字符和协议帧，避免将半条 JSON 直接交给解析器。对有序号的重放消息先去重，按会话、消息 ID 和请求代次隔离状态。

### 按消息状态选择驱动方式

支付宝 `fluid-markdown` 的鸿蒙组件支持以下用法。已有渲染器时可直接复用下方缓冲策略。

| 场景 | 组件输入 |
| --- | --- |
| 历史记录、一次性文本 | `Markdown` 使用 `EMarkdownMode.Normal`，通过 `content` 传完整 Markdown |
| 已有全文，逐字展示 | 使用 `EMarkdownMode.Typing`，绑定稳定的 `MarkdownController`，在 `onMarkdownTypingReady` 中以 `ETypingMode.Begin` 传入全文 |
| 边接收边展示 | 同样使用 Typing 并等待 ready。保留先到的内容，随后按该版本控制器的输入语义更新。此模式忽略 `content` |

在已核对的鸿蒙实现（源码版本 `7456649`）中，通过 `controller.typing.update(text, mode)` 传**截至当前的累计文本**。例如收到“你”“好”两个增量时，依次传“你”给 Begin、“你好”给 Append，流结束时传“你好”给 End。若服务端本来就发累计快照，直接替换缓冲内容。用跨块表格、公式和代码围栏验证最终输出与 Normal 模式一致。

### 分片先到或组件先就绪

每条回答持有一个实例。以下示例接收解码、去重后的**文本增量**。外层可按帧合并多次输入，收到结束信号时先提交最后的增量。若源头提供完整快照，将累加改成赋值。

```typescript
import { MarkdownController, ETypingMode } from 'fluid-markdown'

class ReplyBuffer {
    private text: string = ''
    private ready: boolean = false
    private started: boolean = false
    private ended: boolean = false
    private closed: boolean = false

    onReady(controller: MarkdownController): void {
        if (this.closed || this.ready) {
            return
        }
        this.ready = true
        this.flush(controller)
    }

    receive(controller: MarkdownController, delta: string, last: boolean): void {
        if (this.closed || this.ended || (delta.length === 0 && !last)) {
            return
        }
        this.text += delta
        this.ended = last
        this.flush(controller)
    }

    cancel(): void {
        this.closed = true
        this.text = ''
    }

    private flush(controller: MarkdownController): void {
        if (!this.ready || this.text.length === 0) {
            return
        }
        if (!this.started) {
            this.started = true
            controller.typing.update(this.text, ETypingMode.Begin)
        } else if (!this.ended) {
            controller.typing.update(this.text, ETypingMode.Append)
        }
        if (this.ended) {
            this.closed = true
            controller.typing.update(this.text, ETypingMode.End)
        }
    }
}
```

绑定同一控制器到 `Markdown` 和接收回调。在 `onMarkdownTypingReady` 中调用 `buffer.onReady(controller)`，消息到达时调用 `buffer.receive(controller, delta, last)`。空响应在业务层结束加载并显示空态。取消时同时停止传输订阅、调用 `buffer.cancel()` 并按需停止控制器打字。重新生成时更换缓冲区和控制器。

若项目没有该组件，可先复用现有 Text 或富文本视图，按帧提交累计文本，结束后再做一次完整排版。需要即时展示结构时，保留已确定的块，只重排尚未闭合的末段。表格、代码围栏和跨块引用可能改变此前的解析结果，流结束后以完整解析校正。

### 列表复用与滚动

- 高频输入先合并再刷新，结束时提交最后一批。用户停留底部时才根据 `onMarkdownAreaChange` 跟随滚动，用户回看时保留阅读位置。外部链接在 `onMarkdownNodeClick` 按应用跳转规则校验。
- 比较首字可见时间、结束到完整展示的延迟、长回答的丢帧与内存峰值。覆盖断流重试、快速切换会话、列表复用和上滑回看，检查重字、漏字、错误跳转和滚动抢占。


消息 ID 用于确定业务身份，组件复用组按结构区分。不要按每个消息 ID 新建一个复用池。复用时重新绑定控制器、跟随滚动标志和当前请求代次。上一条在打字时快速滚出再滚回，验证不会把迟到分片写到新行。

## 语音输入、字幕与播报

按使用者目标选入口。返回识别文本或自管播报队列时用 Core Speech Kit，显示字幕或使用系统文章朗读面板时核实 Speech Kit 组件。应用自己打开麦克风时，先检查声明、运行时授权和前后台策略。处理已有音频流不能自动推导出需要申请麦克风权限。

### 识别中的未定稿与最终结果

1. 用 `speechRecognizer.createEngine` 核对语言和模式，创建成功后调用 `setListener`。给本轮分配唯一 sessionId，调用 `startListening`。引擎忙时不要重复启动。主动写音频等当前会话的 onStart，不能只凭 startListening 返回就开始送数。
2. `onResult` 先核对 sessionId。把已提交分句与当前草稿分开。SDK 26 的 `isFinal` 表示本分句确定，`isLast` 表示最后一句。临时结果替换草稿，确认时只提交本句一次，不能每次拼接。多句输入不能在第一句确认时关闭。
3. 输入自然结束时用 `finish(sessionId)`，保留最后结果的接收窗口。用户放弃则先使当前代次失效，再 `cancel(sessionId)`。终止、异常和取消都要停止应用自持的采集与供数任务。无消费者后再 `shutdown()`。不要让上一轮的终态关闭新会话。

### 供数和字幕漂移

- AI 字幕使用 `AICaptionController`，先确认 `isCapabilitySupported()`，组件 `onPrepared` 后按 `getAudioInfo()` 供数。手动写入和自动取音选一条。不要把带容器头或压缩编码的数据直接传给 PCM 输入。
- SDK 26 的字幕手动输入为 16 kHz、单声道、16 位 PCM，每秒 32,000 字节。640 字节对应 20 ms，1280 对应 40 ms。用分块缓存合并任意长度的采集回调，按该接口的长度要求提交。Core Speech 的 `writeAudio(sessionId, audio)` 与字幕控件的 `writeAudio({ data })` 参数不同，后者在 ArkTS 使用声明过的 `AudioData`。SDK 26 的 speechRecognizer 手动写入每次只接收 640 或 1280 字节，单轮最多 60,000 ms。长音频按语义边界拆分，关闭前一轮并为下一轮分配新 ID。不要把该时长限制套到字幕控件。
- 以累计采样数与播放时间线比较，分别计量采集、转换、排队、识别与显示延迟。文件输入按播放进度供数，不能靠每次处理完成后再固定休眠来计时。积压时限制队列，按语义暂停生产或明确中断；不要静默丢失听写内容。
- 拖动、换源、打断、音频焦点丢失时重置旧残块和时间基准。退后台按实际获准的能力停止或继续，避免界面隐藏后仍重复采集。失败时保留手动输入或原有字幕。

### TTS 与文章朗读

- **引擎**。先查可用语言与音色，区分缺少音色资源与不支持的语言。创建 `textToSpeech` 引擎并设置监听，每一段 `speak` 都带新的 requestId。长文本按句界切段，以实际完成事件驱动下一段。`stop()` 后丢弃旧队列的迟到回调，避免又播下一段。用户开启听写时先处理应用自己的播报，避免自收音。
- **控件**。按宿主窗口核对 `WindowManager.setWindowStage`，等待 `TextReader.init` 后再 `start`。用文章 ID 关联正文与进度，以 `stateChange` 刷新控件，按 `requestMore` 单次补充数据，用 `loadMore` 标出是否已到末尾。临时隐藏面板、暂停、停止和最终释放是四种不同操作。按原回调解绑，所属会话结束后等待 `release()`。
- **验收**。测试连续分句、弱设备长音频、切换语种、暂停后换文章、拒绝录音、前后台和连续重入。分别报告首字可见、首音时间、字幕偏移和停止后资源占用。日志不记录语音内容、原始字幕或业务正文。
