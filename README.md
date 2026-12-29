# HarmonyOS NEXT Development Skill

这是一份面向 HarmonyOS 应用开发的 Skill。通过 [SKILL.md](SKILL.md) 处理 ArkTS、ArkUI、Android 迁移和 Native/NDK 任务，随附本地开发指南和性能诊断脚本。

## 安装与使用

将解压得到的 `harmonyos-arkts` 整个目录放在客户端的技能目录中。根目录只保留一份 `SKILL.md`，`references/` 存放主题资料，`scripts/` 存放工具，`agents/` 存放客户端配置。升级旧版时先备份旧目录，再用新目录替换，避免旧的嵌套入口残留。

在对话中指定 `$harmonyos-arkts`，说明目标模块、要完成的行为和验证条件。日常开发可使用本地资料。华为开发者知识 MCP 为可选配置，不影响离线使用。

## Native 静态审计

```bash
python3 scripts/audit_harmony_native.py /path/to/project
python3 scripts/audit_harmony_native.py /path/to/project --module drawing --strict
python3 scripts/audit_harmony_native.py /path/to/project --json
```

脚本只提供静态证据，不能替代项目构建、动态注册检查和目标设备验证。

## 如何选择性能场景

- “启动时导入很多包”先分析启动依赖。“模块已经加载，列表仍卡顿”从 ArkUI 刷新和复用查起。
- “点了很久没反馈”看首次变化帧。“已经反馈，详情很久才就绪”再查请求、解析和预渲染。
- “新版峰值高”用内存预算对比。“每次退出还涨”要对齐回收点查泄漏。分析工具读取已有日志，统一放在 scripts 目录。
- “图片显示晚”先确认是网络首字节慢、后台任务排队、解码太大还是旧结果错绑。先查慢的阶段再考虑更换方案。
- “推理本身很快”仍要量采集到展示的帧龄。对照输入积压、过期结果和渲染提交，不把单次推理耗时当作响应时间。

## 贡献与检查

欢迎提交 Issue 或 PR。运行 `python3 -B -m unittest discover -s tests` 检查单一入口、脚本及本地依赖。使用[验收用例](tests/scenarios.md)检查能否根据证据区分相似问题。

## 维护本地指南

先找对应的使用场景，把新经验合并到原有步骤。补齐适用条件、失败处理和可复现的验证方法，保留影响接口行为的版本信息。新增内容使用仓库内相对链接，避免嵌套技能入口。离线检查时确认读者无需打开外部文章即可完成排查。

## 许可证

本项目基于 [Apache License 2.0](LICENSE) 开源。

---

**维护者**: [@EarFrog](https://github.com/EarFrog)
如有问题，欢迎通过 GitHub Issues 交流
