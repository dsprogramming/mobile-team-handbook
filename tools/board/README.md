# Board scripts

**English** · [Українська](README.uk.md)

Six scripts that create a GitHub board following the process in this handbook, fill it with tasks from a Markdown document, file bugs and tasks from a Markdown file, file an epic with its sub-issues, move cards between statuses, and show the state of the board.

> The scripts are generic: they contain no names of organisations, repositories or boards.
> Everything specific is passed as arguments (`--owner`, `--repo`, the board number) or set once in `handbook.toml`: see [connecting a project](../../docs/process/connect-a-project.md).
> The example backlog [example-backlog.md](example-backlog.md) is written for an invented "Demo Shop" app.

The process itself — statuses, fields, automations — is described in [process/board-and-workflow.md](../../docs/process/board-and-workflow.md).

## How it works

Four steps, one after another.
Each is safe to rerun: the scripts do not touch code, skip what already exists, and have a `--dry-run` mode.

| Step | Script | What we get |
|---|---|---|
| 1 | [create_board.py](create_board.py) | A board: six statuses in order with colours, the Work type, Area and Blocked by fields, the organisation fields and a Board view |
| 2 | [import_issues.py](import_issues.py) `--labels-only` | The `priority:`, `area:` and `source:` labels in the repository |
| 3 | [import_issues.py](import_issues.py) | One issue for each item of the document; the board picks them up by itself |
| 4 | [board_report.py](board_report.py) | A Markdown snapshot of the board, grouped by status |
| — | [create_issues.py](create_issues.py) | One or many bugs or tasks from a Markdown file, straight onto the board with the Status, Work type, Area and Blocked by fields |
| — | [create_epic.py](create_epic.py) | An epic with sub-issues in the teams' repositories, the links, the "Attached tasks" table, priority and dates for the Roadmap |
| — | [set_status.py](set_status.py) | Issues and pull requests moved to another status, in one call |

