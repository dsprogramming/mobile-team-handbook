# Stacked pull requests: building on changes that are still in review

**English** · [Українська](stacked-prs.uk.md)

> **This is a general process, not the rules of a particular project.**
> The task numbers, branch names and PRs in the examples are invented.

A chain of pull requests (stacked PRs) is several open PRs where each one sits on the branch of the previous one.
This way a developer does not wait for a review to start the next change, and a reviewer sees each change separately and small.
This document describes when a chain makes sense, how to run it and how to merge it without losing anything.

## In short

- A new branch starts from the **tip** of the chain, and its PR targets that tip, not `main`.
- Each PR is one change that can be read in one go; the reviewer sees only their part.
- Inside the chain write `Related: #N`, not `Closes #N`: GitHub closes issues only for PRs into the default branch.
- Merge from the bottom: the oldest PR into `main`, then GitHub retargets the next one itself.
- Squash merging breaks the chain unless you know what to do next; see [Merging](#merging-bottom-up).
- The [chain.py](../../tools/git/chain.py) script shows the chain, its tip, the merge order and the commands for a new branch, and can merge the chain after one confirmation or step by step.

## When a chain makes sense

| Makes sense | Better not |
|---|---|
| A feature that naturally splits into steps: model → network → screen → analytics | Independent changes: they are better as separate PRs from `main` |
| Review is slower than development, and waiting for every PR is expensive | A team where PRs merge within an hour: a chain only adds work |
| A large refactoring that would otherwise become one PR of thousands of lines | A chain longer than 4–5 PRs: the changes at the bottom go stale |
| Fixes that must be tested together with earlier unmerged ones | An experiment that may be thrown away: nothing is built on it |

The main risk is that every fix at the bottom of the chain has to travel up to every branch above.
So a chain is kept short and merged as soon as the lower PRs are approved.

## What it looks like

A promo code in the cart, split into three PRs:

```
main
└─ #12 feature/12-promo-field       Show the promo field              → main
   └─ #14 feature/14-promo-validate  Validate the code on the server   → feature/12-promo-field
      └─ #15 feature/15-promo-events  Track promo events                → feature/14-promo-validate
```

- PR #14 shows only the server-side code validation, because its base is `feature/12-promo-field`, not `main`.
- The branch `feature/15-promo-events` is the tip; the next change starts from it.
- A tester can take a build from the tip and test the whole feature together.

The same feature runs through the whole handbook: [specification](../analysis/requirements/feature-spec.md), [events](../analysis/analytics/tracking-plan.md), [board](board-and-workflow.md#3-example-epic-a-promo-code-in-the-cart).

## Rules

1. **A new branch starts from the tip.** Look at the chain before starting work: `tools/git/chain.py`.
2. **A PR targets the branch below it.** `gh pr create --base <tip>`; otherwise the diff includes every change of the lower PRs.
3. **One PR, one change.** If the PR description needs the word "also", it is two PRs.
4. **`Related: #N`, not `Closes #N`.** Closing keywords work only for PRs into the default branch, so inside a chain they silently do nothing.
   Issues are closed by hand after the merge into `main`.
5. **The merge order is in the PR description.** A `Merge order` section with the full chain: `#12 → #14 → this PR`, and the line "This PR targets `feature/14-promo-validate` (#14)".
6. **An independent change stays out of the chain.** Its branch starts from `main`, and the PR description says so.
7. **No force-push to shared branches**, unless the team agreed otherwise: other branches and review comments sit on the chain's branches.

## A new branch in the chain

```bash
tools/git/chain.py                                   # the chain and its tip
git fetch origin
git switch -c feature/16-promo-limit origin/feature/15-promo-events
# ... changes, commits ...
git push -u origin feature/16-promo-limit
gh pr create --base feature/15-promo-events --title "Limit promo attempts"
```

If `chain.py` shows several tips, the chain has branched.
Then decide which branch to build on, or whether the new change is independent and should start from `main`.

## When a PR at the bottom changes

The reviewer asked for a fix in #12, and #14 and #15 already sit on it.

**Without rewriting history (the default):** merge the change up the chain, branch by branch.

```bash
git switch feature/14-promo-validate && git pull && git merge origin/feature/12-promo-field && git push
git switch feature/15-promo-events   && git pull && git merge origin/feature/14-promo-validate && git push
```

The history gets merge commits, but nothing is rewritten and the review comments stay in place.

**With rebase:** the history is cleaner, but every branch above has to be pushed with `--force-with-lease`.
Do it only if the team agreed to it and nobody but the author works on those branches.

## Merging bottom up

1. Merge the lowest PR (#12) into `main`.
2. Delete its branch: GitHub retargets #14 to `main` itself.
   For this to happen automatically, "Automatically delete head branches" is turned on in the repository settings.
3. Check the diff of #14: only its own changes should remain.
4. Close by hand the issues the chain marked as `Related`.
5. Repeat for the next PR.

### Merging a long chain

With nine open PRs it is easy to merge the wrong one or to miss a base that did not change.
There are two ways, and both follow the same plan:

| Command | What it does | When |
|---|---|---|
| `chain.py --merge-plan` | Prints ready commands and runs none of them | You want to read the plan or run every command yourself |
| `chain.py --merge` | Runs the plan after one `y` and checks every step | You want to merge the chain without copying commands |

The plan with ready commands:

```bash
tools/git/chain.py --merge-plan
```

1. **Make sure the tip is green.**
   It holds every change of the chain, so its result says what `main` will be like at the end.
2. **Check that the branches do not lag behind.**
   If a lower PR got a fix, first merge it up the chain, as described [above](#when-a-pr-at-the-bottom-changes).
3. **Look at how the next PR gets its new base.**
   When "Automatically delete head branches" is off, GitHub does not retarget it: `gh pr edit <number> --base main` does.
   Without this step the PR is merged into the old branch, and its changes never reach `main`.
4. **Merge one PR with a merge commit and check the next one.**
   Its base must be `main`, and the number of changed files must be the same as before.
   GitHub needs a few seconds to recalculate, so `mergeable` may be `UNKNOWN` at first.
5. **After the last PR, wait for CI on `main`.**

**If the PRs in the middle are red.**
Find the cause first, as described in [CI runs](ci-runs.md).
If the failure is already fixed higher in the chain and the tip is green, there are two ways:

| Way | What it costs | When |
|---|---|---|
| Merge the whole chain in one go | `main` is red until the last merge, so nobody should branch from it or release in between | One author or a short agreed window |
| Move the fix down to the PR where the problem appeared, then merge it up | Every branch above gets one more merge and one more CI run | Several people work from `main`, or PRs are merged on different days |

If the tip is red too, do not start merging.

### Letting the script merge

```bash
tools/git/chain.py --merge
```

The script checks the chain, says how many changes it will make and asks once how to go on:

| Answer | What happens |
|---|---|
| `y` | The whole chain is merged without more questions; the commands are still shown, and Ctrl+C stops it |
| `s` | Step by step: the script asks before every change |
| `n` | It stops, and nothing is changed |

An empty line, a typing mistake or a letter from another keyboard layout stops nothing: the script says that it does not know the answer and asks again.
What was typed before the question appeared does not count.
The checks are the same in both ways, so a new commit, a conflict or a closed PR always stops the merge with an explanation.

It needs a terminal, so a hook or a background job does not start a merge by accident.
What it looks like on a real project: [the RouteReady example](example-routeready.md#the-merge).

Before the first merge it checks that:

- the last PR to merge is green and its checks have finished;
- that PR contains the newest commits of every PR below it;
- no PR is a draft, and none waits for an approval if the team reviews this chain.

Before every merge it checks that the PR targets `main`, has no new commits or conflicts and changes the same number of files as at the start.

**If it stops halfway,** it says what is already merged.
When the next PR still has to be moved to `main`, it prints the command for that: run it first.
Then start `--merge` again, and it goes on from the PRs that are still open.

A repository without CI gets a reminder instead of a stop: build and test the last branch yourself.

### Merging only the approved part

Ten PRs are open, the lower five are approved, and the upper five have to wait.
The lower five can be merged, because a PR never depends on the ones above it.
The reverse is impossible: each PR contains everything below it, so a PR that is not approved also holds back the approved ones above it.

`chain.py` marks every PR as `[approved]` or `[changes requested]` and names the approved bottom of the chain.
The plan for that part only:

```bash
tools/git/chain.py --merge-plan --up-to 14
```

To let the script merge this part:

```bash
tools/git/chain.py --merge --up-to 14
```

- Check the last PR of the part, here #14, and not the tip: `main` will be like that PR.
- After the last merge the plan retargets the next PR to `main` too; without this it would later be merged into an old branch.
- The PRs above stay open and keep standing on each other, and nobody has to rebase them.
- Merge with merge commits here as well: [squash](#squash-merging) would break every PR that stays open.

### Merging without an approval on GitHub

A reviewer can approve a change in a call while the PR still shows `[changes requested]`, and the script then refuses to merge.
Name exactly those PRs:

```bash
tools/git/chain.py --merge --up-to 14 --approved 12
```

- `--approved` replaces only the missing approval of the named PRs; an unnamed one still stops the merge, and so do a red check, new commits or a conflict.
- The script prints which PRs go by your word and what GitHub shows for them.
- Leave a comment in the PR about who approved it and where the remarks were fixed, because GitHub keeps showing the old decision.
- Neither option bypasses branch protection: when GitHub itself requires a review, the merge is refused.

When nobody is left to review, for example you work on the project alone, there is no point in naming every PR:

```bash
tools/git/chain.py --merge --ignore-reviews
```

`--ignore-reviews` does not look at reviews at all and prints how many PRs have no approval and where changes are requested.
It works with `--up-to` too, and every other check stays: drafts, red checks, conflicts and new commits still stop the merge.

### Squash merging

Squash turns all the commits of #12 into one new commit in `main`.
The branch of #14 still contains the old commits of #12, so after retargeting the diff of #14 shows them again, and the merge gives conflicts.

Options:

| Way | What to do | Cost |
|---|---|---|
| Merge commit for chains | Merge the chain's PRs with a regular merge | The history of `main` has merge commits |
| Rebase the next branch | `git rebase --onto origin/main <old end of #12> feature/14-promo-validate` | A force-push to the branch of #14 |
| Merge `main` into the next branch | `git merge origin/main` in the branch of #14, resolve the conflicts once | Conflicts that are not real conflicts |

A team is better off choosing one way and writing it into the repository rules than deciding every time.

## The chain and the board

- Each PR of the chain is a separate card in `In Review`, or it completes a task that is there.
- The "PR merged → task moves on" automation fires only for PRs into `main`, that is, for the lowest one; the rest are moved by hand.
- A task from the chain goes to testing when its PR is merged into `main` **and** there is a build for testers, like any other: see [statuses](board-and-workflow.md#2-columns-statuses).
- If a tester checks the feature on a build from the tip, the task says so, so that "tested" is not confused with "merged".

The status on the board can be changed from the command line, by number or by address:

```bash
tools/board/set_status.py "In Review" 14 15
```

The script reads the statuses from the board itself: see [Move cards to another status](../../tools/board/README.md#move-cards-to-another-status).

## The chain and an AI agent

An agent that starts a new task does not know about open PRs unless it is shown them.

- A session start hook prints the tip: `tools/git/chain.py --tip`.
- The agent's instructions say: "a new branch starts from the tip, the PR targets the tip, `Related`, not `Closes`".
- The agent pushes, opens and merges PRs only when a person asks: these are outward actions that are hard to undo.

How to set this up is described in the [chapter on AI-assisted development](../ai/README.md) and in the [recipes](../ai/recipes.md).

## Common mistakes

| Mistake | Consequence | Better |
|---|---|---|
| A chain PR targets `main` | The diff contains every lower PR, review is impossible | `--base <the branch below it>` |
| `Closes #N` inside a chain | The issue is not closed, and nobody notices | `Related: #N` and close by hand after the merge |
| A new branch from `main` while a chain is open | The change does not see the unmerged fixes, conflicts at merge time | A branch from the tip |
| Merging from the middle of the chain | The lower PR is left without its base | Bottom up |
| Squash without a plan for the next branches | Repeated commits and artificial conflicts | One way from the table, written into the rules |
| A chain of 8 PRs | A fix at the bottom travels to every branch, review falls even further behind | Merge the lower PRs as soon as they are approved |
| The merge order lives only in the author's head | Someone merges the wrong PR | A `Merge order` section in every PR description |

## The chain.py script

To have the script and its settings inside your own project, [connect it](connect-a-project.md).

```bash
tools/git/chain.py                        # the chain of the current repository
tools/git/chain.py --repo <owner>/<name>  # of another one
tools/git/chain.py --trunk develop        # if the chain starts from develop
tools/git/chain.py --tip                  # only the tip's name, for hooks and scripts
tools/git/chain.py --merge-plan           # the commands that merge the chain, in order
tools/git/chain.py --merge-plan --up-to 14  # only the bottom of the chain up to #14
tools/git/chain.py --merge                # run the same plan after one "y", or "s" to confirm every command
tools/git/chain.py --merge --up-to 14 --approved 12  # #12 is approved outside GitHub
tools/git/chain.py --merge --ignore-reviews  # do not look at reviews
tools/git/chain.py --merge --up-to 14     # the same for the bottom of the chain up to #14
tools/git/chain.py --self-test            # checks the logic on built-in examples
```

Example output:

```
main
└─ #12 feature/12-promo-field [approved]  Show the promo field
   └─ #14 feature/14-promo-validate  Validate the code on the server
      └─ #15 feature/15-promo-events [draft]  Track promo events

Tip: feature/15-promo-events (#15). New work starts from it, and its PR targets it:

  git fetch origin && git switch -c <type>/<issue>-<short> origin/feature/15-promo-events
  gh pr create --base feature/15-promo-events

Merge order, bottom first: #12 → #14 → #15
Approved from the bottom: #12. The plan for them: --merge-plan --up-to 12
```

Only `--merge` changes anything on GitHub, and only after a `y` or an `s` with a `y` for every change; the other commands just read.
It also shows a PR whose base is neither `main` nor the branch of an open PR: this happens when the lower PR was merged or closed and the next one was not retargeted.
