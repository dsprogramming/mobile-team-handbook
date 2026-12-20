# Шаблони issue, PR і документів аналізу

[English](README.md) · **Українська**

Шаблони однакові для iOS і Android, тож QA заводить баги в обидва репозиторії за одними правилами.
Тексти шаблонів англійською, бо GitHub показує їх розробникам і QA з різних команд.

| Файл | Куди покласти в репозиторії команди | Що робить |
|---|---|---|
| [ISSUE_TEMPLATE/bug.yml](ISSUE_TEMPLATE/bug.yml) | `.github/ISSUE_TEMPLATE/bug.yml` | Форма бага: білд, середовище, пристрій, передумови, кроки, очікувано / фактично, відтворюваність, останній робочий білд, скриншот, логи, серйозність |
| [bug-report.md](bug-report.md) | Нікуди: QA копіює його для кожного тестового прогону | Шаблон файлу, з якого [create_issues.py](../../tools/board/create_issues.py) заводить багато багів однією командою; поля ті самі, що в `bug.yml` |
| [ISSUE_TEMPLATE/feature.yml](ISSUE_TEMPLATE/feature.yml) | `.github/ISSUE_TEMPLATE/feature.yml` | Форма фічі: що і навіщо, критерії приймання, дизайн, залежність від бекенду, epic |
| [ISSUE_TEMPLATE/design.yml](ISSUE_TEMPLATE/design.yml) | `.github/ISSUE_TEMPLATE/design.yml` у репозиторії дизайн-команди | Форма дизайн-задачі: epic, обсяг, платформи, критерії приймання, поза обсягом, Figma |
| [ISSUE_TEMPLATE/config.yml](ISSUE_TEMPLATE/config.yml) | `.github/ISSUE_TEMPLATE/config.yml` | Посилання на репозиторії інших команд у меню New issue; замініть `<org>` і назви репозиторіїв |
| [pull_request_template.md](pull_request_template.md) | `.github/pull_request_template.md` | `Closes #` першим рядком, розділ «How to test» для QA, розділ про допомогу AI, чекліст |
| [threat-model.md](threat-model.md) | Поруч із документацією архітектури кожного публічного репозиторію | Одна сторінка для всього, що відкрите в інтернет: активи, хто атакує, шляхи атаки, засоби захисту й прийняті ризики |
| [analysis/feature-spec.md](analysis/feature-spec.md) | Поруч із документацією функції, наприклад `docs/features/` | Специфікація функції: мета, терміни, межі, ризики, критерій успіху, критерій готовності |
| [analysis/epic.md](analysis/epic.md) | Нікуди: з нього пишуть текст epic у репозиторії epics або передають у [create_epic.py](../../tools/board/README.uk.md#завести-epic-з-підзадачами) | Epic на кілька команд: запит, точка входу, шлях, історії, критерії приймання, правила, аналітика, технічні варіанти, API, таблиця «Прикріплені задачі» |
| [analysis/open-questions.md](analysis/open-questions.md) | Один файл на продукт або функцію | Журнал питань до бекенду й продукту: зведена таблиця, повний формат питання, архів |
| [analysis/tracking-plan.md](analysis/tracking-plan.md) | Поруч зі специфікацією функції | План подій: правила назв, спільні параметри, таблиця подій, приватність, перевірка QA |
| [analysis/ab-test.md](analysis/ab-test.md) | Один файл на тест | Картка A/B-тесту, перевірка перед стартом, результат і рішення |

Форми з'являються на кнопці New issue, щойно потрапляють у гілку за замовчуванням.
`bug.yml` — єдине джерело правди про поля бага: скрипт читає саме його, тож нове поле досить додати у форму, і воно запрацює і в браузері, і у файлі.
Як заповнювати кожне поле, описано в [process/qa-bug-reports.md](../process/qa-bug-reports.uk.md).
Як вони вписуються в процес, описано в [process/board-and-workflow.md](../process/board-and-workflow.uk.md).
Заповнені приклади шаблонів аналізу на одній функції — у розділі [analysis/](../analysis/README.uk.md).
