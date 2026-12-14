# Kivio Plugins

[Kivio](https://github.com/kivio-app/kivio) 的公开插件仓库。插件作者在这里提交源码、维护版本，Kivio 维护者审核后发布到应用内的插件市场。

[浏览插件](plugins/bundled) · [市场目录](plugins/catalog.json) · [提交插件](CONTRIBUTING.md) · [开发 Skill](skills/kivio-plugin-creator/SKILL.md) · [English](#english)

## 安装插件

在支持在线市场的 Kivio 客户端打开「插件」，按名称或类别查找，先查看来源、所需账号和能力，再安装到目标设备。每台设备独立管理插件、依赖和登录状态。

- **官方**由 Kivio 维护，可能连接第三方提供的服务。此标签不表示服务商认证。
- **社区**由贡献者维护，同样经过上架审核。
- 用户自行添加的其他市场独立管理。请在信任来源后再启用插件。

## 创建插件

使用 Python 3.11 或更高版本。构建工具只依赖 Python 标准库，不执行插件代码。

```sh
git clone https://github.com/kivio-app/kivio-plugins.git
cd kivio-plugins
python3 scripts/create.py meeting-notes --author "Your name"
python3 scripts/build.py
python3 -m unittest discover -s tests -v
```

示例会创建一个仅处理输入文本的摘要插件。用你的实际功能替换示例说明、图标和任务，把 `plugins/bundled/meeting-notes` 作为本地目录导入开发版测试。验证方法和提交流程见 [贡献指南](CONTRIBUTING.md)。

## 从源码到市场

| 目录 | 内容 |
| --- | --- |
| [plugins/catalog.json](plugins/catalog.json) | 分类、展示信息、维护来源、版本、兼容范围和依赖 |
| [plugins/bundled](plugins/bundled) | 原生插件包，每包有独立的清单和 setup Skill |
| [plugins/icons](plugins/icons) | 市场图标，授权与出处见 [NOTICE](NOTICE.md) |
| [templates](templates) | 可导入的最小插件 |
| [scripts](scripts) | 生成项目、校验、差异报告与可复现打包 |
| [tests](tests) | 市场格式与构建测试 |

1. 插件通过审核并合并到 `main` 后，GitHub Actions 上传待审批的构建产物。CI 不持有生产密钥。
2. 审批人在独立发布机上使用受信任的脚本，从指定提交重建快照、核对产物和变更范围。批准后用离线密钥签名，将 `v1/index.json` 和 `v1/archives/<sha256>.zip` 写入 [registry 分支](https://github.com/kivio-app/kivio-plugins/tree/registry/v1)。
3. Kivio 自有服务器定期验签并同步该分支，对外提供[正式索引](https://kivio-desktop.xyz/plugin-market/v1/index.json)和完整快照。客户端再次校验签名、摘要和发布序号。未获批准的变更不会替换线上版本。

## English

This repository contains the official and community plugins for Kivio. Use the in-app catalog to install a reviewed plugin on a particular host. To contribute, fork this repo, generate a package using the commands above, replace the sample with a real use case, and open a pull request. Plugin code, permissions, dependencies, author details and licenses are reviewed before publication. Only approved snapshots receive a production signature.

## 许可

Kivio 原创内容按 [GPL-3.0-or-later](LICENSE) 分发。第三方内容、外部依赖和商标详见 [NOTICE](NOTICE.md)。
