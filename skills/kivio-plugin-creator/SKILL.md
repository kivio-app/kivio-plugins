---
name: kivio-plugin-creator
description: 在 kivio-app/kivio-plugins 源码仓库创建或更新 Kivio 原生插件，检查清单、依赖和能力范围，生成上架候选。
---

# 创建 Kivio 插件

1. 在仓库根目录读取 AGENTS.md、CONTRIBUTING.md 和 NOTICE.md。搜索 plugins/catalog.json，确认现有集成是否可以扩展。记录用户希望完成的具体任务和最小必要权限。
2. 新插件运行 `python3 scripts/create.py <id> --author "<真实作者>"`。没有作者信息时先询问。已有插件保留原有 ID、来源和作者，按兼容性提高版本。同步修改清单 version、目录 version 和 revision。
3. 按实际任务替换模板，清除示例摘要指令和图标。创建一个负责授权与只读验证的 setup Skill，每项业务功能独立成 Skill。只有需要调用工具时才接入 MCP。涉及 CLI 或 Hook 时写清真实命令、触发条件和失败恢复。密钥仅使用配置占位符。
4. 使用实际产品文档核对依赖、权限、平台和授权。维护图标与第三方来源声明。运行 `python3 -m unittest discover -s tests -v` 和 `python3 scripts/build.py`，检查生成的 dist/report.json。可获得上一版目录时再执行基线对比。
5. 使用已授权的测试设备完成导入、启用、业务任务与停用。清楚区分模拟验证、真实验证和无法测试的项目。交付改动清单、依赖和权限变化、版本、测试证据及 PR 草稿。仅在用户明确授权后投稿。
