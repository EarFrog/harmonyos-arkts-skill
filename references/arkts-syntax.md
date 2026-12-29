# ArkTS 语法速查

## 目录

1. [装饰器](#装饰器)
2. [类型系统](#类型系统)
3. [UI 描述](#ui-描述)
4. [生命周期](#生命周期)
5. [状态管理最佳实践](#状态管理最佳实践)
6. [常用工具函数](#常用工具函数)
7. [Promise 使用规范](#promise-使用规范)
8. [@Watch 监听状态变化](#watch-监听状态变化)
9. [@Builder 详细用法](#builder-详细用法)
10. [@Extend 详细用法](#extend-详细用法)
11. [@Styles 详细用法](#styles-详细用法)
12. [自定义组件事件回调](#自定义组件事件回调)
13. [编程规范](#编程规范)

---

## 装饰器

### @Component

标记自定义组件，必须配合 `struct` 使用。

```typescript
@Component
struct MyComponent {
  build() {
    // UI 描述
  }
}
```

### @Entry

标记页面入口组件。Navigation 的目标页通常由 NavDestination 承载，无需为每个子页新增入口。

```typescript
@Entry
@Component
struct Index {
  build() { }
}
```

### @State

组件内部状态，改变时触发 UI 刷新。

```typescript
@Component
struct Counter {
  @State count: number = 0

  build() {
    Button(`Count: ${this.count}`)
      .onClick(() => this.count++)
  }
}
```

**限制**：不支持 Object、Array 的深层监听；复杂对象用 `@Observed` + `@ObjectLink`。

### @Prop

父 → 子单向数据同步，值拷贝。

```typescript
// 父组件
@Entry @Component
struct Parent {
  @State title: string = 'Hello'

  build() {
    Child({ title: this.title })
  }
}

// 子组件
@Component
struct Child {
  @Prop title: string  // 单向同步

  build() {
    Text(this.title)
  }
}
```

### @Prop 性能问题

V1 的 `@Prop` 保持父子单向同步，对复杂对象的复制可能增加更新成本。先确认是否需要本地编辑隔离，再考虑只传展示所需字段。需要修改同一受观察对象时再检查 `@ObjectLink` 的来源与生命周期。不能为了省拷贝把单向输入改成可回写的 `@Link`。

### @Link

V1 父子双向同步。以下示例用 `$` 传递父组件的状态引用。

```typescript
// 父组件
@Entry @Component
struct Parent {
  @State count: number = 0

  build() {
    Child({ count: $count })  // $ 传递引用
  }
}

// 子组件
@Component
struct Child {
  @Link count: number  // 双向同步

  build() {
    Button(`+1`).onClick(() => this.count++)
  }
}
```

### @Provide / @Consume

跨层级双向同步，替代层层传递 `@Link`。

```typescript
@Entry @Component
struct GrandParent {
  @Provide theme: string = 'dark'

  build() {
    Parent()
  }
}

@Component
struct Parent {
  build() {
    Child()  // 无需传递 theme
  }
}

@Component
struct Child {
  @Consume theme: string  // 自动匹配 @Provide

  build() {
    Text(this.theme)
  }
}
```

### @Watch

监听状态变化，执行回调。

```typescript
@State @Watch('onCountChange') count: number = 0

onCountChange() {
  console.info(`count changed to ${this.count}`)
}
```

### @Observed / @ObjectLink

深层响应式对象（Class 实例）。

```typescript
@Observed
class TodoItem {
  title: string = ''
  done: boolean = false
}

@Component
struct TodoItemComponent {
  @ObjectLink item: TodoItem  // 深层监听

  build() {
    Row() {
      Text(this.item.title)
      Checkbox().select(this.item.done)
        .onChange((checked) => { this.item.done = checked })
    }
  }
}
```

### @Builder

轻量 UI 复用函数，内部可引用组件状态。详见 [@Builder 详细用法](#builder-详细用法)。

```typescript
@Component
struct MyComponent {
  @State label: string = 'Click'

  // 组件内 Builder
  @Builder
  buildHeader(title: string) {
    Text(title).fontSize(20).fontWeight(FontWeight.Bold)
  }

  build() {
    Column() {
      this.buildHeader(this.label)
    }
  }
}
```

### @BuilderParam

允许父组件传入自定义 Builder。

```typescript
@Component
struct Container {
  @BuilderParam content: () => void

  build() {
    Column() {
      this.content()
    }
  }
}

// 使用
Container() {
  Text('Custom content')
}
```

### @Extend

扩展原生组件样式，只支持全局定义。详见 [@Extend 详细用法](#extend-详细用法)。

```typescript
@Extend(Text)
function priceText() {
  .fontSize(18)
  .fontColor('#FF0000')
  .fontWeight(FontWeight.Bold)
}

// 使用
Text('¥99.9').priceText()
```

### @Styles

抽取通用样式，支持全局和组件内。详见 [@Styles 详细用法](#styles-详细用法)。

```typescript
// 组件内
@Component
struct MyComponent {
  @Styles
  cardStyle() {
    .backgroundColor('#FFFFFF')
    .borderRadius(12)
    .padding(16)
    .shadow({ radius: 4, color: '#00000020' })
  }

  build() {
    Column() { }
      .cardStyle()
  }
}

// 全局（组件外）
@Styles
function globalCard() {
  .backgroundColor('#FFFFFF')
  .borderRadius(8)
  .padding(12)
}
```

---

## 类型系统

### 从 TypeScript 迁入

先核实项目语言版本和编译器诊断。固定业务结构使用具名接口或类，动态键选有明确值类型的 Record 或 Map。避免 any、原型修改、运行时扩展对象和依赖 TypeScript 类型运算的写法。类型断言不做运行时校验。枚举可用于有限状态，跨端协议需显式固定传输值。

### 常用类型

```typescript
// 基础
let num: number = 0
let str: string = ''
let flag: boolean = false

// 与传输值一致的状态
enum Status {
    Loading = 'loading',
    Success = 'success',
    Error = 'error'
}

// 接口
interface IUserData {
  id: number
  name: string
  avatar?: string  // 可选
}

// 数组
let list: IUserData[] = []

// Record
let cache: Record<string, string> = {}

// 已经完成运行时校验后的业务接口
type FetchData = (id: number) => Promise<IUserData>

// 回调类型
type OnChange = (value: string) => void
```

### 对象字面量类型限制

ArkTS 不允许对象字面量作为类型声明。需要描述对象结构时，必须显式声明 `interface` 或 `class`。

```typescript
// ❌ 禁止：对象字面量作为类型声明
let badUser: { id: number; name: string } = { id: 1, name: 'Tom' }

function updateUserBad(user: { id: number; name: string }): void {
  // ...
}

// ✅ 推荐：使用 interface
interface IUser {
  id: number
  name: string
}

let user: IUser = { id: 1, name: 'Tom' }

function updateUser(user: IUser): void {
  // ...
}
```

### SDK options 对象必须显式类型化

ArkTSCheck 对 SDK API 的对象字面量也很严格。遇到 `Object literal must correspond to some explicitly declared class or interface (arkts-no-untyped-obj-literals)` 时，不要把 options/record 直接内联传给 SDK 方法；先用 SDK 暴露的 interface 显式声明变量，再传参。

```typescript
import image from '@ohos.multimedia.image'
import photoAccessHelper from '@ohos.file.photoAccessHelper'
import { systemShare } from '@kit.ShareKit'

// ❌ 容易触发 arkts-no-untyped-obj-literals
await packer.packToData(pixelMap, {
  format: 'image/jpeg',
  quality: 100
})

await photoHelper.createAsset(photoAccessHelper.PhotoType.IMAGE, 'jpg', {
  title: imageTitle
})

const data = new systemShare.SharedData({
  utd: utdTypeId,
  uri: fileUri,
  title: '分享我的作品'
})

// ✅ 推荐：先声明为 SDK interface 类型
const packingOption: image.PackingOption = {
  format: 'image/jpeg',
  quality: 100
}
await packer.packToData(pixelMap, packingOption)

const createOptions: photoAccessHelper.CreateOptions = {
  title: imageTitle
}
await photoHelper.createAsset(photoAccessHelper.PhotoType.IMAGE, 'jpg', createOptions)

const shareRecord: systemShare.SharedRecord = {
  utd: utdTypeId,
  uri: fileUri,
  title: '分享我的作品'
}
const shareData = new systemShare.SharedData(shareRecord)

const shareOptions: systemShare.ShareControllerOptions = {
  selectionMode: systemShare.SelectionMode.SINGLE,
  previewMode: systemShare.SharePreviewMode.DETAIL
}
await controller.show(context, shareOptions)
```

常见需要显式类型化的对象：

- `image.PackingOption`：`ImagePacker.packToData()` / `packToFile()`。
- `photoAccessHelper.CreateOptions`：`photoAccessHelper.createAsset()`。
- `systemShare.SharedRecord`：`new systemShare.SharedData(record)`。
- `systemShare.ShareControllerOptions`：`ShareController.show(context, options)`。

---

## UI 描述

### 条件渲染

```typescript
build() {
  Column() {
    if (this.isLoading) {
      LoadingProgress()
    } else if (this.dataList.length > 0) {
      List() { /* ... */ }
    } else {
      Text('暂无数据')
    }
  }
}
```

### 循环渲染

```typescript
@State items: string[] = ['A', 'B', 'C']

build() {
  List() {
    ForEach(this.items, (item: string, index?: number) => {
      ListItem() {
        Text(`${index}: ${item}`)
      }
    }, (item: string) => item)  // keyGenerator
  }
}
```

### 转场动画

组件插入或移除时，在当前 UIContext 的动画闭包内修改一次控制显隐的状态。若在闭包前已把变量设为目标值，闭包内可能没有可动画的变化。见[组件转场示例](ui-layout.md#组件转场-transition)。页面路由转场见[导航转场](navigation-router.md#导航转场与中断)。

---

## 生命周期

### 组件生命周期

| 方法 | 说明 |
|------|------|
| `aboutToAppear()` | 组件即将出现，可做初始化 |
| `aboutToDisappear()` | 组件即将销毁，清理资源 |
| `onPageShow()` | 页面显示时（仅 `@Entry`） |
| `onPageHide()` | 页面隐藏时（仅 `@Entry`） |
| `onBackPress()` | 返回键按下（仅 `@Entry`） |

### 区分隐藏、销毁与复用

- Router 页面压入详情时，原页面可以隐藏并保留实例。返回时先核对 `onPageShow`，不能假定再次运行 `aboutToAppear`。要暂停的播放、订阅和逐帧任务按可见性处理，避免每次显示重复注册。
- Navigation 目标页按实际的 NavDestination 显隐、栈与转场回调判断。页签切换不一定触发所在入口页的 `onPageHide`。取消转场时检查当前真正可见的目标。
- 组件真正移除时清理所持资源并使异步回调失效。复用时还要重绑业务 ID 和本地字段。确认返回由系统还是业务接管，只有业务确实处理返回时才消费该事件。
- 验证首次进入、压栈、返回、后台恢复及快速进出，按实例统计订阅、取消与请求次数。需要实测恢复进程时见[任务恢复](navigation-router.md#任务恢复与跨设备接续)。

---

## 状态管理最佳实践

下面是 V1 的选择示例。V2 与混用边界见[状态迁移](arkui-state-migration.md)。

### 选择决策树

```
需要跨组件共享？
├── 是 → 跨多少层？
│   ├── 1 层（父子）→ @Link（双向）或 @Prop（单向）
│   └── 多层（祖孙）→ @Provide + @Consume
└── 否 → 仅组件内 → @State
```

### 复杂对象

```
对象需要深层响应？
├── 是 → @Observed class + @ObjectLink
└── 否 → @State + 整体替换
```

### 全局状态

V1 在多个组件共享少量应用状态时使用 AppStorage，当前页面或窗口独有的值可使用传入该树的 LocalStorage。先建立键并确保初始化类型与所有消费者一致。同一字段只选择一种同步方式。

| 来源 | 来源变化传给组件 | 需要组件写回 |
| --- | --- | --- |
| AppStorage | `@StorageProp` | `@StorageLink` |
| LocalStorage | `@LocalStorageProp` | `@LocalStorageLink` |

单向输入允许局部变化，但不会同步写回来源。应用级存储不能替代安全的凭据存储或跨进程持久化。切换记录、窗口或账号时检查键的作用域和清理时机。

---

## 常用工具函数

```typescript
import { intl } from '@kit.LocalizationKit'
import { systemDateTime } from '@kit.BasicServicesKit'

const timestamp = systemDateTime.getTime() // Unix 时间戳，可能受校时影响
const formatter = new intl.DateTimeFormat('zh-CN')
const label = formatter.format(new Date(timestamp))

// 同一次启动内测量运行耗时，不含深睡。需包含深睡时两处都换成 STARTUP。
const start = systemDateTime.getUptime(systemDateTime.TimeType.ACTIVE)
// 在这里执行被测操作
const elapsedMs = systemDateTime.getUptime(systemDateTime.TimeType.ACTIVE) - start

```

---

## Promise 使用规范

### 在实际处理边界接住失败

| 目的 | 处理方式 |
| --- | --- |
| 多个顺序操作属于同一业务事务 | 在同一个 try 中 await，失败后回滚或向上层明确传递。finally 释放资源 |
| 本地保存成功，云端同步可延迟 | 区分本地失败与待同步状态，只对待同步的版本重试 |
| 并发加载 | Promise.all 的一个 rejection 不会取消其他任务。需要部分成功时分别收集结果和错误，取消后丢弃过期响应 |
| 回调启动异步操作 | 调用方能等待就返回 Promise，否则在事件边界处理 catch。同步 try 保护不了未 await 的异步失败 |

### 防止旧请求结束时关闭新页面的加载状态

下例只处理页面显示状态，不取消底层网络。切换账号、复用组件、退出页面以及清空搜索时调用 invalidate，其他请求按业务需要决定是否允许并发。

```typescript
class LoadSession {
    private generation: number = 0
    loading: boolean = false
    value: string = ''
    failed: boolean = false

    invalidate(): void {
        this.generation++
        this.loading = false
        this.value = ''
        this.failed = false
    }

    async load(fetch: () => Promise<string>): Promise<void> {
        const id = ++this.generation
        this.loading = true
        this.failed = false
        try {
            const next = await fetch()
            if (id === this.generation) {
                this.value = next
            }
        } catch (error) {
            if (id === this.generation) {
                this.failed = true
            }
        } finally {
            if (id === this.generation) {
                this.loading = false
            }
        }
    }
}
```

上例为普通类。接入页面时按[已有状态模型](arkui-state-migration.md)观察字段。如页面展示旧数据会造成误解，切换记录时应先清空。验证 A 先发、B 后发、B 先返回，以及 A 随后失败的路径。不可逆的业务写入还需单独处理幂等。

---

## @Watch 监听状态变化

V1 的 `@Watch` 写在状态字段上，参数为组件方法名。回调若声明一个字符串参数，它接收变化的属性名。通过 `this` 读取当前值。首次初始化时若需要处理初始值，显式选择初始化时机。

```typescript
@Component
struct SearchPage {
    @State @Watch('onKeywordChange') keyword: string = ''
    @State canSearch: boolean = false

    onKeywordChange(): void {
        this.canSearch = this.keyword.trim().length > 0
    }

    build() {
        Column() {
            TextInput({ text: this.keyword })
                .onChange((value: string) => { this.keyword = value })
            Button('搜索').enabled(this.canSearch)
        }
    }
}
```

示例演示监听写法。只需要控制按钮可用性时，可直接用 `this.keyword.trim().length > 0` 派生，省去冗余状态。监听 `@Prop` 时相同，例如 `@Prop @Watch('onCountChange') count: number = 0`，在回调内读取 `this.count`。避免回写被监听字段引起循环。涉及异步搜索时，结合[请求代次](#防止旧请求结束时关闭新页面的加载状态)避免旧结果覆盖新输入。

---

## @Builder 详细用法

### 无参与有参 Builder

```typescript
// @Builder 轻量复用 UI 片段
@Component
struct MyComponent {
  @State count: number = 0

  // 无参 Builder
  @Builder
  titleBar() {
    Row() {
      Text('标题').fontSize(18).fontWeight(FontWeight.Bold)
    }
    .width('100%')
    .padding(16)
  }

  // 有参 Builder
  @Builder
  itemCard(title: string, value: string) {
    Row() {
      Text(title).fontSize(14).fontColor('#666666')
      Blank()
      Text(value).fontSize(14).fontWeight(FontWeight.Medium)
    }
    .width('100%')
    .padding(16)
    .backgroundColor('#FFFFFF')
    .borderRadius(8)
  }

  build() {
    Column({ space: 12 }) {
      this.titleBar()
      this.itemCard('姓名', '张三')
      this.itemCard('年龄', '25')
    }
  }
}
```

---

## @Extend 详细用法

### 扩展原生组件样式

```typescript
// @Extend 扩展原生组件样式（只支持全局定义）
@Extend(Text)
function highlightText() {
  .fontSize(16)
  .fontColor('#FF0000')
  .fontWeight(FontWeight.Bold)
}

// 带参数的 @Extend
@Extend(Text)
function styledText(size: number, color: string) {
  .fontSize(size)
  .fontColor(color)
}

// 使用
Text('重要').highlightText()
Text('普通').styledText(14, '#333333')
```

---

## @Styles 详细用法

### 组件内与全局样式

```typescript
// @Styles 提取通用样式（组件内或全局）
// 组件内
@Component
struct MyComponent {
  @Styles
  cardStyle() {
    .width('100%')
    .padding(16)
    .backgroundColor('#FFFFFF')
    .borderRadius(12)
  }

  build() {
    Column() {
      Text('卡片1').cardStyle()
      Text('卡片2').cardStyle()
    }
  }
}

// 全局（不支持参数）
@Styles
function globalCardStyle() {
  .width('100%')
  .padding(16)
  .backgroundColor('#FFFFFF')
  .borderRadius(12)
}
```

---

## 自定义组件事件回调

### 子组件向父组件传递事件

```typescript
// 子组件向父组件传递事件
@Component
struct Child {
  @State inputValue: string = ''
  // 回调函数属性
  onSearch?: (keyword: string) => void
  onClose?: () => void

  build() {
    Row() {
      TextInput({ text: this.inputValue })
        .onChange((value: string) => { this.inputValue = value })
      Button('搜索').onClick(() => {
        this.onSearch?.(this.inputValue)
      })
      Button('关闭').onClick(() => {
        this.onClose?.()
      })
    }
  }
}

// 父组件使用
@Entry
@Component
struct Parent {
  @State searchResult: string = ''

  build() {
    Column() {
      Child({
        onSearch: (keyword: string) => {
          this.searchResult = `搜索: ${keyword}`
        },
        onClose: () => {
          console.info('关闭搜索')
        }
      })
      Text(this.searchResult)
    }
  }
}
```

---

## 编程规范

### 本地声明定位与迁移

1. 从实际构建使用的 SDK 开始定位。按 import 的导出名、别名和调用成员查 `ets/kits` 聚合声明，再查 `ets/api` 的具体方法、类型和重载。ArkUI 组件及通用属性还要查 `ets/component`。平台扩展能力同时核对 HMS 声明。纯语言语法、SDK 接口和项目三方库分别查编译器诊断、匹配版本声明和锁定依赖。
2. 记录签名、返回类型、起始版本、系统能力、权限、线程约束和废弃替代。例：同名 API 可能仅废弃旧回调重载。确认目标端版本、参数与错误语义后才改调用方。未找到精确声明时扩大到导出所在命名空间、继承接口和相邻重载，仍无依据则标记未知。
3. 迁移 TypeScript 代码先从首个编译错误回溯类型来源。用具名接口表达固定结构，动态键按实际需求选 Record 或 Map，处理缺失值。解析外部 JSON 后逐字段校验。使用箭头回调和显式字段初始化，避免把动态增删属性、复杂类型运算或不受支持的解构照搬到目标 ArkTS 版本。
4. 桥接类型缺失时核对[门面与实际导出](native-arkts-interop.md)。不要用宽泛断言或修改 SDK 来绕开诊断。按[构建和回归流程](engineering-verification.md)验证实际模块和调用方。

### 按问题读专项指南

| 线索 | 判断与下一步 |
| --- | --- |
| 状态修改后没更新、父子双写、组件复用显示旧值 | 避免在 build 或派生读操作中改状态。先找到写入者和依赖的字段，再按[状态所有权与 V1/V2 迁移](arkui-state-migration.md)确定同步方式。StateStore、Reducer 只在项目采用时沿用 |
| 多次构建、列表卡顿、动画期间反复布局 | 按[ArkUI 性能分析](arkui-performance.md#arkui-首屏与刷新)验证绑定与工作量。稳定结构可复用，记录 ID、输入状态和迟到请求要重新关联 |
| 文本、弹窗和手势冲突 | 按[布局和交互](ui-layout.md)核对真实容器约束。文本折叠考虑可用宽度与字体缩放。弹窗明确外部点击、返回、焦点与软键盘行为，避免多层手势重复提交 |
| 跳转、共享元素、交互式返回 | 区分[路由与栈](navigation-router.md)和[转场协调](navigation-router.md#导航转场与中断)，取消时还原选中态和可见性 |
| 图标、换肤、窗口样式 | 复用项目已有资源。按[设计还原与主题](arkui-experience.md)核对字体、图片、系统栏和 Web 内容。临时调整亮度或常亮时绑定所属窗口，离页、异常与后台恢复原策略 |
