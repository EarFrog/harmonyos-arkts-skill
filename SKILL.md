---
name: harmonyos-arkts
description: >-
  开发、迁移、评审和调优 HarmonyOS NEXT、纯血鸿蒙应用。用于 ArkTS、ArkUI、Android 转鸿蒙、
  窗口断点与栅格布局、多设备与跨端适配、系统 Kit、卡片到详情的一镜到底转场、Native/NDK、Node-API、CMake 和图形渲染，
  以及构建、交互体验、性能与稳定性排查。
---

# HarmonyOS 应用开发

围绕同一项用户任务完成定位、修改和验证。先读目标仓库的约定、当前产品和模块配置，沿真实入口找到调用方、状态所有者及最终产物。以项目锁定依赖和匹配版本的本地 SDK 为准，按需查阅下文的主题资料。

## 先确定要验证的行为

- 开发功能时，先说清用户如何进入、看到什么、失败或取消后如何继续。复用[工程已有的模块和资源](references/project-structure.md)，区分业务源码、生成文件与未启用的实现。
- 修复问题时，先保留可复现输入，定位第一个偏离预期的步骤。分别处理[编译与运行错误](references/troubleshooting.md)、[内存增长和运行故障](references/memory-and-faults.md)。只有静态证据时，标明待验证的假设。
- 优化体验时，先按[同一动作的时间线](references/performance.md)区分等待、计算、页面更新与上屏。比如列表图片出现晚，先分清网络首包、队列等待、解码和刷新各占多久。一次改变一个主要变量，同时检查内存、功耗、正确性和首次交互代价。

## 实现与审查

### 页面与数据

沿用项目的[ArkTS 语法与类型约定](references/arkts-syntax.md)。先确认 [V1/V2 状态所有权](references/arkui-state-migration.md)，避免在 build 中执行请求或写状态。按[布局约束](references/ui-layout.md)使用 vp，字号通常用 fp，像素接口在所属 UIContext 边界转换。

**多端适配优先按栅格布局。** 先复用项目的[栅格规范](references/ui-layout.md#栅格与内容列数)，用 `GridRow` / `GridCol` 按窗口或局部容器宽度调整列数、跨度和间距。栅格能完成的换列无需另加监听。分栏、导航或图文方向需要切换时，优先用[系统窗口断点](references/device-capabilities.md#选择窗口断点接口)，核对编译 SDK 和最低兼容版本，接口不可用时再按窗口尺寸回退。避免按机型或整屏分辨率分支。

处理[导航、转场和恢复](references/navigation-router.md)时，区分隐藏、复用和销毁。对照[设计、主题和无障碍](references/arkui-experience.md)核对反馈和焦点。跨窗口问题先量[可用区域、避让与姿态](references/device-capabilities.md)，再查[首帧、刷新、滑动与预渲染](references/arkui-performance.md)。

实现或排查[卡片到详情的一镜到底](references/arkui-card-transition.md)时，用完整画面对齐内容中心，用列表视口裁剪可见部分。直播卡片分别判断能否复用播放器和 XComponent，可用[单路视频示例](references/arkui-card-transition.md#视频卡片展开与原路收回示例)复测预览、续播与快速返回。

在[请求](references/network-http.md)、[本地存储](references/storage.md)和[网络恢复或 IPC](references/runtime-communication.md)之间明确数据归属、取消和重试语义。处理 Promise 的失败与清理，提交异步结果前核对账号、记录和代次。时间戳与持续时间分开，耗时使用同一时钟和单位。

### 迁移与平台能力

Android 转鸿蒙从[迁移计划](references/android-migration.md)开始，对照[组件与页面](references/android-ui-mapping.md)及[资源与限定词](references/android-resource-migration.md)验证行为。已有 ArkUI-X、KMP/CMP 或 Taro 项目先确认[共享代码与宿主边界](references/cross-platform.md)，只迁移确有差异的部分。

接入 Kit 先核实当前重载、起始版本、系统能力、权限、设备与服务资格，再确定不可用时的回退。只查实际使用的业务能力。

- 账号和业务数据涉及[认证、支付与广告](references/account-payment-ads.md)、[敏感数据与密钥](references/data-protection.md)、[受管设备与策略](references/managed-policies.md)。
- 应用入口与互联涉及[元服务和意图](references/atomic-service-intent.md)、[系统服务与推送](references/system-services.md)、[桌面、输入与传感](references/system-interaction.md)、[设备连接与定位](references/device-integration.md)、[地图、扫码和分享](references/map-scan-share.md)。
- 内容处理涉及[图片、相机、播放与文档](references/media-pipeline.md)、[音频编创](references/audio-pipeline.md)、[视觉识别](references/vision-workflows.md)、[语音、检索与流式对话](references/ai-retrieval.md)、[端侧模型与 CANN](references/native-compute.md)。

### Native 与图形

有 .so、C/C++、XComponent 或原生故障时，先用下方只读工具盘点工程，按[工程审查](references/native-engineering-lessons.md)追踪 [ArkTS 门面](references/native-arkts-interop.md) → [Node-API 注册](references/native-napi-process.md) → [CMake、ABI 与打包](references/native-cmake-build.md)。对照[本地头文件](references/native-official-node-api-guide.md)确认契约。同步维护实现、类型声明与调用方。

检查参数数量、类型、范围和返回状态。JS 值只在所属环境、线程和作用域使用。写清缓冲区布局、所有权及释放时点，按[线程与生命周期](references/native-safety.md)处理取消和异常。图形与数据变更需区分[业务主状态](references/native-architecture-patterns.md)和可重建缓存，按需查[画布与手写](references/native-canvas-performance.md)、[渲染架构](references/native-rendering-architecture.md)、[持久化与导出](references/native-persistence-export-scheduling.md)、[游戏与图形加速](references/game-services.md)、[AR 和空间重建](references/ar-spatial.md)。黑屏、加载和崩溃按[原生排障](references/native-debugging.md)核实。

## 本地只读工具

将 `SKILL_ROOT` 指向本文件所在目录，`PROJECT_ROOT` 指向目标工程。按已有证据选择工具。不要从业务仓库执行同名脚本。

```bash
python3 "$SKILL_ROOT/scripts/audit_harmony_native.py" "$PROJECT_ROOT"
```

[工程审计](scripts/audit_harmony_native.py)检查静态契约。[依赖图](scripts/import_graph.py)、[内存差分](scripts/compare_mappings.py)和[队列耗时](scripts/queue_report.py)读取已有文件。输入格式和解释见性能与内存章节。

## 验证与交付

按[构建、测试与验收](references/engineering-verification.md)运行项目实际提供的检查。优先复测原操作，再验证相邻分支。只改任务相关代码，不为通过验证改动开发环境、签名或工具链。说明修改、证据、未验证范围和剩余风险，区分静态检查、构建和真机实测。

## 官方开发者知识 MCP

本地资料可离线使用。用户要求在线核实时可使用已配置的 `harmonyos_developer_knowledge`。不可用时继续使用目标仓库、匹配版本的本地 SDK 和随附资料。不要在普通开发任务中重复询问或修改全局 MCP 配置。
