# Soulsteads Forge Plugins

🌐 [English](README.md) · [简体中文](README.zh-CN.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Bahasa Indonesia](README.id.md) · [Русский](README.ru.md) · [Français](README.fr.md)

<!-- English source: README.md at 3562e84668aca4525a16d6e2ee20e2be429dacda (blob 8f65cad7926858be9e5c512b4d309e599ed7c7b2). -->

_Die englische README ist die maßgebliche Fassung._

**Erweitere Agent Forge mit wiederverwendbaren Jobs und Workflow-Schritten.**

Dies ist das offizielle Begleit-Repository für [Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge)-Plugins. Forge führt Jobs aus und zeichnet ihre Ergebnisse auf; Plugins erweitern die möglichen Aufgaben. Dieses Repository ist kein eigenständiger Workflow-Dienst. Hier gibt es noch keinen installierbaren Plugin-Katalog und keine veröffentlichten Plugin-Versionen.

<a id="start-here"></a>

## Hier starten

- [Agent Forge erkunden](https://github.com/soulsteads/soulsteads-agent-forge) und erfahren, wie Jobs, Workflows und der Ausführungsverlauf zusammenhängen.
- [Die Plugin-Anleitung zum aktuellen Quellcode lesen](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/docs/plugins.md) für Erweiterungspunkte, Konfiguration, Validierung und Lebenszyklus. Für den Vertrag der veröffentlichten Version v0.4.0 gilt [die Plugin-Anleitung zur getaggten Version](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/docs/plugins.md).
- [Einen Bericht mit Release-Nachweisen erstellen](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/examples/release-readiness-report/README.md) mit einer konfigurierten ausführbaren Python-Datei (Protokoll 1). Das synthetische Offline-Beispiel dokumentiert Prüfungen, Tag und Artefaktnamen für eine festgelegte Revision; es prüft weder Binärdateiinhalte noch veröffentlicht es ein Release.
- [Ein Beispiel für ein Installationsmanifest ansehen](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/tests/fixtures/demo-plugin/manifest.json) (Protokoll 2, aktueller Quellcode). Dies ist eine Forge-Testfixture, kein veröffentlichtes Plugin.

Diese Beispiele befinden sich im Quellcode von Agent Forge, nicht in einem installierbaren Plugin-Katalog hier. Das Berichtsbeispiel erfordert ausdrückliche Konfiguration und Erlaubnis durch den Betreiber.

Prüfe, ob deine installierte Forge-Version die gewünschte Erweiterung unterstützt. Plugins werden mit den Berechtigungen des Dienstbenutzers ausgeführt; Dashboard-Module mit den Berechtigungen der Bedienoberfläche. Installiere ausschließlich vertrauenswürdigen Code; er ist nicht durch eine Sandbox isoliert. Integritätsprüfungen belegen nicht die Urheberschaft eines Plugins.

*Teil der [Soulsteads-Infrastruktur für Agententeams](https://github.com/soulsteads/soulsteads).*

<!-- Soulsteads project concept and direction: Scott Glover (scottgl@gmail.com). -->
