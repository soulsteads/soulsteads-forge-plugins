# Soulsteads Forge Plugins

🌐 [English](README.md) · [简体中文](README.zh-CN.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Bahasa Indonesia](README.id.md) · [Русский](README.ru.md) · [Français](README.fr.md)

<!-- English source: README.md at 3562e84668aca4525a16d6e2ee20e2be429dacda (blob 8f65cad7926858be9e5c512b4d309e599ed7c7b2). -->

_Le README en anglais est la version de référence._

**Étendez Agent Forge avec des tâches et des étapes de workflow réutilisables.**

Il s’agit du dépôt complémentaire officiel des plugins [Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge). Forge exécute les tâches et enregistre leurs résultats ; les plugins élargissent les opérations qu’il peut effectuer. Ce dépôt n’est pas un service de workflow autonome. Il ne propose encore ni catalogue de plugins installables ni versions publiées de plugins.

<a id="start-here"></a>

## Commencer ici

- [Découvrez Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge) pour comprendre les liens entre les tâches, les workflows et l’historique des exécutions.
- [Lisez le guide des plugins correspondant au code source actuel](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/docs/plugins.md) pour connaître les points d’extension, la configuration, la validation et le cycle de vie. Pour le contrat de la version publiée v0.4.0, consultez [le guide des plugins associé à ce tag](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/docs/plugins.md).
- [Créez un rapport de preuves de publication](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/examples/release-readiness-report/README.md) avec un exécutable Python configuré (protocole 1). Cet exemple synthétique hors ligne présente les preuves de vérifications, du tag et des noms d’artefacts pour une révision figée ; il ne vérifie pas le contenu des binaires et ne publie aucune version.
- [Consultez un exemple de manifeste d’installation](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/tests/fixtures/demo-plugin/manifest.json) (protocole 2, code source actuel). Il s’agit d’une fixture de test de Forge, pas d’un plugin publié.

Ces exemples se trouvent dans le code source d’Agent Forge et non dans un catalogue de plugins installables de ce dépôt. L’exemple de rapport nécessite une configuration et une autorisation explicites de l’opérateur.

Vérifiez que la version installée de Forge prend en charge l’extension recherchée. Les plugins s’exécutent avec les droits de l’utilisateur du service et les modules du tableau de bord avec les droits de la page de l’opérateur. Installez uniquement du code de confiance ; il n’est pas isolé dans un bac à sable. Les vérifications d’intégrité ne permettent pas d’établir l’auteur d’un plugin.

*Fait partie de [l’infrastructure Soulsteads pour les équipes d’agents](https://github.com/soulsteads/soulsteads).*

<!-- Soulsteads project concept and direction: Scott Glover (scottgl@gmail.com). -->
