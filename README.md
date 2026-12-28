<div align="center">

[![🇺🇦 Читати українською](https://img.shields.io/badge/%F0%9F%87%BA%F0%9F%87%A6%20%D0%A7%D0%B8%D1%82%D0%B0%D1%82%D0%B8-%D1%83%D0%BA%D1%80%D0%B0%D1%97%D0%BD%D1%81%D1%8C%D0%BA%D0%BE%D1%8E-FFD500?style=for-the-badge&labelColor=0057B7)](README.uk.md)

### 🇬🇧 **English** · [🇺🇦 Українська](README.uk.md)

# 📚 Mobile Team Handbook

### Engineering practices for product teams: requirements, automated tests, AI agents, QA, analytics and process — with examples, templates and scripts that check themselves

[![Checks](https://github.com/dsprogramming/mobile-team-handbook/actions/workflows/checks.yml/badge.svg)](https://github.com/dsprogramming/mobile-team-handbook/actions/workflows/checks.yml)
[![Platforms](https://img.shields.io/badge/platforms-iOS%20%C2%B7%20Android%20%C2%B7%20web-1575F9)](#-what-it-covers)
[![Any platform](https://img.shields.io/badge/also%20fits-web%20%C2%B7%20backend%20%C2%B7%20desktop-5C6BC0)](#-what-it-covers)
[![Areas](https://img.shields.io/badge/areas-7-7B5EA7)](#-what-it-covers)
[![Documents](https://img.shields.io/badge/documents-22-informational)](#-documents)
[![Swift](https://img.shields.io/badge/Swift-XCUITest%20%C2%B7%20Swift%20Testing-orange?logo=swift&logoColor=white)](docs/testing/README.md)
[![Kotlin](https://img.shields.io/badge/Kotlin-Compose%20UI%20Test%20%C2%B7%20Espresso-7F52FF?logo=kotlin&logoColor=white)](docs/testing/README.md)
[![Maestro](https://img.shields.io/badge/E2E-Maestro%20%C2%B7%20Appium-2E7D32)](docs/testing/README.md)
[![Playwright](https://img.shields.io/badge/web-Playwright-2EAD33?logo=playwright&logoColor=white)](docs/testing/README.md#36-and-the-web)
[![Xcode](https://img.shields.io/badge/Xcode-27.2%20verified-lightgrey?logo=apple&logoColor=white)](tools/ios/README.md)
[![GitHub Projects](https://img.shields.io/badge/GitHub%20Projects-boards%20%2B%20scripts-181717?logo=github)](docs/process/board-and-workflow.md)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-hooks%20%C2%B7%20skills%20%C2%B7%20agents-D97757)](docs/ai/README.md)
[![Codex](https://img.shields.io/badge/Codex%20CLI-rules%20%C2%B7%20agents-412991)](docs/ai/README.md)
[![Language](https://img.shields.io/badge/language-English%20%C2%B7%20%D0%A3%D0%BA%D1%80%D0%B0%D1%97%D0%BD%D1%81%D1%8C%D0%BA%D0%B0-FFD500)](#-documents)
[![Dependencies](https://img.shields.io/badge/dependencies-0-brightgreen)](#-stack-and-versions)
[![License](https://img.shields.io/badge/license-noncommercial-black)](LICENSE)

</div>

A handbook for a product engineering team: how to write one specification that every client is tested against, write automated tests for iOS, Android and the web, work with AI agents so that the rules rest on checks rather than on memory, file bugs, measure metrics, and run boards and tasks.

> [!NOTE]
> **🧭 An engineering approach first, grown out of mobile teams — 🌐 and it fits any platform.**
> Requirements, automated tests, AI agents, bug reports, analytics and boards work the same way for iOS, Android, web, backend and desktop: one specification for every client, adapted only where a platform differs, and rules that rest on checks.
> Most examples come from mobile work; the tests also have a web example on Playwright with the same fixtures, the iOS scripts and the chapter on mobile requirements are platform-specific, and where platforms differ, the text says so.

> [!TIP]
> **🌱 A living handbook: it is constantly being extended and improved.**
> New chapters, examples and scripts are added as they prove themselves in real projects, and existing ones are refined.
> Watch or star the repository to follow the changes.

---

## 📑 Contents

- [🧭 What it covers](#-what-it-covers)
- [⚠️ What this is and what it is not](#-what-this-is-and-what-it-is-not)
- [📚 Documents](#-documents)
- [🚦 Where to start](#-where-to-start)
- [🧱 Built with the handbook](#-built-with-the-handbook)
- [🔗 Related projects](#-related-projects)
- [🗂️ Structure](#-structure)
- [✅ Checks](#-checks)
- [📦 Stack and versions](#-stack-and-versions)
- [📄 License](#-license)

---

## 🧭 What it covers

| | Area | What is inside |
|---|---|---|
| 📋 | **Requirements analysis** | Feature specification, User Story and Use Case, open questions log, API contract, mobile requirements |
| 🧪 | **Automated tests** | UI and E2E tests for iOS and Android, the web on Playwright, mocks, CI |
| 🤖 | **AI-assisted development** | Claude Code and Codex: rules, hooks, reviewers and ready-made recipes |
| 🐞 | **QA** | Bug reports, and filing every bug from one file with one command |
| 📊 | **Product analytics** | Metrics, tracking plan, funnels and dashboards, A/B tests |
| 🗂️ | **Process** | Boards and statuses for several teams, stacked pull requests, moving from Trello |
| 🛠️ | **Tools and templates** | Scripts for the board, iOS and Git; templates for issues, PRs and analysis documents |

---

## ⚠️ What this is and what it is not

**It is general advice, not the documentation of a particular project.**
There are no names of companies, repositories, people or code from closed projects: every example is invented and only shows the approach.

**It is not a collection of theory.**
Every piece of advice comes with an example, a template or a script you can copy, and the scripts and the recipes for AI agents are tested in CI.

**One feature runs through the whole handbook.**
Most chapters follow one invented feature — a promo code in the cart.
You can trace it from the epic on the board through the requirements, the API contract and the acceptance criteria for QA to the bug report, the dashboard and the A/B test, and every document links to the neighbouring steps.

---

## 📚 Documents

| Area | Document | For whom |
|---|---|---|
| 📋 Requirements & analytics | [Requirements analysis and product analytics: overview](docs/analysis/README.md) | Analysts, PO, team leads |
| 📋 Requirements | [Feature specification: the promo code example](docs/analysis/requirements/feature-spec.md) | Analysts, PO |
| 📋 Requirements | [User Story and Use Case: the promo code example](docs/analysis/requirements/user-story-and-use-case.md) | Analysts, PO, team leads, QA |
| 📋 Requirements | [Log of open questions for the backend and product](docs/analysis/requirements/open-questions.md) | Analysts, PO, developers |
| 📋 Requirements | [The API contract from the analyst's point of view](docs/analysis/requirements/api-contract.md) | Analysts, developers, backend |
| 📋 Requirements | [Mobile requirements: what sets an app apart from a website](docs/analysis/requirements/mobile-requirements.md) | Analysts, developers, QA |
| 🧪 Tests | [UI and E2E tests for iOS and Android: tools, mocks, CI](docs/testing/README.md) | Developers, QA, backend |
| 🧪 Tests | [Recipes: ready-made test configurations and scripts](docs/testing/recipes.md) | Developers, QA |
| 🤖 AI | [AI-assisted development: Claude Code and Codex in a mobile project](docs/ai/README.md) | Developers, team leads |
| 🤖 AI | [Recipes: ready-made files for Claude Code and Codex](docs/ai/recipes.md) | Developers who set up the repository |
| 🐞 QA | [Bug reports: how to write them and how to file a whole regression run with one command](docs/process/qa-bug-reports.md) | QA, team leads |
| 📊 Product analytics | [Mobile app metrics: from North Star to guardrail](docs/analysis/analytics/metrics.md) | Analysts, PO, team leads |
| 📊 Product analytics | [Tracking plan: what the app sends and how to verify it](docs/analysis/analytics/tracking-plan.md) | Analysts, developers, QA |
| 📊 Product analytics | [Funnels, cohorts and the dashboard after the release](docs/analysis/analytics/funnels-and-dashboards.md) | Analysts, PO, team leads |
| 📊 Product analytics | [A/B tests in a mobile app](docs/analysis/analytics/ab-testing.md) | Analysts, PO, developers |
| 🗂️ Process | [Running boards for several teams: the full process](docs/process/board-and-workflow.md) | Developers, team leads, QA |
| 🗂️ Process | [Onboarding: from an empty computer to the first task, with git, gh, an AI assistant and the handbook scripts](docs/process/onboarding.md) | Every new team member: developers, QA, designers, team leads |
| 🗂️ Process | [Stacked pull requests: building on changes that are still in review](docs/process/stacked-prs.md) | Developers, team leads |
| 🗂️ Process | [CI runs: from a red check to its cause, with logs, test reports and reruns](docs/process/ci-runs.md) | Developers, QA, team leads |
| 🗂️ Process | [Connecting a project: the handbook scripts in your repository, with one settings file and updates](docs/process/connect-a-project.md) | Whoever sets up a repository, team leads |
| 🗂️ Process | [Shared files: one contract in several repositories, with a comparison of a copy, a Git submodule, a package, a registry and a monorepo](docs/process/shared-files.md) | Developers, architects, team leads |
| 🗂️ Process | [Example: connecting RouteReady and merging eleven pull requests, with real output](docs/process/example-routeready.md) and [the same as a page with a replay](https://dsprogramming.github.io/mobile-team-handbook/) | Whoever sets up a repository, team leads |
| 🗂️ Process | [Repository security and the review process: rulesets, pull requests, signed commits, pinned actions and a threat model](docs/process/repository-security.md) | Team leads, developers, whoever sets up a repository |
| 🗂️ Process | [Moving a team from Trello to GitHub Projects](docs/process/trello-to-github.md) | Teams on Trello, team leads |
| 🛠️ Tools | [Board scripts: create a board, import a backlog, file bugs from a file, get a report](tools/board/README.md) | Team leads who set up the board; everyone who files tasks |
| 🛠️ Tools | [Scripts for an iOS project: build, tests, rules, layer boundaries](tools/ios/README.md) | iOS developers, team leads, whoever sets up CI |
| 🛠️ Tools | [Scripts for an Android project: checks, tests on a device, Maestro](tools/android/README.md) | Android developers, team leads, whoever sets up CI |
| 📝 Templates | [Templates for issues, PRs and analysis documents](docs/templates/README.md) | Everyone who sets up a repository; analysts |

---

## 🚦 Where to start

- **Everyone new to the team:** [onboarding.md](docs/process/onboarding.md) — tools, access to GitHub, the repositories, an AI assistant and the first safe run of a script.
- **Want the scripts in your own project:** [connect-a-project.md](docs/process/connect-a-project.md) — download one file, and it brings the folders you choose and updates them later.
- **Developer:** [the API contract](docs/analysis/requirements/api-contract.md), [tests](docs/testing/README.md) and [AI-assisted development](docs/ai/README.md), then the naming rules in [board-and-workflow.md](docs/process/board-and-workflow.md), [stacked pull requests](docs/process/stacked-prs.md), [what to do when CI is red](docs/process/ci-runs.md) and the section "Working on tasks" in [trello-to-github.md](docs/process/trello-to-github.md).
- **QA:** [qa-bug-reports.md](docs/process/qa-bug-reports.md) — how to write a bug report and how to file every bug of a regression run with one command, then "Instructions for QA" in [board-and-workflow.md](docs/process/board-and-workflow.md).
- **Analyst or PO:** the overview [analysis/README.md](docs/analysis/README.md), then [the specification](docs/analysis/requirements/feature-spec.md), [User Story and Use Case](docs/analysis/requirements/user-story-and-use-case.md) and the epic example in [board-and-workflow.md](docs/process/board-and-workflow.md).
- **Designer:** the section "A design team" in [board-and-workflow.md](docs/process/board-and-workflow.md#a-design-team) — the statuses, the design issue and its Definition of Done, then [the epic template](docs/templates/analysis/epic.md).
- **Team lead:** all of [board-and-workflow.md](docs/process/board-and-workflow.md), especially roles, rituals, WIP limits and the recommendation on Jira, GitLab or GitHub; then [AI-assisted development](docs/ai/README.md) if the team works with AI agents.

---

## 🧱 Built with the handbook

These are only the public projects that use the scripts or follow the method of the handbook.
The handbook is also used in a few private repositories, including volunteer projects, which are not listed here.

[Connecting a project](docs/process/connect-a-project.md) says how to take the scripts into your own repository, and [a real example](docs/process/example-routeready.md) shows it on two of these projects.

| Project | What it shows | What it takes from the handbook |
|---|---|---|
| [RouteReady](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code) | The iOS client of the same specification: Claude Code with hooks, reviewers and an architecture guard with `--self-test` | Scripts for chains of pull requests and CI reports |
| [RouteReady for the web](https://github.com/dsprogramming/typescript-server-driven-onboarding-playwright) | One documented specification on a second client: a TypeScript port of the iOS app, every documented behavior traced to its Playwright test in Chromium, Firefox and WebKit, a governed Claude Code workspace and a [live demo](https://dsprogramming.github.io/typescript-server-driven-onboarding-playwright/) | The method, without the scripts: one specification for every client, shared test identifiers, and the setup of the AI agent |
| [RouteReady for Android](https://github.com/dsprogramming/kotlin-compose-server-driven-onboarding-maestro) | The same specification on a third client: Kotlin and Jetpack Compose in eight Gradle modules, with JVM tests, Compose tests and Maestro flows in CI | The same scripts, and the Android ones: the fast gate, tests on a device, Maestro, and the check of the release APK |
| [RouteReady for macOS](https://github.com/dsprogramming/macos-cpp-appkit-server-driven-onboarding) 🚧 | A native Mac app in progress: a portable C++23 core with its tests, and screens in AppKit | Scripts for chains of pull requests, CI reports, and checked copies of shared files |
| [Appium Multiplatform E2E](https://github.com/dsprogramming/appium-multiplatform-e2e) | One set of 16 user journeys for the iOS, Android and web apps, written in Java, Kotlin, Python, TypeScript, Ruby and C#, with a script that proves no language misses one, and one command for a run on a computer or on GitHub | Scripts for CI reports |
| [QA bug reports demo](https://github.com/dsprogramming/qa-bug-reports-demo) | Bugs from one Markdown file are filed on GitHub with one command, with board fields | Scripts for the board, the bug form, and the QA guide |

---

## 🔗 Related projects

<!-- product-map:start, written by product/map.mjs of server-driven-app-contracts -->
> 🌍 **One product on every platform:** [iOS](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code) · [Android](https://github.com/dsprogramming/kotlin-compose-server-driven-onboarding-maestro) · [Web](https://github.com/dsprogramming/typescript-server-driven-onboarding-playwright) · [macOS](https://github.com/dsprogramming/macos-cpp-appkit-server-driven-onboarding) 🚧 · Windows, Linux and a server 📋<br/>
> **What they share:** [one contract](https://github.com/dsprogramming/server-driven-app-contracts) · [one Appium suite](https://github.com/dsprogramming/appium-multiplatform-e2e) in Java, Kotlin, Python, TypeScript, Ruby and C# · **the Mobile Team Handbook (this repository)**<br/>
> **[See the whole product →](https://github.com/dsprogramming/server-driven-app-contracts#-the-whole-product)**
<!-- product-map:end -->

Other public projects of the author, where the same approaches work in real code:

| Project | What it shows |
|---|---|
| [Server-Driven App Contracts](https://github.com/dsprogramming/server-driven-app-contracts) | One contract between a server and every app: JSON Schemas, examples with the expected result, and a small reference program |
| [spec-to-project](https://github.com/dsprogramming/spec-to-project) | A Markdown specification becomes a built Xcode or Android project with one command |
| [RestaurantReservation](https://github.com/dsprogramming/claude-code-swiftui-ddd-restaurant-reservation) | A specification, a domain model, a decision log and a Definition of Done check by a subagent |
| [Pagination & Async Images](https://github.com/dsprogramming/swiftui-pagination-async-images) | The same setup for Codex CLI, with tests for its hooks and rules |

---

## 🗂️ Structure

```
mobile-team-handbook/
├── AGENTS.md              ← rules for every coding agent
├── CLAUDE.md              ← imports AGENTS.md
├── README.md              ← in English; every document has a Ukrainian pair foo.uk.md next to it
├── README.uk.md
├── LICENSE                ← which license covers which files, in short
├── SECURITY.md            ← how to report a vulnerability
├── docs/                  ← documents: process, requirements and analytics, AI, tests, templates
│   ├── TERMINOLOGY.md     ← translation rules and a glossary of terms in English and Ukrainian
│   ├── ROADMAP.md         ← chapters planned next
│   ├── process/
│   │   ├── trello-to-github.md
│   │   ├── board-and-workflow.md
│   │   ├── ci-runs.md          ← a red check: finding the run, logs, test reports, rerun or fix
│   │   ├── connect-a-project.md  ← the scripts in your own repository: modules, settings, updates
│   │   ├── example-routeready.md  ← a real project: connecting it and merging eleven PRs
│   │   ├── onboarding.md       ← the first day: tools, GitHub access, repositories, an AI assistant
│   │   ├── qa-bug-reports.md   ← the QA guide: writing a bug report and filing bugs from a file
│   │   ├── repository-security.md  ← rulesets, PRs, signed commits, pinned actions, threat models
│   │   ├── shared-files.md     ← one contract in several repositories: the options, the recommendation, the script
│   │   ├── stacked-prs.md      ← stacked PRs: branch from the tip, Related instead of Closes, merge bottom up
│   │   └── images/             ← pictures for the guides
│   ├── analysis/
│   │   ├── README.md      ← overview: requirements analysis and product analytics, the path of one feature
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
│   │   ├── README.md      ← article: Claude Code and Codex, six mechanisms, the work loop, checks
│   │   └── recipes.md     ← ready-made files: AGENTS.md and CLAUDE.md, settings.json, hooks, commands, reviewer and test writer, Codex
│   ├── testing/
│   │   ├── README.md      ← article: tools, mocks, CI, recommendation
│   │   └── recipes.md     ← ready-made configurations and scripts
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
│       └── analysis/      ← specification, questions log, tracking plan, A/B test card
│           ├── epic.md
│           ├── feature-spec.md
│           ├── open-questions.md
│           ├── tracking-plan.md
│           └── ab-test.md
├── site/                  ← the public page with the RouteReady example, in English and Ukrainian
├── tools/
│   ├── handbook.py        ← connects a project to the scripts and updates them
│   ├── handbook_config.py ← reads the project's handbook.toml
│   ├── hb                 ← short names for the scripts: hb chain, hb merge, hb ci, hb vendor
│   ├── VERSION
│   ├── android/           ← the fast gate, tests on a device, Maestro, debug code in the release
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
│   │   ├── runs.py            ← CI runs: now, the last one, why it failed, a list, a start by hand
│   │   └── junit_failures.py  ← the failed tests from downloaded JUnit reports
│   ├── git/
│   │   └── chain.py       ← the chain of open PRs, its tip, the merge
│   ├── ios/               ← build, tests, rules on added lines, layer boundaries, verify
│   │   ├── README.md
│   │   ├── config.example.sh  common.sh  simulator.sh
│   │   ├── build.sh  classify-warnings.sh  test.sh
│   │   ├── check-diff.sh  check-diff.rules
│   │   ├── check-layers.sh  layers.rules
│   │   └── verify.sh
│   └── vendor/
│       └── vendor.py      ← a copy of files from a tag of another repository, and its check
├── ci/                    ← checks of the handbook itself: links, script self-tests, recipes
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

Planned chapters are listed in the [roadmap](docs/ROADMAP.md).

---

## ✅ Checks

The handbook checks itself the way it advises teams to: `ci/run-all.sh` locally and in CI on every PR.
Links and anchors, one sentence per line, English and Ukrainian document pairs, syntax and self-tests of every script, and the files from the [recipes for AI agents](docs/ai/recipes.md), which are assembled into a temporary project and run.
Details are in [ci/README.md](ci/README.md).

---

## 📦 Stack and versions

| Item | Choice |
|---|---|
| Boards | GitHub Projects, with a comparison to Jira, GitLab and Trello |
| iOS tests | XCUITest for UI, Swift Testing and XCTest for unit tests |
| Android tests | Compose UI Test and Espresso |
| Cross-platform E2E | Maestro as the recommended choice, Appium as the alternative; WireMock for network mocks |
| Web tests | Playwright with `page.route` mocks on the same fixtures |
| Xcode | 27.2, on which the [iOS scripts](tools/ios/README.md) were verified on a real project |
| Shell | bash 3.2 as shipped with macOS; `shellcheck` with no warnings |
| Python | 3.11+ for the checks in `ci/`, 3.9+ for the scripts in `tools/`; **standard library only** — no third-party package |
| GitHub | `gh` CLI for the board scripts, the PR chain and CI runs |
| AI agents | Claude Code (AGENTS.md imported by CLAUDE.md, hooks, skills, subagents) and Codex CLI (AGENTS.md, rules, agents) |
| CI | GitHub Actions on Ubuntu, [one script](ci/run-all.sh) locally and in CI |
| Languages | English and Ukrainian, with a language switcher in every document and a [glossary of terms](docs/TERMINOLOGY.md) |
| Dependencies | none |

---

## 📄 License

[Noncommercial license](LICENSE) © 2026 Oleksandr Abakumov

Questions and suggestions are welcome: [oleksandr.abakumov@icloud.com](mailto:oleksandr.abakumov@icloud.com)
