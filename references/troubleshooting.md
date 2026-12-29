# 常见错误排查

## 目录

1. [编译错误](#编译错误)
2. [运行时错误](#运行时错误)
3. [UI 渲染问题](#ui-渲染问题)
4. [网络请求问题](#网络请求问题)
5. [状态管理问题](#状态管理问题)
6. [权限管理](#权限管理)
7. [性能问题](#性能问题)
8. [调试技巧](#调试技巧)
9. [真机调试问题](#真机调试问题)

---

## 编译错误

### 编译环境保护约束

修改鸿蒙业务代码、页面代码、资源或配置后，可以运行项目已有的编译命令做校验，但禁止为了让编译通过而修改编译环境。

禁止自动修改：

- DevEco Studio、SDK、JDK、Node、ohpm、hvigor 等工具链
- `local.properties`、PATH、shell profile、本机环境变量
- 签名证书、Profile、自动签名配置
- ohpm 全局缓存、SDK 安装目录、本机工具目录

如果编译失败指向环境、依赖安装、签名或本机路径问题，应停止修改并报告阻塞项；只有编译器明确指向本次代码变更产生的 ArkTS、资源、权限或项目源码问题时，才继续修代码。

### ArkTS 空值收窄与 ArkUI 成员冲突

按诊断正文和报错位置排查，同一个错误码可能对应不同原因。

- **10605999，`'result' is possibly 'undefined'`**。检查 `Array.isArray(result?.items)` 后直接访问 `result.items` 时，编译器可能仍认为 `result` 为空。改用 `if (result && Array.isArray(result.items))`，在分支内访问数组。若超时后仍要读取本地配置，保留分支后的回退逻辑。
- **10605999，`null` 无法赋给 `NavPathStack | undefined`**。核对 SDK 返回类型和函数入参。若两种空值都表示没有父栈，在调用处用 `stack.getParent() ?? undefined` 适配。若必须有父栈，先判空并处理缺失路径。
- **10505001，成员与 `CustomComponent` 基类不兼容**。检查组件字段是否与 ArkUI 通用属性方法重名。例如将 `@State enabled: boolean` 改为 `@State centerEnabled: boolean`，同步更新所有读写、组件传参和字符串引用，保留修饰符调用 `.enabled(...)`。

修改后用原模块和构建变体复编，检查完整诊断和最终构建结果。

### 名称、类型和字段报错

- `Cannot find name`。从当前模块的真实导出核对名称、别名、相对路径、大小写和 SDK 版本。不要为消除错误创建空实现。
- `Type ... is not assignable`。核对调用者与被调用者的类型，尤其是从网络或路由进入的字符串 ID 与数值 ID。先校验再转换。
- `Property ... does not exist`。可选链只能处理访问对象为空，不能为类型添加未声明的字段。若字段确实是可选的，在具名类型中声明并为缺失值提供回退。

```typescript
interface Person {
    name: string
    age?: number
}

function displayAge(person?: Person): string {
    const age = person?.age
    return age === undefined ? '未填写' : String(age)
}
```

对于动态键值，按实际语义选择 Record 或 Map。不要用 any 或强制断言掩盖服务端字段变化。

### 枚举成员或类型报错

先核对报错位置是枚举声明、动态索引、声明合并还是成员的实际类型。优先使用单一声明和明确的常量值，避免以 `as const` 和 `keyof typeof` 拼装替代类型。参见[状态枚举示例](arkts-syntax.md#常用类型)。

### ❌ `ArkTS:Cannot use 'for...in'`

**原因**：ArkTS 禁止 `for...in`

**解决**：
```typescript
// ❌ 禁止
for (let key in obj) { }

// ✅ 将动态对象改为数组化键值结构，再用常规 for 循环
interface IKeyValue {
    key: string
    value: string
}

let items: IKeyValue[] = [
    { key: 'name', value: 'Tom' },
    { key: 'city', value: 'Shenzhen' }
]

for (let i = 0; i < items.length; i++) {
    let item = items[i]
    console.info(`${item.key}: ${item.value}`)
}
```

---

## 运行时错误

有 faultlog、应用无响应、崩溃或 Kit 接口报错时，先按[运行故障分诊](memory-and-faults.md#运行故障分诊)核对进程、时间窗和事件，再追到具体业务调用。

### 运行时对象为空

区分数据尚未到达、解析失败、组件已复用和对象已释放。对可缺失的展示字段使用 `user?.profile?.name ?? '未填写'`，对必须存在的身份、状态和资源应显式失败并保留重试或返回路径。

### JSON 解析失败或字段为空

区分空响应、非 JSON 错误页、传输尚未完成、语法错误和字段结构不匹配。先检查响应码和内容类型，流式请求完成协议解帧后再解析。捕获语法错误并在运行时校验必需字段与类型，不能只做类型断言。记录状态码、请求标识和脱敏错误，避免输出完整响应。

网络连接、HTTP 状态和数据格式按[网络请求问题](#网络请求问题)分别排查。

---

## UI 渲染问题

### 页面空白或内容溢出

先检查节点是否创建、条件分支、父容器约束、可见性、层级和实际可用区域。给所有组件设满屏宽高或裁剪溢出可能掩盖真正占用空间的节点。优先保留必要操作，动态文本分配剩余宽度，按产品设计换行或滚动。具体见[窗口和容器断点](device-capabilities.md#窗口尺寸与响应式布局)。

### 键盘盖住输入框或输入栏跳动

确认窗口现有的键盘避让模式、可滚动容器和已消费的安全距离。键盘弹起后测量焦点项与剩余视口是否相交，只滚动仍被遮挡的部分。`expandSafeArea` 用于扩展指定区域，不能用作自动上移输入框的开关。检查收起键盘、切换焦点、弹窗、横屏和多窗口场景，见[窗口避让](device-capabilities.md#沉浸式窗口与避让)。

---

## 网络请求问题

按[网络请求指南](network-http.md)核对 INTERNET 权限、目标地址、超时和客户端释放。先区分 DNS、连接、TLS、服务端返回和解析阶段。证书错误时核对主机名、证书链、设备时间和应用实际信任配置，不要关闭验证。

Network Kit 的 HTTP 状态字段是 `responseCode`。收到 401 时先核对认证域及本次账号，区分传输状态与自定义业务码。并发失效共用一次刷新，排除刷新请求自身。刷新完成后仅重放符合业务约定的操作。账号已切换时忽略旧响应，不能删除新账号的凭据或重复跳登录页。切网时再核对[恢复与重连](runtime-communication.md#切网与弱网恢复)。

---

## 状态管理问题

### 数据有变化但列表不刷新

定位谁写、哪个组件读取、读取的是对象引用还是字段。区分替换数组项、修改普通项的嵌套字段和可观察模型变化。浅复制整个数组仍保留旧项引用，不能保证所有子组件都会刷新。检查列表项稳定键、复用后参数同步和过期任务回写，见[刷新与复用](arkui-performance.md#arkui-首屏与刷新)。

V1 使用 `@Link` 要传入可绑定状态，使用 `@Provide` 和 `@Consume` 核对别名与祖先关系。V2 按已有传参和事件约定检查，不混套不同体系的装饰器。详见[状态管理](arkui-state-migration.md)。

---

## 权限管理

1. 区分设备能力、模块权限声明、用户授权、当前服务开关和应用资格。按当前构建变体核对实际使用该能力的模块、弹窗理由、使用场景和目标 API，不要把系统专有权限当成普通运行时申请项。
2. 对需要用户授权的能力，在用户发起操作时使用有效 UIAbilityContext，经 `abilityAccessCtrl.createAtManager()` 调用 `requestPermissionsFromUser`。按实际返回的权限和结果逐项核对，处理取消、拒绝及请求本身失败。不要只看数组第一项。
3. [定位](device-integration.md#定位与后台功耗)区分近似、精确和后台权限。仅需用户选图时优先[系统选择器](media-pipeline.md#图片加载与编辑)，不要为单次选择扩大媒体访问范围。通知授权按[推送与实况窗](system-services.md#推送与实况窗)处理。
4. 权限撤回后停止依赖该权限的在途操作。返回前台时重新读取授权状态，保留可用的手动路径，避免重复弹出请求。

---

## 性能问题

新版本性能下降、点击后迟迟没有反馈或滑动丢帧，先按[线上报告](performance.md#apms-线上性能分析)缩小范围，能复现时用[帧分析](performance.md#点击响应与首个变化帧)定位。若首次反馈及时但详情内容慢，再按瓶颈评估[智能预渲染](arkui-performance.md#列表详情预渲染)。

### 列表和页面加载慢

固定同一数据量，对照第一次进入和再次进入。查清最慢阶段再修改：

- 列表创建或布局慢，检查实际构建项、稳定 key 和单项成本。按设备和滚动速度实测缓存预算。
- 任务早已提交但迟迟没有开始，查[队列等待](performance.md#后台任务与-ffrt-排队分析)。查询慢则区分执行、遍历和绑定，见[本地数据时延](storage.md#本地查询与写入时延)。
- 首屏可交互前有非必要工作时，检查能否延后或合并。区分首次创建和每次显示，防止切回页面重复请求。AI 回答已有数据但气泡为空时查[缓冲与控制器就绪顺序](ai-retrieval.md#流式对话与-markdown-渲染)。

### 内存占用高或持续增长

- 单次进入、切换页签或新版升级后峰值偏高，按[内存预算](memory-and-faults.md#内存预算与版本回归)对照页面树、堆、文件映射和图形占用。
- 多轮进出后对象、缓冲或 FD 持续增加，按[泄漏分析](memory-and-faults.md#资源泄漏定位)回查强引用和释放路径。例如定时器按页面生命周期启动时，检查重复启动、退出时清理及已排队回调。一次快照只能提供候选。

---

## 调试技巧

### 1. 日志输出

```typescript
import { hilog } from '@kit.PerformanceAnalysisKit'

const TAG = 'MyApp'

hilog.info(0x0000, TAG, '普通信息')
hilog.debug(0x0000, TAG, '调试信息')
hilog.warn(0x0000, TAG, '警告信息')
hilog.error(0x0000, TAG, '错误信息')
```

### 2. 断点调试

- DevEco Studio 支持断点调试
- 在代码行号处点击添加断点
- Debug 模式运行

### 3. 性能分析

- DevEco Studio → Profiler
- 分析 CPU、内存、网络

### 4. 检查组件树

- DevEco Studio → View Hierarchy
- 查看组件层级和属性

### 5. 网络请求抓包

- DevEco Studio → Network Profiler
- 查看请求详情和响应

---

## 真机调试问题

### ❌ 设备连接不上

**排查步骤**：
1. USB 线是否支持数据传输（非仅充电线）
2. 手机是否开启开发者模式和 USB 调试
3. DevEco Studio 是否识别到设备
4. 执行 `hdc list targets` 检查设备列表

```bash
# hdc 是鸿蒙的设备调试工具（类似 adb）
hdc list targets              # 列出已连接设备
hdc install xxx.hap           # 安装应用
hdc shell                     # 进入设备 shell
hdc log -x                    # 查看日志
```

### 安装签名失败

先核对目标设备、产品、bundleName、证书、Profile 与已安装版本的签名关系。保留首次安装错误和实际产物路径。不要自动更换签名、卸载用户应用或改写本机配置来掩盖安装失败。

### 真机运行白屏

先确认原进程是否仍在。进程已退出时核对退出证据，仍存活时区分冷启动、跳转和清栈，按[存活白屏排查](memory-and-faults.md#存活白屏或启动空窗)检查剩余可见内容。
