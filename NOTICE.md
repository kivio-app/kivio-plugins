# 来源与许可

Kivio 原创内容 © ZM 与贡献者，采用 [GPL-3.0-or-later](LICENSE)。初始目录来自 [kivio-app/kivio 的 cb228810](https://github.com/kivio-app/kivio/tree/cb228810a94007cf0d0c75da47eadf1edd55ec55/src-tauri/resources/plugins)，包含 48 个原生包和两个历史 Skill 条目。新仓库补充了维护来源、版本及宿主兼容信息。

- [Stitch 上游组件](plugins/bundled/stitch/.upstream) 来自 Google Labs [stitch-skills](https://github.com/google-labs-code/stitch-skills/tree/15545974e710467808243266def9f8e6184a3678)，保留其 [Apache-2.0 许可](plugins/bundled/stitch/.upstream/LICENSE)。
- 高德地图 1.0.1 使用 Kivio 编写的 [amap-cli-skill](plugins/bundled/amap/skills/amap-cli-skill/SKILL.md)。原先存放在 .upstream 的第三方说明未附再分发许可，本仓库不包含该文件。原有 MCP 及 CLI 依赖声明保持不变。
- [图标来源、署名及哈希](docs/licenses/plugin-logo-sources.md) · [Devicon MIT](docs/licenses/Devicon-MIT.txt) · [Pandoc Logo CC BY-SA 4.0](docs/licenses/PandocLogo-CC-BY-SA-4.0.txt)。品牌和商标归各自权利人所有，图标只用于识别对应集成。
- 安装过程可能单独取得第三方软件、CLI 或服务商的 Skill。其来源、提交、版本及校验方式见 [目录](plugins/catalog.json) 各条目的 `official` 声明。原服务商的许可、服务条款和凭据要求继续适用。Google Workspace CLI 的六个 SHA-256 由维护者对 2026-12-14 从 Google 官方 HTTPS 地址下载的文件计算得出。上游滚动更新后需要重新核验并升版，HubSpot CLI 使用厂商在线校验文件，市场签名不覆盖这些外部下载内容。
