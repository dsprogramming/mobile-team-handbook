# Приклад: підключення RouteReady і злиття трьох pull requests

[English](example-routeready.md) · **Українська**

> **Це справжній приклад, а не вигаданий.**
> [RouteReady](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code) — iOS-застосунок із відкритим кодом; команди та їхнє виведення записано 23 грудня 2026 року з версією скриптів 0.6.0.
> Довгі рядки скорочено, пропуски позначено знаком `…`.

У проєкті було три відкриті pull requests, кожен стояв на попередньому.
Ця сторінка показує, як у нього додали скрипти довідника і як одна команда злила весь ланцюжок у `main`.
Той самий приклад із покроковим переглядом злиття: [сторінка довідника](https://dsprogramming.github.io/mobile-team-handbook/uk/).

## Коротко

| Було | Стало |
|---|---|
| ![Було: три відкриті pull requests, кожен стоїть на попередньому, і лише перший націлено на main](images/chain-before.svg) | ![Стало: усі три pull requests злито в main, відкритих немає](images/chain-after.svg) |

- Три pull requests, п'ять підтверджень і 25 секунд від першого злиття до останнього.
- Злиття запускає людина й відповідає `y` перед кожною зміною; між ними скрипт перевіряє стан на GitHub.
- Результат можна побачити самостійно: [PR 1](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code/pull/1), [PR 2](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code/pull/2) і [PR 3](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code/pull/3).

## Встановлення

Потрібні Git, Python 3.9 або новіший і [GitHub CLI](https://cli.github.com), у який ви вже увійшли через `gh auth login`.
Цю частину повторено на копії проєкту, взятій до підключення.
Усі налаштування й модулі описує [Підключення проєкту](connect-a-project.uk.md).

**Завантажте один файл** в окремій гілці; решту він візьме сам з останнього випуску:

```bash
git switch -c add-handbook
gh release download --repo dsprogramming/mobile-team-handbook --pattern handbook.py
```

**Подивіться план.**
Поки що нічого не записано:

```bash
python3 handbook.py init --modules git,ci --dry-run
```

```text
Connecting dsprogramming/swiftui-uikit-… to the handbook 0.6.0

  + add    handbook.toml
  + add    Scripts/handbook/README.md
  + add    Scripts/handbook/ci/junit_failures.py
  + add    Scripts/handbook/ci/runs.py
  + add    Scripts/handbook/git/chain.py
  + add    Scripts/handbook/handbook.py
  + add    Scripts/handbook/handbook_config.py
  + add    Scripts/handbook/hb
…
Dry run: nothing was changed.
```

**Підключіть.**
Та сама команда без `--dry-run` чекає на вашу відповідь:

```bash
python3 handbook.py init --modules git,ci
```

```text
…
Write these files? [y/N] y

handbook.py moved to Scripts/handbook/handbook.py

Done. Check the result with `git status` and send it as an ordinary pull request.
…
```

**Перевірте.**
Кожен рядок має починатися з `ok`:

```bash
Scripts/handbook/hb doctor
```

```text
  ok   handbook.toml is readable
  ok   python3 is 3.9 or newer
  ok   the installed files are in place
  ok   gh is installed
  ok   gh is signed in
  ok   the repository dsprogramming/swiftui-uikit-… opens

The project is ready.
```

**Надішліть звичайним pull request.**
Його націлюють на верхівку ланцюжка, а якщо ланцюжка ще немає, то на `main`:

```bash
git add handbook.toml Scripts/handbook
git commit -m "Connect the project to the handbook scripts"
git push -u origin add-handbook
gh pr create --base main --fill
```

У RouteReady вже була папка `Scripts`, тому скрипти потрапили в неї; в інших проєктах шлях буде `scripts/handbook`.

## Що відкрито і що буде зроблено

Обидві команди лише читають GitHub, тож їх можна запускати будь-коли.

```bash
Scripts/handbook/hb chain
```

```text
main
└─ #1 add-handbook  Connect the project to the handbook scripts
   └─ #2 design-system-5.0  Apply design 5.0 with layouts for iPhone, …
      └─ #3 update-handbook  Update the handbook to 0.5.0 and run CI …

Tip: update-handbook (#3). New work starts from it, and its PR targets it:
…
Merge order, bottom first: #1 → #2 → #3
```

`plan` друкує команди, які виконає злиття:

```bash
Scripts/handbook/hb plan
```

```text
Merge plan for dsprogramming/swiftui-uikit-…: 3 PR(s) into main. Nothing has been run.
…
1. #1 Connect the project to the handbook scripts

  gh pr merge 1 --repo … --merge
  gh pr edit 2 --repo … --base main
  gh pr view 2 --repo … --json baseRefName,changedFiles,mergeable

2. #2 Apply design 5.0 with layouts for iPhone, iPhone Duo, and iPad

  gh pr merge 2 --repo … --merge
  gh pr edit 3 --repo … --base main
  gh pr view 3 --repo … --json baseRefName,changedFiles,mergeable

3. #3 Update the handbook to 0.5.0 and run CI on an older Mac

  gh pr merge 3 --repo … --merge
…
```

## Злиття

```bash
Scripts/handbook/hb merge
```

```text
dsprogramming/swiftui-uikit-…: #1 → #2 → #3 into main.
#3 is green.

1/3  #1 Connect the project to the handbook scripts

  gh pr merge 1 --repo … --merge --match-head-commit 67fb24f…

Run it? [y/N] y
#1 is merged.

  gh pr edit 2 --repo … --base main

Run it? [y/N] y
#2 now targets main.
…
3/3  #3 Update the handbook to 0.5.0 and run CI on an older Mac

  gh pr merge 3 --repo … --merge --match-head-commit 1fef42a…

Run it? [y/N] y
#3 is merged.

Done: #1, #2, #3 merged into main. Check its CI:
…
```

Найважливіший момент настає одразу після першого злиття:

![Перший pull request уже в main, але другий ще націлено на його стару гілку](images/chain-retarget.svg)

Перший pull request уже в `main`, але другий ще націлено на його стару гілку.
Якби його злили зараз, GitHub показав би «Merged», а код не потрапив би в `main`.
Тому скрипт спершу переводить його на `main` і перевіряє, що кількість змінених файлів лишилася та сама.

Якщо репозиторій сам видаляє злиті гілки, цей крок не потрібен: GitHub переводить наступний pull request сам, а скрипт лише перевіряє його.

Що скрипт перевіряє перед початком і що робити, якщо він зупинився посередині: [Дати скрипту злити ланцюжок](stacked-prs.uk.md#дати-скрипту-злити-ланцюжок).
