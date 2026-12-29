# 本地 SDK 与 Node-API 版本核对

## 来源优先级

按以下顺序解决 API 行为和版本差异：

1. 工程实际 compileSdk/compatibleSdk、构建日志和生成产物。
2. 该 SDK 安装目录中的头文件与注释。
3. 项目随附的匹配版本说明、最小用例及真机行为。
4. 示例代码和本 skill 的案例提炼。

案例与官方/SDK 冲突时，以匹配版本 SDK 和官方文档为准。不要在 skill 中写死“最新更新时间”或旧版 `-Vxx` URL。

## 本地 SDK 重点头文件

在实际 SDK root 下查找：

- `native/sysroot/usr/include/napi/native_api.h`
- `native/sysroot/usr/include/node_api.h`
- `native/sysroot/usr/include/node_api_types.h`
- `native/sysroot/usr/include/arkui/native_node_napi.h`
- `native/sysroot/usr/include/arkui/native_node.h`
- `native/sysroot/usr/include/native_drawing/`
- `native/sysroot/usr/include/EGL/`
- `native/sysroot/usr/include/GLES3/`

用头文件确认：

- API 起始版本和 deprecated 标记。
- 函数输出参数、返回 status 和允许的 null 参数。
- `NAPI_MODULE` 的真实展开与注册名。
- ArrayBuffer/TypedArray 的目标版本行为。
- ArkUI/XComponent/Native Drawing 对线程和生命周期的约束。

## 从症状回查本地契约

| 现象 | 需要核实的证据 | 继续排查 |
| --- | --- | --- |
| 导入成功但方法缺失 | 注册模块名、导出描述符、类型声明和运行时实际属性名是否一致 | [注册与导出](native-napi-process.md) |
| 参数异常或返回空值 | 首个非 `napi_ok` 的调用、实参数量、输出值是否有效、是否存在 pending exception。未处理异常前避免继续执行正常 JS 路径 | [异常和线程](native-safety.md) |
| 缓冲区偶发错位 | 比较视图的 byteOffset、元素数量、元素宽度和底层 buffer 字节数。异步执行前确认数据持有期 | [二进制协议](native-arkts-interop.md) |
| 编译通过而设备加载失败 | 比对最低系统支持版本、目标 ABI、包内实际动态库和导入符号。头文件有声明只能证明编译可见 | [构建和打包](native-cmake-build.md) |
| 退后台后黑屏或崩溃 | 记录 Surface 代次、创建与销毁线程、最后一次提交和取消时间，核对旧回调是否访问了新实例 | [图形和运行时排障](native-debugging.md) |

在目标构建的实际 include 路径下查符号及其注释，核实起始版本、参数、返回值、线程约束和配对释放函数。多个 SDK 并存时，以实际编译命令为准。若缺少对应版本，列出已验证范围和待确认的符号，避免根据较新版本推定旧设备行为。
