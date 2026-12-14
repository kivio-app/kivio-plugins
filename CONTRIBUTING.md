# 贡献插件

欢迎修复已有插件或提交新的集成。先在 [市场目录](plugins/catalog.json) 中搜索同类功能。同一服务的新任务优先作为已有插件的一个 Skill。

## 本地开发

1. 从 [README 示例](README.md#创建插件) 开始。ID 由小写英文、数字和单连字符组成，最长 64 字符。新社区插件保持 `channel: community`，在清单中填写真实作者和许可证。
2. 编辑 `plugins/bundled/<id>/.kivio-plugin/plugin.json`。使用 [Kivio v1 清单](docs/schemas/kivio-plugin.v1.schema.json)，`name` 对应 ID。声明路径以 `./` 开始，必须位于包内，禁止链接。支持 Skills、Commands、Agents、Hooks 和 MCP，详见 [宿主协议](https://github.com/kivio-app/kivio/blob/main/docs/agents/kivio-plugin-format.md)。
3. 保留 `skills/setup/SKILL.md`，写清依赖、授权、只读检查和错误恢复。每个日常任务用独立 Skill。声明会触发的程序、外发数据和写入范围。用户密钥留在设备端，禁止在对话中收集、重新打印或提交。不要读取其他应用的凭据。
4. 在 `plugins/catalog.json` 更新名称、介绍、分类、示例提示语和最低宿主版本。原生插件的 `version`、`revision` 与清单 `version` 三处一致，使用稳定的 X.Y.Z。已有插件每次改动都要升版本，包括图标与依赖变更。`minHostVersion` 指实际可用的最低宿主版本；`schemaVersion` 标识清单格式。
5. 提交有权分发的 PNG 或 SVG 到 `plugins/icons/<id>.*`，在 NOTICE 记录出处和许可。第三方源码保留原始许可、作者和上游提交。不要加入编译产物、用户配置、密钥、测试账号或 node_modules。
6. 在开发版导入你的插件目录。验证 setup、日常操作、无授权时的错误、停用与卸载。声明支持的平台和实测范围。对外部写入使用测试账号并确认结果，超时后先查状态。

## 本地复现 CI

```sh
python3 -m unittest discover -s tests -v
python3 scripts/build.py --source plugins --output dist
```

要和上一次发布比较，可把上次批准的 `catalog.zip` 解压到临时目录，执行以下命令。CI 使用 PR 基线或上次主分支提交。

```sh
python3 scripts/build.py --source plugins --output dist --baseline /path/to/previous
```

- `dist/catalog.zip` 是可复现的完整市场快照。ZIP 最多 32 MiB，展开后最多 100 MiB、8192 个文件，每个文件不超过 8 MiB。组件 JSON 与 Markdown 单文件上限为 1 MiB。
- `dist/packages/` 便于逐个检查源码。完整的官方依赖配置保存在市场快照中。飞书和企业微信的历史包只含 Skills，不接受新增此类条目。
- `dist/report.json` 包含 SHA-256、每包版本和组件。启用基线比较后，`changes` 列出新增包、边界变化和普通更新。静态报告无法判断所有自然语言指令的副作用，审查人需核对实际行为。

## 提交与审核

从 fork 提交 PR，建议每个 PR 聚焦一项集成。列明测试证据、可能的副作用、平台和回滚办法。PR 工作流使用只读权限，不接触生产签名密钥。每个 PR 都需要维护者检查。

| 范围 | 必查内容 |
| --- | --- |
| 常规更新 | CI 结果、变更目的、实际操作步骤、版本递增 |
| 新插件或边界变更 | 作者、许可、依赖锁定、网络目标、OAuth 范围、凭据来源、自动 Hooks、进程和文件写入 |
| 仓库治理 | 工作流、校验规则、维护者、部署工具需单独审阅。移除或改名已发布 ID 需先设计迁移 |

社区插件不得使用官方依赖安装配置 `official`。发布前，在受信任的 Kivio Host 上检查候选包兼容性。GitHub Actions 的 main 产物进入待审状态。审批人在独立发布机上使用可信构建脚本重建并核对候选的提交和摘要，批准后用离线密钥签名，发布到 registry 分支。Kivio 服务器定期验签同步该分支，详见[发布流程](README.md#从源码到市场)。拒绝候选会保留已批准版本。紧急恢复时使用新发布序号重新发布已核验内容，避免回放旧索引。报告敏感问题时请先私下联系维护者，公开 Issue 不应含任何令牌。
