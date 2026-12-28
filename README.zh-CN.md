# Soulsteads Forge Plugins

🌐 [English](README.md) · [简体中文](README.zh-CN.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Bahasa Indonesia](README.id.md) · [Русский](README.ru.md) · [Français](README.fr.md)

<!-- English source: README.md at 3562e84668aca4525a16d6e2ee20e2be429dacda (blob 8f65cad7926858be9e5c512b4d309e599ed7c7b2). -->

_英文 README 为权威版本。_

**通过可复用的作业和工作流步骤扩展 Agent Forge。**

这是 [Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge) 插件的官方配套仓库。Forge 运行作业并记录结果；插件扩展其可执行的工作。本仓库不是独立的工作流服务。目前此处尚无可安装的插件目录或已发布的插件版本。

<a id="start-here"></a>

## 从这里开始

- [探索 Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge)了解作业、工作流和运行历史如何协同工作。
- [阅读当前源码的插件指南](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/docs/plugins.md)了解扩展点、配置、验证和生命周期。对于已发布的 v0.4.0 接口约定，请参阅[带版本标签的插件指南](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/docs/plugins.md)。
- [生成发布证据报告](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/examples/release-readiness-report/README.md)使用已配置的 Python 可执行文件（协议 1）。此合成离线示例报告针对固定修订版本的检查、标签及资产名称证据；它不会验证二进制文件内容，也不会发布版本。
- [查看安装清单示例](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/tests/fixtures/demo-plugin/manifest.json)（协议 2，当前源码）。这是 Forge 的测试夹具，并非已发布的插件。

这些示例位于 Agent Forge 的源码中，而非本仓库可安装的插件目录。报告示例需要操作员明确配置并授权。

请确认已安装的 Forge 版本支持所需扩展。插件以服务用户的权限运行，仪表板模块以操作员页面的权限运行。仅安装可信代码；它们并不在沙箱中运行。完整性检查无法证明插件的作者身份。

*属于[Soulsteads 团队智能体基础设施](https://github.com/soulsteads/soulsteads)。*

<!-- Soulsteads project concept and direction: Scott Glover (scottgl@gmail.com). -->
