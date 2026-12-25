# Connecting a project: the handbook scripts in your repository

**English** · [Українська](connect-a-project.uk.md)

> **This is a general process, not the rules of a particular project.**
> The organisation and repository in the examples are invented: replace `example-org/shop` with your own.

The handbook has ready scripts: they show a chain of pull requests, list failed tests, file bugs and build an iOS app.
This guide shows how to add only the ones you need to your project, set them up once and get their updates later.
One person connects the project; everyone else gets the scripts with an ordinary `git pull` and installs nothing extra.

## In short

- Try a script without connecting anything: [section 1](#1-try-it-without-connecting).
- Connect: download one file, `handbook.py`, and `init --modules git,ci` brings only the folders you choose and creates `handbook.toml`.
- The settings live in one file, `handbook.toml`, so nobody types the repository name in every command.
- Update: the project has its own copy of `handbook.py`, and `update` brings the latest release; the changes go through a pull request like any others.
- See it on a real project: [the RouteReady example](example-routeready.md).
- Do not edit the copied scripts: improve them in the handbook, and every project gets the improvement.

## Contents

1. [Try it without connecting](#1-try-it-without-connecting)
2. [Choosing the modules](#2-choosing-the-modules)
3. [Connecting in five minutes](#3-connecting-in-five-minutes)
4. [The settings: handbook.toml](#4-the-settings-handbooktoml)
5. [Everyday commands](#5-everyday-commands)
6. [Updating](#6-updating)
7. [Why copies and not a submodule or a package](#7-why-copies-and-not-a-submodule-or-a-package)
8. [Disconnecting](#8-disconnecting)
9. [If something goes wrong](#9-if-something-goes-wrong)

## 1. Try it without connecting

Clone the handbook next to your project, if you have not done it during [onboarding](onboarding.md#5-the-handbook-scripts):

```bash
gh repo clone dsprogramming/mobile-team-handbook
```

Then, from the handbook's folder, look at the open pull requests of any repository you can read:

```bash
python3 tools/git/chain.py --repo example-org/shop
```

The script only reads, so it is a safe way to see whether it is useful to you.

## 2. Choosing the modules

A module is one folder with scripts.
Take only what the project needs; another module can be added at any time.

| Module | What it gives | Which projects |
|---|---|---|
| `git` | [The chain of pull requests](stacked-prs.md), its tip and the plan of its merge | Any project on GitHub |
| `ci` | [The CI runs](ci-runs.md#the-short-way-hb-ci) of a branch, waiting for them and the reason of a failure | Any project with GitHub Actions; the names of failed tests need reports in JUnit XML |
| `board` | [The GitHub board](../../tools/board/README.md), tasks and bugs from a file | Any project with GitHub Projects |
| `ios` | [Build, tests, rules and layer boundaries](../../tools/ios/README.md) | Projects with Xcode |
| `android` | [The fast gate, tests on a device, Maestro](../../tools/android/README.md) | Projects with Gradle and an Android app |
| `vendor` | [A copy of files from a released tag of another repository](shared-files.md#5-setting-it-up), for example an API contract, and a check that nobody changed it | Projects that share files with other repositories |

Modules are divided by job, not by platform: `git`, `ci`, `board` and `vendor` work the same for iOS, Android, web and backend.
A project without a module for its platform is connected the same way and keeps its own build scripts.
If the project already has its own build scripts, compare them with the `ios` or `android` module before adding it: two scripts for one job confuse people.
The old names can stay and call the module, as [the Android scripts](../../tools/android/README.md#if-the-project-already-has-such-scripts) show.

## 3. Connecting in five minutes

One person does this once per project; a clone of the handbook is not needed.

**On a new computer first:** install `git`, `gh` and `python3` 3.9 or newer and sign in to GitHub, as [onboarding](onboarding.md#1-tools) describes.
Then clone your project, go to its folder and start a branch:

```bash
git switch -c add-handbook
```

**Step 1. Download one file.**
It always comes from the latest release:

```bash
gh release download --repo dsprogramming/mobile-team-handbook --pattern handbook.py
```

**Step 2. Look at the plan.**

```bash
python3 handbook.py init --modules git,ci --dry-run
```

The command takes the repository and the main branch from `origin` and shows every file it would add.
Nothing is written yet.

What is filled in by itself and what is not:

| What | Where it comes from |
|---|---|
| Repository | `origin`; a new project without it first needs a repository on GitHub, or `--repo <owner>/<name>` |
| Main branch | `origin` of a cloned project, otherwise `main`; another one is given with `--trunk` |
| Your name and access | Not written anywhere: the scripts work as the person signed in with `gh auth login`, and being signed in to Git is not enough |
| Board | Not guessed: give its number with `--board` if you take the `board` module |

**Step 3. Connect.**
The same command without `--dry-run` shows the plan again and asks before writing:

```bash
python3 handbook.py init --modules git,ci
```

The project gets:

```
shop/
├── handbook.toml                  ← the settings of the project; you edit this file
└── scripts/handbook/              ← the copied scripts; you do not edit these
    ├── README.md                  ← what is here, how to run it, and links to the license
    ├── handbook.py                ← the file you downloaded; it updates all of this
    ├── hb                         ← short names for the scripts
    ├── handbook_config.py         ← reads handbook.toml
    ├── handbook.lock.json         ← the installed version and the hash of every file
    ├── git/chain.py
    └── ci/runs.py, ci/junit_failures.py
```

The downloaded file moves into this folder, so nothing extra is left in the root.
Only the chosen modules are downloaded, not the whole handbook.

If the project already has a folder spelled `Scripts`, the new one goes into it.
The `ios` module also creates `ios-tools.config`, `check-diff.rules` and `layers.rules` in the root: they belong to the project, so fill them in, and updates never touch them.
The `android` module does the same with `android-tools.config`.

**Step 4. Check.**

```bash
python3 scripts/handbook/handbook.py doctor
```

Every line should say `ok`; next to a `FAIL` there is a hint on how to fix it.

**Step 5. Tell the team.**
At the end `init` prints a few lines for `AGENTS.md` or the project's README: where the scripts came from and when to run them.
Add them, commit everything and open an ordinary pull request.
After it is merged, everyone else gets the scripts with `git pull`.

## 4. The settings: handbook.toml

```toml
[handbook]
modules = ["git", "ci", "board"]
folder = "scripts/handbook"

[project]
repo = "example-org/shop"
trunk = "main"
board = 1
board_owner = "example-org"
```

| Key | What it means | When it is needed |
|---|---|---|
| `modules` | The folders to install | Always |
| `folder` | Where they lie in the project | Always; `init` fills it in |
| `repo` | The repository on GitHub, `owner/name` | For `git` and `board` |
| `trunk` | The branch the work starts from and is merged into | When it is not `main` |
| `board` | The number from the board's address | For `board` |
| `board_owner` | Who owns the board | When it is not the owner of the repository |
| `[vendor-…]` | Where shared files are copied from and to | For `vendor`, see [shared files](shared-files.md#5-setting-it-up) |

An option in the command always wins over the file.
With `--repo` of another repository the project's settings are not used at all, so the board of one project never gets the tasks of another.

There are no passwords or tokens here, and there must not be: access comes from each person's own `gh auth login`.

## 5. Everyday commands

A team member runs these from the project's folder and does not need a clone of the handbook.

| Task | Command |
|---|---|
| Where to start a new branch | `python3 scripts/handbook/git/chain.py` |
| In what order to merge the chain | `python3 scripts/handbook/git/chain.py --merge-plan` |
| Merge only the lower, approved part | `python3 scripts/handbook/git/chain.py --merge-plan --up-to 14` |
| Merge the chain after one confirmation, or step by step | `python3 scripts/handbook/git/chain.py --merge` |
| What CI is doing and how the last run ended | `python3 scripts/handbook/ci/runs.py` |
| Wait for CI after a push | `python3 scripts/handbook/ci/runs.py --watch` |
| Why CI failed and which tests | `python3 scripts/handbook/ci/runs.py --report` |
| The last CI runs, to choose one | `python3 scripts/handbook/ci/runs.py --list` |
| Start CI by hand after one confirmation | `python3 scripts/handbook/ci/runs.py --start` |
| Wait for the newest run of any branch or tag | `python3 scripts/handbook/ci/runs.py --watch --last` |
| Check a file with bugs before filing them | `python3 scripts/handbook/board/create_issues.py --file bugs.md --dry-run` |
| Move a task or a PR to another status | `python3 scripts/handbook/board/set_status.py "In Review" 64` |
| The state of the board | `python3 scripts/handbook/board/board_report.py` |
| Check an iOS project before a PR | `scripts/handbook/ios/verify.sh` |
| Check an Android project before a PR | `scripts/handbook/android/verify.sh` |
| Take the shared files of the tag named in `handbook.toml` | `python3 scripts/handbook/vendor/vendor.py --update` |
| Compare the copy of the shared files with the source | `python3 scripts/handbook/vendor/vendor.py --check` |
| Is there a newer version | `python3 scripts/handbook/handbook.py status` |

### The short way: hb

`hb` lies in the same folder and starts the same scripts under short names.
It needs no setup, so it works for everybody in the project:

| Short | The same as |
|---|---|
| `scripts/handbook/hb chain` | `git/chain.py` |
| `scripts/handbook/hb plan` | `git/chain.py --merge-plan` |
| `scripts/handbook/hb merge` | `git/chain.py --merge` |
| `scripts/handbook/hb ci --watch` | `ci/runs.py --watch`; `--last`, `--report`, `--list` and `--start` work the same way |
| `scripts/handbook/hb board` | `board/board_report.py` |
| `scripts/handbook/hb move "In Review" 64` | `board/set_status.py "In Review" 64` |
| `scripts/handbook/hb verify` | `ios/verify.sh` or `android/verify.sh` |
| `scripts/handbook/hb vendor` | `vendor/vendor.py`; `--update` and `--check` work the same way |
| `scripts/handbook/hb update` | `handbook.py update`; `status` and `doctor` work the same way |

Options after the name go to the script, for example `hb merge --up-to 14`.
Without a command `hb` lists what this project has.

**Even shorter, if you like.**
Add this function to your own `~/.zshrc` or `~/.bashrc` and open a new terminal:

```bash
hb() {
  local root folder
  root="$(git rev-parse --show-toplevel 2>/dev/null)" || { echo "hb: this is not a Git project" >&2; return 1; }
  folder="$(sed -n 's/^folder = "\(.*\)"$/\1/p' "$root/handbook.toml" 2>/dev/null)"
  [ -x "$root/$folder/hb" ] || { echo "hb: this project has no handbook with hb" >&2; return 1; }
  "$root/$folder/hb" "$@"
}
```

Now `hb merge` works from any folder of any connected project and always starts the version of that project.
The function is a personal setting: those who do not add it use the long path, and both ways work at the same time.

> **`create_issues.py` without `--dry-run` creates real issues.**
> Always look at the dry run first.

## 6. Updating

The handbook keeps improving, but a project changes only when its team decides so.
Nothing updates by itself: a new version of a script cannot break the project overnight.

**How to learn about a new version.**
On the [handbook's page](https://github.com/dsprogramming/mobile-team-handbook) choose Watch → Custom → Releases, and GitHub will write to you about every release.
One person in the team is enough.

**See whether there is something new for this project:**

```bash
python3 scripts/handbook/handbook.py status
```

**Update on a separate branch:**

```bash
python3 scripts/handbook/handbook.py update
```

It finds the latest release by itself and updates itself together with the other files.
If `handbook.py` itself has changed, the new one then checks the rest by its own rules, shows its list and asks once more.
To take a certain release, or to go back to one, add `--release v0.2.0`.

The command shows a list and asks before writing:

```
Installed: 0.1.0 1a2b3c4
Handbook:  0.2.0 5d6e7f8

  ~ update scripts/handbook/git/chain.py
  + add    scripts/handbook/git/stats.py
  ! keep   scripts/handbook/ci/junit_failures.py  changed in this project, not touched
```

| Sign | What it means |
|---|---|
| `+` | A new file, or one that was deleted in the project |
| `~` | The handbook has a newer version, and nobody changed the file here |
| `-` | The handbook no longer has this file |
| `!` | The file was changed in the project, so the update leaves it alone |

Look through `git diff`, let CI run and merge the pull request.
If the new version does not suit you, close the pull request: the project stays on the old one.

**A module is added or removed the same way:** change `modules` in `handbook.toml` and run `update`.

### If a script needs a change

- **The change is useful to everyone:** make it in the handbook with a pull request, then run `update` in the project.
- **The change is only for this project:** first see whether a setting can solve it.
  If not, copy the script out of `scripts/handbook/` under another name, and it becomes the project's own.
- **The script was already edited in place:** `update` shows it with `!` and keeps it.
  To return to the handbook's version, delete the file and run `update` again.

### Trying a change before its release

Whoever changes the handbook tries it on a project from a clone.
Inside a clone the script uses the files of the clone, not a release:

```bash
python3 ../mobile-team-handbook/tools/handbook.py update --dry-run
```

### Releasing a new version

This is for the maintainer of the handbook, after the checks on `main` are green.
Projects see only releases, so a commit without one changes nothing for them.

1. Raise the number in `tools/VERSION` in the same pull request as the change.
2. Create the release with `handbook.py` attached, because the first step of connecting downloads it:

```bash
gh release create "v$(cat tools/VERSION)" tools/handbook.py --generate-notes
```

### Several projects

Each project has its own `handbook.lock.json`, so projects can stay on different versions.
An update goes to one project first, and to the others after it has worked there for a while.

## 7. Why copies and not a submodule or a package

| Way | Good | Bad | When |
|---|---|---|---|
| **Copied folders with a lock file** | Works right after `git clone`, in CI too; no clone of the handbook; the change is visible in the pull request; only the needed folders | An update has to be started by a person | The default |
| Git submodule | An exact version of the source | Brings the whole repository, not one folder; everybody needs `--recursive`, and CI needs an extra setting; the pull request shows only a changed commit id | One closed team that already uses submodules |
| Package | An ordinary version number, an ordinary update command | Has to be published and installed on every computer; iOS shell scripts and rules do not fit well | Many projects and a stable set of commands |
| Download on every run | Always the latest | Somebody else's change runs in your project without a review, and nothing works without a network | Never |

Moving to a package later is not a problem: `handbook.toml` stays the same, only the way the scripts arrive changes.

## 8. Disconnecting

Delete the folder from `folder` and `handbook.toml`, and remove the lines from `AGENTS.md`.
If the `ios` module was connected, also delete `ios-tools.config`, `check-diff.rules` and `layers.rules`; after the `android` module delete `android-tools.config`.
After the `vendor` module delete `vendor.lock.json`; the copied files stay and become ordinary files of the project.
The scripts change nothing outside these files, so nothing else is left.

## 9. If something goes wrong

| Message | Cause and fix |
|---|---|
| `GitHub did not answer …` | No network, `gh` is not signed in, or the release does not exist: read the line below the message, then try `gh auth status` |
| `gh is not installed` | Install it from https://cli.github.com and run `gh auth login` |
| `The project has …, which is newer than …` | Your clone of the handbook is old, or the newer version was not released: update the clone, or go back on purpose with `--release` |
| `This is not a Git repository` | The command was run from the wrong folder: go to the project's folder |
| `The project has no origin remote yet` | Create the repository on GitHub and connect it, or pass `--repo <owner>/<name>` |
| `origin is on …, and the modules git and board work only with GitHub` | The project is on GitLab or another service: take `ci`, `ios` or `android`, or give the GitHub repository with `--repo` |
| `handbook.toml already exists` | The project is already connected: use `update` |
| `handbook.toml: line …` | A typo in the settings: text goes in double quotes, items of a list are separated by commas |
| `… is damaged: restore it from Git` | The lock file was edited or merged with a conflict: `git checkout main -- scripts/handbook/handbook.lock.json`, then `update` |
| `there is nobody to ask, so repeat with --yes` | The command runs without a person, for example from an agent: look at `--dry-run`, then add `--yes` |
| `No module named 'handbook_config'` | Only one script was copied by hand: connect the project with `init` |

The handbook is free for noncommercial use, including volunteer projects; regular commercial work needs a permission.
The terms are in the [LICENSE](../../LICENSE) of the handbook, and the `README.md` next to the copied scripts links to it.
