# Soulsteads Forge Plugins

🌐 [English](README.md) · [简体中文](README.zh-CN.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Bahasa Indonesia](README.id.md) · [Русский](README.ru.md) · [Français](README.fr.md)

<!-- English source: README.md at 3562e84668aca4525a16d6e2ee20e2be429dacda (blob 8f65cad7926858be9e5c512b4d309e599ed7c7b2). -->

_El README en inglés es la versión de referencia._

**Amplía Agent Forge con trabajos y pasos de flujos de trabajo reutilizables.**

Este es el repositorio complementario oficial de plugins de [Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge). Forge ejecuta los trabajos y registra sus resultados; los plugins amplían las tareas que puede realizar. Este repositorio no es un servicio de flujos de trabajo independiente. Todavía no hay aquí un catálogo de plugins instalables ni versiones publicadas de plugins.

<a id="start-here"></a>

## Empieza aquí

- [Explora Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge) para entender cómo se relacionan los trabajos, los flujos de trabajo y el historial de ejecuciones.
- [Lee la guía de plugins del código fuente actual](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/docs/plugins.md) para conocer los puntos de extensión, la configuración, la validación y el ciclo de vida. Para el contrato de la versión publicada v0.4.0, consulta [la guía de plugins de esa versión etiquetada](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/docs/plugins.md).
- [Elabora un informe de evidencias de publicación](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/examples/release-readiness-report/README.md) con un ejecutable de Python configurado (protocolo 1). El ejemplo sintético sin conexión informa de las comprobaciones, la etiqueta y los nombres de los artefactos de una revisión fija; no verifica el contenido de los binarios ni publica una versión.
- [Consulta un manifiesto de instalación de ejemplo](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/tests/fixtures/demo-plugin/manifest.json) (protocolo 2, código fuente actual). Es un recurso de prueba de Forge, no un plugin publicado.

Estos ejemplos están en el código fuente de Agent Forge, no en un catálogo de plugins instalables de este repositorio. El ejemplo de informe requiere configuración y autorización explícitas por parte del operador.

Comprueba que la versión instalada de Forge admite la extensión que necesitas. Los plugins se ejecutan con los permisos del usuario del servicio, y los módulos del panel con los permisos de la página del operador. Instala solo código de confianza; no se ejecutan en un entorno aislado. Las comprobaciones de integridad no acreditan quién creó un plugin.

*Parte de [la infraestructura Soulsteads para equipos de agentes](https://github.com/soulsteads/soulsteads).*

<!-- Soulsteads project concept and direction: Scott Glover (scottgl@gmail.com). -->
