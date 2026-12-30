# Soulsteads Forge Plugins

🌐 [English](README.md) · [简体中文](README.zh-CN.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Bahasa Indonesia](README.id.md) · [Русский](README.ru.md) · [Français](README.fr.md)

<!-- English reference: README.md (blob 8a13c631da5aa9c0bb2674654b82520d0b44f4a4). -->

_O README em inglês é a versão de referência._

**Amplie o Agent Forge com tarefas e etapas de fluxos de trabalho reutilizáveis.**

**Prévia a partir do código-fonte:** A instalação pelo GitHub e as revisões direcionadas exigem uma compilação do Forge que inclua [as alterações de #130](https://github.com/soulsteads/soulsteads-agent-forge/pull/130), ausentes nas versões v0.4.0 e v0.5.0.

Instale o [GitHub PR Reviewer](github-pr-reviewer/README.md) para visualizar propostas de revisão de pull requests em repositórios públicos selecionados no Agent Forge. Uma pessoa confere as evidências e publica a revisão no GitHub.

<a id="start-here"></a>

## Comece aqui

- [Explore o Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge) para entender como tarefas, fluxos de trabalho e históricos de execução se relacionam.
- [Leia o guia de plugins do código-fonte atual](https://github.com/soulsteads/soulsteads-agent-forge/blob/main/docs/plugins.md) para conhecer pontos de extensão, configuração, validação e ciclo de vida. Para o contrato da versão publicada v0.4.0, consulte [o guia de plugins da versão marcada com a tag](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/docs/plugins.md).
- [Crie um relatório de evidências de lançamento](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/examples/release-readiness-report/README.md) com um executável Python configurado (protocolo 1). O exemplo sintético offline apresenta evidências de verificações, tag e nomes de artefatos relativas a uma revisão fixa; não verifica o conteúdo dos binários nem publica um lançamento.
- [Examine um manifesto de instalação de exemplo](https://github.com/soulsteads/soulsteads-agent-forge/blob/main/tests/fixtures/demo-plugin/manifest.json) (protocolo 2, código-fonte atual). Trata-se de um recurso de teste do Forge, não de um plugin publicado.

Os exemplos de relatório e manifesto estão no código-fonte do Agent Forge. O exemplo de relatório exige configuração e autorização explícitas do operador.

Verifique se a versão instalada do Forge oferece suporte à extensão desejada. Os plugins são executados com as permissões do usuário do serviço; os módulos do painel, com as permissões da página do operador. Instale apenas código confiável; não há isolamento por sandbox. Verificações de integridade não comprovam a autoria de um plugin.

*Parte da [infraestrutura Soulsteads para equipes de agentes](https://github.com/soulsteads/soulsteads).*

<!-- Soulsteads project concept and direction: Scott Glover (scottgl@gmail.com). -->
