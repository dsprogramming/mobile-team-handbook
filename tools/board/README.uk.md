# Скрипти для борди

[English](README.md) · **Українська**

П'ять скриптів, які створюють GitHub-борду за процесом із цього довідника, наповнюють її задачами з Markdown-документа, заводять баги й задачі з Markdown-файлу, заводять epic з підзадачами і показують стан борди.

> Скрипти загальні: у них немає назв організацій, репозиторіїв чи борд.
> Усе конкретне передається аргументами (`--owner`, `--repo`, номер борди).
> Приклад беклогу [example-backlog.md](example-backlog.md) написано для вигаданого застосунку «Demo Shop».

Сам процес — статуси, поля, автоматизації — описано в [process/board-and-workflow.md](../../docs/process/board-and-workflow.uk.md).

## Як це працює

Чотири кроки по черзі.
Кожен безпечно перезапускати: скрипти не чіпають код, пропускають те, що вже існує, і мають режим `--dry-run`.

| Крок | Скрипт | Що отримуємо |
|---|---|---|
| 1 | [create_board.py](create_board.py) | Борда: шість статусів по порядку з кольорами, плюс поля Work type, Area, Blocked by |
| 2 | [import_issues.py](import_issues.py) `--labels-only` | Лейбли `priority:`, `area:`, `source:` у репозиторії |
| 3 | [import_issues.py](import_issues.py) | Одна issue на кожен пункт документа; борда підхоплює їх сама |
| 4 | [board_report.py](board_report.py) | Знімок борди в Markdown, згрупований за статусами |
| — | [create_issues.py](create_issues.py) | Один або багато багів чи задач з Markdown-файлу, одразу на борді з полями Status, Work type, Area, Blocked by |
| — | [create_epic.py](create_epic.py) | Epic з підзадачами в репозиторіях команд, прив'язка, таблиця «Прикріплені задачі», пріоритет і дати для Roadmap |

