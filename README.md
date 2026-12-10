# Mobile Team Handbook

Довідник мобільної команди: як вести борди й задачі, як заводити баги, як писати автотести для iOS і Android.

> **Це загальні поради, а не документація конкретного проєкту.**
> Тут немає назв компаній, репозиторіїв, людей чи коду з закритих проєктів: усі приклади вигадані й лише показують підхід.
> Зараз довідник написано насамперед для Android-команди, яка переходить з Trello на GitHub, але більшість правил однакові для iOS, Android, вебу й бекенду.

## Зміст

| Розділ | Документ | Для кого |
|---|---|---|
| Процес | [Перехід команди з Trello на GitHub Projects](process/trello-to-github.md) | Android-команда, тімліди |
| Процес | [Як вести борди для кількох команд: повний процес](process/board-and-workflow.md) | Розробники, тімліди, QA |
| QA | [Баг-репорти: як їх писати і як завести десять багів однією командою](process/qa-bug-reports.md) | QA, тімліди |
| Вимоги | [User Story і Use Case: приклад на промокоді](process/user-story-and-use-case.md) | Аналітики, PO, тімліди, QA |
| Тести | [UI- та E2E-тести для iOS і Android: інструменти, моки, CI](testing/README.md) | Розробники, QA, Backend |
| Інструменти | [Скрипти для борди: створити борду, імпортувати беклог, завести баги з файлу, отримати звіт](tools/board/README.md) | Тімліди, хто налаштовує борду; усі, хто заводить задачі |
| Шаблони | [Шаблони issue і PR](templates/README.md) | Усі, хто налаштовує репозиторій |

## З чого почати

- **Розробник:** розділ «Як вести задачі» в [trello-to-github.md](process/trello-to-github.md), далі правила іменування в [board-and-workflow.md](process/board-and-workflow.md).
- **QA:** [qa-bug-reports.md](process/qa-bug-reports.md) — як писати баг-репорт і як завести всі баги регресу однією командою, далі «Інструкція для QA» в [board-and-workflow.md](process/board-and-workflow.md).
- **Аналітик або PO:** [user-story-and-use-case.md](process/user-story-and-use-case.md), далі приклад epic у [board-and-workflow.md](process/board-and-workflow.md).
- **Тімлід:** увесь [board-and-workflow.md](process/board-and-workflow.md), особливо ролі, ритуали, WIP-ліміти й рекомендація щодо Jira, GitLab чи GitHub.

## Структура

```
mobile-team-handbook/
├── README.md
├── process/
│   ├── trello-to-github.md
│   ├── board-and-workflow.md
│   ├── qa-bug-reports.md   ← посібник QA: баг-репорт і заведення багів з файлу
│   └── user-story-and-use-case.md
├── testing/
│   ├── README.md          ← стаття: інструменти, моки, CI, рекомендація
│   └── recipes.md         ← готові конфігурації та скрипти
├── tools/
│   └── board/
│       ├── README.md
│       ├── create_board.py
│       ├── import_issues.py
│       ├── board_report.py
│       ├── create_issues.py
│       ├── example-backlog.md
│       └── example-bugs.md
└── templates/
    ├── README.md
    ├── bug-report.md
    ├── pull_request_template.md
    └── ISSUE_TEMPLATE/
        ├── bug.yml
        ├── feature.yml
        └── config.yml
```

---

Можна вільно копіювати й адаптувати під свою команду.
