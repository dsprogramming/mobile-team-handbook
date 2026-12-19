# Безпека репозиторію й процес рев'ю

[English](repository-security.md) · **Українська**

> **Це загальний процес, а не правила конкретного проєкту.**
> Назви репозиторіїв, гілок і перевірок у прикладах вигадані.

Репозиторій — місце, де зміна стає видимою й постійною, тож правила, які його захищають, належать процесу, а не пам'яті.
Цей документ описує налаштування репозиторію й звички рев'ю, які тримають зміни переглянутими, відстежуваними й достовірними, з AI-агентом або без нього.
Кожен розділ закінчується перевіркою, яку людина може виконати.

## Гілка main під ruleset

Мінімальний захист — це ruleset на `main`.
Він забороняє видалення гілки й force push, тримає історію лінійною, пропускає зміни лише через pull request, вимагає пройдених перевірок CI і підписаних комітів.
Ruleset — це налаштування GitHub, а не файл у репозиторії, тож людина змінює його по одному кроку й перевіряє результат після кожного кроку.

**Перевірка.** Прямий push у `main` відхилено, force push відхилено, а єдиний шлях у `main` — pull request із зеленими перевірками.

## Pull request навіть для однієї людини

Pull request — не лише для команд: для одного розробника він фіксує, що саме перевірено, запускає CI до злиття й лишає слід рев'ю.
Опис каже, що змінилося, як це перевірено й які ризики лишилися.
Автор зливає після зелених обов'язкових перевірок і, для суттєвої зміни, після того, як рев'юер її переглянув.

**Перевірка.** Кожна зміна, зокрема правка в один рядок, приходить через pull request, опис якого каже, що перевірено.

## Позначка AI у pull request

Шаблон pull request має розділ **AI assistance**: що робив агент, які файли він змінив і що людина перевірила сама.
Розділ заповнюють, навіть коли агент не брав участі: `No AI assistance` — валідна відповідь.
Читач має бачити, де закінчилася робота агента й почалося рев'ю людини.

**Перевірка.** [Шаблон pull request](../templates/pull_request_template.md) має розділ AI assistance, а свіжий pull request називає і роботу агента, і перевірку людини.

## Підписані коміти й теги

Коміти й теги підписують SSH-ключем, щоб кожен міг перевірити, хто їх зробив.
Той самий публічний ключ додають на GitHub як **Signing Key** у Settings → SSH and GPG keys → New SSH key → Key type: Signing Key.

```bash
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
git config --global tag.gpgsign true
```

**Перевірка.** `git log --show-signature -1` показує добрий підпис, а GitHub позначає коміт як verified.

## Actions закріплені на SHA коміту

Workflow, що посилається на `actions/checkout@v7`, іде за тегом, який можна пересунути.
Кожен `uses:` називає повний SHA коміту з версією в коментарі: `uses: actions/checkout@<sha> # v7`.
SHA читають із тегу:

```bash
gh api repos/actions/checkout/commits/v7 --jq .sha
```

**Перевірка.** Жоден workflow не містить `uses:` з тегом версії; кожна дія називає повний SHA і коментар із версією.

## Dependabot тримає закріплення свіжими

Dependabot стежить за `github-actions` і менеджером пакетів проєкту та щотижня відкриває pull request.
Dependabot відкриває pull request для закріпленої дії, коли в тому самому рядку є коментар із версією.
Він не створює Dependabot alerts для дій, закріплених на SHA, тож оновлення версій тримають ці закріплення свіжими.

**Перевірка.** `.github/dependabot.yml` існує, а pull request-и Dependabot з'являються для actions і залежностей.

## SECURITY.md і приватне повідомлення про вразливості

`SECURITY.md` каже, як повідомити про вразливість і що команда обіцяє: контакт, очікувану відповідь і межі.
Приватне повідомлення про вразливості (Private vulnerability reporting) увімкнено в налаштуваннях репозиторію, тож дослідник може повідомити без публічного issue.

**Перевірка.** Той, хто повідомляє, знаходить `SECURITY.md` і може відкрити приватне повідомлення, а репозиторій не просить публічного issue.

