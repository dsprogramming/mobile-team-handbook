# Running boards for several teams: the full process

**English** · [Українська](board-and-workflow.uk.md)

> **This is general advice, not the document of a particular project.**
> There are no names of companies, repositories, people or real tasks: every example is invented and shows the approach.
> The process is the same for iOS, Android, web and backend.
> A short version for a team moving from Trello is in [trello-to-github.md](trello-to-github.md).

## In short

A task on any team's board moves from left to right through the same 6 statuses.
Done means "verified in the test environment", not "merged".
This document describes what each column and each field means and who does what.
The second half is about choosing a tool for several teams and QA: Jira, GitLab or GitHub.

**For whom:**

- **Developers** — how to take a task, when to move it, what to link to the PR.
- **Team leads** — how to plan, what to keep an eye on, which rules are mandatory.
- **QA** — when a task is ready for testing, where to file bugs, how to close them.
- **Designers** — how mock-ups move on their own board and when the platforms can start ([a design team](#a-design-team)).

## Target setup: teams and boards

One board per team with the same statuses and fields, plus one [product board for epics](#a-product-board-for-epics).
Teams differ only in the name of the fifth status (where exactly the change is tested) and in the values of the Area field.
The one exception is a [design team](#a-design-team): its board has the same shape, but the statuses describe mock-ups instead of code.

| Team | Board | Repository | Where the change is verified |
|---|---|---|---|
| iOS | Its own GitHub board | iOS repository | TestFlight |
| Android | Its own GitHub board | Android repository | Google Play Internal testing |
| Web + CMS | Its own GitHub board | Website repository | Staging |
| Backend | Its own GitHub board | Backend repository | Staging |
| Design | Its own GitHub board | Design repository, issues only | Design review by the platform team leads |
| All teams | Product board with epics and the Roadmap | Epics repository | Final QA check sub-issue |

Typical problems worth looking for at home:

- One of the teams lives in a separate tool (for example, Trello) with no link to PRs.
- The backend has no board of its own, and its bugs sit on another team's board.
- One board has turned into a "shared QA board" where every team's bugs are dumped, so another team's PR does not close them.

## The reference board (GitHub Projects)

A board is an organisation-level GitHub Project with a Board view whose columns come from the `Status` field.

### 1. Access

1. The board is private: only organisation members with access to the project see it.
2. Every issue from the team's repository lands on the board automatically.
3. The `Priority` and `Effort` fields are organisation-level, so only an organisation admin changes their options.
   This is deliberate: the vocabulary is the same for every team.
4. Who sees and who edits the board is set in Settings → Manage access: visibility (Private or Public) and Base role.
   For the whole organisation to see a board, keep it Private and set Base role to Read; Public opens it to anyone on the internet.
   Some guides mention an Internal visibility, but an ordinary organisation's projects do not offer it.
   A new board often has Base role Write, so every organisation member can move cards and change views; Read is enough for most boards, and those who run the board get Write separately.

### 2. Columns (statuses)

| # | Status | What it means | Entry condition | Who moves it |
|---|---|---|---|---|
| 1 | **Backlog** | Recorded, not planned | Automatically when the issue is created | Automation |
| 2 | **Ready** | Can be taken into work | Has acceptance criteria and design | Team lead |
| 3 | **In Progress** | Someone is writing code | There is an assignee in `Assignees` | Developer |
| 4 | **In Review** | PR is open, waiting for review | A PR is linked to the issue | Automation or developer |
| 5 | **In testing** | Merged **and** in a build for testers | PR merged, build uploaded | Automation + release manager |
| 6 | **Done** | Verified on a build | QA confirmed | QA |

- **Most boards lack the fifth status.** A merged PR cannot be tested until the build is uploaded.
- **Blocked is not a status.** A blocked task stays in its real column, and the reason goes into the `Blocked by` field.
- The column colours follow the order, so the state of the board is visible without reading the captions.

### 3. Task fields

| Field | Values | Required | Rule |
|---|---|---|---|
| `Status` | The 6 statuses above | Yes | See the table above |
| `Team` | Backend · Web · iOS · Android | Yes | Needed for Roadmap and QA filters |
| `Priority` | Urgent · High · Medium · Low | Yes, to leave Backlog | Organisation-level, shared by every board |
| `Effort` | High · Medium · Low | Yes, for Ready | Low — hours, Medium — about a day, High — several days (better to split) |
| `Work type` | Bug · Feature · Chore · Refactor · Spike | Yes | Spike is time-boxed research; its result is a decision, not code |
| `Area` | Mobile: Auth · Networking · Catalog · Profile · Notifications · Architecture · Build & Release · Design System; web and backend — set by the team lead | Yes | Matches the feature folders in the app |
| `Blocked by` | A link to the blocking task + a short note | Only if there is a blocker | For example, `waiting for backend endpoint` |
| `Build` | iOS — TestFlight build number; Android — versionCode; web and backend — version or tag on staging | In the fifth status | Filled in by CI or the release manager |
| `QA result` | Passed · Failed · Not needed | For Done | Done only with Passed or Not needed |

Standard GitHub fields worth using too: `Assignees`, `Reviewers`, `Linked pull requests`, `Milestone`, `Parent issue` + `Sub-issues progress`, `Labels`.

### 4. Labels

Fields exist only on the board, while labels work in issue search, in PRs and in the API, so some fields are worth duplicating as labels.

| Group | Labels |
|---|---|
| Priority | `priority: urgent` · `priority: high` · `priority: medium` · `priority: low` |
| Area | `area: …` — the same list as in the `Area` field |
| Source | `source: code-review` · `source: qa` … |

There must be one list of areas for both the labels and the field.
A label such as `area: bug` duplicates `Work type = Bug`, so it is not needed.

### 5. Automations

| Automation | What it does |
|---|---|
| Auto-add to project | Every new issue from the repository lands on the board |
| Auto-add sub-issues to project | Sub-issues are added together with their parent |
| Item added to project | Sets `Status = Backlog` |
| Pull request linked to issue | A linked PR moves the task to In Review |
| Pull request merged | The merge moves the task to the fifth status |
| Item closed | A closed issue moves to Done |
| Auto-close issue | A task in Done closes the issue |

Check in the board settings that `Pull request merged` sets the fifth status, not Done.

### 6. Stable IDs in titles

If tasks came from an audit or a code review, give each a stable prefix, for example `[S-1]` for security or `[B-1]` for a bug.
Then the same ID means the same thing on the board, in a commit and in conversation: `Hide the checkout screen in the app switcher (S-1)`.

### 7. Board rules

1. One task, one result.
   If it needs two PRs, it is two tasks, or a parent with sub-issues.
2. A task leaves Backlog only with written acceptance criteria.
3. A bug fix comes with a regression test as soon as the project has tests.
4. A PR is always linked to its task (`Closes #N`), otherwise the automations do not fire.
   The exception is a [chain of PRs](stacked-prs.md): there you write `Related: #N` and move the task by hand.

## Trello versus GitHub Projects

| What | GitHub Projects | Trello |
|---|---|---|
| Statuses | 6: Backlog → Ready → In Progress → In Review → In testing → Done | Usually 4: To-do → Doing → On Review → Done |
| "Can be taken" | Ready | None, mixed into To-do |
| Testing on a build | A separate status | None |
| Priority / Effort / Work type / Area | Separate fields shared by every board | Coloured labels without names |
| Blocked by | A field | None |
| Link to the PR | `Closes #N`, automatic transitions | Only through a Power-Up |
| Stable task ID | `#N` and a prefix | None |
| Where it lives | Next to the code, the same account | A separate service and account |

Trello is convenient for one small team.
But it has no fields shared with other boards and no link to PRs, so it gets in the way of epics that span several teams.
A typical symptom: the Trello card is in Done, the PR is merged, the issue about the same bug is still open, and one more duplicate sits on the QA board.

### How to bring a Trello board into the shared process

1. Create a GitHub board as a copy of the reference one: the same statuses, fields and automations, with the fifth status for Android called Internal testing.
2. Find out with the team what the coloured labels mean, and map them to Work type, Priority or Area.
3. Move the cards into issues: To-do → Backlog (or Ready if there are criteria), Doing → In Progress, On Review → In Review, Done → Done, or Internal testing if the change has not been verified on a build yet.
4. Give cards that duplicate other platforms' tasks a shared epic, or at least a link.
5. After the move, make the Trello board read-only, so two boards are not run in parallel.

Questions for the team before the move:

- What does each label colour mean?
- Who on the board is a developer, a team lead and QA?
- What does Done mean: "merged" or "verified on a build"?
- Are Power-Ups, Custom Fields or automation rules connected?

## One process for backend, web and mobile

If every team runs its board with one set of statuses and fields, a team lead or QA can read any board without explanations, and the shared Roadmap view gathers tasks from all of them.

### 1. Statuses

The six statuses are the same for everyone; only the name of the fifth differs.

| # | Status | iOS | Android | Web + CMS | Backend |
|---|---|---|---|---|---|
| 1 | Backlog | Backlog | Backlog | Backlog | Backlog |
| 2 | Ready | Ready | Ready | Ready | Ready |
| 3 | In Progress | In Progress | In Progress | In Progress | In Progress |
| 4 | In Review | In Review | In Review | In Review | In Review |
| 5 | In testing | In TestFlight | Internal testing (Google Play) | In Staging | Deployed to staging |
| 6 | Done | Done | Done | Done | Done |

- **In testing** means the same for everyone: the change is merged and deployed where QA can verify it, and the build or version number is recorded in the Build field.
- **Done** means "verified in the test environment", not "in production".
  Going to production is tracked by a Milestone (an app version or a web or backend release).
- On the backend, "in testing" is often verified not only by QA but also by the client team that was waiting for the endpoint.
  Then its confirmation counts as QA result = Passed.

### 2. Epics that span several teams

1. **An epic is a separate issue** describing the feature for the user, with one owner: the team lead of the team with the most work.
2. **A sub-issue in every team**: a sub-issue in the team's repository, which lands on its board by itself.
3. **The API contract comes first**: the backend's first sub-issue is a description of the endpoints, agreed with web and mobile.
   The clients write code against mocks without waiting for the implementation.
4. **Blocking by link**: a client sub-issue waiting for an endpoint has a link to the backend task in Blocked by.
   The block is lifted when that task reaches Deployed to staging.
5. **iOS and Android are paired sub-issues**: the same title and the same acceptance criteria, so QA tests both apps with one scenario.
6. **The epic is closed** when every sub-issue is in Done.
   The feature reaches users when it is in production on every platform, or hidden behind a flag where it is not ready yet.
7. **Roadmap**: a view with epics only, with dates and sub-issue progress, on the [product board](#a-product-board-for-epics).
   Once a week the team leads check on it who is blocking whom.
8. **A team prefix in the sub-issue title** — `[iOS] Promo code in the cart`, `[Android] Promo code in the cart`, `[Backend] Promo code validation endpoint`, `[Web] Promo code in the cart`, `[Design] Promo code field and error states`, `[QA] Final check: promo code`.
   This is purely for easier reading on the product board, where every team's sub-issues stand side by side, and not a requirement: the team is visible from the repository anyway.

### 3. Example epic: a promo code in the cart

A typical situation: marketing wants to launch promo codes on the website and in the apps at the same time.
Without the backend, which checks the code and calculates the discount, no client can start.

| Level | Repository | Task | Status at the start | Blocked by |
|---|---|---|---|---|
| Epic | Repository for epics | A buyer can apply a promo code in the cart on every platform | Ready | — |
| Backend | Backend | The promo code validation endpoint returns a discount or a rejection reason | Ready | — |
| Web | Website | Promo code field in the cart | Backlog | Backend |
| Android | Android | Promo code field in the cart | Backlog | Backend |
| iOS | iOS | Promo code field in the cart | Backlog | Backend |

1. The epic owner is the backend team lead, because without their endpoint the clients cannot start.
2. Together with the client team leads, they agree on the request, the response and the error texts (the code does not exist, has expired, does not apply to the cart).
   This is the epic's "contract", and the clients write code against mocks before the implementation.
3. The backend sub-issue goes Ready → In Progress → In Review → Deployed to staging, and the version number goes into Build.
4. As soon as it is on staging, the client sub-issues have their Blocked by cleared, and the team leads move them to Ready.
5. Android and iOS have the same acceptance criteria, and QA tests both apps with one scenario: cart → promo code → discount in the total → checkout.
6. The epic is closed when every sub-issue is in Done; on the Roadmap it is visible as one row with the sub-issue progress.

### 4. Definition of Done per team

Common to everyone: the PR is merged with an approval and green CI, the acceptance criteria are verified, QA result = Passed or Not needed.

| Team | Where we verify | In addition to Done |
|---|---|---|
| iOS | Build in TestFlight | Build number in Build |
| Android | Build in Internal testing (Google Play) | versionCode in Build; the release build with R8 builds without errors |
| Web + CMS | Staging | Version or tag in Build; checked in the supported browsers |
| Backend | Staging | Migrations applied; API documentation updated; client teams notified if the contract changed |

## A product board for epics

Team boards show what each team is doing, but they do not answer the product question: where the whole feature stands right now and who is holding it.
For that, epics live on a separate product board, and the team boards stay as they are.

```
Product board                      Team boards

Epic (epics repository)
 ├─ [iOS] sub-issue      ───────▶  iOS board
 ├─ [Android] sub-issue  ───────▶  Android board
 ├─ [Backend] sub-issue  ───────▶  backend board
 ├─ [Web] sub-issue      ───────▶  web board
 ├─ [Design] sub-issue   ───────▶  design board
 └─ [QA] final check
```

### 1. When you need it

- A feature touches two teams or more, and the product owner needs to see its state without switching between boards.
- You need a Roadmap with features only, without technical tasks.
- QA checks the whole feature, on every platform, with one scenario.

If there is only one team, a parent issue with sub-issues on its own board is enough.

### 2. A repository for epics

An epic belongs to no platform, so it lives in a separate repository without code, with issues only.
That way epics do not mix with the teams' bugs and technical tasks, and Auto-add takes everything from this repository into the product board.

- Mock-ups, schemes and diagrams for the epic text live in the same repository, for example in a `design/` folder.
- If the repository is private, the pictures in the epic text are seen only by those who have access to it.
- Link the product board to the repository (`gh project link <number> --owner <org> --repo <org>/<repo>`): then it shows on the repository's Projects tab.

### 3. Epic statuses

The product board's statuses describe the feature, not the code, so they differ from the teams' statuses.

| # | Status | What it means | Moves on when |
|---|---|---|---|
| 1 | **Backlog** | The idea is written down | The product owner takes it up |
| 2 | **Discovery** | User stories, acceptance criteria, mock-ups, API contract, spike | Every team has agreed on the specification |
| 3 | **Ready** | Sub-issues are created on every platform | The first team starts work |
| 4 | **In Progress** | At least one team is working | Every sub-issue has reached its team's fifth status |
| 5 | **In Testing** | QA checks the whole feature | The final check has passed |
| 6 | **Done** | The feature is verified on every platform | — |

As on the team boards, Blocked is not a status, and Done is not production.

### 4. Fields and views

The fields are the same as on the [reference board](#3-task-fields), with two additions: `Figma` (a link to the mock-up, required for Ready) and `Blocked by`.
The Roadmap dates are the organisation fields `Start date` and `Target date`, so they are the same on every board where the epic is.

| View | Layout | Filter | For whom |
|---|---|---|---|
| Epics | Board by Status | `repo:<org>/<epics-repo>` | Product owner: where each feature is |
| All sub-issues | Table, Show hierarchy | — | Team leads: the epic and the teams' sub-issues under it |
| Roadmap | Roadmap, Start date → Target date | `repo:<org>/<epics-repo>` | The team leads' weekly sync |
| QA | Table, Show hierarchy | `status:"In Testing"` | QA |

### 5. Automations

| Automation | What it does |
|---|---|
| Auto-add to project | A new epic from the epics repository lands on the board |
| Auto-add sub-issues to project | An epic's sub-issues from the teams' repositories appear on the product board under it |
| Item added to project | Sets `Status = Backlog` |
| Item closed | A closed epic moves to Done |
| Auto-close issue | An epic in Done is closed |

`Pull request linked` and `Pull request merged` are off here: PRs are linked to the teams' sub-issues, not to the epic.
A sub-issue also lands on its team's board by itself, because Auto-add to project is on there for its repository.

### 6. Sub-issues and the "Attached tasks" table

Sub-issues are created by the rules for [epics that span several teams](#2-epics-that-span-several-teams): one per team, in the team's repository, paired for iOS and Android.
At the end of the epic text there is an "Attached tasks" table with every team that takes part in the feature.
If a team's sub-issue is not created yet, its row says "⏳ link pending", so you see at a glance what is missing.

| Team | Task | State |
|---|---|---|
| iOS | `[iOS] Promo code in the cart` | ✅ attached |
| Android | `[Android] Promo code in the cart` | ✅ attached |
| Backend | `[Backend] Promo code validation endpoint` | ✅ attached |
| Web | `[Web] Promo code in the cart` | ✅ attached |
| Design | `[Design] Promo code field and error states` | ✅ attached |
| QA: final check | `[QA] Final check: promo code` | ✅ attached |

The structure of the epic text is in the [epic.md](../templates/analysis/epic.md) template.
To create the epic, the paired sub-issues, the links, the table, the priority and the dates with one command, use [create_epic.py](../../tools/board/README.md#file-an-epic-with-sub-issues).

### 7. Final QA check

If there is no separate QA board, QA works on two levels.

| Level | Where | What QA checks |
|---|---|---|
| Team | The fifth status of the team board | Its own platform's sub-issue on a build, as always |
| The whole feature | The product board, QA view | The `[QA] Final check: <feature>` sub-issue in the epics repository |

1. The final check sub-issue is created together with the others when the epic moves to Ready; its `Blocked by` holds the iOS and Android sub-issues.
2. When every team is in its fifth status, the epic moves to In Testing, and QA checks both apps with one scenario from the epic's acceptance criteria.
3. A bug is filed in the repository of the platform where it reproduces ([how](#instructions-for-qa-how-to-file-bugs)).
4. When the check passes, QA closes its sub-issue and moves the epic to Done.

### 8. Access

- The board: Settings → Manage access → visibility **Private** and Base role **Read**, so the whole organisation sees it; Write only for those who run the epics.
- The epics repository: at least **Read** for the teams (Settings → Collaborators and teams).
  Without it a person sees a locked card instead of the epic on the board, and a link to the epic opens a 404.
- Linking a sub-issue to an epic needs **Write** on the sub-issue's repository.
  Without it GitHub answers with a permission error, and silently drops the type and labels when the issue is created.

## A design team

When designers draw mock-ups for several platforms, they get a board of their own, like any other team.
Without it, the `[Design]` sub-issue of an epic has nowhere to live, and its state is seen only on the product board.

### 1. Repository and board

- **A repository without code.** Design issues live in a separate repository with issues and a README only; the mock-ups themselves stay in Figma.
  The README says what the board is for, links the Figma project and lists who reviews the mock-ups.
- **The board is created by the same script:** `create_board.py --kind design` ([how](../../tools/board/README.md#1-create-the-board)).
  It sets the design statuses and descriptions, adds the `Figma` field and leaves out the pull request automations.
- **The same Area list as the platforms.** Then one filter by Area finds the mock-ups and the code of the same feature.

### 2. Statuses

The six statuses keep their order and colours; the fifth is where the mock-ups are checked by those who will build them.

| # | Status | What it means | Entry condition | Who moves it |
|---|---|---|---|---|
| 1 | **Backlog** | Recorded, not planned | Automatically when the issue is created | Automation |
| 2 | **Ready** | Can be taken into work | The epic's acceptance criteria and the scope of the mock-ups are written | Design lead |
| 3 | **In Progress** | A designer is drawing | There is an assignee in `Assignees` | Designer |
| 4 | **In Review** | Another designer reviews the mock-ups | A link to the frames is in `Figma` | Designer |
| 5 | **Design review** | The platform team leads check that it can be built as drawn | The review comments are fixed | Designer |
| 6 | **Done** | Approved, the platforms can start | Every platform team lead has approved | Design lead |

- In Review is a review inside the design team: consistency with the design system, every state drawn.
- Design review is a review by the people who build it: iOS, Android, web, and the backend if the screen needs new data.
- Done does not mean "in the app": it means the mock-ups are final, and the platform sub-issues can leave Backlog.

### 3. Fields and automations

The fields are those of the [reference board](#3-task-fields) plus `Figma`, a link to the frames, required from In Review on.
`Build` and `QA result` are not used: nothing is built or tested here.

| Automation | State |
|---|---|
| Auto-add to project, Item added to project, Item closed, Auto-close issue | On, as on any board |
| Item reopened | On, → In Progress: a reopened mock-up goes back to work |
| Pull request linked, Pull request merged, Code changes requested | Off: the repository has no pull requests |

### 4. A design issue

A design issue is the `[Design]` sub-issue of an epic, so it is created together with the others by [create_epic.py](../../tools/board/README.md#file-an-epic-with-sub-issues).
Its text answers five questions.

| Section | What to write | Example |
|---|---|---|
| Epic | A link to the parent epic | `Part of #12` |
| Scope | Every screen and state to draw | Promo code field: empty, entered, applied, three error texts |
| Platforms | Who builds it | iOS, Android, Web |
| Acceptance criteria | Copied from the epic, the ones the mock-ups must show | "The error says why the code was rejected" |
| Out of scope | What is not drawn, so it is not waited for | The promo code banner on the home screen |

When the issue moves to In Review, the `Figma` field holds a link to the frames, not to the whole file.

The same sections make the issue form [design.yml](../templates/ISSUE_TEMPLATE/design.yml), which goes into the design repository's `.github/ISSUE_TEMPLATE/`.
It lets a designer file a task in the browser, and a task without an epic, such as a design-system change, gets `none` in the Epic field.
Many such tasks are filed from one file with `form: design` by [create_issues.py](../../tools/board/README.md#create-issues-from-a-file), which checks the required fields against the form.

### 5. Definition of Ready and Done for design

**Ready** when:

- The epic has acceptance criteria
- The scope lists every screen and state
- `Priority` and `Effort` are filled in

**Done** when:

- Every state from the scope is drawn and reviewed inside the design team
- Each platform team lead has approved it in a comment
- The `Figma` link points to the final frames
- The platform sub-issues that waited for the design have their `Blocked by` cleared

### 6. Example: the promo code mock-ups

1. The epic moves to Ready, and `[Design] Promo code field and error states` lands in the design board's Backlog with the other sub-issues.
2. The iOS, Android and web sub-issues have a link to it in `Blocked by`.
3. The design lead writes the scope and moves it to Ready; the designer takes it and draws.
4. Another designer reviews the frames, the iOS, Android and web team leads approve them in Design review, and the issue goes to Done.
5. The platform team leads clear `Blocked by` and move their sub-issues to Ready.

### 7. Adding a new team

These steps are the same for any team, design or code.

1. Create the organisation team (Organisation → Teams) and invite its members.
   An invited person stays **pending** until they accept the invitation, and until then they cannot be added to the team.
2. Create the repository and give the team **Write** on it (Settings → Collaborators and teams).
3. Create the board with [create_board.py](../../tools/board/README.md#1-create-the-board) and go through the manual steps it prints.
4. Link the board to the repository: `gh project link <number> --owner <org> --repo <org>/<repo>`.
5. In Settings → Manage access, keep Base role **Read** and give the team **Write**.
6. Paste the board README, written from this document, into Settings → README.

### 8. Adding a team to epics that already exist

A team that joins later has to appear in every open epic, otherwise its work is invisible on the product board.

- [ ] Add the team's sub-issue to every open epic: add it to the epic file and rerun `create_epic.py`, which updates the "Attached tasks" table
- [ ] For a design team, put a link to the design issue into `Blocked by` of the platform sub-issues that wait for it
- [ ] Check that each epic now has one sub-issue more than before, and that no "⏳ link pending" row is left

## Task lifecycle

A task does not skip statuses: merged but not yet in the test environment, it is not Done yet.
A blocked task stays where it is, with `Blocked by` filled in.

```
Backlog → Ready → In Progress → In Review → In testing → Done
                       ↑                        │
                       └──── QA result: Failed ─┘
```

1. **Creation.** Anyone opens an issue from a template, and it lands in Backlog by itself.
2. **Grooming.** The team lead adds acceptance criteria, sets Priority, Effort, Work type, Area and moves the task to Ready.
3. **Work.** The developer assigns themselves in `Assignees`, creates a branch and moves the task to In Progress.
4. **Review.** An open PR with `Closes #N` moves the task to In Review; review comments are fixed in the same PR.
5. **Build.** After the merge and the build upload or the staging deployment, the task moves to its team's fifth status, and the number goes into Build.
6. **Verification.** QA checks the criteria on that build: Passed → Done, Failed → back to In Progress.

## What happens automatically and what by hand

A person does only three things by hand: writes the issue, opens the PR and sets QA result.
The board's automations do everything else.

| # | Who does it | Action | What GitHub does by itself | Status after |
|---|---|---|---|---|
| 1 | Anyone | Creates an issue in the team's repository | Auto-add to project adds it to the board; Item added to project sets Status | Backlog |
| 2 | Anyone | Adds a sub-issue | Auto-add sub-issues adds it together with its parent | Backlog |
| 3 | Team lead | Writes acceptance criteria, sets Priority, Effort, Work type, Area | — | Ready (by hand) |
| 4 | Developer | Assigns themselves, creates a branch | — | In Progress (by hand) |
| 5 | Developer | Opens a PR with `Closes #N` | Pull request linked to issue moves the task | In Review |
| 6 | Reviewer | Approves, the PR is merged | Pull request merged moves the task | In testing |
| 7 | Release manager or CI | Uploads the build, writes the number into Build | — | In testing |
| 8 | QA | Verifies on the build, sets QA result = Passed | — | Done (by hand) |
| 9 | — | — | Auto-close issue closes the issue | Done, issue closed |

- If the issue is closed by hand, Item closed moves the task to Done by itself.
- Without `Closes #N` in the PR, steps 5–6 do not fire, and the task has to be dragged by hand.
- If tasks are imported from a document (for example, from a code review), one script does it, and after that new tasks are created as ordinary issues.
  Ready-made scripts that create a board, import a backlog and print a report are in [tools/board](../../tools/board/README.md).

## Instructions for QA: how to file bugs

A bug is filed as an issue in the repository of the team whose code it is, with one template for every team.
It lands on the board by itself.

> The full guide for QA — how to fill in each field, how to write the title, what to do with screenshots and how to file every bug of a regression run from one file with one command — is in [qa-bug-reports.md](qa-bug-reports.md).

### 1. Where to file

| Where the bug was noticed | Repository |
|---|---|
| iOS app | iOS repository |
| Android app | Android repository |
| Website or CMS | Website repository |
| API error: 500, a wrong response, a link from an email | Backend repository |
| Unclear whose bug it is | The repository of the client where it was noticed; the team lead moves it after triage (Transfer issue) |

Prefixes such as `[AndroidTest]` or `[Backend]` in a bug title are not needed: the team is visible from the repository and the Team field.
The optional team prefix in an epic's sub-issues is a separate convention for the product board ([item 8](#2-epics-that-span-several-teams)).

### 2. Step by step

1. **Check for duplicates.** Search by keyword among open and closed issues.
   If the bug already exists, add a comment with your build number instead of creating a new one.
2. **New issue → Bug template.** The title says what is broken and where: "Crashes after tapping "Place order"", not "Cart bug".
3. **Fill in the template:** build and environment, device or browser, preconditions, steps, expected and actual result, reproducibility, last working build (if you know it), screenshot or video, logs, severity.
   If there are several bugs, write them in one file using the [template](../templates/bug-report.md) and file them with one command ([how exactly](qa-bug-reports.md#6-many-bugs-from-one-file-setup)).
4. **Link it to the feature.** A bug in the task you are verifying right now becomes a sub-issue of that task; in a feature with an epic, add a link to the epic.
5. **Press Create.** From here everything happens by itself: the bug lands on the team's board in Backlog with Work type = Bug.
6. **The team lead triages the bug within 1 working day:** sets Priority, Area and moves it to Ready, or closes it as a duplicate or "not a bug" with a comment.
7. **After the fix** the bug comes back to you in the fifth status with the number in Build.
   Verify on that build: Passed → Done, Failed → back to In Progress with a comment.

### 3. Severity and priority

Severity (how bad it is) is set by QA, and Priority (when to do it) by the team lead.

| Severity | When | Example | Typical Priority |
|---|---|---|---|
| Blocker | Crash, data loss, cannot sign in or pay | The app crashes after tapping "Place order" | Urgent |
| Major | A feature does not work, but there is a workaround | The price filter does not work, but the item can be found by search | High |
| Minor | Validation, layout, text | The promo code field has no hint | Medium / Low |

### 4. What not to do

- Do not use Bug as a status: Bug is a Work type, and the task stays in its real status.
- Do not create draft cards right on the board: they are not visible in the repository, and a PR will not close them.
- Do not file one team's bug in another team's repository, because then the PR will not close it.
- Do not move a task to Done without verifying it on a build and without QA result.

### 5. If the verification fails

1. QA sets `QA result = Failed` and writes a comment with the build number.
2. If the acceptance criteria of the task itself are not met, it goes back to **In Progress**, to the same developer.
3. If a different problem was found, QA files a new Bug as a sub-issue of the feature, and the feature itself can go to Done.

### 6. What to add to the board for QA

- **The `Build` field** — the build number or the version on staging; filled in by CI (fastlane for mobile) or the release manager.
- **The `QA result` field** — Passed · Failed · Not needed.
- **A "How to test" section in the PR template** — screen, steps, test account, environment.
- **A "QA" view** — the fifth status of every team, grouped by Team and Build.
  QA sees only what is waiting for verification, build by build.
- **An epic's final check sub-issue** — if there is no separate QA board, QA checks the whole feature on every platform through a sub-issue in the epics repository ([how](#7-final-qa-check)).

## Three options: Jira, GitLab or GitHub

The difference between the options is not in the columns, since they can be made the same everywhere.
It is in how many tools have to be kept in sync and where QA lives.

- **A. Everyone in Jira** — tasks, sprints and tests in Jira, while the code stays in GitHub or GitLab and is connected by an integration.
- **B. Everyone in GitLab** — code, CI, tasks and boards in one place, but the repositories have to be moved from GitHub.
- **C. Everyone in GitHub** — GitHub Projects + Actions, with test cases in a separate tool.

Trello is not considered as a tool for several teams.
Without a Power-Up it has no link between a task and a PR, no shared fields and no transition rules between boards, and epics across teams would have to be synchronised by hand.

| Criterion | A. Jira | B. GitLab | C. GitHub |
|---|---|---|---|
| Statuses and transitions | Workflow with rules: who may move, required fields on a transition | Scoped labels `workflow::*` or a Status field; almost no transition rules | A Status field; anyone drags anything anywhere |
| Link to the code | Through an integration, the `KEY-123` key in the branch and commit | Native: an MR closes the issue | Native: a PR closes the issue |
| Sprints and planning | The strongest: Scrum/Kanban, velocity, burndown, roadmap across teams | Iterations, milestones, epics (paid tiers) | Iteration field, Roadmap view, no burndown |
| Several teams | Separate projects + a shared planning board | Group boards at group level | Organisation fields + separate boards |
| QA and test cases | Xray / Zephyr plugins: cases, runs, bug ↔ case links | Test cases only in the most expensive tier | None; a separate tool is needed (TestRail, Qase) |
| Reports for management | Dashboards, JQL, ready-made reports | Basic analytics, value stream in paid tiers | Board Insights charts, modest |
| CI/CD for mobile | Not applicable | GitLab CI; iOS needs macOS runners | GitHub Actions with macOS runners |
| Cost of moving | Medium: move the tasks, set up the workflow and the integration | High: repositories, fastlane, secrets, automations, team habits | Low if the code is already in GitHub |
| Administration | Needs a person responsible for Jira | One tool, less admin | Minimal |
| Access for non-technical people | The most convenient | Needs an account and getting used to the interface | Same as GitLab |

**When to choose each:**

- **Jira** — when there are more than two or three teams, there are PMs and customers, and QA needs full test management.
- **GitLab** — when the company is already on GitLab or needs self-hosting; moving just for the board is not worth it.
- **GitHub** — when the team is technical, up to ~15 people, and QA is ready to keep cases in a separate service.

Check the prices and tier limits on the vendors' websites before deciding.

### What it looks like for QA

| What QA needs | A. Jira | B. GitLab | C. GitHub |
|---|---|---|---|
| A "waiting for test" status | An `In QA` status, the move to Done allowed only for the QA group | A `workflow::testing` label | The board's fifth status |
| No Done without verification | Yes, through transition conditions | No, only an agreement | No, only an agreement |
| Test cases and regression runs | Xray / Zephyr right in the tasks | Test cases (top tier) or an external service | An external service with links to issues |
| Bug ↔ feature link | Issue links (`is caused by`, `blocks`) | Linked items, sub-tasks | Sub-issues |
| Pre-release report | A "bugs per release" dashboard through JQL | A filter by milestone | A view with a filter by milestone |

For QA, Jira + Xray is the most convenient: cases, runs and bugs in one place, and the system itself does not let a task into Done without verification.
For a small QA team (1–2 people), GitHub + Qase gives the same result without moving.

## Processes for a large team

These rules are the same for any tool; the tool only decides how many of them a machine checks and how many a person does.

### 1. Roles

| Role | Responsible for | Moves the task |
|---|---|---|
| Team lead | Backlog order, priorities, acceptance criteria, WIP limits | Backlog → Ready |
| Developer | Code, PR, linking the PR to the task, notes for QA | Ready → In Progress → In Review |
| Reviewer | Review within 1 working day | Approval → merge |
| Release manager (on duty) | A build for testers, the build number in the tasks | → In testing |
| QA | Verification on a build, bug reports, regression before a release | In testing → Done or back |

### 2. Rituals

| Meeting | How often | Who | What we do with the board |
|---|---|---|---|
| Stand-up | Daily, 15 min | Team | Walk the board **from right to left**: first what is closer to Done |
| Grooming | Once a week | Team lead + 1–2 developers + QA | Acceptance criteria, Effort, moving to Ready |
| Planning | At the start of an iteration (2 weeks) | Team | Choosing tasks from Ready for the iteration |
| Retro | At the end of an iteration | Team | Where tasks got stuck and why |
| Team lead sync | Once a week | Team leads of every team | Cross-team blockers (`Blocked by`) |

### 3. WIP limits

- **In Progress:** no more than 1 task per developer (2 if one is blocked).
- **In Review:** no more tasks than developers.
  If the limit is exceeded, review first, then new code.
- **Ready:** a stock for 1–2 weeks, no more; everything else waits in Backlog.

### 4. Definition of Ready and Definition of Done

**Ready** when:

- Acceptance criteria are written
- There is a design in [Done on the design board](#a-design-team), or it says explicitly that none is needed
- `Priority`, `Effort`, `Work type`, `Area` are filled in
- Effort is not High (otherwise the task has to be split into sub-issues)
- There is no open blocker from the backend

**Done** when:

- The PR is merged with an approval and green CI
- The change is in the team's test environment, with the build or version number in Build
- QA verified the acceptance criteria on that build
- A Bug has a regression test

### 5. Naming

| What | Format | Example |
|---|---|---|
| Branch | `<type>/<id>-<short>` | `fix/42-checkout-crash` |
| Commit | A verb in the imperative mood + the ID in parentheses | `Hide the checkout screen in the app switcher (S-1)` |
| PR | Like the commit + `Closes #N` in the description | `Closes #42` |

In Jira, the `KEY-123` key is used in the branch name instead of `#N`, because without it the integration will not link the PR to the task.

### 6. When there are several teams

- One board per team with **the same** statuses and fields.
- A feature that spans several teams is a parent task (epic) with a sub-issue on each board.
- Management has a separate Roadmap view: epics only, by date.
- A blocked cross-team task has a link to the blocking task in `Blocked by`, not just text.

## Bug report template

```
**Build:** 1.4.0 (212) · **Environment:** Dev / Prod
**Device:** Pixel 7, Android 14
**Preconditions:** test account, the data on it, network
**Steps:**
1. …
**Expected:** …
**Actual:** …
**Reproducibility:** Always / Sometimes / Once
**Last working build:** 1.3.2 (205)
**Screenshot / video:** …
**Logs:** …
**Severity:** Blocker / Major / Minor
```

In GitHub this is an issue form in `.github/ISSUE_TEMPLATE/bug.yml` (ready-made templates are in the [templates](../templates/) folder), in GitLab it is `.gitlab/issue_templates/Bug.md`, in Jira it is the fields of the Bug type.
For a batch of bugs, the same template is written in the file [bug-report.md](../templates/bug-report.md) and filed by a script ([guide](qa-bug-reports.md)).

## Recommendation

**If the code is already in GitHub, run every team in GitHub Projects with one process, and move to Jira when one of the triggers below fires.**
The reference board can be copied for each team.
Keeping Trello for one of the teams is not worth it: it has no testing status, no shared fields and no link to PRs, so shared epics would have to be run by hand.
GitHub's weakest point is test cases and reports; they are covered by a separate tool for cases, the Team field and the Roadmap and QA views.
GitLab is worth considering only if the company moves all its code there, not for the sake of the board.

**Triggers for moving to Jira:**

- Joint releases of several teams no longer fit into the Roadmap view: dependencies between epics, dates and a risk report are needed.
- A PM or a customer needs regular reports that GitHub does not give.
- QA keeps more than ~200 test cases and runs regular regression passes.
- Despite agreements, work that bypasses the statuses keeps happening (Done without QA).

### Plan for the first 2 weeks

- [ ] Align the `area:` labels with the `Area` field
- [ ] Check the target statuses of the `Pull request linked` and `Pull request merged` automations
- [ ] Add the `Team`, `Build` and `QA result` fields
- [ ] Create the "QA", "My tasks" and "Roadmap" views
- [ ] Add the Bug, Feature and PR templates to every repository
- [ ] Hand filling in `Build` over to CI (fastlane) after the build upload
- [ ] Choose a tool for test cases together with QA
- [ ] Move the team that lives in Trello to a GitHub board
- [ ] Create a board for the backend if there is none
- [ ] Move each team's bugs to its repository and close the duplicates

### Questions to settle

- How many teams and people will work on the boards in 6 months?
- Does the company already pay for Jira or GitLab?
- How many people are in QA, and do they need full test management right now?
- Where do epics live: in a separate planning repository or in the owner team's repository?