Кроки 1–3 — одноразове налаштування на репозиторій.
Крок 4 запускають щоразу, коли потрібен звіт.
`create_issues.py` — для щоденної роботи QA і розробників (див. [Завести задачі з файлу](#завести-задачі-з-файлу)).

## Що потрібно

Усе запускається у звичайному терміналі: Python 3 і GitHub CLI, без жодних IDE чи AI-інструментів.

- `python3` 3.8 або новіший; на macOS він ставиться разом з Xcode command line tools (`xcode-select --install`).
- `gh` — GitHub CLI, з виконаним входом.
- `git`, який уже пушить у репозиторій, бо `import_issues.py` бере той самий токен.
- **Право запису в репозиторій** (щоб створювати issues і лейбли) і **право створювати проєкти в організації** (щоб створити борду).
  Звичайний учасник організації зазвичай має перше, але не завжди друге: якщо `create_board.py` падає з помилкою доступу, зверніться до власника організації.

```bash
brew install gh
gh auth login
gh auth refresh -s project
```

Три речі потребують доступу, і в кожної свій шлях:

- `create_board.py` і `board_report.py` працюють через `gh`, тому їм потрібен scope `project`, який і додає `gh auth refresh -s project`.
- `import_issues.py` **не** використовує `gh`.
  Він бере токен із системного сховища через `git credential fill` і працює з REST API напряму, тож потрібен токен зі scope `repo`, той самий, яким уже користується `git push`.
  Скрипт нічого не просить вставити і нічого не зберігає.
- Організаційні поля й workflows борди налаштовує **адмін організації в браузері**, бо API для них немає (див. [Що лишається вручну](#що-лишається-вручну)).

## Формат документа з задачами

Беклог не вбивають у борду руками, а розбирають з Markdown-документа: рев'ю коду, аудиту чи будь-якого списку задач.
Формат заголовків суворий:

```markdown
## 1. Security

### 🔴 S-1. Checkout screen visible in the app switcher snapshot

Усе під заголовком до наступного заголовка
стає описом issue.
```

- `###` + емодзі серйозності + `<ЛІТЕРА>-<НОМЕР>.` + назва → одна issue з назвою `[S-1] Checkout screen visible in the app switcher snapshot`.
- `##` — назва розділу, яка потрапляє в підпис issue; з неї issue не створюється.
- `###` без емодзі та ID пропускається, тому `### Severity legend` не стане задачею.
- Емодзі задає пріоритет: 🔴 urgent · 🟠 high · 🟡 medium · 🔵 low.
  Назви збігаються з організаційним полем `Priority`, тому лейбли мають вигляд `priority: urgent`, а не `priority: critical`.
- Літера задає область: `S` security · `B` bug · `A` architecture · `Q` code-quality · `T` build-release · `P` product · `G` repository · `I` process.
  Свої префікси додають у словник `AREA` на початку `import_issues.py`.

Якщо після імпорту змінити назву пункту в документі, скрипт створить **другу** issue: він шукає вже створені задачі за повною назвою.

## Запуск

### 1. Створити борду

Спершу подивитися план:

```bash
python3 create_board.py --owner <org> --title "Android" --test-status "Internal testing" --dry-run
```

Потім створити борду:

```bash
python3 create_board.py --owner <org> --title "Android" --test-status "Internal testing" --repo <repo>
```

- `--test-status` — назва п'ятого статусу: `In TestFlight` для iOS (за замовчуванням), `Internal testing` для Android, `In Staging` для вебу, `Deployed to staging` для бекенду.
- `--areas "Auth,Catalog,Profile"` замінює загальний список областей на папки фіч вашого застосунку.
- `--repo` лише підставляється в список ручних кроків наприкінці; увімкнути workflow скрипт не може.

Скрипт переписує вбудоване поле `Status` на `Backlog → Ready → In Progress → In Review → <тест> → Done` з кольорами від сірого до зеленого й додає поля `Work type`, `Area` і `Blocked by`.
Для `Backlog` він бере id першого наявного варіанта статусу, тож прапорець `Default` і прив'язка workflow `Item added to project` зберігаються.
Це важливо: якщо варіант видалити й створити заново, обидва зникнуть, і кожна імпортована issue потрапить на борду без статусу.

### 2. Створити лейбли

```bash
python3 import_issues.py --file REVIEW.md --repo <org>/<repo> --labels-only
```

Скрипт створює `priority: urgent/high/medium/low`, `area: …` для кожного префікса і лейбл джерела.
Для `REVIEW.md` це `source: code-review`, для `IMPROVEMENTS.md` — `source: improvements`, для інших файлів — значення `--source-label`.
Наявні лейбли пропускаються, тож команду можна повторювати.

### 3. Імпортувати задачі

Спершу подивитися, що буде створено (нічого не змінює):

```bash
python3 import_issues.py --file example-backlog.md --repo <org>/<repo> --dry-run
```

Подивитися повний опис однієї issue саме в тому вигляді, в якому його буде опубліковано:

```bash
python3 import_issues.py --file example-backlog.md --repo <org>/<repo> --dry-run --show-body --limit 1
```

Спершу імпортувати найтерміновіші, перевірити їх на борді, а потім решту:

```bash
python3 import_issues.py --file REVIEW.md --repo <org>/<repo> --severity urgent
```

```bash
python3 import_issues.py --file REVIEW.md --repo <org>/<repo>
```

Скрипт спершу читає назви всіх наявних issues і пропускає ті, що вже є, тож після часткового імпорту повторний запуск продовжує, а не дублює.
Між створеннями він чекає 2 секунди (`--sleep`), щоб не впертися в ліміт запитів GitHub.

**Issues потрапляють на борду самі.** Скрипт не має доступу до Projects і не потребує його: workflow борди `Auto-add to project` стежить за `is:issue is:open` у репозиторії й додає їх.
Якщо цей workflow вимкнено, issues створяться, а борда лишиться порожньою — це найчастіша причина, чому «нічого не працює».

### 4. Подивитися борду

```bash
python3 board_report.py --owner <org> <номер>
```

```bash
python3 board_report.py --owner <org> <номер> <номер> > board.md
```

Номер борди — це число в її адресі: `github.com/orgs/<org>/projects/<номер>`.
У звіті задачі згруповано за статусами, з пріоритетом, effort, типом роботи, областю й виконавцями.

## Завести задачі з файлу

`import_issues.py` — для одноразового імпорту рев'ю.
Для щоденної роботи є [create_issues.py](create_issues.py): він заводить один баг або десять з одного Markdown-файлу й одразу ставить їх на борду з полями Status, Work type, Area і Blocked by.

- Баги перевіряються за формою репозиторію (`bug.yml`): обов'язкові поля, значення списків, і опис збирається так само, як GitHub збирає надіслану форму.
- Спершу перевіряється весь файл; якщо хоч щось не так, не створюється нічого.
- Вже створені задачі пропускаються, тож повторний запуск безпечний.
- Фічі й технічні задачі без форми публікуються як є.

```bash
python3 create_issues.py --file example-bugs.md --repo <org>/<repo> --project <номер> --dry-run
```

Повний посібник — формат файлу, усі ключі, скриншоти, помилки й чекліст — у [process/qa-bug-reports.md](../../docs/process/qa-bug-reports.uk.md).
Приклад файлу — [example-bugs.md](example-bugs.md), порожній шаблон — [templates/bug-report.md](../../docs/templates/bug-report.md).
Скрипту потрібен `gh` зі scope `project` (`gh auth refresh -s project`).

## Завести epic з підзадачами

Для [продуктової борди](../../docs/process/board-and-workflow.uk.md#продуктова-борда-для-epics) є [create_epic.py](create_epic.py): один Markdown-файл описує epic і його підзадачі в репозиторіях команд.

1. Створює epic і кожну підзадачу, якої ще немає; та сама назва в тому самому репозиторії вважається наявною.
2. Прив'язує підзадачі до epic.
3. Замінює `<!-- attached-tasks -->` у тексті epic таблицею «Прикріплені задачі»: рядок на кожну підзадачу з посиланням і рядок «посилання очікується» на кожну команду з необов'язкового ключа `pending`, якщо її підзадача з'явиться пізніше.
4. Ставить організаційні поля `Priority`, `Start date` і `Target date`, з яких будується Roadmap.

Спершу перевіряються файл, дати, варіант пріоритету, поля організації й дублі; якщо щось не так, не створюється нічого.
Значення, у якому є `: `, беруть у лапки, як у прикладі: `title: "[QA] Final check: promo code"`.
Повторний запуск безпечний: наявні issues і зв'язки використовуються, текст epic оновлюється з файлу.

```bash
python3 create_epic.py --file example-epic.md --offline     # лише файл, без GitHub
python3 create_epic.py --file epic.md --dry-run --lang uk   # прочитати GitHub і показати план
```

Приклад файлу — [example-epic.md](example-epic.md), порожній шаблон — [templates/analysis/epic.md](../../docs/templates/analysis/epic.md).
Прив'язати підзадачу можна лише з правом Write на її репозиторій; без нього скрипт створить issue, але скаже, що прив'язки й типу немає.

## Як перевірити, що спрацювало

Після кроку 1 — шість статусів по порядку і поля з варіантами (текстове поле `Blocked by` тут не показується, так і має бути):

```bash
gh project field-list <номер> --owner <org> --format json --jq '.fields[] | select(.options) | {name, options: [.options[].name]}'
```

Після кроку 2 — лейбли на місці:

```bash
gh label list --repo <org>/<repo> --limit 100 | grep -cE "priority:|area:|source:"
```

Після кроку 3 — кожен пункт документа став issue, тож ці два числа мають збігтися:

```bash
python3 import_issues.py --file REVIEW.md --repo <org>/<repo> --dry-run | tail -1
```

```bash
gh issue list --repo <org>/<repo> --state all --limit 500 --json title --jq '[.[] | select(.title|test("^\\[[A-Z]-[0-9]+\\]"))] | length'
```

І задачі справді потрапили на борду:

```bash
python3 board_report.py --owner <org> <номер>
```

Якщо задачі видно в `Backlog`, увесь ланцюжок працює.
Якщо issues є, а борда порожня, вимкнено workflow `Auto-add to project`.

## Якщо щось пішло не так

| Що бачите | Що це означає |
|---|---|
| `Cannot find REVIEW.md (looked in …)` | Ви не в тій папці: перейдіть туди, де лежить документ, або передайте повний шлях у `--file` |
| `Unknown prefix X-` | Літери немає в словнику `AREA`: додайте її на початку `import_issues.py` |
| `No GitHub token in the credential store` | Зробіть будь-який `git fetch` у репозиторії: скрипт бере токен, яким користується `git push` |
| `HTTP 403` від issues API | У токена немає scope `repo` або у вас немає права запису в репозиторій |
| `HTTP 404` на `POST /repos/.../issues` | Неправильний `--repo` або issues вимкнено в налаштуваннях репозиторію |
| `gh project … failed: … insufficient scopes` | Виконайте `gh auth refresh -s project` |
| Issues створено, борда порожня | `Auto-add to project` вимкнено або він дивиться на інший репозиторій |
| Усе змерджене потрапляє в `Done`, а не в п'ятий статус | У workflow `Pull request merged` лишилося значення за замовчуванням |
| Дублікати після повторного запуску | Назву пункту в документі змінили після першого імпорту |
| `Nothing to import.` | `--severity` нічого не знайшов або `--limit 0` |
| На борду потрапляють лише баги чужого репозиторію | У новому `Auto-add to project` лишилися значення за замовчуванням: перше репо зі списку й фільтр з `label:bug` |
| Біля workflow червоний «!», він вимкнувся сам | Список статусів змінили, і workflow посилався на видалений статус: виберіть статус знову й увімкніть |
| Issue створено без типу й лейблів | Немає права Write на репозиторій: GitHub мовчки відкидає `type` і `labels` |
| Прив'язка підзадачі: `HTTP 404` або `FORBIDDEN … AddSubIssue` | Немає права Write на репозиторій підзадачі |

## Що лишається вручну

Для цього GitHub не має API, тому скриптами це не зробити.
Усе робиться в браузері на сторінці `https://github.com/orgs/<org>/projects/<номер>/settings`.

| Де | Що | Чому це важливо |
|---|---|---|
| View → Fields → Introducing issue fields → Add | Підключити організаційні поля `Priority`, `Effort`, `Start date`, `Target date` | Якщо створити власні поля з тими самими назвами через `+ Add field`, вийдуть два різні `Priority`, які виглядають однаково, але ніколи не збігаються; значення підключених полів скрипт ставить сам ([create_epic.py](create_epic.py)) |
| Workflows | `Auto-add to project` → ваш репозиторій, фільтр `is:issue is:open` | Без нього імпорт створює issues, які ніколи не з'являються на борді; за замовчуванням GitHub підставляє перше репо зі списку й фільтр з `label:bug`, обидва треба змінити |
| Workflows | `Pull request merged` → п'ятий статус | За замовчуванням він ставить `Done`, і тоді колонка тестування втрачає сенс |
| Workflows | `Item added to project` → `Backlog` | Має бути правильно одразу, бо `Backlog` успадковує прапорець `Default` |
| Workflows | `Item closed` → `Done` | — |
| Workflows | `Code changes requested` і `Item reopened` → `In Progress` | Обидва вимкнено за замовчуванням, їх треба увімкнути |
| Settings → README | Вставити опис борди | Саме його відкриває новий учасник команди, щоб зрозуміти, що означає кожна колонка |
| Settings → Short description | Короткий опис борди | Показується в списку проєктів організації |

Після кроку 1 скрипт сам друкує цей список.

## Чи потрібен AI-асистент

Для всього на цій сторінці — ні.
Скрипти використовують лише стандартну бібліотеку Python, `gh` і GitHub REST API.

Не автоматизовано одне: **написання самого документа з задачами**.
Рев'ю коду чи аудит пише людина, яка читає код, сама або разом з асистентом, а потім перевіряє результат.

| Що | Як |
|---|---|
| Вирішити, які є задачі, і написати документ | Людина, за бажанням з AI-асистентом |
| Усе після цього: борда, лейбли, issues, звіти | Ці скрипти з терміналу |

Якщо беклог уже є в іншому вигляді, рев'ю не потрібне: досить переписати його в [формат заголовків](#формат-документа-з-задачами), і імпорт спрацює так само.

## Як налаштувати для іншої команди

1. Записати задачі в Markdown-документ у форматі заголовків вище; без емодзі та ID `X-N.` нічого не розбереться.
2. `create_board.py --owner <org> --title "<назва>" --test-status "<п'ятий статус>"`.
3. Пройти список ручних кроків, особливо `Auto-add to project` для нового репозиторію.
4. `import_issues.py --file <документ> --repo <org>/<repo> --labels-only`, потім те саме без `--labels-only`.
5. Вставити README борди, адаптований з [process/board-and-workflow.md](../../docs/process/board-and-workflow.uk.md).

Підлаштувати під свій застосунок варто дві речі: список областей (`--areas` або `DEFAULT_AREAS` у `create_board.py`) і словник префіксів `AREA` в `import_issues.py`.

## Чому зроблено саме так

**Поле називається `Work type`, а не `Type`.** GitHub резервує `Type` для вбудованих типів issues, тож поле проєкту з такою назвою мовчки не створюється.

**`Status` переписується, а не створюється заново.** Скрипт бере id першого наявного варіанта для `Backlog`.
Саме на цьому варіанті стоїть прапорець `Default`, і на нього вказує workflow `Item added to project`; якщо його видалити, обидва зв'язки зникнуть, і кожна імпортована issue прийде без статусу.

**Імпорт не торкається Projects API.** Він створює issues і зупиняється, а борда забирає їх через власний workflow `Auto-add to project`.
Тому скрипту досить звичайного токена зі scope `repo`, але workflow має бути увімкнений, інакше issues ніде не з'являться.
