# Soulsteads Forge Plugins

🌐 [English](README.md) · [简体中文](README.zh-CN.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Bahasa Indonesia](README.id.md) · [Русский](README.ru.md) · [Français](README.fr.md)

<!-- English reference: README.md (blob 8a13c631da5aa9c0bb2674654b82520d0b44f4a4). -->

_英文 README 为权威版本。_

**通过可复用的作业和工作流步骤扩展 Agent Forge。**

**源码构建预览：** 从 GitHub 安装以及针对指定拉取请求的审查，需要包含 [#130 中的变更](https://github.com/soulsteads/soulsteads-agent-forge/pull/130)的 Forge 构建版本。v0.4.0 和 v0.5.0 均不包含这些变更。

安装 [GitHub PR Reviewer](github-pr-reviewer/README.md) 后，可以在 Agent Forge 中预览所选公开仓库的拉取请求审查意见。由人工核对依据并在 GitHub 上发布审查意见。

<a id="start-here"></a>

## 从这里开始

- [探索 Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge)了解作业、工作流和运行历史如何协同工作。
- [阅读当前源码的插件指南](https://github.com/soulsteads/soulsteads-agent-forge/blob/main/docs/plugins.md)了解扩展点、配置、验证和生命周期。对于已发布的 v0.4.0 接口约定，请参阅[带版本标签的插件指南](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/docs/plugins.md)。
- [生成发布证据报告](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/examples/release-readiness-report/README.md)使用已配置的 Python 可执行文件（协议 1）。此合成离线示例报告针对固定修订版本的检查、标签及资产名称证据；它不会验证二进制文件内容，也不会发布版本。
- [查看安装清单示例](https://github.com/soulsteads/soulsteads-agent-forge/blob/main/tests/fixtures/demo-plugin/manifest.json)（协议 2，当前源码）。这是 Forge 的测试夹具，并非已发布的插件。

报告和清单示例位于 Agent Forge 的源代码中。报告示例需要操作员明确配置并授权。

请确认已安装的 Forge 版本支持所需扩展。插件以服务用户的权限运行，仪表板模块以操作员页面的权限运行。仅安装可信代码；它们并不在沙箱中运行。完整性检查无法证明插件的作者身份。

*属于[Soulsteads 团队智能体基础设施](https://github.com/soulsteads/soulsteads)。*

<!-- Soulsteads project concept and direction: Scott Glover (scottgl@gmail.com). -->
