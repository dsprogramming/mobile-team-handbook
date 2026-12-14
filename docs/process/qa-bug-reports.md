# Bug reports: how to write them and how to file a whole regression run with one command

**English** · [Українська](qa-bug-reports.uk.md)

A guide for QA engineers.
The first half is about the bug report itself: which fields it has, what to write in them and why each one matters to the developer.
The second half is about automation: after a regression run, every bug found is written in one Markdown file and filed on GitHub with one command, straight onto the board with the right fields.

> **In short**
>
> | How many bugs | How to file |
> |---|---|
> | One or two | In the browser: **New issue → Bug**, the form prompts for every field |
> | Three or more, for example after a regression run | In a file from the [template](../templates/bug-report.md), then `create_issues.py --dry-run` and `create_issues.py` |
>
> Both ways give identical issues: the script assembles the description exactly the way GitHub assembles a submitted form.

## Contents

1. [What makes a bug report good](#1-what-makes-a-bug-report-good)
2. [Bug report fields](#2-bug-report-fields)
3. [Title](#3-title)
4. [Severity, reproducibility, regression](#4-severity-reproducibility-regression)
5. [Screenshots, videos and logs](#5-screenshots-videos-and-logs)
6. [Many bugs from one file: setup](#6-many-bugs-from-one-file-setup)
7. [File format](#7-file-format)
8. [Running it](#8-running-it)
9. [What the script checks before creating anything](#9-what-the-script-checks-before-creating-anything)
10. [After the run](#10-after-the-run)
11. [If something went wrong](#11-if-something-went-wrong)
12. [Checklist before the run](#12-checklist-before-the-run)
13. [Questions and answers](#13-questions-and-answers)
14. [Honest limitations](#14-honest-limitations)

The files involved:

| File | What it is |
|---|---|
| [templates/ISSUE_TEMPLATE/bug.yml](../templates/ISSUE_TEMPLATE/bug.yml) | The bug form in the browser; the single source of truth for the fields |
| [templates/bug-report.md](../templates/bug-report.md) | A blank file template for QA: copy it and fill it in |
| [tools/board/example-bugs.md](../../tools/board/example-bugs.md) | A filled-in example: four bugs from one regression run |
| [tools/board/create_issues.py](../../tools/board/create_issues.py) | The script that files bugs from the file |

---

## 1. What makes a bug report good

A good bug report is one from which the developer **reproduces the bug on the first try without asking a single question**.
Everything else follows from this rule.

- **One bug, one issue.** Two bugs in one issue cannot be closed separately, and the second gets lost when the first is closed.
- **Facts, not conclusions.** "After tapping "Pay" the app closes" is a fact.
  "Payment is broken" is a conclusion from which nothing can be reproduced.
- **Expected separately from actual.** The developer should see the gap between them, not guess what exactly is wrong.
- **Exact error texts.** Copy the alert text word for word: it is what people search the code for.
- **No judgements or emotions.** "Looks terrible" does not help; "the button overlaps the price on iPhone SE" does.
- **No secrets.** No passwords, no tokens, no real card data; black out personal data on screenshots.

---

## 2. Bug report fields

The fields are the same in the browser form and in the file: [bug.yml](../templates/ISSUE_TEMPLATE/bug.yml) defines them.
In the file, each field is written either as a line in the settings block (`build: 1.4.0 (212)`) or as a `### Field name` section with any number of lines.

| Field | Key in the file | Required | What to write | Why the developer needs it |
|---|---|---|---|---|
| **Build** | `build` | ✅ | Version and build number: `1.4.0 (212)` | To know whether the fix is in this build |
| **Environment** | `environment` | ✅ | `Dev` or `Prod` | Different backends and data: the bug may be in only one |
| **Device and OS version** | `device` | ✅ | `Pixel 8, Android 15` | Some bugs appear only on one OS or screen size |
| **Preconditions** | `preconditions` | — | Test account (without the password), its data, settings, network | The steps work only from the same state |
| **Steps to reproduce** | `steps` | ✅ | Numbered steps, one action per step | To walk the same path |
| **Expected** | `expected` | ✅ | What should have happened; a link to the design or the acceptance criteria | To know what counts as correct |
| **Actual** | `actual` | ✅ | What happened, with the exact error text | To see where exactly the gap is |
| **Reproducibility** | `reproducibility` | ✅ | `Always`, `Sometimes` or `Once` | To tell "fixed" from "did not happen this time" |
| **Last working build** | `last working build` | — | The newest build where it still worked | Marks a regression and narrows the search to the changes between builds |
| **Screenshot or video** | `attachments` | — | A public link, or a file added in the browser | To see what QA saw |
| **Logs** | `logs` | — | Crash log, console, request and response | A crash without a log is often impossible to find |
| **Severity** | `severity` | ✅ | `Blocker`, `Major` or `Minor` | To triage bugs in the right order |
| **Related feature or epic** | `related` | — | The number of the task being tested: `#42` | To connect the bug with the feature and its PR |

GitHub shows an empty optional field as *No response*; the script does the same, so issues from the browser and from the file cannot be told apart.

---

## 3. Title

The title is what people see on the board, in search and in the release list.
Formula: **what is broken + where + under which condition** (the condition when it matters).

| ❌ Bad | ✅ Good | What is wrong with the bad one |
|---|---|---|
| Cart bug | The cart is empty after returning to the app from the background | It does not say what exactly is broken |
| Crash | The app closes after tapping "Place order" with a saved card | It does not say where and under which condition |
| Filter does not work!!! | The price filter ignores the upper limit | Emotions instead of facts |
| [Android][Bug] Promo code | The promo code field on the payment screen has no hint | The prefixes duplicate the repository and the Work type field |

Prefixes such as `[Bug]` or `[Android]` are not needed: the type is visible from the Work type field, and the platform from the repository.

---

## 4. Severity, reproducibility, regression

### QA sets the severity, the team lead sets the priority

**Severity** is how bad it is for the user.
**Priority** is when it gets fixed; the team lead sets it during triage, because they see the release, the risks and the other tasks.
So in the file QA does **not** write `priority: …` labels.

| Severity | When | Example |
|---|---|---|
| **Blocker** | Crash, data loss, cannot sign in or pay | The app closes after "Place order" |
| **Major** | A feature does not work, but there is a workaround | The price filter does not work, but the item can be found by search |
| **Minor** | Validation, layout, text | The promo code field has no hint |

### Reproducibility

| Value | What it means | What to add |
|---|---|---|
| **Always** | Every attempt | — |
| **Sometimes** | At least one of several attempts | Write in "Actual" how many attempts out of how many, for example "3 of 10" |
| **Once** | Seen once, could not repeat it | A video or a log is a must: there will be no other traces |

### Regression

If you know a build where everything still worked, put it in `last working build`.
Then the developer only has to look at the changes between two builds, not search the whole code.

---

## 5. Screenshots, videos and logs

### What GitHub cannot do

**An image or a video can be uploaded to an issue only in the browser**: drag the file into the issue text or into a comment.
GitHub has no API for attachments, so neither the script, nor `gh`, nor any other tool can upload a file from your computer.

### What to do about it

| Way | How | When it fits |
|---|---|---|
| **Drag the file in the browser** | After creation, open the issue and drag the file into a comment | Always; the only way for videos and private screenshots |
| **A public link to the image** | `![What the screenshot shows](https://…/screen.png)` right in the file | The image already sits on a service with direct public links |
| Put the files into the repository | Commit `screens/*.png` and link to them | Not recommended: the repository grows, and screenshots are needed only until the fix |

### Can external links be used

**Yes**, any public `https://` link works, but with three conditions:

1. **The link must lead to the file itself**, not to a preview page.
   `https://…/screen.png` shows up as an image.
   A "Share" page from Google Drive, Dropbox, OneDrive or iCloud is an HTML page, so the issue gets a broken image; the script warns about such links.
2. **The file must be accessible without signing in.**
   GitHub shows external images through its proxy (camo), which fetches them without your cookies.
   A link that opens only for you (a private Drive, Slack, a corporate SharePoint) will open for nobody in the issue.
3. **Public means public.**
   Anyone with the link sees the file, even if the repository is private.
   So always black out personal data on screenshots, and use only dragging in the browser for anything sensitive.

An external video is not embedded in the issue: it becomes an ordinary link that opens the video on another site.
Only videos dragged in through the browser get an embedded player.

### Local files in the bug file

If the file contains a path to a file on disk, for example `![No hint](screens/promo-field.png)`, the script does not break:

- instead of the image, the issue gets the note 📎 *Attach by hand: `promo-field.png`*;
- at the end of the run, the script prints a list: which issue to open and which file to drag into it.

This way you can write all the screenshots into the file at once, and then drag them in from the list in 2 minutes.

### Logs

Write the log in the `### Logs` section as plain text: the script wraps it in a code block itself.
Remove tokens, passwords, emails and phone numbers before pasting.

---

## 6. Many bugs from one file: setup

Done **once** per computer.

**1. Install the tools.**
You need `python3` (3.8 or newer) and the GitHub CLI `gh`; the script needs no other libraries.
On macOS:

```bash
xcode-select --install
```

```bash
brew install gh
```

On Windows, `gh` is installed from https://cli.github.com and Python from https://www.python.org; the commands below are the same.

**2. Sign in to GitHub and grant access to boards.**

```bash
gh auth login
```

```bash
gh auth refresh -s project
```

**3. Check.**

```bash
gh auth status
```

The output should show your login and the `project` scope.
The permissions needed are the usual ones: create issues in the repository and edit the board, the same as you do in the browser.

**4. Get the script.**
The [create_issues.py](../../tools/board/create_issues.py) script is one file with no dependencies.
It is easiest to keep the handbook nearby and run the script from it; copying it into the app repository is not necessary.

---

## 7. File format

Copy [templates/bug-report.md](../templates/bug-report.md) and name it, for example, `regression-1.4.0.md`.
A filled-in example is [tools/board/example-bugs.md](../../tools/board/example-bugs.md).

### File structure

```markdown
A note for people: what this run is. Text before the first `---` is not published.

---                            ← shared values block: no title
form: bug
build: 2.3.0 (41)
environment: Dev
device: Pixel 8, Android 15
work type: Bug
status: Backlog
---

---                            ← bug 1: a block with a title
title: App crashes after tapping "Place order" with a saved card
severity: Blocker
reproducibility: Always
area: Catalog
---

### Steps to reproduce         ← long fields as sections
1. Open the cart.
2. …

### Expected
…

### Actual
…

---                            ← bug 2
title: …
```

| Part | Rule |
|---|---|
| Settings block | `key: value` lines between two `---` lines |
| Shared values block | The first block in the file, without `title` and without text; every bug below gets its values |
| Bug | A block with `title`, then `### Field` sections |
| A value in one bug | Overrides the shared one; `labels` and `assignees` are added to the shared ones |
| `<!-- … -->` comments | Not published: handy for separating bugs or leaving hints |
| A `---` line in a bug's text | Stays in the text: it becomes a settings block only when `key: value` lines follow it |

### Settings block keys

**About the issue itself:**

| Key | What it sets | Example |
|---|---|---|
| `title` | Issue title | `title: Cart is empty after returning from the background` |
| `form` | Which form to validate against and build the description from | `form: bug` |
| `labels` | Comma-separated labels; the form adds `bug` itself | `labels: regression` |
| `assignees` | Comma-separated assignee logins | `assignees: dev-login` |
| `parent` | Make the bug a sub-issue of the feature being tested | `parent: #42` |

**About the board** (the values must match the board's options exactly; the script suggests the right ones):

| Key | Board field | Example |
|---|---|---|
| `status` | Status | `status: Backlog` |
| `work type` | Work type | `work type: Bug` |
| `area` | Area | `area: Catalog` |
| `blocked by` | Blocked by (text) | `blocked by: #57` |

**Form fields** — any field from the [table above](#2-bug-report-fields): a short one as a line in the block (`severity: Major`), a long one as a `### Steps to reproduce` section.
A section name can be written as in the form (`### Device and OS version`) or as the key (`### device`).

For dropdowns a short name is enough and the case does not matter: `severity: blocker` means "Blocker — crash, data loss, cannot sign in or pay".

### Not only bugs

Without `form`, the text is published as is, so the same script files features and technical tasks.
The title can then be the text's first `# …` heading instead of the `title` key.

---

## 8. Running it

The commands are run from the app repository's folder: then the script takes the form from its `.github/ISSUE_TEMPLATE/bug.yml`, the same one people see in the browser.
The form in the repository must be copied from the [handbook](../templates/ISSUE_TEMPLATE/bug.yml): the script does not accept fields the form does not have.

- `~/handbook` — the folder where you cloned the handbook.
- `<org>/<repo>` — the repository to file the bugs in.
- `<number>` — the number from the board address `github.com/orgs/<org>/projects/<number>`.
- On Windows, write `py` instead of `python3`.

### Step 1. Check, nothing is created

```bash
python3 ~/handbook/tools/board/create_issues.py --file regression-1.4.0.md --repo <org>/<repo> --project <number> --dry-run
```

The script checks the whole file and prints a plan:

```
4 issue(s) from regression-1.4.0.md → <org>/<repo>, board <org> #<number>

1. App crashes after tapping "Place order" with a saved card  [create]
   labels: bug
   Status: Backlog
   Work type: Bug
   Area: Catalog

3. Promo code field has no hint on the checkout screen  [create]
   …
   attach by hand: screens/promo-field.png

Dry run: 4 to create, 0 to skip, nothing created.
```

If there are errors, the script lists **all of them at once** with line numbers and creates nothing.

### Step 2. See the description as it will be published

```bash
python3 ~/handbook/tools/board/create_issues.py --file regression-1.4.0.md --repo <org>/<repo> --project <number> --dry-run --show-body --only 1
```

`--only 1` — only the first bug; `--only 2,4` — the second and the fourth.

### Step 3. Create

```bash
python3 ~/handbook/tools/board/create_issues.py --file regression-1.4.0.md --repo <org>/<repo> --project <number> --report created.md
```

At the end, the script prints a table with links to the created issues, and `--report` saves it to a file that is easy to paste into the test run report:

```
| # | Issue | Result |
|---|---|---|
| 1 | App crashes after tapping "Place order" with a saved card | #301 |
| 2 | Catalog price filter ignores the upper limit | #302 |
| 3 | Promo code field has no hint on the checkout screen | #303 |
| 4 | Cart is empty after returning to the app from the background | #304 |

Attach these files by hand (drag them into a comment or into the issue text in the browser):

- #303: `screens/promo-field.png`
```

### All options

| Option | What it does |
|---|---|
| `--file` | The bug file |
| `--repo` | The `<org>/<repo>` repository |
| `--project` | The board number; without it the issues are created, and the board's automation adds them to the board (then the file must not have board fields) |
| `--owner` | The board owner, if it is not the repository owner |
| `--forms-dir` | The folder with the forms; by default `.github/ISSUE_TEMPLATE` of the current folder, otherwise the handbook's templates |
| `--only` | Only the chosen bugs, by their order in the file |
| `--dry-run` | Only the check and the plan |
| `--show-body` | With `--dry-run`: show each bug's description |
| `--report` | Save the results table to a Markdown file |

---

## 9. What the script checks before creating anything

First **the whole file** is checked, and only if everything is fine is the first issue created.
There will not be half of the bugs on the board because of one mistake in the file.

| Check | Example message |
|---|---|
| Settings block keys | `bugs.md:24: \`colour\` is not a field of the \`bug\` form; fields: build, environment, …` |
| Required form fields | `bugs.md:8: required field \`Actual\` is empty` |
| Dropdown values | `bugs.md:10: \`Severity\` cannot be \`Critical\`; choose one of: Blocker, Major, Minor` |
| Text outside sections | `bugs.md:27: text outside a \`### <field>\` section` |
| A field set twice | `\`Severity\` is set twice (front matter line 22 and this section)` |
| Labels exist in the repository | `label \`priority: hot\` does not exist (issues 1, 2, 3)` |
| Board field options | `\`Area\` has no option \`Catalog\`; options: Auth, Networking, …` |
| Assignees | `\`octocat\` cannot be assigned: wrong login, or not a collaborator` |
| The parent task exists | `parent issue #99999 does not exist` |
| Identical titles in the file | `\`Same title\` appears twice in the file (lines 24 and 34)` |
| An issue with this title already exists | Not an error: the bug is skipped with the note `skip, exists as #151` |
| A link to a page, not to an image | A warning: `looks like a share page, not an image file` |

Thanks to the last two points, **running it again is safe**: what was created earlier is skipped, so after a network drop it is enough to run the same command again.

---

## 10. After the run

1. **Drag in the files** from the "Attach these files by hand" list, if there is one.
2. **Check the board**: the new bugs are in Backlog with Work type = Bug and their Areas.
3. **Keep the report** (`--report`) in the test run report or in a comment on the release task.
4. **The bug file** can be deleted or kept in the run notes; GitHub is the source of truth, and from now on the bugs live only there.

From here the bug goes the usual way: the team lead triages it, sets Priority and moves it to Ready (see [board-and-workflow.md](board-and-workflow.md#instructions-for-qa-how-to-file-bugs)).

---

## 11. If something went wrong

| What you see | What it means and what to do |
|---|---|
| `command not found: gh` | The GitHub CLI is not installed: [step 1 of the setup](#6-many-bugs-from-one-file-setup) |
| `gh auth … failed` or `HTTP 401` | Not signed in: `gh auth login` |
| `… failed: … INSUFFICIENT_SCOPES` or `missing required scopes [project]` | `gh auth refresh -s project` |
| `no issues found` | The file has no block with `title:`; check that the blocks are framed by `---` lines |
| `no form \`bug.yml\` in …` | Not run from the repository's folder: go there or pass `--forms-dir` |
| `label … does not exist` | Ask the team lead to create the label, or remove it from the file |
| `` `Area` has no option `` | Copy the value from the hint: it must match the board letter for letter |
| `HTTP 404` on the repository | A mistake in `--repo`, or no access to the repository |
| `Stopped. Fix the problem and run the same command again` | A drop in the middle of creating: fix the cause and run the same command, what was created will be skipped |
| The issue is created but not on the board | `--project` was not passed, and the board's Auto-add automation is off |
| The image in the issue is broken | The link leads to a preview page or is behind a sign-in: see [section 5](#5-screenshots-videos-and-logs) |

---

## 12. Checklist before the run

- [ ] Every bug's title is "what + where + under which condition", without prefixes.
- [ ] Build, environment and device are correct for every bug (especially if part of them was tested on another device).
- [ ] Every bug has steps, expected, actual, severity and reproducibility.
- [ ] `Once` bugs and crashes have a video or a log.
- [ ] No passwords, tokens or personal data in the text, logs and screenshots.
- [ ] Searched for duplicates among open and closed issues.
- [ ] `--dry-run` passed without errors.

---

## 13. Questions and answers

**Can a bug be edited after it is created?**
Yes, in the browser, like any issue.
The file is not updated after that, and there is no need to rerun the script for changes: it only creates new issues.

**I changed a bug's title in the file and ran it again — a duplicate appeared.**
The script finds created issues by title.
Change the titles of bugs already created in the browser, not in the file.

**Can bugs from one file go to several repositories?**
No: one run, one `--repo`.
Split the file by team: API bugs go to the backend repository, app bugs to the app's repository.

**How do I file a bug as a sub-issue of a feature?**
`parent: #42` in the bug's block; for the whole run, in the shared values block.

**Can features and technical tasks be filed this way?**
Yes: without `form` the text is published as is, and labels and board fields work the same.

**Does it work with Jira or GitLab?**
No, the script is written for GitHub Issues and GitHub Projects.
The file format itself does not depend on the tracker, so for another tracker it is enough to replace the part that creates the issue.

---

## 14. Honest limitations

- **Files are not uploaded automatically.** GitHub has no API for attachments; the script only reminds you what to drag where.
- **The script does not set the organisation-level `Priority` and `Effort` fields.** The team lead sets them during triage, and this is deliberate.
- **Duplicates are found only by exact title.** The script does not recognise a similar bug with a different title; searching for duplicates before filing stays with QA.
- **The form is read in a simplified way.** The script understands the part of the issue forms syntax that our templates use (`input`, `textarea`, `dropdown` fields, required, `render`); it may fail to read unusual YAML constructs in a form.
