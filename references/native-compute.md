# 端侧模型与音频推理

[端侧模型正确性与延迟](#端侧模型正确性与延迟) · [CANN Kit 音频推理](#cann-kit-音频推理)

## 端侧模型正确性与延迟

先定位实际模型、输入样本、目标设备和执行框架。追踪实际的预处理、张量、输出与标签表。保留一组固定样本和可信参考输出，先证明结果可比，再判断是否要切换后端。

### 按工程选择一条构建路径

- **MindSpore Lite**。核对 `mindspore/model.h`、`libmindspore_lite_ndk.so` 和模型格式。读取 rawfile 时检查实际字节数，所有路径关闭文件。检查 `OH_AI_ContextCreate`、`OH_AI_DeviceInfoCreate` 和设备选项，通过 `OH_AI_ContextAddDeviceInfo` 绑定设备，再 `OH_AI_ModelCreate`、`OH_AI_ModelBuild`。按模型真实支持的后端测试，不能从某个 .ms 样例仅用 CPU 推断所有模型都只能用 CPU。检查每个句柄与构建状态。
- **NNRt 自建图**。`neural_network_runtime.h` 提供构图接口，`neural_network_core.h` 提供设备、编译和执行器接口，按实际调用分别核实 `libneural_network_runtime.so` 与 `libneural_network_core.so`。从 `OH_NNModel_Construct` 开始，按顺序添加张量描述、常量和算子。保存每个索引，区分权重与模型输入。声明输入输出后调用 `OH_NNModel_Finish`。离线模型已有专用构造路径，不再重复建图。
- 用 `OH_NNDevice_GetAllDevicesID` 枚举实际设备，输出数组指针先初始化为空，检查状态和设备数。返回数组由运行时管理，仅在下一次枚举前有效，要缓存时复制需要的 ID，不要自行释放。确认设备支持待编译的图，构造编译对象，选设备并按需配置缓存。仅在 Build 成功后创建执行器。缓存按模型内容版本、后端、形状策略和编译选项隔离。失效后清除此模型的派生缓存再构建，不能删除原模型。设备不支持时走已验证的备用路径或上报不可用。

### 先排除错误输入

| 观察 | 最少要核对的证据 |
| --- | --- |
| 换图后分类几乎相同 | 对比实际输入张量是否更新，核实颜色通道、Alpha、裁剪、旋转、归一化范围、标签顺序和输出是概率还是原始分数 |
| 一换设备就花屏或崩溃 | 区分 PixelMap 的逐行字节数和模型连续内存。按实际格式剥离行填充，显式做 RGB/BGR 与 NHWC/NCHW 变换。不要把 RGBA 原缓冲直接传给浮点输入 |
| 只有量化模型不准 | 对照模型的 dtype、scale、zeroPoint 与按通道参数。避免重复归一化或直接把有符号数据当无符号 |
| 改了图像尺寸后越界 | 动态形状先确定实际维度再核对分配。检查维度相乘和字节数溢出、缓冲区有效范围与所有权 |

例如形状为 [1,224,224,3]、类型 float32 的稠密输入需要 602112 字节。等尺寸 RGBA8 即使行无填充也只有 200704 字节。MindSpore 先查 `OH_AI_ModelGetInputs`、`OH_AI_TensorGetDataSize` 与可写指针，校验通过后再填入，检查 `OH_AI_ModelPredict` 状态并读取本次输出。NNRt 使用已创建的张量执行，动态形状在成功后用 `OH_NNExecutor_GetOutputShape` 校正实际输出范围。该接口的 outputIndex 是输出列表中的顺序号，不能直接传建图时的张量编号。传入的 shape 指针先置空，返回内存由执行器管理，若跨调用保留应复制维度值。

### 连续推理与回归

1. 将读取、编译、解码、预处理、拷贝、排队、推理、后处理、显示分段计时。冷启动看首个可信结果，稳态看分位数、队列长度和结果对应的采集帧年龄。跨 JS 线程之前复制仍会被复用的输入，后台不操作 JS 值。
2. 没有并发保证时，同一模型实例串行运行。可复用的模型、执行器、缓冲池绑定到业务会话。实时预览允许跳过过期帧时只保留最新待处理输入；离线逐项任务应使用有界队列与背压。输出若指向运行时复用的内存，在下一次推理前复制消费所需部分。
3. 切模型或离页时使旧请求失效，先停提交并等待在途运行退出，按所用 SDK 的所有权规则释放。区分借用的张量句柄、已转交的设备配置与自行创建的对象，避免重复销毁。验证首次构建失败、重复初始化、缓存损坏、连续取景和中途退出。
4. 用同一批样本对照正确率或数值误差、首次耗时、稳态长尾、内存峰值及持续功耗。若计算变快但拷贝、排队或热降频抵消收益，先处理端到端瓶颈。

## CANN Kit 音频推理

音频增强接入前先确认模型输入输出和实时预算。如果只需要播放、解码或调音量，沿原音频链路排查。已有 ArkTS 门面时，使用该入口管理模型会话、能力状态和错误，不把原始指针暴露给页面。

### 分开验证设备、模型和执行器

| 关口 | 核对方法 | 失败时 |
| --- | --- | --- |
| 编译与加载 | 对照目标 SDK、设备类型和系统能力。版本查询接口在 `<CANNKit/hiai_helper.h>`，对应 `libhiai_foundation.so`。检查目标 ABI 的加载依赖 | 若加速可选，确认不支持的设备仍能加载基础功能。库本身加载失败时，库内探测代码不会执行 |
| 设备支持 | 调用 `HMS_HiAI_GetVersion()`，按 `hiaiversion AAA.XXX.YYY.ZZZ` 的数字段解析第二段首位 X1。X1 为 0 表示不支持 NPU | 空值、格式异常或不支持时走已验证的降级路径，避免仅凭 SDK 版本或非空字符串开启推理 |
| 编译后模型 | 对文件或内存中的已编译模型分别使用 `HMS_HiAICompatibility_CheckFromFile` 或 `HMS_HiAICompatibility_CheckFromBuffer`，显式比较 `HIAI_COMPATIBILITY_COMPATIBLE`，其值为 0 | 失效旧缓存，有可用源模型时重新编译。未编译的源模型按转换流程处理 |
| 执行 | 核对目标设备、张量数量、shape、类型、布局、量化参数和缓冲区字节数，使用固定输入与参考输出比对 | 定位到编译、加载、执行或后处理阶段，记录错误码。必需能力不可用时向调用方明确报错 |

### 离线模型的生命周期

SDK 26 中，版本与兼容性检查使用 `libhiai_foundation.so`，下列编译和执行接口使用 `libneural_network_core.so`。把用到的库链接到实际消费它们的 CMake target。能力探测通过后，使用当前设备上枚举并选定的 deviceId，避免写死设备序号。

**关键风险**。`OH_NNCompilation_ConstructWithOfflineModelBuffer` 只保存输入指针。编译对象销毁前不能移动或释放模型内存。如果输入来自 ArkTS ArrayBuffer 且后台异步编译，在 JS 线程校验长度上限并复制到任务持有的 Native 缓冲区，再提交任务。不要在工作线程访问裸 JS 值。

下面的函数只做同步构建，在后台线程调用。调用方保证模型内存在函数返回前有效，并负责接管成功创建的执行器。失败时按返回阶段记录诊断。

```cpp
#include <neural_network_runtime/neural_network_core.h>

enum class BuildStage { InvalidInput, Construct, SelectDevice, Compile, Executor, Ready };

BuildStage CreateAudioExecutor(const void* model, size_t bytes, size_t deviceId,
                               OH_NNExecutor*& out)
{
    if (out != nullptr || model == nullptr || bytes == 0) {
        return BuildStage::InvalidInput;
    }
    auto* compilation = OH_NNCompilation_ConstructWithOfflineModelBuffer(model, bytes);
    if (compilation == nullptr) {
        return BuildStage::Construct;
    }
    BuildStage stage = BuildStage::SelectDevice;
    if (OH_NNCompilation_SetDevice(compilation, deviceId) == OH_NN_SUCCESS) {
        stage = BuildStage::Compile;
        if (OH_NNCompilation_Build(compilation) == OH_NN_SUCCESS) {
            out = OH_NNExecutor_Construct(compilation);
            stage = out == nullptr ? BuildStage::Executor : BuildStage::Ready;
        }
    }
    OH_NNCompilation_Destroy(&compilation);
    return stage;
}
```

- 调用前将输出指针初始化为 `nullptr`。执行器创建后，若无需继续创建其他执行器，可以销毁编译对象。若保留编译对象供后续复用，模型缓冲区必须一起保留。
- 依模型描述创建输入输出张量并填入数据。工作线程调用 `OH_NNExecutor_RunSync` 成功后再读结果。动态输出用 `OH_NNExecutor_GetOutputShape` 核实实际形状，防止按上次长度读取。
- 关闭会话时先将状态设为停止接收并使旧回调失效。停止提交、等待在途执行退出、释放张量，再调用 `OH_NNExecutor_Destroy(&executor)`。覆盖编译失败、切歌中关闭和重复销毁。

### 音频推理的验证方法

- 确认输入采样率、通道顺序、PCM 格式、窗口长度和步长。以“每声道每块采样点数 ÷ 采样率”估算块周期，结合可用缓冲量判断排队与计算是否赶得上播放。
- 将模型加载、首次编译和预热移出实时音频回调。若异步推理，使用有界队列或缓冲池，明确超时、过载时的旁路策略。切歌、拖动进度或切换输出设备后，丢弃旧会话的迟到结果并按模型要求重置状态。
- 同设备、同音源对比基础播放和推理路径，分开报冷启动与稳态的排队、拷贝、推理、后处理耗时。检查爆音、断音、欠载、功耗和内存峰值，覆盖模型不兼容、后台恢复和持续播放。

例如采样率 48 kHz，每声道每块 480 个采样点，块周期为 10 ms。若单路串行处理持续每块花 12 ms，每秒输入 100 块却只能处理约 83 块。加深队列只能延后欠载，先分段测量并降低稳态成本，或在预算不足时旁路可选效果。
