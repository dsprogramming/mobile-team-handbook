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
| Тести | [UI / E2E-тести для iOS та Android: рекомендація і варіанти](testing/README.md) | Розробники, QA, Backend |
| Інструменти | [Скрипти для борди: створити борду, імпортувати беклог, отримати звіт](tools/board/README.md) | Тімліди, хто налаштовує борду |
| Шаблони | [Шаблони issue і PR](templates/README.md) | Усі, хто налаштовує репозиторій |

## З чого почати

- **Розробник:** розділ «Як вести задачі» в [trello-to-github.md](process/trello-to-github.md), далі правила іменування в [board-and-workflow.md](process/board-and-workflow.md).
- **QA:** «Інструкція для QA: як заводити баги» в [board-and-workflow.md](process/board-and-workflow.md).
- **Тімлід:** увесь [board-and-workflow.md](process/board-and-workflow.md), особливо ролі, ритуали, WIP-ліміти й рекомендація щодо Jira, GitLab чи GitHub.

## Структура

```
mobile-team-handbook/
├── README.md
├── process/
│   ├── trello-to-github.md
│   └── board-and-workflow.md
├── testing/
│   ├── README.md          ← огляд і рекомендація
│   ├── demo-shop.md
│   ├── ui-tools.md
│   ├── network-mocks.md
│   ├── fixtures.md
│   └── running.md
├── tools/
│   └── board/
│       ├── README.md
│       ├── create_board.py
│       ├── import_issues.py
│       ├── board_report.py
│       └── example-backlog.md
└── templates/
    ├── README.md
    ├── pull_request_template.md
    └── ISSUE_TEMPLATE/
        ├── bug.yml
        ├── feature.yml
        └── config.yml
```

---

Можна вільно копіювати й адаптувати під свою команду.