## Мінімальні права у workflow

Кожен workflow починається з `permissions: contents: read` і дає більше лише тому job, якому це потрібно, з коментарем, чому.
Workflow, який має опублікувати реліз, отримує право на запис лише в тому job, а не на весь workflow.

**Перевірка.** Кожен workflow оголошує `permissions` на верхньому рівні, а ширший дозвіл з'являється лише в job, якому він потрібен.

## Стабільне ім'я обов'язкової перевірки

Ruleset вимагає перевірку за іменем, тож ім'я job не має змінюватися від входів workflow.
Ім'я на кшталт `Verify on ${{ inputs.runner }}` зникає, коли змінюється runner; стале ім'я на кшталт `Gate` лишається.

**Перевірка.** Обов'язкова перевірка має однакове ім'я в кожному прогоні, зокрема в ручних запусках з іншими входами.

## Модель загроз для всього публічного

Публічний сайт, API або застосунок має модель загроз на одну сторінку: активи, хто може атакувати, як він атакував би й що захищає кожен актив.
Команда явно приймає ризики, що лишилися, і називає власника й дату перегляду.
Шаблон — [threat-model.md](../templates/threat-model.md).

**Перевірка.** Кожен публічний репозиторій має модель загроз, яка називає активи, тих, хто атакує, шляхи атаки й засоби захисту, а кожен прийнятий ризик має власника.

## Застосування налаштувань

Не кожному репозиторію потрібен одразу весь набір.
Репозиторій-документація з одним супровідником найбільше виграє від дешевих засобів: `SECURITY.md`, приватного повідомлення про вразливості, actions, закріплених на SHA, і Dependabot.
Ruleset із pull request і підписаними комітами має сенс, коли репозиторій стає доказом готовності, отримує зовнішні внески або має кількох супровідників.

Команди нижче припускають, що GitHub CLI залогінений як адміністратор; замініть `<owner>` і `<repo>` на власника й назву репозиторію.
Запускайте по одній команді й перевіряйте результат перед наступною.

```bash
# Dependabot alerts: warn about known vulnerabilities in dependencies.
gh api -X PUT repos/<owner>/<repo>/vulnerability-alerts

# Dependabot security updates: open pull requests that fix those vulnerabilities.
gh api -X PUT repos/<owner>/<repo>/automated-security-fixes

# Check the security updates setting; expect "enabled".
gh api repos/<owner>/<repo> --jq '.security_and_analysis.dependabot_security_updates.status'

# Private vulnerability reporting: a researcher can report without a public issue.
gh api -X PUT repos/<owner>/<repo>/private-vulnerability-reporting

# Check private vulnerability reporting; expect true.
gh api repos/<owner>/<repo>/private-vulnerability-reporting --jq .enabled

# Check the ruleset after creating it in Settings -> Rules -> Rulesets -> New branch ruleset.
gh api repos/<owner>/<repo>/rulesets --jq '.[] | "\(.name) \(.enforcement)"'

# Sign commits and tags with an SSH key, once per machine.
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
git config --global tag.gpgsign true

# After adding the public key to GitHub as a Signing Key, check a new commit; expect G.
git log -1 --format='%G? %GS'
```

Файл `.github/dependabot.yml` відповідає за планові оновлення версій; команди вище — за попередження й оновлення безпеки.

Ruleset у браузері має такі поля:

- ім'я `main`, enforcement Active, порожній bypass list і гілка за замовчуванням як ціль;
- Restrict deletions, Block force pushes, Require linear history і Require signed commits;
- Require a pull request before merging з 0 обов'язкових схвалень;
- Require status checks to pass з ім'ям job із CI, а також Require branches to be up to date.

У цьому репозиторії job називається `Links, scripts and recipes` у [checks.yml](../../.github/workflows/checks.yml).
Скопіюйте [pull_request_template.md](../templates/pull_request_template.md) у `.github/pull_request_template.md`, щоб кожен pull request мав розділ AI assistance.
Поля докладніше описано в розділі [Гілка main під ruleset](#гілка-main-під-ruleset).
