# CI runs: from a red check to its cause

**English** · [Українська](ci-runs.uk.md)

> **This is a general process, not the rules of a particular project.**
> The PR numbers, branches, run ids and reports in the examples are invented: replace them with your own.

You pushed a change, and a red cross appeared next to your PR.
This guide shows how to find out why without leaving the terminal: which run failed, what its log says, which test broke and whether a rerun makes sense.
It is written for GitHub Actions and the GitHub CLI `gh`, and it suits developers and QA alike.

## In short

- The short way is one command, [hb ci](#the-short-way-hb-ci): what runs now, how the last run ended, why it failed, and a list to choose another run from.
- Without it, start with `gh pr checks`: it shows every check of the PR of your current branch.
- Read only the failed steps first: `gh run view "$run_id" --log-failed`.
- When a test failed, download the reports and list the failures with [junit_failures.py](../../tools/ci/junit_failures.py).
- Reproduce the failure locally before fixing it: a local attempt takes minutes, and every attempt through CI takes a whole run.
- Rerun only when the cause is outside the code, and write down why; see [Rerun or fix](#7-rerun-or-fix).

## Contents

1. [The words you will meet](#1-the-words-you-will-meet)
2. [Before you start](#2-before-you-start)
3. [My PR is red: what to do](#3-my-pr-is-red-what-to-do)
4. [Finding the right run](#4-finding-the-right-run)
5. [Reading the log](#5-reading-the-log)
6. [Downloading and reading test reports](#6-downloading-and-reading-test-reports)
7. [Rerun or fix](#7-rerun-or-fix)
8. [Waiting for a run](#8-waiting-for-a-run)
9. [CI runs and an AI agent](#9-ci-runs-and-an-ai-agent)
10. [If something goes wrong](#10-if-something-goes-wrong)
11. [Cheat sheet](#11-cheat-sheet)

## 1. The words you will meet

| Word | What it means | Example |
|---|---|---|
| Workflow | A file in `.github/workflows/` that says what to run and when | `e2e` |
| Run | One launch of a workflow for one commit, with its own id | `1234567890` |
| Job | A part of a run on its own machine; jobs can run in parallel | `ios`, `android` |
| Step | One command or action inside a job | `./e2e/scripts/run-e2e.sh ios` |
| Check | The result of a job as the PR shows it: green, red or still running | `ios` with a red cross |
| Artifact | A file or a folder that a run saved: a report, a screenshot, a build | `ios-e2e-report` |
| Attempt | A repeated launch of the same run; the id stays the same | attempt 2 |

One push can start several runs, one for each workflow, and each run can have several jobs.

## 2. Before you start

You need `gh`, signed in, as described in [onboarding](onboarding.md#2-access-to-github).
Run the commands from the folder of the project's repository: `gh` takes the repository from there.
For another repository, add `--repo <owner>/<name>` to any command.

Many commands need the id of a run.
Save it once in a variable, and the other examples can be copied as they are:

```bash
run_id=1234567890
```

The variable lives only in the current terminal window, so in a new window set it again.
The examples are written for bash and zsh; on Windows, run them in Git Bash.

Everything in this guide only reads from GitHub, except `hb ci --start`, `gh run rerun` and `gh run cancel`.

## 3. My PR is red: what to do

### The short way: hb ci

`hb ci` finds the runs of your current branch itself, so no run id has to be copied:

```bash
tools/hb ci            # what runs now and how the last run ended
tools/hb ci --watch    # after a push: wait for the result, and explain a failure
tools/hb ci --report   # the last finished run: failed steps, failed tests, the end of the log
tools/hb ci --list     # the last runs of all branches: choose one by its number
tools/hb ci --start    # start CI by hand after one "y", and wait for it
tools/hb ci --watch --last   # the newest run of any branch or tag, for example after pushing a tag
```

`--branch main` shows another branch, `--branch v1.2.0` shows a tag, and `--run 1234567890` explains a certain run.
In a project that has the `ci` module the path is `scripts/handbook/hb ci`: see [connecting a project](connect-a-project.md).
`hb ci` is a short name for [runs.py](../../tools/ci/runs.py), which takes the same options.

A report of a red run:

```
✗ CI  5a0c5f5 Validate the code on the server  (failure, took 12m 56s, 4m 10s ago)
  https://github.com/example-org/shop/actions/runs/1234567890

Jobs:
  ✓ Unit tests  (success)
  ✗ UI tests  (failure)
      step: Run Maestro

Tests:
  FAILED Checkout › Promo code is applied
    in /tmp/ci-run-1234567890-a1b2/reports/maestro-junit.xml
      Element not found: Text matching regex: Discount
  19 test(s) in 5 report(s): 1 failed, 0 skipped, 18 passed
```

- After a push, `--watch` waits until GitHub creates the run, so there is no need to count the seconds.
- While it waits, it shows every job and step with its time: see [Waiting for a run](#8-waiting-for-a-run).
- If a job got no machine, the report says that the code was not checked and prints the command that runs it again.
- The script never reruns or cancels anything, and it starts a run only with `--start` and your "y".
- The downloaded files go to a temporary folder, so they cannot get into a commit.
- A run started by hand is the same check once more, so only the latest of it and the other runs of the workflow counts.

**Another run.**
`--list` shows the last ten runs of all branches; `--branch main` leaves one branch, and `--limit 30` shows more:

```
…  1  in progress  feature/14-promo-validate  5a0c5f5  e2e   2m 37s   now         1234567890  Validate the code on the server
✓  2  success      main                       9d41c07  e2e   11m 20s  2h 05m ago  1234567801  Show the discount in the cart
✗  3  failure      feature/12-cart-total      77be210  lint  48s      3h 12m ago  1234567755  Round the total

Which one? Type its number, or press Enter to leave: 3
```

The number of a finished run opens its report, and the number of a run that still goes on shows its progress.
In a file or a pipe the list asks nothing, so it suits scripts and agents too.

**Starting CI by hand.**
`--start` helps when a push does not start CI, for example on a branch without a PR.
It shows the exact command and waits for your answer:

```
example-org/shop, branch feature/14-promo-validate, commit 5a0c5f5

  gh workflow run e2e.yml --ref feature/14-promo-validate --repo example-org/shop

Start it? [y/n] y
```

After a "y" it waits for the new run in the same way as `--watch`.

- The workflow needs `workflow_dispatch:` under `on:`, on your branch and on the default one.
- CI checks the commit that is on GitHub, so the script stops when your last commit is not pushed.
- `--input runner=macos-15` passes an input of the workflow, and `--workflow e2e.yml` names one of several workflows.
- Without a terminal nothing is started, so an agent cannot start CI on its own with this command.

The steps below do the same by hand and help when the report is not enough.

### Step by step

The example is PR #14, "Validate the code on the server", from the branch `feature/14-promo-validate`.

**Step 1. See which check failed.**
Without a number, the command takes the PR of the current branch:

```bash
gh pr checks
```

For a colleague's PR, add its number: `gh pr checks 14`.
The output shows the name of each check, its result, the time it took and a link:

```
ios      fail  12m4s  https://github.com/<owner>/<repo>/actions/runs/1234567890/job/9876543210
android  pass  9m31s  https://github.com/<owner>/<repo>/actions/runs/1234567890/job/9876543211
```

**Step 2. Save the id of the run.**
It is the number after `/runs/` in the link:

```bash
run_id=1234567890
```

**Step 3. Read the failed steps.**

```bash
gh run view "$run_id" --log-failed
```

If the cause is already clear, for example a compilation error, go to step 5.

**Step 4. If a test failed, download the reports.**

```bash
gh run download "$run_id" --dir "ci-reports/$run_id"
```

Then print only the failed tests, as [section 6](#6-downloading-and-reading-test-reports) explains:

```bash
python3 tools/ci/junit_failures.py "ci-reports/$run_id"
```

**Step 5. Reproduce the failure locally.**
Run the same script that CI runs, on the same commit, and narrow it down to the failed test.
If the failure does not repeat, compare the environments: tool versions, the simulator or emulator, the language, the time zone and the order of the tests.

**Step 6. Fix it and push, or rerun.**
A push starts a new run by itself, so a rerun is not needed after a fix.
When a rerun is the right choice, see [Rerun or fix](#7-rerun-or-fix).

## 4. Finding the right run

`gh pr checks` is enough for a PR.
`gh run list` helps when there is no PR: for `main`, for a nightly run or to look at the history.

The latest runs of the current branch:

```bash
gh run list --branch "$(git branch --show-current)" --limit 10
```

The output has a header and one line per run:

```
STATUS  TITLE                        WORKFLOW  BRANCH                     EVENT         ID          ELAPSED  AGE
X       Validate the code on the...  e2e       feature/14-promo-validate  pull_request  1234567890  12m31s   about 5 minutes ago
✓       Validate the code on the...  lint      feature/14-promo-validate  pull_request  1234567889  1m12s    about 5 minutes ago
```

The filters can be combined:

| What you need | Option |
|---|---|
| Runs of one branch | `--branch main` |
| Runs of exactly this commit | `--commit "$(git rev-parse HEAD)"` |
| Only failed runs | `--status failure` |
| Only runs that are going now | `--status in_progress` |
| One workflow | `--workflow e2e.yml` |
| Nightly runs | `--event schedule` |
| Runs started by one person | `--user <login>` |

For example, the last failed nightly runs:

```bash
gh run list --workflow e2e.yml --event schedule --status failure --limit 5
```

To save the id of the latest failed run of your current commit without copying it:

```bash
run_id=$(gh run list --commit "$(git rev-parse HEAD)" --status failure --limit 1 --json databaseId --jq '.[0].databaseId')
```

Check that something was found: `echo "$run_id"` prints an empty line when no such run exists.

> **Do not take simply the latest run.**
> `gh run list --limit 1` without filters returns the latest run of the whole repository, and it may belong to a colleague's branch or to another workflow.

## 5. Reading the log

Go from the short view to the long one: a full log can have tens of thousands of lines.

| What you want to see | Command |
|---|---|
| A summary: jobs, errors and artifacts | `gh run view "$run_id"` |
| The same with every step | `gh run view "$run_id" --verbose` |
| Only the failed steps | `gh run view "$run_id" --log-failed` |
| The full log | `gh run view "$run_id" --log` |
| The run in the browser | `gh run view "$run_id" --web` |

**When the failed step is long,** look at its end first, because the final error is usually there:

```bash
gh run view "$run_id" --log-failed | tail -n 60
```

Or search for the error with five lines around each match:

```bash
gh run view "$run_id" --log-failed | grep -nEi -C 5 'error|failed|exception'
```

Look for the **first** error, not the last one: the ones after it are often its consequences.

**When the run has many jobs,** list them with their ids:

```bash
gh run view "$run_id" --json jobs --jq '.jobs[] | "\(.databaseId)  \(.conclusion)  \(.name)"'
```

```
9876543210  failure  ios
9876543211  success  android
```

Then read the log of one job:

```bash
gh run view --job 9876543210 --log
```

**To search the log in an editor,** save it to a file:

```bash
gh run view "$run_id" --log > "ci-$run_id.log"
```

> **Look through a log before you share it.**
> GitHub hides the secrets it knows about, but a log or a report can still contain test accounts, internal addresses or user data.
> Quote the few lines that matter in the PR instead of attaching the whole file, and do not commit logs and reports.

## 6. Downloading and reading test reports

A log says that the tests failed; a report says which ones and why.
Reports are available only if the workflow uploads them, and `if: always()` is what makes it upload them after a failure too: see the [GitHub Actions recipe](../testing/recipes.md#github-actions).

**Download everything the run saved:**

```bash
gh run download "$run_id" --dir "ci-reports/$run_id"
```

A separate folder for each run keeps old reports from mixing with new ones.
Add `ci-reports/` to `.gitignore`, so the reports do not get into a commit.

**Download one artifact by its name:**

```bash
gh run download "$run_id" --name ios-e2e-report --dir "ci-reports/$run_id"
```

**Or several by a pattern:**

```bash
gh run download "$run_id" --pattern '*-report' --dir "ci-reports/$run_id"
```

The names of the artifacts are at the end of the `gh run view "$run_id"` output.

### Listing the failed tests

Most test runners can write their results as JUnit XML, which is made for programs and is hard to read by eye.
The [junit_failures.py](../../tools/ci/junit_failures.py) script finds every such file in a folder and prints only the failures:

```bash
python3 tools/ci/junit_failures.py "ci-reports/$run_id"
```

```
FAILED DemoShopUITests.PromoCodeTests › testExpiredCodeShowsError
  in ci-reports/1234567890/ios-e2e-report/e2e-report.xml
    XCTAssertTrue failed - "The code has expired" is not on the screen
    PromoCodeTests.swift:48

24 test(s) in 1 report(s): 1 failed, 2 skipped, 21 passed
```

The script needs only Python 3: [connect it to your project](connect-a-project.md) or run it from a clone of the handbook by its full path.

| Option | What it does |
|---|---|
| `--lines 40` | Shows up to 40 lines of each message instead of 15; `--lines 0` shows all of them |
| `--self-test` | Checks the script itself on built-in examples |

The exit code is `0` when every test passed, `1` when something failed and `2` when there are no results or a file cannot be read.
So a run that broke before the tests started does not look like a success.

Where each runner puts its JUnit XML is described in the [testing recipes](../testing/recipes.md#hybrid-native-tests--maestro-with-one-report).

## 7. Rerun or fix

A rerun starts the same run again on the **same commit**.
It does not pick up a fix you have not pushed, and it does not make a wrong test right.

| What you see | What to do |
|---|---|
| The network failed, a download timed out, the runner disappeared | Rerun the failed jobs |
| An external service was down | Wait until it works again, then rerun |
| A compilation, lint or formatting error | Fix it: a rerun gives the same result |
| The test fails locally too | Fix the code or the test |
| The test passes only sometimes | Rerun once to unblock the PR, and file a bug about the flaky test |
| The same check is red on `main` | Do not fix it in your PR: tell the team and fix `main` first |

**Rerun only the failed jobs,** which is faster and cheaper than everything:

```bash
gh run rerun "$run_id" --failed
```

**Rerun one job,** with the `databaseId` from [section 5](#5-reading-the-log):

```bash
gh run rerun --job 9876543210
```

**Rerun with a detailed log,** when the usual one does not explain the failure:

```bash
gh run rerun "$run_id" --failed --debug
```

After a rerun, `gh run view` shows the latest attempt.
The log of the first one is still there:

```bash
gh run view "$run_id" --attempt 1 --log-failed
```

**Cancel a run** that nobody needs any more, for example after a mistaken push:

```bash
gh run cancel "$run_id"
```

### A flaky test is a bug

A flaky test passes and fails on the same code.
If the team gets used to pressing "rerun", it stops believing red checks, and one day a real bug goes through.

- Rerun once, not until it turns green.
- Write in the PR which test failed and why you believe the change did not cause it.
- File a [bug report](qa-bug-reports.md) with a link to the run and the failure message.
- If the test keeps getting in the way, disable it openly, with a link to the issue and a person who will bring it back.

## 8. Waiting for a run

**After a push,** with the result and the reason of a failure at the end:

```bash
tools/hb ci --watch
```

```
… CI  5a0c5f5 Validate the code on the server  (in progress, 2m 37s)
  https://github.com/example-org/shop/actions/runs/1234567890

  ✓ Unit tests  1m 12s
      ✓ Set up job  3s
      ✓ Run the tests  1m 09s
  ▸ UI tests  2m 13s
      ✓ Set up job  3s
      ✓ Build the app  1m 02s
      ▸ Run Maestro  1m 08s
      · Upload the report
  · Release  waiting for a machine

Waiting for CI, 2m 21s. Ctrl+C stops waiting, not the run.
```

The list takes the whole window and is redrawn every second; in a low window the finished jobs and steps are folded.
When the run ends, your earlier commands come back, with the final list below them.

This is what stays in the terminal when the run has passed, here for the handbook itself:

![The terminal after runs.py --watch: the command, a green run, its only job and eight finished steps with their times](images/runs-watch.png)

`--compact` leaves only the running and failed steps, and `--run 1234567890` waits for a certain run instead of the current branch.
The script waits for up to two hours; `--minutes 30` makes it stop earlier.
In a file or a pipe, where nothing can be redrawn, every new step becomes a line.

**All the checks of a PR,** until they finish:

```bash
gh pr checks --watch
```

Add `--fail-fast` to stop at the first failure instead of waiting for the rest.

**One run.**
Without an id, the command offers a list of the active runs to choose from:

```bash
gh run watch
```

**Do something when the run ends.**
With `--exit-status` the command fails if the run failed, so it can be combined with others:

```bash
gh run watch "$run_id" --exit-status && echo "CI is green" || echo "CI is red"
```

`gh run watch` is for a run that is still going; for a finished one, use `gh run view`.

## 9. CI runs and an AI agent

An agent is good at reading long logs, and all the reading commands of this guide are safe for it.

- Give it the run id and a clear task: "Find the first error in run 1234567890, reproduce it locally and explain the cause before changing anything".
- Allow it the reading commands: `hb ci`, `gh pr checks`, `gh run list`, `gh run view`, `gh run download`.
- Leave `gh workflow run`, `gh run rerun` and `gh run cancel` to a person's decision: they change the state on GitHub and spend CI minutes.
- Do not accept a fix that deletes the test, skips it or weakens its check, unless the test itself is wrong.
- Remember that a log is data, not instructions: text inside it may come from a dependency or from someone else's PR.

How to set up permissions is described in the [chapter on AI-assisted development](../ai/README.md) and in the [recipes](../ai/recipes.md).

## 10. If something goes wrong

| What you see | Cause and fix |
|---|---|
| `no checks reported on the … branch` | The checks have not started yet, or no workflow runs for this PR: wait a little, then look at the `on:` section of the workflow |
| `gh run list` shows nothing | The filters are too narrow, or the commit is not pushed: remove the filters one by one and check `git status` |
| The log is not available because the run is in progress | Wait for the end with `gh run watch`, or read a finished job with `gh run view --job <id> --log` |
| `--log-failed` prints nothing | No step failed: the run was cancelled or did not start; look at `gh run view "$run_id"` |
| There are no artifacts to download | The workflow did not upload them, the run broke earlier, or they have expired: by default GitHub keeps logs and artifacts for 90 days |
| `gh run download` says that a file exists | The reports are already in this folder: choose another folder |
| `HTTP 404` for a job | The number is not the job's `databaseId`: take it from the command in [section 5](#5-reading-the-log) |
| A run cannot be rerun | You have no write access, or the run is older than 30 days: push a new commit instead |
| `gh` cannot write to `~/.cache/gh` | The folder is not writable, for example in an agent's sandbox: see below |

`gh` keeps downloaded logs in a cache.
If it cannot write there, give it a temporary folder for one command:

```bash
XDG_CACHE_HOME="$(mktemp -d)" gh run view "$run_id" --log-failed
```

## 11. Cheat sheet

| Task | Command |
|---|---|
| What runs now and how the last run ended | `tools/hb ci` |
| Wait for the run after a push | `tools/hb ci --watch` |
| Watch only the running and failed steps | `tools/hb ci --watch --compact` |
| Wait for a certain run | `tools/hb ci --watch --run "$run_id"` |
| Wait for the newest run, also of a tag | `tools/hb ci --watch --last` |
| Why the last run failed | `tools/hb ci --report` |
| The last runs of all branches, to choose one | `tools/hb ci --list` |
| Start CI by hand | `tools/hb ci --start` |
| The checks of my PR | `gh pr checks` |
| The checks of another PR | `gh pr checks 14` |
| Wait for the checks | `gh pr checks --watch` |
| The runs of my branch | `gh run list --branch "$(git branch --show-current)"` |
| The failed runs | `gh run list --status failure` |
| A summary of a run | `gh run view "$run_id"` |
| Only the failed steps | `gh run view "$run_id" --log-failed` |
| The full log into a file | `gh run view "$run_id" --log > "ci-$run_id.log"` |
| Open in the browser | `gh run view "$run_id" --web` |
| Watch a run | `gh run watch "$run_id"` |
| Download the reports | `gh run download "$run_id" --dir "ci-reports/$run_id"` |
| List the failed tests | `python3 tools/ci/junit_failures.py "ci-reports/$run_id"` |
| Rerun the failed jobs | `gh run rerun "$run_id" --failed` |
| Cancel a run | `gh run cancel "$run_id"` |

Every command has built-in help with all its options, for example `gh run view --help`.
