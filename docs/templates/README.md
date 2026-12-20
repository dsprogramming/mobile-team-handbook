# Templates for issues, PRs and analysis documents

**English** · [Українська](README.uk.md)

The templates are the same for iOS and Android, so QA files bugs in both repositories by the same rules.
The template texts are in English, because GitHub shows them to developers and QA from different teams.

| File | Where it goes in the team's repository | What it does |
|---|---|---|
| [ISSUE_TEMPLATE/bug.yml](ISSUE_TEMPLATE/bug.yml) | `.github/ISSUE_TEMPLATE/bug.yml` | Bug form: build, environment, device, preconditions, steps, expected / actual, reproducibility, last working build, screenshot, logs, severity |
| [bug-report.md](bug-report.md) | Nowhere: QA copies it for every test run | The file template from which [create_issues.py](../../tools/board/create_issues.py) files many bugs with one command; the fields are the same as in `bug.yml` |
| [ISSUE_TEMPLATE/feature.yml](ISSUE_TEMPLATE/feature.yml) | `.github/ISSUE_TEMPLATE/feature.yml` | Feature form: what and why, acceptance criteria, design, backend dependency, epic |
| [ISSUE_TEMPLATE/design.yml](ISSUE_TEMPLATE/design.yml) | `.github/ISSUE_TEMPLATE/design.yml` in the design team's repository | Design form: epic, scope, platforms, acceptance criteria, out of scope, Figma |
| [ISSUE_TEMPLATE/config.yml](ISSUE_TEMPLATE/config.yml) | `.github/ISSUE_TEMPLATE/config.yml` | Links to the other teams' repositories in the New issue menu; replace `<org>` and the repository names |
| [pull_request_template.md](pull_request_template.md) | `.github/pull_request_template.md` | `Closes #` as the first line, a "How to test" section for QA, an AI assistance section, a checklist |
| [threat-model.md](threat-model.md) | Next to the architecture documentation of each public repository | One page for everything open to the internet: assets, attackers, attack paths, controls and accepted risks |
| [analysis/feature-spec.md](analysis/feature-spec.md) | Next to the feature's documentation, for example `docs/features/` | Feature specification: goal, terms, scope, risks, success criterion, Definition of Done |
| [analysis/epic.md](analysis/epic.md) | Nowhere: the epic text in the epics repository is written from it, or it is passed to [create_epic.py](../../tools/board/README.md#file-an-epic-with-sub-issues) | An epic for several teams: request, entry point, flow, stories, acceptance criteria, rules, analytics, technical options, API, the "Attached tasks" table |
| [analysis/open-questions.md](analysis/open-questions.md) | One file per product or feature | Log of questions to backend and product: summary table, full question format, archive |
| [analysis/tracking-plan.md](analysis/tracking-plan.md) | Next to the feature specification | Tracking plan: naming rules, shared parameters, event table, privacy, QA verification |
| [analysis/ab-test.md](analysis/ab-test.md) | One file per test | A/B test card, pre-launch check, result and decision |

The forms appear on the New issue button as soon as they reach the default branch.
`bug.yml` is the single source of truth for the bug fields: the script reads exactly this file, so a new field only needs to be added to the form, and it works both in the browser and in the file.
How to fill in each field is described in [process/qa-bug-reports.md](../process/qa-bug-reports.md).
How they fit into the process is described in [process/board-and-workflow.md](../process/board-and-workflow.md).
Filled-in examples of the analysis templates on one feature are in the [analysis/](../analysis/README.md) section.
