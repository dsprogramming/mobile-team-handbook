# Example: connecting RouteReady and merging eleven pull requests

**English** · [Українська](example-routeready.uk.md)

> **This is a real example, not an invented one.**
> [RouteReady](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code) for iOS and [RouteReady for Android](https://github.com/dsprogramming/kotlin-compose-server-driven-onboarding-maestro) are open-source apps; the commands and their output were recorded on 23 and 24 December 2026 with version 0.6.0 of the scripts.
> Long lines are shortened, and gaps are marked with `…`.

The Android project had eleven open pull requests, each one on top of the previous.
One command merged the whole chain into `main`.
The steps are shown on the iOS project, where the same chain had only three.
The same example with a replay of the merge, step by step: [the page of the handbook](https://dsprogramming.github.io/mobile-team-handbook/).

## In short

**Before:** eleven open pull requests on Android.

```text
main
└─ #3 block-1-domain  Add the RouteReady domain layer
   └─ #4 block-2-data  Add the lossless data pipeline
      └─ #5 block-3-navigation  Add navigation and onboarding coordination
         └─ #6 block-4-ui  Add the real onboarding screens and composition
            └─ #7 block-5-maestro  Add the pinned Maestro smoke layer
               └─ #8 block-6-coverage  Close the first Block 6 coverage gaps
                  └─ #9 block-7-accessibility  Add accessibility and resilience coverage
                     └─ #10 block-8-release  Add tag-gated release automation
                        └─ #11 block-9-docs  Complete the documentation and release-readiness pass
                           └─ #12 design-system-5.0  Move the app to design 5.0
                              └─ #13 add-handbook  Connect the Mobile Team Handbook
```

**After:** all eleven are in `main`, and none of the chain is open.

- 11 merges and 10 moves to `main` are 21 changes on GitHub, and a person confirmed each one.
- It took five minutes, with [one stop on the way](#a-real-stop-and-how-the-merge-went-on).
- On iOS three pull requests took five confirmations and 25 seconds from the first merge to the last.
- You can see the result yourself: [the merged pull requests on Android](https://github.com/dsprogramming/kotlin-compose-server-driven-onboarding-maestro/pulls?q=is%3Apr+is%3Amerged+sort%3Acreated-asc), and on iOS [PR 1](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code/pull/1), [PR 2](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code/pull/2) and [PR 3](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code/pull/3).

## Installation

You need Git, Python 3.9 or newer and the [GitHub CLI](https://cli.github.com), already signed in with `gh auth login`.
This part was repeated on a copy of the iOS project taken before it was connected.
All the settings and modules are described in [Connecting a project](connect-a-project.md).

**Download one file** on a separate branch; it takes the rest from the latest release itself:

```bash
git switch -c add-handbook
gh release download --repo dsprogramming/mobile-team-handbook --pattern handbook.py
```

**Look at the plan.**
Nothing is written yet:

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

**Connect.**
The same command without `--dry-run` waits for your answer:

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

**Check.**
Every line should start with `ok`:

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

**Send it as an ordinary pull request.**
Its target is the tip of the chain, or `main` when there is no chain yet:

```bash
git add handbook.toml Scripts/handbook
git commit -m "Connect the project to the handbook scripts"
git push -u origin add-handbook
gh pr create --base main --fill
```

RouteReady already had a folder named `Scripts`, so the scripts went there; in other projects the path is `scripts/handbook`.

## What is open and what will be done

Both commands only read GitHub, so you can run them at any time.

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

`plan` prints the commands that the merge will run:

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

## The merge

On iOS the chain had three pull requests:

| Before | After |
|---|---|
| ![Before: three open pull requests, each on top of the previous one, and only the first targets main](images/chain-before.svg) | ![After: all three pull requests are merged into main, and none is open](images/chain-after.svg) |

This was recorded with 0.6.0, which asked before every change.
Since 0.7.0 one `y` is enough for the whole chain, and the same questions appear only if you answer `s`.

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

The important moment is right after the first merge:

![The first pull request is in main, but the second one still targets its old branch](images/chain-retarget.svg)

The first pull request is already in `main`, but the second one still targets its old branch.
If someone merged it now, GitHub would say "Merged", and the code would not reach `main`.
That is why the script moves it to `main` first and checks that it still changes the same number of files.

A repository that deletes merged branches automatically does not need this step by hand: GitHub moves the next pull request itself, and the script only checks it.

What the script checks before it starts and what to do if it stops halfway: [Letting the script merge](stacked-prs.md#letting-the-script-merge).

## A real stop, and how the merge went on

On Android, after ten merged pull requests, the script got an empty answer instead of `y`.
In 0.6.0 an empty answer meant "no", so it stopped, listed what was already merged and printed the one command to run next:

```text
…
  gh pr edit 13 --repo … --base main

Run it? [y/N]
Stopped: the command was not confirmed.
Merged: #3, #4, #5, #6, #7, #8, #9, #10, #11, #12.
Run this before anything else, otherwise the next PR would be merged into an old branch:
  gh pr edit 13 --repo … --base main
```

Since 0.7.0 such a slip stops nothing: the script asks again.
It stops only when something is really wrong, for example after a new commit or a lost connection.

The printed command moved the last pull request to `main`.
Meanwhile Dependabot had opened a separate pull request, number 14, and two separate ones have no single order.
So `--up-to 13` names the one to merge, and number 14 stays open:

```bash
gh pr edit 13 --base main
scripts/handbook/hb merge --up-to 13
```

```text
…: #13 into main; #14 stay open.
#13 is green.
…
1/1  #13 Connect the Mobile Team Handbook

  gh pr merge 13 --repo … --merge --match-head-commit f90d744…

Run it? [y/N] y
#13 is merged.

Done: #13 merged into main. Check its CI:
…
```
