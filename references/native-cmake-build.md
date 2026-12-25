# CMake、Hvigor、ABI 与三方库

## 目录

- [构建链](#构建链)
- [目标级 CMake](#目标级-cmake)
- [系统 Native 库](#系统-native-库)
- [预编译三方库](#预编译三方库)
- [源码三方依赖](#源码三方依赖)
- [失败策略](#失败策略)
- [排查顺序](#排查顺序)

## 构建链

先确认模块级 `build-profile.json5`：

```json5
{
  "buildOption": {
    "externalNativeOptions": {
      "path": "./src/main/cpp/CMakeLists.txt",
      "arguments": "",
      "cppFlags": "",
      "abiFilters": ["arm64-v8a"]
    }
  }
}
```

核对：

- path 相对模块目录是否正确。
- `abiFilters` 是否覆盖发布设备。
- compileSdk/compatibleSdk 与使用的 Native API 是否匹配。
- 构建产物是否实际打进目标 HAP/HAR/HSP。
- 仓库使用的 Hvigor/DevEco 版本和任务名；不要从别的项目复制 wrapper 命令。

## 目标级 CMake

优先写成目标级配置：

```cmake
cmake_minimum_required(VERSION 3.5.0)
project(foo LANGUAGES CXX)

add_library(foo SHARED
    napi_init.cpp
    core/engine.cpp
)

target_compile_features(foo PRIVATE cxx_std_20)
set_target_properties(foo PROPERTIES
    CXX_EXTENSIONS OFF
)

target_include_directories(foo PRIVATE
    "${CMAKE_CURRENT_SOURCE_DIR}/include"
)

target_compile_definitions(foo PRIVATE FOO_SCHEMA_VERSION=3)
target_link_libraries(foo PRIVATE
    libace_napi.z.so
)
```

避免重复设置全局标准、全局 include 和无关 flags。新增源文件时验证它确实进入 target，而不是只存在于目录中。

## 系统 Native 库

以匹配版本 SDK 头文件和官方参考为准。真实画布模块可能需要：

| 能力 | 常见链接库 |
| --- | --- |
| Node-API | `libace_napi.z.so` |
| ArkUI Native Node/NodeContent | `libace_ndk.z.so` |
| hilog | `libhilog_ndk.z.so` |
| Native Drawing | `libnative_drawing.so` |
| NativeWindow | `libnative_window.so` |
| EGL/OpenGL ES | `libEGL.so`、`libGLESv3.so` |
| Image packer/PixelMap | `libimage_packer.so`、`libpixelmap.so` |

不要仅凭头文件能找到就认为链接完整；最终以 undefined symbol、SDK API reference 和目标产物依赖为准。

## 预编译三方库

接入静态库的基本形态：

```cmake
add_library(vendor STATIC IMPORTED)
set_target_properties(vendor PROPERTIES
    IMPORTED_LOCATION "${VENDOR_ROOT}/lib/libvendor.a"
    INTERFACE_INCLUDE_DIRECTORIES "${VENDOR_ROOT}/include"
)

target_compile_definitions(foo PRIVATE VENDOR_STATIC)
target_link_libraries(foo PRIVATE vendor z m pthread dl)
```

逐项验证：

- archive 的 CPU 架构与 `abiFilters` 一致。
- 使用 HarmonyOS 目标 triple、兼容 API level 和兼容 libc++ 构建。
- 静态库链接进 `.so` 时使用 PIC。
- exceptions、RTTI、C++ 标准、visibility 和宏与调用方一致。
- 传递依赖、库顺序和循环静态依赖正确。
- 许可证和必须随包分发的资源完整。
- `.pc`/导出 CMake 文件里没有构建机绝对路径；优先使用项目内可重定位路径。

对多个 archive 组成的栈，先列完整依赖图，再决定链接顺序。不要用“不断追加库直到能链接”代替依赖分析。

## 源码三方依赖

三方库以 C/C++ 源码形式进入构建（git 仓库、tarball）时，需要配置期先获取源码再一起编译。推荐 FetchContent；submodule 和 ExternalProject 仅在特定条件下使用：

| 方式 | 适用场景 | 主要代价 |
| --- | --- | --- |
| FetchContent | 默认选择；仓库内含 CMakeLists 或源码可直接纳入 | 配置期需要网络，首次拉取慢 |
| git submodule | CI 强隔离无外网、团队已有 submodule 工作流 | 使用者必须 `--recursive` clone；Hvigor/DevEco 不会替你 init |
| ExternalProject | 依赖必须独立多步构建、自带不可纳入的构建系统 | 构建期子项目单独配置，需手动传递工具链，否则产出宿主架构产物 |

FetchContent 基本形态：

```cmake
include(FetchContent)
FetchContent_Declare(
    libfoo
    GIT_REPOSITORY https://github.com/org/libfoo.git
    GIT_TAG        v1.2.3        # 固定 tag 或 commit，禁止用分支名
    GIT_SHALLOW    TRUE
    EXCLUDE_FROM_ALL ON
)
FetchContent_MakeAvailable(libfoo)

target_link_libraries(foo PRIVATE libfoo)
```

要点：

- 被引入的 target 与本工程同一 CMake 上下文，自动继承 `ohos.toolchain.cmake` 交叉编译到目标 ABI；不存在宿主工具链泄漏。
- 下载失败即 configure 失败，符合配置期失败原则，不生成表面成功、运行时才失败的产物。
- 仓库根目录没有 `CMakeLists.txt` 时，用 `SOURCE_SUBDIR` 指向子目录；依赖没有 CMake 工程时，`FetchContent_Populate` 后把源文件列进本工程普通 `STATIC` target，不要用 `IMPORTED`（IMPORTED 只能指向已构建产物）。
- 平台差异（musl 缺少的头文件、Android 特有代码路径）用 `PATCH_COMMAND` 修，并在旁注明原因和上游链接。
- 编译选项一致性检查同预编译三方库：PIC、exceptions、RTTI、C++ 标准、visibility 与宿主 target 一致。
- 离线或 vendored 场景用 `FETCHCONTENT_SOURCE_DIR_LIBFOO` 指向仓库内已提交的源码目录，同一份 CMake 不改动。

逐项验证：

- `GIT_TAG` pin 到 commit 或发布 tag，升级走显式变更而不是飘分支。
- 源码能在 OHOS triple + musl 下编译；依赖 Android NDK、glibc 扩展或 execinfo 的代码先补丁或换实现。
- FetchContent 依赖自身的传递依赖不重复声明；两处 `FetchContent_Declare` 同名时由第一个生效，确认版本是想要的那个。
- CI 同时验证首次冷配置（有网络）和缓存命中（无下载）两条路径。

## 失败策略

如果三方能力是产品必需功能，缺 archive/header 时使用配置期失败：

```cmake
if(NOT EXISTS "${VENDOR_LIB}")
    message(FATAL_ERROR "required vendor library is missing: ${VENDOR_LIB}")
endif()
```

只有确实存在可测试的降级功能时，才用 compile definition 切换实现。降级版本必须：

- 对 ArkTS 暴露明确 capability。
- 不生成表面成功、运行时才失败的接口。
- 在 CI 同时覆盖 enabled/disabled 构建。

## 排查顺序

1. **配置未进入 CMake**：检查 `externalNativeOptions.path` 和构建变体。
2. **配置阶段卡在下载**：检查网络/代理、`GIT_TAG` 是否存在、FetchContent 缓存目录；改用 vendored 目录时检查 `FETCHCONTENT_SOURCE_DIR_*` 路径。
3. **找不到头文件**：检查 target include、大小写、生成顺序和 API level。
4. **编译错误**：检查目标 triple、C++ 标准、宏、exceptions/RTTI；源码依赖另查 musl 兼容性。
5. **undefined symbol**：检查源文件、函数签名、C linkage、archive 架构、依赖和顺序。
6. **运行时找不到 `.so`**：检查 target 名、import 名、注册名、ABI 和打包产物。
7. **dlopen 失败**：检查动态依赖、符号版本、libc++/系统 API 兼容。
8. **仅某 ABI 失败**：逐 ABI 检查 archive 和 `abiFilters`，不要拿 arm64 成功推断其他 ABI。
