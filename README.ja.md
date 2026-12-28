# Soulsteads Forge Plugins

🌐 [English](README.md) · [简体中文](README.zh-CN.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Bahasa Indonesia](README.id.md) · [Русский](README.ru.md) · [Français](README.fr.md)

<!-- English source: README.md at 3562e84668aca4525a16d6e2ee20e2be429dacda (blob 8f65cad7926858be9e5c512b4d309e599ed7c7b2). -->

_英語版 README が正本です。_

**再利用可能なジョブとワークフローのステップで Agent Forge を拡張します。**

[Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge) プラグインの公式関連リポジトリです。Forge がジョブを実行して結果を記録し、プラグインは実行可能な作業を拡張します。このリポジトリは独立したワークフローサービスではありません。現時点では、ここにインストール可能なプラグインカタログや公開済みのプラグインリリースはありません。

<a id="start-here"></a>

## まずはこちら

- [Agent Forge を確認する](https://github.com/soulsteads/soulsteads-agent-forge)：ジョブ、ワークフロー、実行履歴の関係を理解できます。
- [現行ソースのプラグインガイドを読む](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/docs/plugins.md)：拡張ポイント、設定、検証、ライフサイクルを確認できます。リリース済み v0.4.0 の仕様については[タグ付きのプラグインガイド](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/docs/plugins.md)を参照してください。
- [リリース証跡レポートを作成する](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/examples/release-readiness-report/README.md)：設定済みの Python 実行ファイルを使用します（プロトコル 1）。この合成データを使ったオフライン例は、固定リビジョンのチェック、タグ、成果物名に関する証跡を報告します。バイナリの内容を検証したり、リリースを公開したりするものではありません。
- [インストールマニフェストの例を確認する](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/tests/fixtures/demo-plugin/manifest.json)（プロトコル 2、現行ソース）。これは Forge のテスト用フィクスチャであり、リリース済みプラグインではありません。

これらの例は Agent Forge のソースにあり、このリポジトリにインストール可能なプラグインカタログとして存在するわけではありません。レポート例には、オペレーターによる明示的な設定と許可が必要です。

インストール済みの Forge バージョンが必要な拡張をサポートしているか確認してください。プラグインはサービスユーザーの権限で、ダッシュボードモジュールはオペレーターページの権限で動作します。信頼できるコードだけをインストールしてください。サンドボックスでは分離されていません。整合性チェックではプラグインの作者を証明できません。

*[Soulsteads のチーム向けエージェント基盤](https://github.com/soulsteads/soulsteads)の一部です。*

<!-- Soulsteads project concept and direction: Scott Glover (scottgl@gmail.com). -->
