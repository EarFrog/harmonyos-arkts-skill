# 项目结构规范

## 目录

1. [标准项目结构](#标准项目结构)
2. [模块划分](#模块划分)
3. [命名规范](#命名规范)
4. [资源管理](#资源管理)
5. [最佳实践](#最佳实践)

---

## 标准项目结构

```
MyApp/
├── AppScope/
│   ├── app.json5                    # 应用全局配置
│   └── resources/
│       └── base/
│           ├── element/
│           │   ├── color.json       # 全局颜色
│           │   └── string.json      # 全局字符串
│           └── media/
│               └── app_icon.png     # 应用图标
│
├── entry/                           # 主模块（入口模块）
│   ├── src/
│   │   └── main/
│   │       ├── ets/                 # ArkTS 源码
│   │       │   ├── entryability/
│   │       │   │   └── EntryAbility.ets
│   │       │   ├── pages/           # 页面
│   │       │   │   ├── Index.ets
│   │       │   │   ├── Home.ets
│   │       │   │   └── Profile.ets
│   │       │   ├── components/      # 通用组件
│   │       │   │   ├── common/
│   │       │   │   │   ├── Header.ets
│   │       │   │   │   └── Loading.ets
│   │       │   │   └── business/    # 业务组件
│   │       │   │       ├── UserCard.ets
│   │       │   │       └── NewsItem.ets
│   │       │   ├── viewmodels/      # 视图模型
│   │       │   │   ├── HomeViewModel.ets
│   │       │   │   └── ProfileViewModel.ets
│   │       │   ├── models/          # 数据模型
│   │       │   │   ├── IUser.ets
│   │       │   │   └── INews.ets
│   │       │   ├── services/        # 服务层
│   │       │   │   ├── api/
│   │       │   │   │   ├── Api.ets
│   │       │   │   │   ├── UserApi.ets
│   │       │   │   │   └── NewsApi.ets
│   │       │   │   └── storage/
│   │       │   │       ├── PreferencesUtil.ets
│   │       │   │       └── DbUtil.ets
│   │       │   ├── utils/           # 工具类
│   │       │   │   ├── HttpUtil.ets
│   │       │   │   ├── DateUtil.ets
│   │       │   │   └── LogUtil.ets
│   │       │   ├── constants/       # 常量
│   │       │   │   ├── AppConstants.ets
│   │       │   │   └── ApiConstants.ets
│   │       │   └── common/          # 公共定义
│   │       │       ├── enums.ets
│   │       │       └── types.ets
│   │       ├── resources/           # 模块资源
│   │       │   └── base/
│   │       │       ├── element/
│   │       │       │   ├── color.json
│   │       │       │   ├── string.json
│   │       │       │   └── float.json
│   │       │       ├── media/
│   │       │       │   └── images/
│   │       │       └── profile/
│   │       │           └── main_pages.json
│   │       └── module.json5         # 模块配置
│   ├── build-profile.json5
│   ├── hvigorfile.ts
│   └── oh-package.json5
│
├── feature_user/                    # Feature 模块（用户模块）
│   └── src/main/ets/
│       ├── pages/
│       │   ├── Login.ets
│       │   └── Register.ets
│       ├── components/
│       └── viewmodels/
│
├── feature_news/                    # Feature 模块（新闻模块）
│   └── ...
│
├── common/                          # 公共共享模块
│   └── src/main/ets/
│       ├── components/              # 共享组件
│       ├── utils/                   # 共享工具
│       └── constants/               # 共享常量
│
├── build-profile.json5              # 构建配置
├── hvigorfile.ts                    # 构建脚本
├── oh-package.json5                 # 依赖配置
└── oh_modules/                      # 依赖包
```

---

## 模块划分

### 模块类型

| 类型 | 说明 | 示例 |
|------|------|------|
| `entry` | 入口模块，应用启动页 | 主页、Tab 导航 |
| `feature_*` | 功能模块，按业务划分 | `feature_user`、`feature_news` |
| `common` | 公共共享模块 | 通用组件、工具类 |

### 模块依赖关系

```
entry → feature_user → common
      → feature_news → common
      → feature_cart → common
```

示例中的 feature 按业务依赖 common。检查实际入口、共享包和构建变体，避免让公共层反向导入业务实现。出现循环时先定位具体文件的双向引用，必要时将公共契约下沉或由调用方注入。

### HAR 共享包

核对 oh-package.json5 中的 name、main 和实际导出。跨包使用已公开的入口或子路径，包内优先引用具体模块，不依赖三方包私有目录。聚合导出可能把无关初始化带到首屏。按[启动依赖与副作用](performance.md#冷启动与模块加载)核对报告，再决定是否拆分入口。

## 命名规范

### 通用命名原则

- 标识符应清晰表达意图，避免单字母、非标准缩写、中文拼音和容易产生歧义的命名。
- 使用正确英文单词并符合英文语法，缩写只使用团队或业界通用缩写。
- 类名通常使用名词或名词短语，避免动词，避免 `Data`、`Info` 等语义模糊的后缀。
- 变量名通常使用名词或名词短语；函数/方法名通常使用动词或动词短语。

### 文件命名

| 类型 | 命名规则 | 示例 |
|------|---------|------|
| 页面 | PascalCase.ets | `Index.ets`、`UserProfile.ets` |
| 组件 | PascalCase.ets | `UserCard.ets`、`LoadingSpinner.ets` |
| 工具类 | PascalCase + Util.ets | `HttpUtil.ets`、`DateUtil.ets` |
| 接口/模型（项目约定） | I + PascalCase.ets | `IUser.ets`、`INews.ets` |
| 常量 | PascalCase + Constants.ets | `AppConstants.ets` |
| 服务 | PascalCase + Service.ets | `UserService.ets` |

### 代码命名

```typescript
// 类名/组件名/命名空间名：UpperCamelCase
@Component
struct UserCard { }

class UserProfile { }

namespace Base64Utils { }

// 如使用 enum，枚举名：UpperCamelCase，枚举值：UPPER_SNAKE_CASE
enum UserType {
    TEACHER = 0,
    STUDENT = 1
}

// 变量/函数/方法/参数：lowerCamelCase
let userName: string = ''
function fetchUserData(userId: string) { }

// 常量/枚举值：UPPER_SNAKE_CASE
const MAX_RETRY_COUNT = 3
const API_BASE_URL = 'https://api.example.com'

// 布尔变量/方法：is/has/can/should 等前缀，避免否定命名
let isFound: boolean = true
let hasNextPage: boolean = false
function canRetry(): boolean {
    return true
}

// 接口：I 前缀（项目约定）
interface IUserData {
    id: number
    name: string
}

// 枚举替代：常量类
class UserStatus {
    static readonly ACTIVE: string = 'active'
    static readonly INACTIVE: string = 'inactive'
}

// 私有成员：_ 前缀（项目可选约定）
private _cache: Map<string, string> = new Map()
```

### 函数和布尔命名

- 函数/方法名优先使用动词或动词短语，如 `loadUser()`、`putUser()`、`findUser()`。
- 返回布尔值的函数/方法使用 `is`、`has`、`can`、`should` 等前缀，如 `isEmpty()`、`hasNext()`。
- 避免否定布尔命名，使用 `isFound` 替代 `isNotFound`，使用 `isError` 替代 `isNoError`。

---

## 资源管理

### 资源目录结构

```
resources/
└── base/
    ├── element/
    │   ├── color.json          # 颜色
    │   ├── string.json         # 字符串
    │   ├── float.json          # 尺寸
    │   ├── integer.json        # 整数
    │   └── boolean.json        # 布尔
    ├── media/
    │   ├── icon.png
    │   ├── logo.png
    │   └── images/
    │       ├── banner.png
    │       └── avatar.png
    ├── profile/
    │   └── main_pages.json     # 页面路由配置
    └── rawfile/                # 原始文件
        └── config.json
```

### 资源定义

```json
// element/color.json
{
    "color": [
        { "name": "primary", "value": "#007DFF" },
        { "name": "secondary", "value": "#666666" },
        { "name": "error", "value": "#FF0000" },
        { "name": "background", "value": "#F5F5F5" },
        { "name": "card_bg", "value": "#FFFFFF" }
    ]
}

// element/string.json
{
    "string": [
        { "name": "app_name", "value": "我的应用" },
        { "name": "login", "value": "登录" },
        { "name": "logout", "value": "退出登录" }
    ]
}

// element/float.json
{
    "float": [
        { "name": "font_size_small", "value": "12vp" },
        { "name": "font_size_normal", "value": "14vp" },
        { "name": "font_size_large", "value": "18vp" },
        { "name": "padding_normal", "value": "16vp" },
        { "name": "border_radius", "value": "8vp" }
    ]
}
```

### 资源引用

```typescript
// 引用颜色
.fontColor($r('app.color.primary'))
.backgroundColor($r('app.color.card_bg'))

// 引用字符串
.text($r('app.string.login'))

// 引用尺寸
.fontSize($r('app.float.font_size_normal'))
.padding($r('app.float.padding_normal'))

// 引用图片
Image($r('app.media.icon')).width(24).height(24)

// 引用 rawfile
Image($rawfile('images/banner.png'))

// 国际化：自动根据系统语言切换
// resources/en/element/string.json
// resources/zh/element/string.json
```

---

## 最佳实践

### 目录和导入

优先沿用项目分层，按职责和真实依赖拆分文件。同一能力保留一个公开契约。调整模块边界时同时核对 import、再导出、模块注册、产品配置和所有消费方。

### 页面路由配置

```json
// main_pages.json
{
    "src": [
        "pages/Index",
        "pages/Home",
        "pages/Profile",
        "pages/Settings",
        "pages/Login"
    ]
}
```

### 模块化建议

- 小型项目：单 `entry` 模块即可
- 中型项目：`entry` + `common`
- 大型项目：`entry` + 多个 `feature_*` + `common`

### 注释规范

```typescript
/**
 * 用户卡片组件
 * @param user - 用户数据
 * @param onAvatarClick - 头像点击回调
 */
@Component
export struct UserCard {
  @Prop user: IUser
  onAvatarClick?: () => void

  build() {
    // ...
  }
}
```
