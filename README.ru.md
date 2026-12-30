# Soulsteads Forge Plugins

🌐 [English](README.md) · [简体中文](README.zh-CN.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md) · [日本語](README.ja.md) · [Deutsch](README.de.md) · [Bahasa Indonesia](README.id.md) · [Русский](README.ru.md) · [Français](README.fr.md)

<!-- English reference: README.md (blob 8a13c631da5aa9c0bb2674654b82520d0b44f4a4). -->

_Англоязычный README является эталонной версией._

**Расширяйте возможности Agent Forge с помощью повторно используемых заданий и шагов рабочих процессов.**

**Предварительная версия из исходного кода:** Для установки через GitHub и проверки конкретного пул-реквеста нужна сборка Forge с [изменениями из #130](https://github.com/soulsteads/soulsteads-agent-forge/pull/130), которых нет в v0.4.0 и v0.5.0.

Установите [GitHub PR Reviewer](github-pr-reviewer/README.md), чтобы просматривать в Agent Forge черновики рецензий на пул-реквесты в выбранных публичных репозиториях. Человек проверяет обоснование и публикует рецензию на GitHub.

<a id="start-here"></a>

## С чего начать

- [Изучите Agent Forge](https://github.com/soulsteads/soulsteads-agent-forge) чтобы понять, как связаны задания, рабочие процессы и история запусков.
- [Прочитайте руководство по плагинам для текущего исходного кода](https://github.com/soulsteads/soulsteads-agent-forge/blob/main/docs/plugins.md) о точках расширения, настройке, проверке и жизненном цикле. Контракт выпущенной версии v0.4.0 описан в [руководстве по плагинам для соответствующего тега](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/docs/plugins.md).
- [Создайте отчёт со свидетельствами готовности релиза](https://github.com/soulsteads/soulsteads-agent-forge/blob/v0.4.0/examples/release-readiness-report/README.md) с помощью настроенного исполняемого файла Python (протокол 1). Этот синтетический автономный пример сообщает о проверках, теге и именах артефактов для фиксированной ревизии; содержимое двоичных файлов не проверяется, релиз не публикуется.
- [Посмотрите пример установочного манифеста](https://github.com/soulsteads/soulsteads-agent-forge/blob/main/tests/fixtures/demo-plugin/manifest.json) (протокол 2, текущий исходный код). Это тестовая фикстура Forge, а не выпущенный плагин.

Примеры отчёта и манифеста находятся в исходном коде Agent Forge. Для примера отчёта необходимы явная настройка и разрешение оператора.

Убедитесь, что установленная версия Forge поддерживает нужное расширение. Плагины работают с полномочиями пользователя службы, а модули панели управления — с полномочиями страницы оператора. Устанавливайте только доверенный код: изоляции в песочнице нет. Проверки целостности не подтверждают авторство плагина.

*Часть [инфраструктуры Soulsteads для команд агентов](https://github.com/soulsteads/soulsteads).*

<!-- Soulsteads project concept and direction: Scott Glover (scottgl@gmail.com). -->
