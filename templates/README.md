# Шаблони issue і PR

Шаблони однакові для iOS і Android, тож QA заводить баги в обидва репозиторії за одними правилами.
Тексти шаблонів англійською, бо GitHub показує їх розробникам і QA з різних команд.

| Файл | Куди покласти в репозиторії команди | Що робить |
|---|---|---|
| [ISSUE_TEMPLATE/bug.yml](ISSUE_TEMPLATE/bug.yml) | `.github/ISSUE_TEMPLATE/bug.yml` | Форма бага: білд, середовище, пристрій, кроки, очікувано / фактично, серйозність |
| [ISSUE_TEMPLATE/feature.yml](ISSUE_TEMPLATE/feature.yml) | `.github/ISSUE_TEMPLATE/feature.yml` | Форма фічі: що і навіщо, критерії приймання, дизайн, залежність від бекенду, epic |
| [ISSUE_TEMPLATE/config.yml](ISSUE_TEMPLATE/config.yml) | `.github/ISSUE_TEMPLATE/config.yml` | Посилання на репозиторії інших команд у меню New issue; замініть `<org>` і назви репозиторіїв |
| [pull_request_template.md](pull_request_template.md) | `.github/pull_request_template.md` | `Closes #` першим рядком, розділ «How to test» для QA, чекліст |

Форми з'являються на кнопці New issue, щойно потрапляють у гілку за замовчуванням.
Як вони вписуються в процес, описано в [process/board-and-workflow.md](../process/board-and-workflow.md).
