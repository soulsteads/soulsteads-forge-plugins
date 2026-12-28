# Soulsteads Forge Plugins

🌐 [English](README.md) · [简体中文](README.zh-CN.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Bahasa Indonesia](README.id.md) · [Русский](README.ru.md) · [Français](README.fr.md)

<!-- English source: README.md at 3562e84668aca4525a16d6e2ee20e2be429dacda (blob 8f65cad7926858be9e5c512b4d309e599ed7c7b2). -->

_Англоязычный README является эталонной версией._

**Расширяйте возможности Agent Forge с помощью повторно используемых заданий и шагов рабочих процессов.**

Это официальный сопутствующий репозиторий плагинов [Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge). Forge выполняет задания и записывает их результаты; плагины расширяют набор доступных операций. Этот репозиторий не является самостоятельным сервисом рабочих процессов. Здесь пока нет каталога устанавливаемых плагинов или опубликованных релизов плагинов.

<a id="start-here"></a>

## С чего начать

- [Изучите Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge) чтобы понять, как связаны задания, рабочие процессы и история запусков.
- [Прочитайте руководство по плагинам для текущего исходного кода](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/docs/plugins.md) о точках расширения, настройке, проверке и жизненном цикле. Контракт выпущенной версии v0.4.0 описан в [руководстве по плагинам для соответствующего тега](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/docs/plugins.md).
- [Создайте отчёт со свидетельствами готовности релиза](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/examples/release-readiness-report/README.md) с помощью настроенного исполняемого файла Python (протокол 1). Этот синтетический автономный пример сообщает о проверках, теге и именах артефактов для фиксированной ревизии; содержимое двоичных файлов не проверяется, релиз не публикуется.
- [Посмотрите пример установочного манифеста](https://github.com/soulsteads/soulsteads-agent-forge/blob/4cf519c2f5d73ed8164069d82534811218fe6402/tests/fixtures/demo-plugin/manifest.json) (протокол 2, текущий исходный код). Это тестовая фикстура Forge, а не выпущенный плагин.

Эти примеры находятся в исходном коде Agent Forge, а не в каталоге устанавливаемых плагинов данного репозитория. Для примера отчёта необходимы явная настройка и разрешение оператора.

Убедитесь, что установленная версия Forge поддерживает нужное расширение. Плагины работают с полномочиями пользователя службы, а модули панели управления — с полномочиями страницы оператора. Устанавливайте только доверенный код: изоляции в песочнице нет. Проверки целостности не подтверждают авторство плагина.

*Часть [инфраструктуры Soulsteads для команд агентов](https://github.com/soulsteads/soulsteads).*

<!-- Soulsteads project concept and direction: Scott Glover (scottgl@gmail.com). -->
