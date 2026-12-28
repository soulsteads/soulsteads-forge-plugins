# Soulsteads Forge Plugins

🌐 [English](README.md) · [简体中文](README.zh-CN.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Bahasa Indonesia](README.id.md) · [Русский](README.ru.md) · [Français](README.fr.md)

<!-- English source: README.md at 3562e84668aca4525a16d6e2ee20e2be429dacda (blob 8f65cad7926858be9e5c512b4d309e599ed7c7b2). -->

_O README em inglês é a versão de referência._

**Amplie o Agent Forge com tarefas e etapas de fluxos de trabalho reutilizáveis.**

Este é o repositório complementar oficial de plugins do [Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge). O Forge executa as tarefas e registra seus resultados; os plugins ampliam o trabalho que ele pode realizar. Este repositório não é um serviço independente de fluxos de trabalho. Ainda não há aqui um catálogo de plugins instaláveis nem versões publicadas de plugins.

<a id="start-here"></a>

## Comece aqui

- [Explore o Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge) para entender como tarefas, fluxos de trabalho e históricos de execução se relacionam.
- [Leia o guia de plugins do código-fonte atual](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/docs/plugins.md) para conhecer pontos de extensão, configuração, validação e ciclo de vida. Para o contrato da versão publicada v0.4.0, consulte [o guia de plugins da versão marcada com a tag](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/docs/plugins.md).
- [Crie um relatório de evidências de lançamento](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/examples/release-readiness-report/README.md) com um executável Python configurado (protocolo 1). O exemplo sintético offline apresenta evidências de verificações, tag e nomes de artefatos relativas a uma revisão fixa; não verifica o conteúdo dos binários nem publica um lançamento.
- [Examine um manifesto de instalação de exemplo](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/tests/fixtures/demo-plugin/manifest.json) (protocolo 2, código-fonte atual). Trata-se de um recurso de teste do Forge, não de um plugin publicado.

Esses exemplos estão no código-fonte do Agent Forge, não em um catálogo de plugins instaláveis neste repositório. O exemplo de relatório exige configuração e autorização explícitas do operador.

Verifique se a versão instalada do Forge oferece suporte à extensão desejada. Os plugins são executados com as permissões do usuário do serviço; os módulos do painel, com as permissões da página do operador. Instale apenas código confiável; não há isolamento por sandbox. Verificações de integridade não comprovam a autoria de um plugin.

*Parte da [infraestrutura Soulsteads para equipes de agentes](https://github.com/soulsteads/soulsteads).*

<!-- Soulsteads project concept and direction: Scott Glover (scottgl@gmail.com). -->