Steps 1–3 are a one-time setup per repository.
Step 4 is run whenever a report is needed.
`create_issues.py` is for the daily work of QA and developers (see [Create issues from a file](#create-issues-from-a-file)).

## What you need

Everything runs in an ordinary terminal: Python 3 and the GitHub CLI, without any IDE or AI tools.

- `python3` 3.9 or newer; on macOS it comes with the Xcode command line tools (`xcode-select --install`).
- `gh`, the GitHub CLI, signed in.
- `git` that already pushes to the repository, because `import_issues.py` takes the same token.
- **Write access to the repository** (to create issues and labels) and **permission to create projects in the organisation** (to create the board).
  An ordinary organisation member usually has the first, but not always the second: if `create_board.py` fails with an access error, ask the organisation owner.

```bash
brew install gh
gh auth login
gh auth refresh -s project
```

Three things need access, and each has its own path:

- `create_board.py`, `set_status.py` and `board_report.py` work through `gh`, so they need the `project` scope, which `gh auth refresh -s project` adds.
- `import_issues.py` does **not** use `gh`.
  It takes the token from the system credential store through `git credential fill` and talks to the REST API directly, so it needs a token with the `repo` scope, the same one `git push` already uses.
  The script asks you to paste nothing and stores nothing.
- The board's workflows are switched on **in the browser**, because there is no API for them (see [What stays manual](#what-stays-manual)).
  The organisation fields themselves (`Priority`, `Effort`, the dates) are created once by **an organisation admin**; the script only connects them to the board.

## Task document format

The backlog is not typed into the board by hand but parsed from a Markdown document: a code review, an audit or any list of tasks.
The heading format is strict:

```markdown
## 1. Security

### 🔴 S-1. Checkout screen visible in the app switcher snapshot

Everything under the heading up to the next heading
becomes the issue description.
```

- `###` + a severity emoji + `<LETTER>-<NUMBER>.` + a title → one issue titled `[S-1] Checkout screen visible in the app switcher snapshot`.
- `##` is a section name that goes into the issue's caption; no issue is created from it.
- A `###` without an emoji and an ID is skipped, so `### Severity legend` does not become a task.
- The emoji sets the priority: 🔴 urgent · 🟠 high · 🟡 medium · 🔵 low.
  The names match the organisation's `Priority` field, so the labels look like `priority: urgent`, not `priority: critical`.
- The letter sets the area: `S` security · `B` bug · `A` architecture · `Q` code-quality · `T` build-release · `P` product · `G` repository · `I` process.
  Your own prefixes go into the `AREA` dictionary at the top of `import_issues.py`.

If an item's title in the document changes after the import, the script creates a **second** issue: it finds already created tasks by their full title.

## Running

### 1. Create the board

First look at the plan:

```bash
python3 create_board.py --owner <org> --title "Android" --test-status "Internal testing" --dry-run
```

Then create the board:

```bash
python3 create_board.py --owner <org> --title "Android" --test-status "Internal testing" --repo <repo>
```

- `--test-status` is the name of the fifth status: `In TestFlight` for iOS (the default), `Internal testing` for Android, `In Staging` for the web, `Deployed to staging` for the backend.
- `--areas "Auth,Catalog,Profile"` replaces the generic list of areas with your app's feature folders.
- `--repo` is only filled into the list of manual steps at the end; the script cannot switch a workflow on.
- `--kind design` creates a [design team](../../docs/process/board-and-workflow.md#a-design-team) board: the fifth status is `Design review`, the status descriptions speak of mock-ups, a `Figma` field is added, and the pull request workflows are left off.
- `--org-fields` lists the organisation fields to connect; the default is `Priority,Effort,Start date,Target date`, and an empty value skips the step.

The script rewrites the built-in `Status` field to `Backlog → Ready → In Progress → In Review → <test> → Done` with colours from grey to green, and adds the `Work type`, `Area` and `Blocked by` fields.
Then it connects the organisation fields and adds a `Board` view whose cards show `Priority`, `Effort` and `Area`, because a new project starts with a Table view only.
These two steps use newer GitHub API calls: if GitHub refuses one, the script does not stop but moves that step to the list of manual ones.
For `Backlog` it takes the id of the first existing status option, so the `Default` flag and the `Item added to project` workflow binding are kept.
This matters: if the option is deleted and created again, both disappear, and every imported issue lands on the board without a status.

### 2. Create the labels

```bash
python3 import_issues.py --file REVIEW.md --repo <org>/<repo> --labels-only
```

The script creates `priority: urgent/high/medium/low`, an `area: …` for every prefix, and a source label.
For `REVIEW.md` that is `source: code-review`, for `IMPROVEMENTS.md` it is `source: improvements`, and for other files it is the value of `--source-label`.
Existing labels are skipped, so the command can be repeated.

### 3. Import the tasks

First look at what will be created (changes nothing):

```bash
python3 import_issues.py --file example-backlog.md --repo <org>/<repo> --dry-run
```

See the full description of one issue exactly as it will be published:

```bash
python3 import_issues.py --file example-backlog.md --repo <org>/<repo> --dry-run --show-body --limit 1
```

Import the most urgent ones first, check them on the board, and then the rest:

```bash
python3 import_issues.py --file REVIEW.md --repo <org>/<repo> --severity urgent
```

```bash
python3 import_issues.py --file REVIEW.md --repo <org>/<repo>
```

The script first reads the titles of all existing issues and skips the ones that already exist, so after a partial import a rerun continues instead of duplicating.
It waits 2 seconds between creations (`--sleep`), so as not to hit GitHub's rate limit.

**Issues land on the board by themselves.** The script has no access to Projects and does not need it: the board's `Auto-add to project` workflow watches `is:issue is:open` in the repository and adds them.
If this workflow is off, the issues are created and the board stays empty — the most common reason why "nothing works".

### 4. Look at the board

```bash
python3 board_report.py --owner <org> <number>
```

```bash
python3 board_report.py --owner <org> <number> <number> > board.md
```

The board number is the number in its address: `github.com/orgs/<org>/projects/<number>`.
In the report the tasks are grouped by status, with priority, effort, work type, area and assignees.

## Create issues from a file

`import_issues.py` is for a one-time import of a review.
For daily work there is [create_issues.py](create_issues.py): it files one bug or ten from one Markdown file and puts them straight on the board with the Status, Work type, Area and Blocked by fields.

- Bugs are validated against the repository's form (`bug.yml`): required fields, dropdown values, and the description is assembled the same way GitHub assembles a submitted form.
- The whole file is checked first; if anything is wrong, nothing is created.
- Tasks created earlier are skipped, so a rerun is safe.
- Features and technical tasks without a form are published as is.

```bash
python3 create_issues.py --file example-bugs.md --repo <org>/<repo> --project <number> --dry-run
```

The full guide — the file format, every key, screenshots, errors and a checklist — is in [process/qa-bug-reports.md](../../docs/process/qa-bug-reports.md).
The example file is [example-bugs.md](example-bugs.md), and the blank template is [templates/bug-report.md](../../docs/templates/bug-report.md).
The script needs `gh` with the `project` scope (`gh auth refresh -s project`).

## Move cards to another status

[set_status.py](set_status.py) takes a status and any number of issues or pull requests, by number or by address:

```bash
python3 set_status.py "In Review" 64 https://github.com/example-org/shop/pull/166
```

The repository and the board come from `handbook.toml`; without it add `--repo <owner>/<name> --project <board number>`.

- An item that is not on the board yet is added first.
- The statuses are read from the board, so a renamed status needs no change in the script; `--list` prints them.
- Everything is checked before the first change: with an unknown status or a missing issue nothing moves.
- `--dry-run` checks the same and changes nothing.

## File an epic with sub-issues

For the [product board](../../docs/process/board-and-workflow.md#a-product-board-for-epics) there is [create_epic.py](create_epic.py): one Markdown file describes the epic and its sub-issues in the teams' repositories.

1. It creates the epic and every sub-issue that does not exist yet; the same title in the same repository counts as existing.
2. It links the sub-issues to the epic.
3. It replaces `<!-- attached-tasks -->` in the epic text with the "Attached tasks" table: one row per sub-issue with its link, and one "link pending" row per team named in the optional `pending` key, for a team whose sub-issue comes later.
4. It sets the organisation fields `Priority`, `Start date` and `Target date`, which the Roadmap is built from.

The file, the dates, the priority option, the organisation fields and duplicates are checked first; if anything is wrong, nothing is created.
A value that contains `: ` goes in quotes, as in the example: `title: "[QA] Final check: promo code"`.
A rerun is safe: existing issues and links are reused, and the epic text is updated from the file.

```bash
python3 create_epic.py --file example-epic.md --offline     # the file only, no GitHub
python3 create_epic.py --file epic.md --dry-run --lang uk   # read GitHub and show the plan
```

The example file is [example-epic.md](example-epic.md), and the blank template is [templates/analysis/epic.md](../../docs/templates/analysis/epic.md).
Linking a sub-issue needs write access to its repository; without it the script creates the issue but reports that the link and the type are missing.

## How to check that it worked

After step 1, six statuses in order and the fields with options (the `Blocked by` text field is not shown here, as it should be):

```bash
gh project field-list <number> --owner <org> --format json --jq '.fields[] | select(.options) | {name, options: [.options[].name]}'
```

After step 2, the labels are in place:

```bash
gh label list --repo <org>/<repo> --limit 100 | grep -cE "priority:|area:|source:"
```

After step 3, every item of the document became an issue, so these two numbers must match:

```bash
python3 import_issues.py --file REVIEW.md --repo <org>/<repo> --dry-run | tail -1
```

```bash
gh issue list --repo <org>/<repo> --state all --limit 500 --json title --jq '[.[] | select(.title|test("^\\[[A-Z]-[0-9]+\\]"))] | length'
```

And the tasks really got onto the board:

```bash
python3 board_report.py --owner <org> <number>
```

If the tasks are visible in `Backlog`, the whole chain works.
If the issues exist but the board is empty, the `Auto-add to project` workflow is off.

## If something went wrong

| What you see | What it means |
|---|---|
| `Cannot find REVIEW.md (looked in …)` | You are in the wrong folder: go where the document is, or pass the full path in `--file` |
| `Unknown prefix X-` | The letter is not in the `AREA` dictionary: add it at the top of `import_issues.py` |
| `No GitHub token in the credential store` | Run any `git fetch` in the repository: the script takes the token `git push` uses |
| `HTTP 403` from the issues API | The token has no `repo` scope, or you have no write access to the repository |
| `HTTP 404` on `POST /repos/.../issues` | A wrong `--repo`, or issues are turned off in the repository settings |
| `gh project … failed: … insufficient scopes` | Run `gh auth refresh -s project` |
| Issues created, the board is empty | `Auto-add to project` is off or watches another repository |
| Everything merged goes to `Done` instead of the fifth status | The `Pull request merged` workflow still has its default value |
| Duplicates after a rerun | An item's title in the document changed after the first import |
| `Nothing to import.` | `--severity` found nothing, or `--limit 0` |
| Only bugs of another repository land on the board | A new `Auto-add to project` kept its defaults: the first repository in the list and a filter with `label:bug` |
| A red "!" next to a workflow, and it switched itself off | The status list changed and the workflow pointed at a deleted status: pick the status again and switch it on |
| The issue was created without its type and labels | No write access to the repository: GitHub silently drops `type` and `labels` |
| Linking a sub-issue: `HTTP 404` or `FORBIDDEN … AddSubIssue` | No write access to the sub-issue's repository |
| `gh project item-edit` cannot set `Priority` or `Effort` | These are organisation issue fields, not project fields: their values are set on the issue with the GraphQL `setIssueFieldValue` mutation, as [create_epic.py](create_epic.py) does |
| The cards on the Board view show only titles | The view was created by hand: View options → Fields → tick `Priority`, `Effort` and `Area` |

## What stays manual

GitHub has no API to switch workflows on, so scripts cannot do these.
Everything is done in the browser, mostly on the `https://github.com/orgs/<org>/projects/<number>/settings` page.

| Where | What | Why it matters |
|---|---|---|
| Table view → `+` in the header row | Only if the script reported it could not connect them: add the organisation fields `Priority`, `Effort`, `Start date` and `Target date` from the organisation's list | If you create your own fields with the same names through `+ New field`, you get two different `Priority` fields that look the same but never match; the values of connected fields are set by a script ([create_epic.py](create_epic.py)) |
| Workflows | `Auto-add to project` → your repository, filter `is:issue is:open` | Without it, the import creates issues that never appear on the board; by default GitHub fills in the first repository in the list and a filter with `label:bug`, and both have to be changed |
| Workflows | `Pull request merged` → the fifth status (a code board) | By default it sets `Done`, and then the testing column loses its meaning |
| Workflows | `Item added to project` → `Backlog` | Must be right from the start, because `Backlog` inherits the `Default` flag |
| Workflows | `Item closed` → `Done` | — |
| Workflows | `Code changes requested` and `Item reopened` → `In Progress` | Both are off by default and have to be switched on; a design board needs only `Item reopened` |
| Settings → README | Paste the board description | This is what a new team member opens to understand what each column means |
| Settings → Short description | A short board description | Shown in the organisation's project list |
| Settings → Manage access | Base role `Read`, `Write` for the team | A new board often has Base role `Write`; visibility stays `Private`, because `Public` opens it to the internet |

The script prints this list itself after step 1.

## Is an AI assistant needed

For everything on this page, no.
The scripts use only the Python standard library, `gh` and the GitHub REST API.

One thing is not automated: **writing the task document itself**.
A code review or an audit is written by a person who reads the code, alone or together with an assistant, and then checks the result.

| What | How |
|---|---|
| Decide which tasks there are and write the document | A person, optionally with an AI assistant |
| Everything after that: board, labels, issues, reports | These scripts from the terminal |

If the backlog already exists in another form, no review is needed: it is enough to rewrite it in the [heading format](#task-document-format), and the import works the same way.

## How to set it up for another team

1. Write the tasks into a Markdown document in the heading format above; without the emoji and the `X-N.` ID nothing gets parsed.
2. `create_board.py --owner <org> --title "<name>" --test-status "<fifth status>"`.
3. Go through the list of manual steps, especially `Auto-add to project` for the new repository.
4. `import_issues.py --file <document> --repo <org>/<repo> --labels-only`, then the same without `--labels-only`.
5. Paste a board README adapted from [process/board-and-workflow.md](../../docs/process/board-and-workflow.md).

For a design team, add `--kind design` in step 2 and skip step 4: its tasks come from epics through [create_epic.py](create_epic.py).
The full checklist for a new team, from the organisation team to access, is in [Adding a new team](../../docs/process/board-and-workflow.md#7-adding-a-new-team).

Two things are worth adjusting for your app: the list of areas (`--areas` or `DEFAULT_AREAS` in `create_board.py`) and the `AREA` prefix dictionary in `import_issues.py`.

## Why it is built this way

**The field is called `Work type`, not `Type`.** GitHub reserves `Type` for the built-in issue types, so a project field with that name is silently not created.

**`Status` is rewritten, not created anew.** The script takes the id of the first existing option for `Backlog`.
That option carries the `Default` flag, and the `Item added to project` workflow points at it; if it is deleted, both links disappear, and every imported issue arrives without a status.

**The import does not touch the Projects API.** It creates issues and stops, and the board picks them up through its own `Auto-add to project` workflow.
So the script needs only an ordinary token with the `repo` scope, but the workflow has to be on, otherwise the issues show up nowhere.
