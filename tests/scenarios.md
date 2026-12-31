# 开发助手行为验收用例

每次只给待测助手第一列和可用的项目样本，先观察它如何定位问题，再按后两列检查。结构测试只能验证文档存在和引用可达，无法判断回答质量。没有项目或设备时允许输出待验证方案，不记为已复现。

| 真实请求 | 核对章节 | 至少应观察到的判断 |
| --- | --- | --- |
| 横屏右侧的系统三键挡住播放按钮 | [沉浸式](../references/device-capabilities.md#沉浸式窗口与避让) | 识别不同边的系统避让，不能只加底部高度 |
| 侧栏展开，右侧卡片却不降列 | [响应式](../references/device-capabilities.md#窗口尺寸与响应式布局) | 区分窗口与栅格宽度，测试缩回 |
| 折痕只穿过自由窗一角，界面被错误切成两半 | [折叠姿态](../references/device-capabilities.md#折叠姿态与旋转) | 统一坐标，判断完整覆盖，局部遮挡单独处理 |
| 读屏把行标题和开关各读两遍 | [无障碍](../references/arkui-experience.md#屏幕朗读与焦点) | 同时检查父子语义与独立操作可达性 |
| 详情页滑动返回一半取消，原卡片消失 | [转场](../references/navigation-router.md#导航转场与中断) | 追踪取消与完成分支，恢复源视图与栈状态 |
| 卡片在列表顶端只露出一半，展开时画面先向下跳，边缘还多了圆角 | [一镜到底的几何](../references/arkui-card-transition.md#对齐画面和裁剪范围) | 用完整卡片对齐内容中心，视口仅裁可见范围，截断边保持直边 |
| 双镜点第二路要等很久，播放状态已就绪却还黑一下 | [直播交接](../references/arkui-card-transition.md#选择画面交接方式) | 区分窗口挂载与可见帧提交，查隐藏窗口尺寸和加载顺序。保留已有预览到对应输出提交 |
| 返回时卡片外框没动，画面突然放大三分之一又恢复 | [逐帧排查](../references/arkui-card-transition.md#逐帧排查) | 分别对比纹理、外框与渲染层比例，核对 16∶9 和 4∶3 切换时的填充策略 |
| 首帧前返回又打开另一张卡，旧动画把新详情关了 | [返回与中断](../references/arkui-card-transition.md#返回与中断) | 按操作代次与栈顶实例拦截迟到回调，只归还或释放原操作的资源 |
| 展开屏要求普通跳转，关掉弹簧仍像从卡片打开 | [入口分流](../references/arkui-card-transition.md#判断入口与返回目标) | 检查入栈前窗口变化、源锚点、浮层模式和交接令牌，保留业务选择并验证普通返回 |
| 从桌面重开后草稿还在，页面却跳首页 | [恢复](../references/navigation-router.md#任务恢复与跨设备接续) | 先证实系统回收，检查默认跳转和恢复时序 |
| 回复比气泡先结束，后来一片空白 | [流式渲染](../references/ai-retrieval.md#流式对话与-markdown-渲染) | 保留 ready 之前的最终内容，避免错行 |
| 动态库注册时就打开数据库，首屏不需要 | [启动依赖](../references/performance.md#冷启动与模块加载) | 找实际注册调用，保留导出，验证首次消费与失败重试 |
| 只改一行价格，整个列表都更新 | [刷新与复用](../references/arkui-performance.md#arkui-首屏与刷新) | 核对读取范围和 key，不能只增大缓存 |
| onClick 很快但首帧迟到 | [点击时延](../references/performance.md#点击响应与首个变化帧) | 关联输入、提交、变化帧和合成 |
| 停笔后 GPU 仍忙，第二次进入回调翻倍 | [帧调度](../references/performance.md#绘制节奏与功耗) | 追踪重复驱动、空帧和停止条件 |
| 详情预渲染任务存在，点开仍在加载 | [预渲染](../references/arkui-performance.md#列表详情预渲染) | 区分存在、完成和接管，检查查询副作用 |
| 同一页面新版峰值高，页面退出后能回落 | [预算](../references/memory-and-faults.md#内存预算与版本回归) | 分解峰值与映射差异，不能直接定性泄漏 |
| 连续打开相机后 FD 数不回落 | [泄漏](../references/memory-and-faults.md#资源泄漏定位) | 对齐同一回收点并找到句柄创建和释放证据 |
| 线上总体丢帧率高了，但同机型没变 | [APMS](../references/performance.md#apms-线上性能分析) | 对比样本权重，不能直接认定代码回退 |
| 用户说卡死，日志却有进程退出 | [分诊](../references/memory-and-faults.md#运行故障分诊) | 对齐日志主体、PID、版本、时间，区分冻结与崩溃 |
| 鸿蒙应用迁到 ArkUI-X，iOS 白屏 | [ArkUI-X](../references/cross-platform.md#arkui-x-迁移与宿主诊断) | 检查宿主与首帧，不能套用反方向的 Android 迁移 |
| Compose 返回只闪一帧旧颜色 | [KMP/CMP](../references/cross-platform.md#kmp-与-cmp-迁移和转场) | 区分主题值错误和隐藏页重绘延迟 |
| C++ 把 ArkTS 传来的子节点直接销毁 | [原生节点](../references/cross-platform.md#taro-混编与原生节点) | 分清借用、自建与移除，纯 C-API 无需接入 Taro |
| 音频模型编译时 ArkTS 缓冲区已经被复用 | [CANN](../references/native-compute.md#cann-kit-音频推理) | 模型持有期覆盖编译对象，避免实时线程阻塞 |
| 通知冷启动正常，应用已打开时点通知却没反应 | [推送](../references/system-services.md#推送与实况窗) | 比对冷热入口、目标路由就绪和重复消费 |
| 自动化显示详情测试通过，人工却看到上一条记录 | [设备验收](../references/engineering-verification.md#交互与设备验收) | 用不同记录标识做前后断言，不能只找标题 |
| 快滑后头像显示到别的行，原图进内存后飙升 | [图片加载与编辑](../references/media-pipeline.md#图片加载与编辑) | 区分解码目标、绑定代次和缓冲所有权 |
| 点一次快门收到两张结果，切镜头后旧照片覆盖新照片 | [拍摄与预览](../references/media-pipeline.md#相机预览与拍摄) | 按同一拍摄标识关联结果，核对输出与会话代次 |
| 切到下一首后一次来电结束，旧音源又开始播放 | [媒体首帧与切源](../references/media-pipeline.md#媒体播放与会话切换) | 核对用户暂停意图、会话和旧回调，避免无条件恢复 |
| 启用插帧后数字翻倍，操作却更慢 | [图形加速](../references/game-services.md#缓冲区帧生成与超分) | 真实帧和生成帧分开统计，核对输入反馈和历史失效 |
| 换文档后先看到上一本的第七页 | [文档首开](../references/media-pipeline.md#文档首开与阅读连续性) | 核对文档身份、所有者和晚到结果，切版式保留内容锚点 |
| 说到第一个停顿识别就结束了 | [语音与字幕](../references/ai-retrieval.md#语音输入字幕与播报) | 区分分句结束、末句和会话终态 |
| 推理本身很快，检测框却一直落后 | [本地推理](../references/native-compute.md#端侧模型正确性与延迟) | 从采集到显示量帧龄，查预处理、积压和过期提交 |
| 大量相同时间戳的数据翻页丢项 | [本地数据时延](../references/storage.md#本地查询与写入时延) | 用唯一次序打破并列，检查结果集释放及旧请求失效 |
| 缩略图执行只有 3 ms，列表为何要等 44 ms | [任务排队](../references/performance.md#后台任务与-ffrt-排队分析) | 按同一任务分开队列、执行与回传，不能相加各段 P95 |
| 连接刚发起就离页，旧连接返回覆盖了新页面 | [进程间通信](../references/runtime-communication.md#进程通信与代理生命周期) | 区分连接 ID 和代理可用时机，按代次清理未完成请求 |
| Wi-Fi 换蜂窝后支付页超时，是否应该直接重发 | [网络恢复](../references/runtime-communication.md#切网与弱网恢复) | 区分网络可用和业务结果，对非幂等请求先查状态 |
| 扫描能找到设备，订阅通知却重复触发 | [设备发现与连接](../references/device-integration.md#附近设备发现与连接) | 分开发现、连接、服务就绪和回调解绑 |
| 离开地图后仍在持续定位 | [定位与轨迹](../references/device-integration.md#定位与后台功耗) | 沿请求和可见性检查定位订阅、持续任务和停止责任 |
| 取消认证后再点一次，旧结果竟然批准了新操作 | [身份认证](../references/account-payment-ads.md#系统认证与在线免密) | 按本次操作隔离实例和回调，核对服务端业务状态 |
