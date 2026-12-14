# Moving a team from Trello to GitHub Projects

**English** · [Українська](trello-to-github.uk.md)

> **This is general advice, not the document of a particular project.**
> There are no names of companies, repositories or real tasks: every example is invented and shows the approach.
> The advice is for a team that keeps its tasks in Trello and its code in GitHub.
> The examples are mobile, but the approach is the same for iOS, Android, web or backend.

The full process for several teams (iOS, Android, web, backend, QA), the comparison of Jira, GitLab and GitHub, roles, rituals and WIP limits are in [board-and-workflow.md](board-and-workflow.md).

## In short

The team moves from Trello to a GitHub board with the same statuses, fields and automations as the other teams.
QA files bugs in the repository of the team whose code it is, so the PR closes its own bug.
Done means "QA verified it on a build", not "merged".

## Why move

When tasks live in Trello and code lives in GitHub, the same piece of work easily spreads over several places.
A typical picture:

| Where | What is there | State |
|---|---|---|
| Trello | Card "Fix crash when opening checkout" | Done |
| Android repository | PR with the fix | Merged |
| Android repository | Issue about this crash | Still open |
| Shared QA board | Bug from QA about the same crash | Status Bug |

The developer did the work, but QA and the team leads do not see it.
Trello has no link to the PR, so everything has to be synchronised by hand.

On GitHub it is one issue: a PR with `Closes #N` moves it across the board itself, and QA closes it after verifying it on a build.

## What changes

Instead of 4 Trello lists there will be 6 statuses, of which only Ready and Internal testing are new.

| Trello | GitHub board | What it means | Who moves it |
|---|---|---|---|
| To-do | Backlog | Recorded, not planned | Automatically when the issue is created |
| To-do | Ready | Has acceptance criteria and design, can be taken | Team lead |
| Doing | In Progress | Someone is writing code, there is an assignee | Developer |
| On Review | In Review | PR is open, waiting for review | Automatically when a PR is linked |
| — | Internal testing | Merged and in a Google Play Internal testing build | Automatically after the merge, versionCode in the Build field |
| Done | Done | QA verified it on a build | QA |

For iOS the fifth status is called In TestFlight, and for web and backend it is In Staging.

**Fields instead of coloured labels:**

- `Priority`: Urgent · High · Medium · Low
- `Effort`: High · Medium · Low
- `Work type`: Bug · Feature · Chore · Refactor · Spike
- `Area`: the part of the app (Auth, Networking, Profile, Notifications…)
- `Blocked by`: a link to the blocking task and a short note
- `Build`: the versionCode of the build that contains the change
- `QA result`: Passed · Failed · Not needed

Blocked is not a status.
A blocked task stays in its column, and the reason goes into `Blocked by`.

## GitHub Projects automations

A person does three things by hand: writes the issue, opens a PR with `Closes #N` and sets `QA result`.
The board's built-in automations do the rest:

| Automation | What it does |
|---|---|
| Auto-add to project | Every new issue from the repository lands on the board |
| Auto-add sub-issues | Sub-issues are added together with their parent |
| Item added to project | Sets the Backlog status |
| Pull request linked to issue | A linked PR moves the task to In Review |
| Pull request merged | The merge moves the task to the fifth status |
| Item closed | A closed issue moves to Done |
| Auto-close issue | A task in Done closes the issue |

Without `Closes #N` in the PR the transitions do not fire, and the task has to be dragged by hand.

## Working on tasks

### Developer

1. **The task appears by itself.** A new issue in the repository lands on the board in Backlog.
2. **Take a task only from Ready.** Put yourself in Assignees and move it to In Progress.
3. **Branch:** `<type>/<number>-<short>`, for example `fix/42-checkout-crash`.
4. **Commit:** a verb in the imperative mood, for example `Fix crash when opening checkout with an empty cart`.
5. **PR:** the first line of the description is `Closes #42`, then a "How to test" section for QA.
   The task moves to In Review by itself.
6. **After the merge** the task moves to Internal testing, and whoever uploads the build writes the versionCode into `Build`.
7. **If QA sends the task back** (`QA result = Failed`), it goes to In Progress again, to the same developer.

### QA

1. A bug in the Android app is filed as an issue in the Android repository using the Bug template, without prefixes such as `[AndroidTest]`.
2. An API error (500, a wrong response, a link from an email) is filed in the backend repository.
3. Before creating a bug, search for duplicates; if one exists, add a comment with the versionCode.
4. In the template give the versionCode, environment (Dev / Prod), device and Android version, steps, expected and actual result, screenshot, severity.
5. You verify on Internal testing: Passed → Done, Failed → a comment with the versionCode and back to In Progress.

### Severity and priority

Severity (how bad it is) is set by QA, and Priority (when to do it) by the team lead.

| Severity | When | Example | Typical Priority |
|---|---|---|---|
| Blocker | Crash, data loss, cannot sign in or pay | The app crashes after tapping "Place order" | Urgent |
| Major | A feature does not work, but there is a workaround | The price filter does not work, but the item can be found by search | High |
| Minor | Validation, layout, text | The promo code field has no hint | Medium / Low |

### What not to do

- Do not use Bug as a status: Bug is a `Work type`, and the task stays in its real status.
- Do not create draft cards right on the board: they are not visible in the repository, and a PR will not close them.
- Do not file one team's bug in another team's repository, because then the PR will not close it.
- Do not move a task to Done without verifying it on a build and without `QA result`.

## Templates in the repository

Form templates go into `.github/ISSUE_TEMPLATE/`, and the PR template into `.github/pull_request_template.md` in the team's repository.
The forms start working on the New issue button as soon as they reach the default branch.
Ready-made templates for iOS and Android are in the [templates](../templates/) folder.

## Migration plan

The migration takes about a week and does not stop the work.

- [ ] Agree with the team on what the coloured Trello labels mean, and map them to `Work type`, `Priority` or `Area`.
- [ ] Decide who on the board is a developer, a team lead and QA.
- [ ] Agree on what Done meant in Trello: "merged" or "verified on a build".
- [ ] Check whether Trello had Power-Ups, Custom Fields or automation rules, so no data is lost.
- [ ] Create a GitHub board with the same statuses, fields and automations as the other teams.
- [ ] Add the Bug, Feature and PR templates to the repository.
- [ ] Move the cards into issues: To-do → Backlog or Ready, Doing → In Progress, On Review → In Review, Done → Done or Internal testing.
- [ ] Move the team's bugs out of other repositories with Transfer issue and close the duplicates.
- [ ] Make the Trello board read-only.
- [ ] Hold a 15-minute meeting and walk through the new board together.

## How to tell the team

Start with their own pain, not with theory: show one task that currently lives in three places.
Say that the changes are few: the columns are almost the same, and there is less manual work.
Ask a few questions, so the team takes part in the decision rather than receiving it from above.
Give a concrete plan and a deadline.
