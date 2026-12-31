# Soulsteads Forge Plugins

🌐 [English](README.md) · [简体中文](README.zh-CN.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Bahasa Indonesia](README.id.md) · [Русский](README.ru.md) · [Français](README.fr.md)

**Extend Agent Forge with reusable jobs and workflow steps.**

[Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge) runs jobs, schedules workflows and records results. This repository contains plugins that add new capabilities to Forge.

## GitHub PR Reviewer

**Source-build preview:** GitHub installation and targeted reviews require a Forge build containing [the changes in #130](https://github.com/soulsteads/soulsteads-agent-forge/pull/130), which are not included in v0.4.0 or v0.5.0.

[Install the reviewer and run a preview](github-pr-reviewer/README.md) to review pull requests on selected repositories with your Forge runner. It previews reviews for selected public repositories. A human reviews the evidence and posts any decision directly on GitHub.

## QA automation preview

[Profile the suite and assess submitted evidence offline](qa/README.md). The [first-workflow browser and defect review design](qa/BROWSER.md) describes additional prototype capabilities, including a [Model Router journey](qa/ROUTER.md), pending isolation, provenance and approval qualification. The preview follows the proposed action and expected-result format in [test-plan PR #6](https://github.com/nullbog/soulsteads-test-plan/pull/6). Deferred visual workflows depend on [Forge image support](https://github.com/soulsteads/soulsteads-agent-forge/pull/133).

## Start here

- [Explore Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge) to learn how jobs, workflows and run history fit together.
- [Read the current-source plugin guide](https://github.com/soulsteads/soulsteads-agent-forge/blob/main/docs/plugins.md) for extension points, configuration, validation and lifecycle. For the released v0.4.0 contract, use the [tagged plugin guide](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/docs/plugins.md).
- [Build a release-evidence report](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/examples/release-readiness-report/README.md) with a configured Python executable (protocol 1). The synthetic offline example reports checks, tag and asset-name evidence for a pinned revision; it does not verify binary contents or publish a release.
- [Inspect a sample installation manifest](https://github.com/soulsteads/soulsteads-agent-forge/blob/main/tests/fixtures/demo-plugin/manifest.json) (protocol 2, current source). This is a Forge test fixture, not a released plugin.

The release report and sample manifest live in Agent Forge's source. The report example requires explicit operator configuration and permission.

Check that your installed Forge version supports the extension you need. Plugins run with the service user's authority, and dashboard modules run with the operator page's authority. Install only code you trust; they are not sandboxed. Integrity checks do not establish who authored a plugin.

*Part of [Soulsteads team agent infrastructure](https://github.com/soulsteads/soulsteads).*

<!-- Soulsteads project concept and direction: Scott Glover (scottgl@gmail.com). -->
