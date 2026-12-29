# 元服务、ASCF 与意图调用

## 从工程产物判断路径

| 现有工程 | 修改入口与构建检查 |
| --- | --- |
| 原生 ArkTS 元服务 | 先核对 AppScope 的 `app.json5` 中 `bundleType: "atomicService"`、应用标识、模块类型和入口。逐个检查所用 API 的 `@atomicservice` 支持版本，不能直接假设普通应用的组件和权限也能沿用 |
| ASCF 小程序 | 从 `ascf.config.json`、`app.json`、页面源文件和项目脚本确认输入目录与分包。按锁定工具链验证 `has` API 支持，必要时走 `has.canIUse` 与降级分支。频繁刷新时只提交变化字段并合并 setData |
| Taro 转 ASCF | 查 `@tarojs/plugin-platform-ascf` 与 Taro 版本匹配，使用项目中对应 `taro build --type ascf` 的脚本。按 `TARO_ENV` 切换 outputRoot，使输出对准 ASCF 工程实际的 `ascf_src`。特殊页面可走 `.ascf.tsx` 等平台文件。不要使用打包普通鸿蒙应用的 harmony_cpp |
| uni-app 转 ASCF | 核对 `manifest.json` 的元服务包名、`pages.json`、`harmony-mp-configs` 与 `@dcloudio/uni-mp-harmony`。区别 HBuilderX 与 CLI、Vue 2 与 Vue 3 原有脚本。目标平台为 `mp-harmony`，条件编译用 `MP-HARMONY`。检查输出目录对应下游 ASCF 工程 |

转换工程先验证前端编译产物，再验证 ASCF 编译和实际安装包。修改源配置后比较两阶段输出和最终模块标识，避免改动下一次构建就丢失的生成文件。

## 运行与发布前排查

1. **首页白屏**。检查目标平台条件编译是否删除了入口，产物清单首项、实际页面、分包路径和资源大小写是否一致。Tab 首页应在主包，非首屏按访问顺序分包。冷启动分别记录代码加载、网络、首次内容和首次交互。
2. **登录或网络只在元服务失败**。核对环境对应的包名、签名、client_id 与已配置服务端域名，包含实际重定向目标。ASCF 的 `has.login`、uni-app 封装的 `uni.login` 和原生 Account Kit 参数不可套用同一返回结构。未授权应保留可用的浏览或返回路径。
3. **H5 容器或能力受限**。按目标 SDK 检查 `AtomicServiceEnhancedWeb`、加载地址与可调用的桥接能力。分别核实平台隐私托管、敏感能力声明、安装包大小、图标与跳转目标。将本地已验证的项目与仍需平台验证的项目分列，不在文档中固化审核限额。

## 按执行目标选择意图

普通应用与元服务都先验证该版本、该形态能使用所选 `@kit.AbilityKit` 装饰器。已有可执行逻辑优先复用，意图层只负责校验、分发和回传。

| 目标 | 核对方式 |
| --- | --- |
| 已有 URI 入口 | `@InsightIntentLink`，对照已注册的 URI 与字段映射，限制可接受的目标和参数 |
| 打开固定页面 | `@InsightIntentPage`，验证真实页面注册、UIAbility、页面参数及冷启动时栈的就绪时机 |
| 无 UI 的查询和计算 | 在类上用 `@InsightIntentFunction`，静态方法用 `@InsightIntentFunctionMethod`。数据依赖先等待初始化，不依赖页面出现 |
| 自定义执行逻辑或标准意图 | `@InsightIntentEntry` 与 `InsightIntentEntryExecutor`。标准意图沿用实际 schema，核对执行模式、参数结构、错误结果和重复调用的行为 |
| 添加卡片或声明复杂参数 | `@InsightIntentForm` 对照实际 FormExtensionAbility 和卡片名。嵌套对象用 `@InsightIntentEntity` 描述，保持执行器与参数类型一致 |

装饰器方式在模块的 `src/main/resources/base/profile/insight_intent.json` 核对 `insightIntentsSrcEntry`。它是含 `srcEntry` 的对象数组，例如一项为 `{ "srcEntry": "./ets/intents/OpenDetail.ets" }`。合并已有条目，检查路径大小写；不要把旧式配置的 `insightIntents` 数组直接改名。

分别验证冷启动、已有页面复用、缺少必填参数、未登录与动作重复到达。跨账号恢复时重新校验访问范围。若页面能手动打开而意图跳转空白，沿“注册产物 → 执行器命中 → 参数解析 → 栈就绪 → 目标页绑定”隔离问题，不能靠固定延时掩盖初始化顺序。
