<div align="center">

[![🇬🇧 Read in English](https://img.shields.io/badge/%F0%9F%87%AC%F0%9F%87%A7%20Read-in%20English-0A3161?style=for-the-badge&labelColor=C8102E)](README.md)

### [🇬🇧 English](README.md) · 🇺🇦 **Українська**

# 📚 Mobile Team Handbook

### Інженерні практики для продуктових команд: вимоги, автотести, AI-агенти, QA, аналітика й процес — з прикладами, шаблонами й скриптами, які перевіряють себе

[![Checks](https://github.com/dsprogramming/mobile-team-handbook/actions/workflows/checks.yml/badge.svg)](https://github.com/dsprogramming/mobile-team-handbook/actions/workflows/checks.yml)
[![Platforms](https://img.shields.io/badge/platforms-iOS%20%C2%B7%20Android%20%C2%B7%20web-1575F9)](#-що-охоплює)
[![Any platform](https://img.shields.io/badge/also%20fits-web%20%C2%B7%20backend%20%C2%B7%20desktop-5C6BC0)](#-що-охоплює)
[![Areas](https://img.shields.io/badge/areas-7-7B5EA7)](#-що-охоплює)
[![Documents](https://img.shields.io/badge/documents-22-informational)](#-документи)
[![Swift](https://img.shields.io/badge/Swift-XCUITest%20%C2%B7%20Swift%20Testing-orange?logo=swift&logoColor=white)](docs/testing/README.uk.md)
[![Kotlin](https://img.shields.io/badge/Kotlin-Compose%20UI%20Test%20%C2%B7%20Espresso-7F52FF?logo=kotlin&logoColor=white)](docs/testing/README.uk.md)
[![Maestro](https://img.shields.io/badge/E2E-Maestro%20%C2%B7%20Appium-2E7D32)](docs/testing/README.uk.md)
[![Playwright](https://img.shields.io/badge/web-Playwright-2EAD33?logo=playwright&logoColor=white)](docs/testing/README.uk.md#36-а-веб)
[![Xcode](https://img.shields.io/badge/Xcode-27.2%20verified-lightgrey?logo=apple&logoColor=white)](tools/ios/README.uk.md)
[![GitHub Projects](https://img.shields.io/badge/GitHub%20Projects-boards%20%2B%20scripts-181717?logo=github)](docs/process/board-and-workflow.uk.md)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-hooks%20%C2%B7%20skills%20%C2%B7%20agents-D97757)](docs/ai/README.uk.md)
[![Codex](https://img.shields.io/badge/Codex%20CLI-rules%20%C2%B7%20agents-412991)](docs/ai/README.uk.md)
[![Language](https://img.shields.io/badge/language-English%20%C2%B7%20%D0%A3%D0%BA%D1%80%D0%B0%D1%97%D0%BD%D1%81%D1%8C%D0%BA%D0%B0-FFD500)](#-документи)
[![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)](#-стек-і-версії)
[![License](https://img.shields.io/badge/license-noncommercial-black)](LICENSE)

</div>

Довідник продуктової інженерної команди: як написати одну специфікацію, за якою перевіряють кожен клієнт, писати автотести для iOS, Android і вебу, працювати з AI-агентами так, щоб правила трималися не на пам'яті, а на перевірках, заводити баги, рахувати метрики й вести борди та задачі.

> [!NOTE]
> **🧭 Насамперед інженерний підхід, що виріс із мобільних команд — 🌐 і підходить для будь-якої платформи.**
> Вимоги, автотести, AI-агенти, баг-репорти, аналітика й борди однаково працюють для iOS, Android, вебу, бекенду й десктопу: одна специфікація для всіх клієнтів, адаптована лише там, де платформа відрізняється, і правила, що тримаються на перевірках.
> Більшість прикладів узято з мобільної роботи; в автотестах є ще й веб-приклад на Playwright з тими самими фікстурами, скрипти для iOS і розділ про мобільні вимоги прив'язані до платформи, а де платформи відрізняються, це сказано окремо.

> [!TIP]
> **🌱 Живий довідник: він постійно доповнюється й покращується.**
> Нові розділи, приклади й скрипти з'являються, щойно перевірені на реальних проєктах, а наявні уточнюються.
> Додайте репозиторій у Watch або Star, щоб стежити за змінами.

---

## 📑 Зміст

- [🧭 Що охоплює](#-що-охоплює)
- [⚠️ Що це і чим це не є](#-що-це-і-чим-це-не-є)
- [📚 Документи](#-документи)
- [🚦 З чого почати](#-з-чого-почати)
- [🧱 Побудовано на довіднику](#-побудовано-на-довіднику)
- [🔗 Пов'язані проєкти](#-повязані-проєкти)
- [🗂️ Структура](#-структура)
- [✅ Перевірки](#-перевірки)
- [📦 Стек і версії](#-стек-і-версії)
- [📄 Ліцензія](#-ліцензія)

---

## 🧭 Що охоплює

| | Сфера | Що всередині |
|---|---|---|
| 📋 | **Аналіз вимог** | Специфікація, User Story і Use Case, журнал відкритих питань, контракт API, мобільні вимоги |
| 🧪 | **Автотести** | UI- та E2E-тести для iOS і Android, веб на Playwright, моки, CI |
| 🤖 | **AI-асистована розробка** | Claude Code і Codex: правила, хуки, рев'юери й готові рецепти |
| 🐞 | **QA** | Баг-репорти і заведення багів з одного файлу однією командою |
| 📊 | **Продуктова аналітика** | Метрики, план подій, воронки й дашборди, A/B-тести |
| 🗂️ | **Процес** | Борди й статуси для кількох команд, ланцюжки PR, перехід з Trello |
| 🛠️ | **Інструменти й шаблони** | Скрипти для борди, iOS і Git; шаблони issue, PR і документів аналізу |

---

## ⚠️ Що це і чим це не є

**Це загальні поради, а не документація конкретного проєкту.**
Тут немає назв компаній, репозиторіїв, людей чи коду з закритих проєктів: усі приклади вигадані й лише показують підхід.

**Це не набір теорії.**
Кожна порада має приклад, шаблон або скрипт, який можна скопіювати, а скрипти й рецепти для AI-агентів перевіряються в CI.

**Одна функція через увесь довідник.**
Більшість розділів ідуть за однією вигаданою функцією — промокодом у кошику.
Її можна простежити від epic на борді через вимоги, контракт API й критерії для QA до баг-репорту, дашборда й A/B-тесту, і кожен документ посилається на сусідні кроки.

---

## 📚 Документи

| Розділ | Документ | Для кого |
|---|---|---|
| 📋 Аналіз | [Аналіз вимог і продуктова аналітика: огляд розділу](docs/analysis/README.uk.md) | Аналітики, PO, тімліди |
| 📋 Аналіз | [Специфікація функції: приклад на промокоді](docs/analysis/requirements/feature-spec.uk.md) | Аналітики, PO |
| 📋 Аналіз | [User Story і Use Case: приклад на промокоді](docs/analysis/requirements/user-story-and-use-case.uk.md) | Аналітики, PO, тімліди, QA |
| 📋 Аналіз | [Журнал відкритих питань до бекенду й продукту](docs/analysis/requirements/open-questions.uk.md) | Аналітики, PO, розробники |
| 📋 Аналіз | [Контракт API з погляду аналітика](docs/analysis/requirements/api-contract.uk.md) | Аналітики, розробники, Backend |
| 📋 Аналіз | [Мобільні вимоги: що відрізняє застосунок від сайту](docs/analysis/requirements/mobile-requirements.uk.md) | Аналітики, розробники, QA |
| 🧪 Тести | [UI- та E2E-тести для iOS і Android: інструменти, моки, CI](docs/testing/README.uk.md) | Розробники, QA, Backend |
| 🧪 Тести | [Рецепти: готові конфігурації та скрипти для тестів](docs/testing/recipes.uk.md) | Розробники, QA |
| 🤖 AI | [AI-асистована розробка: Claude Code і Codex у мобільному проєкті](docs/ai/README.uk.md) | Розробники, тімліди |
| 🤖 AI | [Рецепти: готові файли для Claude Code і Codex](docs/ai/recipes.uk.md) | Розробники, хто налаштовує репозиторій |
| 🐞 QA | [Баг-репорти: як їх писати і як завести всі баги регресу однією командою](docs/process/qa-bug-reports.uk.md) | QA, тімліди |
| 📊 Аналітика | [Метрики мобільного застосунку: від North Star до guardrail](docs/analysis/analytics/metrics.uk.md) | Аналітики, PO, тімліди |
| 📊 Аналітика | [План подій: що надсилає застосунок і як це перевірити](docs/analysis/analytics/tracking-plan.uk.md) | Аналітики, розробники, QA |
| 📊 Аналітика | [Воронки, когорти й дашборд після релізу](docs/analysis/analytics/funnels-and-dashboards.uk.md) | Аналітики, PO, тімліди |
| 📊 Аналітика | [A/B-тести в мобільному застосунку](docs/analysis/analytics/ab-testing.uk.md) | Аналітики, PO, розробники |
| 🗂️ Процес | [Як вести борди для кількох команд: повний процес](docs/process/board-and-workflow.uk.md) | Розробники, тімліди, QA |
| 🗂️ Процес | [Онбординг: від порожнього комп'ютера до першої задачі, з git, gh, AI-асистентом і скриптами довідника](docs/process/onboarding.uk.md) | Кожен новий учасник команди: розробники, QA, дизайнери, тімліди |
| 🗂️ Процес | [Ланцюжки PR: як вести залежні зміни, поки попередні ще на рев'ю](docs/process/stacked-prs.uk.md) | Розробники, тімліди |
| 🗂️ Процес | [Запуски CI: від червоної перевірки до її причини, з логами, звітами тестів і перезапуском](docs/process/ci-runs.uk.md) | Розробники, QA, тімліди |
| 🗂️ Процес | [Підключення проєкту: скрипти довідника у вашому репозиторії, з одним файлом налаштувань і оновленнями](docs/process/connect-a-project.uk.md) | Хто налаштовує репозиторій, тімліди |
| 🗂️ Процес | [Спільні файли: один контракт у кількох репозиторіях, порівняння копії, Git submodule, пакета, реєстру й монорепозиторію](docs/process/shared-files.uk.md) | Розробники, архітектори, тімліди |
| 🗂️ Процес | [Приклад: підключення RouteReady і злиття одинадцяти pull requests, зі справжнім виведенням](docs/process/example-routeready.uk.md) і [те саме як сторінка з покроковим переглядом](https://dsprogramming.github.io/mobile-team-handbook/uk/) | Хто налаштовує репозиторій, тімліди |
| 🗂️ Процес | [Безпека репозиторію й процес рев'ю: rulesets, pull requests, підписані коміти, закріплені actions і модель загроз](docs/process/repository-security.uk.md) | Тімліди, розробники, хто налаштовує репозиторій |
| 🗂️ Процес | [Перехід команди з Trello на GitHub Projects](docs/process/trello-to-github.uk.md) | Команди на Trello, тімліди |
| 🛠️ Інструменти | [Скрипти для борди: створити борду, імпортувати беклог, завести баги з файлу, отримати звіт](tools/board/README.uk.md) | Тімліди, хто налаштовує борду; усі, хто заводить задачі |
| 🛠️ Інструменти | [Скрипти для iOS-проєкту: збирання, тести, правила, межі шарів](tools/ios/README.uk.md) | iOS-розробники, тімліди, хто налаштовує CI |
| 🛠️ Інструменти | [Скрипти для Android-проєкту: перевірки, тести на пристрої, Maestro](tools/android/README.uk.md) | Android-розробники, тімліди, хто налаштовує CI |
| 📝 Шаблони | [Шаблони issue, PR і документів аналізу](docs/templates/README.uk.md) | Усі, хто налаштовує репозиторій; аналітики |

---

## 🚦 З чого почати

- **Кожен новий у команді:** [onboarding.md](docs/process/onboarding.uk.md) — інструменти, доступ до GitHub, репозиторії, AI-асистент і перший безпечний запуск скрипта.
- **Хочете скрипти у власному проєкті:** [connect-a-project.md](docs/process/connect-a-project.uk.md) — завантажте один файл, і він принесе вибрані папки та згодом їх оновить.
- **Розробник:** [контракт API](docs/analysis/requirements/api-contract.uk.md), [тести](docs/testing/README.uk.md) і [AI-асистована розробка](docs/ai/README.uk.md), далі правила іменування в [board-and-workflow.md](docs/process/board-and-workflow.uk.md), [ланцюжки PR](docs/process/stacked-prs.uk.md), [що робити, коли CI червоний](docs/process/ci-runs.uk.md) і розділ «Як вести задачі» в [trello-to-github.md](docs/process/trello-to-github.uk.md).
- **QA:** [qa-bug-reports.md](docs/process/qa-bug-reports.uk.md) — як писати баг-репорт і як завести всі баги регресу однією командою, далі «Інструкція для QA» в [board-and-workflow.md](docs/process/board-and-workflow.uk.md).
- **Аналітик або PO:** огляд [analysis/README.md](docs/analysis/README.uk.md), далі [специфікація](docs/analysis/requirements/feature-spec.uk.md), [User Story і Use Case](docs/analysis/requirements/user-story-and-use-case.uk.md) і приклад epic у [board-and-workflow.md](docs/process/board-and-workflow.uk.md).
- **Дизайнер:** розділ «Дизайн-команда» в [board-and-workflow.md](docs/process/board-and-workflow.uk.md#дизайн-команда) — статуси, дизайн-задача та її Definition of Done, далі [шаблон epic](docs/templates/analysis/epic.md).
- **Тімлід:** увесь [board-and-workflow.md](docs/process/board-and-workflow.uk.md), особливо ролі, ритуали, WIP-ліміти й рекомендація щодо Jira, GitLab чи GitHub; далі [AI-асистована розробка](docs/ai/README.uk.md), якщо команда працює з AI-агентами.

---

## 🧱 Побудовано на довіднику

Тут лише публічні проєкти, які використовують скрипти або метод довідника.
Довідник також використовують у кількох приватних репозиторіях, зокрема у волонтерських проєктах, яких немає в цьому списку.

[Підключення проєкту](docs/process/connect-a-project.uk.md) пояснює, як узяти скрипти у свій репозиторій, а [реальний приклад](docs/process/example-routeready.uk.md) показує це на двох із цих проєктів.

| Проєкт | Що показує | Що бере з довідника |
|---|---|---|
| [RouteReady](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code) | iOS-клієнт тієї самої специфікації: Claude Code з хуками, рев'юерами й вартовим архітектури з `--self-test` | Скрипти для ланцюжків PR і звітів CI |
| [RouteReady for the web](https://github.com/dsprogramming/typescript-server-driven-onboarding-playwright) | Одна задокументована специфікація на другому клієнті: порт iOS-застосунку на TypeScript, кожна задокументована поведінка простежена до свого Playwright-тесту в Chromium, Firefox і WebKit, керований робочий простір Claude Code і [живе демо](https://dsprogramming.github.io/typescript-server-driven-onboarding-playwright/) | Метод, без скриптів: одна специфікація для всіх клієнтів, спільні ідентифікатори для тестів і налаштування AI-агента |
| [RouteReady for Android](https://github.com/dsprogramming/kotlin-compose-server-driven-onboarding-maestro) | Та сама специфікація на третьому клієнті: Kotlin і Jetpack Compose у восьми модулях Gradle, з JVM-тестами, Compose-тестами та сценаріями Maestro у CI | Ті самі скрипти й скрипти для Android: швидка перевірка, тести на пристрої, Maestro і перевірка релізного APK |
| [RouteReady for macOS](https://github.com/dsprogramming/macos-cpp-appkit-server-driven-onboarding) 🚧 | Нативний застосунок для Mac у розробці: переносне ядро на C++23 з тестами й екрани на AppKit | Скрипти для ланцюжків PR, звітів CI і перевірених копій спільних файлів |
| [Appium Multiplatform E2E](https://github.com/dsprogramming/appium-multiplatform-e2e) | Один набір із 16 шляхів користувача для застосунків iOS, Android і web, написаний на Java, Kotlin, Python, TypeScript, Ruby і C#, зі скриптом, який доводить, що жодна мова нічого не пропустила, і однією командою для запуску на комп'ютері чи на GitHub | Скрипти для звітів CI |
| [QA bug reports demo](https://github.com/dsprogramming/qa-bug-reports-demo) | Баги з одного Markdown-файлу заводяться на GitHub однією командою, з полями борди | Скрипти для борди, форма бага й посібник для QA |

---

## 🔗 Пов'язані проєкти

<!-- product-map:start, written by product/map.mjs of server-driven-app-contracts -->
> 🌍 **One product on every platform:** [iOS](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code) · [Android](https://github.com/dsprogramming/kotlin-compose-server-driven-onboarding-maestro) · [Web](https://github.com/dsprogramming/typescript-server-driven-onboarding-playwright) · [macOS](https://github.com/dsprogramming/macos-cpp-appkit-server-driven-onboarding) 🚧 · Windows, Linux and a server 📋<br/>
> **What they share:** [one contract](https://github.com/dsprogramming/server-driven-app-contracts) · [one Appium suite](https://github.com/dsprogramming/appium-multiplatform-e2e) in Java, Kotlin, Python, TypeScript, Ruby and C# · **the Mobile Team Handbook (this repository)**<br/>
> **[See the whole product →](https://github.com/dsprogramming/server-driven-app-contracts#-the-whole-product)**
<!-- product-map:end -->

Інші публічні проєкти автора, де ті самі підходи працюють у реальному коді:

| Проєкт | Що показує |
|---|---|
| [Server-Driven App Contracts](https://github.com/dsprogramming/server-driven-app-contracts) | Один контракт між сервером і кожним застосунком: JSON Schema, приклади з очікуваним результатом і невелика еталонна програма |
| [spec-to-project](https://github.com/dsprogramming/spec-to-project) | Специфікація в Markdown стає зібраним Xcode- або Android-проєктом однією командою |
| [RestaurantReservation](https://github.com/dsprogramming/claude-code-swiftui-ddd-restaurant-reservation) | Специфікація, доменна модель, журнал рішень і перевірка Definition of Done субагентом |
| [Pagination & Async Images](https://github.com/dsprogramming/swiftui-pagination-async-images) | Те саме налаштування для Codex CLI, з тестами хуків і правил |

---

## 🗂️ Структура

```
mobile-team-handbook/
├── AGENTS.md              ← правила для кожного агента
├── CLAUDE.md              ← імпортує AGENTS.md
├── README.md              ← англійською; кожен документ має українську пару foo.uk.md поруч
├── README.uk.md
├── LICENSE                ← коротко: яка ліцензія для яких файлів
├── SECURITY.md            ← як повідомити про вразливість
├── docs/                  ← документи: процес, вимоги й аналітика, AI, тести, шаблони
│   ├── TERMINOLOGY.md     ← правила перекладу і словник термінів англійською та українською
│   ├── ROADMAP.md         ← розділи, заплановані далі
│   ├── process/
│   │   ├── trello-to-github.md
│   │   ├── board-and-workflow.md
│   │   ├── ci-runs.md          ← червона перевірка: пошук запуску, логи, звіти тестів, перезапустити чи виправити
│   │   ├── connect-a-project.md  ← скрипти у власному репозиторії: модулі, налаштування, оновлення
│   │   ├── example-routeready.md  ← справжній проєкт: підключення і злиття одинадцяти PR
│   │   ├── onboarding.md       ← перший день: інструменти, доступ до GitHub, репозиторії, AI-асистент
│   │   ├── qa-bug-reports.md   ← посібник QA: баг-репорт і заведення багів з файлу
│   │   ├── repository-security.md  ← rulesets, PR з позначкою AI, підписані коміти, закріплені actions, моделі загроз
│   │   ├── shared-files.md     ← один контракт у кількох репозиторіях: варіанти, рекомендація, скрипт
│   │   ├── stacked-prs.md      ← ланцюжки PR: гілка з верхівки, Related замість Closes, злиття знизу
│   │   └── images/             ← картинки для гайдів
│   ├── analysis/
│   │   ├── README.md      ← огляд: аналіз вимог і продуктова аналітика, шлях однієї функції
│   │   ├── requirements/
│   │   │   ├── feature-spec.md
│   │   │   ├── user-story-and-use-case.md
│   │   │   ├── open-questions.md
│   │   │   ├── api-contract.md
│   │   │   └── mobile-requirements.md
│   │   └── analytics/
│   │       ├── metrics.md
│   │       ├── tracking-plan.md
│   │       ├── funnels-and-dashboards.md
│   │       └── ab-testing.md
│   ├── ai/
│   │   ├── README.md      ← стаття: Claude Code і Codex, шість механізмів, робочий цикл, перевірки
│   │   └── recipes.md     ← готові файли: AGENTS.md і CLAUDE.md, settings.json, хуки, команди, рев'юер і автор тестів, Codex
│   ├── testing/
│   │   ├── README.md      ← стаття: інструменти, моки, CI, рекомендація
│   │   └── recipes.md     ← готові конфігурації та скрипти
│   └── templates/
│       ├── README.md
│       ├── bug-report.md
│       ├── pull_request_template.md
│       ├── threat-model.md
│       ├── ISSUE_TEMPLATE/
│       │   ├── bug.yml
│       │   ├── feature.yml
│       │   ├── design.yml
│       │   └── config.yml
│       └── analysis/      ← специфікація, журнал питань, план подій, картка A/B-тесту
│           ├── epic.md
│           ├── feature-spec.md
│           ├── open-questions.md
│           ├── tracking-plan.md
│           └── ab-test.md
├── site/                  ← публічна сторінка з прикладом RouteReady, англійською та українською
├── tools/
│   ├── handbook.py        ← підключає проєкт до скриптів і оновлює їх
│   ├── handbook_config.py ← читає handbook.toml проєкту
│   ├── hb                 ← короткі назви скриптів: hb chain, hb merge, hb ci, hb vendor
│   ├── VERSION
│   ├── android/           ← швидка перевірка, тести на пристрої, Maestro, debug-код у release
│   │   ├── README.md
│   │   ├── config.example.sh  common.sh
│   │   ├── verify.sh  check-apk.sh
│   │   └── device-tests.sh  maestro.sh
│   ├── board/
│   │   ├── README.md
│   │   ├── create_board.py
│   │   ├── import_issues.py
│   │   ├── board_report.py
│   │   ├── set_status.py
│   │   ├── create_issues.py
│   │   ├── create_epic.py
│   │   ├── example-backlog.md
│   │   ├── example-bugs.md
│   │   └── example-epic.md
│   ├── ci/
│   │   ├── runs.py            ← запуски CI: поточний, останній, чому впав, список і запуск вручну
│   │   └── junit_failures.py  ← тести, що впали, із завантажених JUnit-звітів
│   ├── git/
│   │   └── chain.py       ← ланцюжок відкритих PR, верхівка, злиття
│   ├── ios/               ← збирання, тести, правила на доданих рядках, межі шарів, verify
│   │   ├── README.md
│   │   ├── config.example.sh  common.sh  simulator.sh
│   │   ├── build.sh  classify-warnings.sh  test.sh
│   │   ├── check-diff.sh  check-diff.rules
│   │   ├── check-layers.sh  layers.rules
│   │   └── verify.sh
│   └── vendor/
│       └── vendor.py      ← копія файлів із тегу іншого репозиторію та її перевірка
├── ci/                    ← перевірки самого довідника: посилання, самотести скриптів, рецепти
│   ├── README.md
│   ├── run-all.sh
│   ├── check_android_tools.py
│   ├── check_ios_settings.sh
│   ├── check_links.py
│   ├── check_recipes.py
│   ├── check_sentences.py
│   └── check_translations.py
└── .github/
    ├── workflows/checks.yml
    ├── dependabot.yml
    └── pull_request_template.md
```

Заплановані розділи — у [дорожній карті](docs/ROADMAP.uk.md).

---

## ✅ Перевірки

Довідник перевіряє себе так само, як радить командам: `ci/run-all.sh` локально і в CI на кожен PR.
Посилання й якорі, одне речення на рядок, пари англійських і українських документів, синтаксис і самотести всіх скриптів, а також файли з [рецептів для AI-агентів](docs/ai/recipes.uk.md), які збираються в тимчасовий проєкт і запускаються.
Деталі — у [ci/README.md](ci/README.uk.md).

---

## 📦 Стек і версії

| Що | Вибір |
|---|---|
| Борди | GitHub Projects; є порівняння з Jira, GitLab і Trello |
| iOS-тести | XCUITest для UI, Swift Testing і XCTest для юніт-тестів |
| Android-тести | Compose UI Test і Espresso |
| Крос-платформні E2E | Maestro як рекомендований вибір, Appium як альтернатива; WireMock для моків мережі |
| Веб-тести | Playwright з моками через `page.route` на тих самих фікстурах |
| Xcode | 27.2, на ньому перевірено [скрипти для iOS](tools/ios/README.uk.md) на реальному проєкті |
| Shell | bash 3.2, який є в macOS; `shellcheck` без попереджень |
| Python | 3.11+ для перевірок у `ci/`, 3.9+ для скриптів у `tools/`; **лише стандартна бібліотека** — жодного стороннього пакета |
| GitHub | `gh` CLI для скриптів борди, ланцюжка PR і запусків CI |
| AI-агенти | Claude Code (AGENTS.md, який імпортує CLAUDE.md, хуки, навички, субагенти) і Codex CLI (AGENTS.md, правила, агенти) |
| CI | GitHub Actions на Ubuntu, [один скрипт](ci/run-all.sh) локально і в CI |
| Мови | Англійська й українська, з перемикачем мови в кожному документі й [словником термінів](docs/TERMINOLOGY.md) |
| Залежності | немає |

---

## 📄 Ліцензія

[Некомерційна ліцензія](LICENSE) © 2026 Oleksandr Abakumov

Питання й пропозиції — пишіть: [oleksandr.abakumov@icloud.com](mailto:oleksandr.abakumov@icloud.com)
