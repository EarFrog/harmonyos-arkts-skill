# 系统入口、桌面输入与感知反馈

## PC 与桌面扩展

- **快捷栏**。在支持的 PC 或 2in1 终端用 `@kit.DeskTopExtensionKit` 的 `quickBarManager` 先查已有分类与任务。按业务标识匹配，分类存在后再添加或更新任务。改名或切换语言时保留任务与实际路由关系，不在每次前台恢复时重复创建。核对目标 Ability、窗口分组与任务参数，失效记录只删除本应用拥有的部分。
- **桌面状态栏图标**。与手机顶部系统栏避让区分开来。核对 `StatusBarViewExtensionAbility` 的声明、页面与会话绑定，准备深浅色图标。用 `statusBarManager.addToStatusBar` 建立应用图标，分别验证左键弹层和右键菜单。对已有图标增量更新，避免每个窗口重复添加。检查前台移除条件并解绑监听。无桌面能力时保留页内入口。
- **键鼠**。用 `inputDevice.getDeviceList` 取已连接设备，按需读取键盘类型。设备接入、移除与初值查询可能交错，按 ID 合并，设备离线后丢弃旧异步结果。按原回调解绑。全屏隐藏指针与按窗口设置 `pointer.setPointerStyle` 分开处理，样式取实际所属窗口 ID。取色器等自定义光标需校验图片和热点，离开工具、失焦或销毁后恢复可用指针。通用交互见[输入归一与焦点](device-capabilities.md)。
- **输入法沉浸**。普通应用在 TextInput 或 TextArea 使用 `keyboardAppearance` 表达需求。输入法扩展在 `editorAttributeChanged` 中保存最新编辑框要求，成功创建 Panel 后再 `setImmersiveMode`。处理跟随主题、指定深浅与退出沉浸，避免延迟面板覆盖新焦点。普通应用无需自行创建键盘 Panel。

## 场景服务与意图

| 需求 | 最小接入与判定 |
| --- | --- |
| 系统信息 | Stage 环境按 `atomicService` 的字段类型请求。稳定属性可用 `getSystemInfoSync`，窗口尺寸与安全区走异步 `getSystemInfo` 并在有效 UI 上下文核实。动态布局仍由实际窗口事件驱动 |
| 系统设置 | 用 `getSystemSetting` 读取需要的属性。区分字段缺失、无权限、不支持和显式关闭，不能将 undefined 解释为 false。检查当前版本 Wi-Fi 与蓝牙权限分支；查询不能改变设置 |
| 手机号验证 | `FunctionalButton` 选择 `GET_PHONE_NUMBER`，由控制器的 `onGetPhoneNumber` 接收本次授权码并交给已有服务端换取结果。区分拒绝、过期和网络失败，保留手动验证。与[华为账号一键登录](account-payment-ads.md)的凭据不能混用 |
| 习惯推荐 | 先对齐 `insight_intent.json` 的预置意图、版本、实体和真实执行入口，按有效动作限量 `insightIntent.shareIntent`。分别验证 UIAbility 与 Form 收到的参数。内容删除或用户退出时，按 identifier、entityId 清理对应意图和实体，避免删除范围过宽 |
| 天气卡片 | 已有用户选择的地点时无需再次定位。按设备和上下文选 `weatherService.getWeather` 或 `getWeatherWithContext`，位置与查询范围相同的请求合并。仅需当前天气时设 `limitedDatasets: [weatherService.Dataset.CURRENT]`，省略或传空数组会返回全部支持的数据。地点变化时丢弃旧结果，用目标时区展示更新时间。网络异常保留带时间标识的缓存和手动重试 |
| 硬件一致性检测 | 只在符合资格的设备回收业务核实 `DETECT_DEVICE` 受限权限与实际签名授权，按 `deviceDetection.getDeviceComponentVerificationDetails` 结果逐项展示。不可用、网络失败或缺项标为未完成，不替代普通硬件能力检测 |

## 低功耗感知与触觉

- **操作手与握持手**。动作识别的 `operatingHandChanged` 与 `holdingHandChanged` 表达不同。按目标版本与权限分开订阅。未识别时保留稳定布局，变更需在状态稳定后生效，手指按下至抬起期间不要移动正在操作的按钮。优先尊重用户自选左右手，页面退出时取消订阅。
- **传感器**。先查设备支持与该类数据的权限，单次读取优先 `sensor.once`，持续采样用 `on` 与配对 `off`。数字型 interval 在 SDK 26 的 sensor.Options 中按纳秒计，20 ms 对应 20 000 000 ns。用实际时间戳差核对上报频率，不能把申请值当实测。回调只采集必要数据，按时间窗或显示帧聚合 UI 更新。校验姿态改变后的轴向、重复进入后的回调数量及不可见期间的采样率。
- **振动**。核对 `VIBRATE` 权限与 `vibrator.isSupportEffect`，支持时再调用 `startVibration`。优先在吸附、越过刻度或确认动作时反馈一次，避免每个移动事件触发。停止时处理 `stopVibration`、事件解绑及文件描述符回收。无马达或用户关闭触觉时保留视觉与可访问反馈。
