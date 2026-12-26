#!/usr/bin/env python3
"""Show the chain of open pull requests from the trunk to its tip, and where new work starts.

In a stacked-PR workflow every new branch starts from the newest branch of the chain, and its PR targets that branch.
This script reads the open PRs, draws the chain, names the tip, prints the merge order and the commands for the next branch.
Only --merge changes anything on GitHub: it runs the merge plan after one "y" for the whole chain, or asks before every command.

Needs `gh` signed in; run it inside a clone, or pass --repo.
The repository and the trunk can be set once in handbook.toml, see docs/process/connect-a-project.md in the handbook.

Usage:
  ./chain.py                          # the chain of the current repository
  ./chain.py --repo <owner>/<name>    # another repository
  ./chain.py --trunk develop          # a trunk other than main
  ./chain.py --tip                    # print only the tip branch, for scripts and hooks
  ./chain.py --merge-plan             # print the commands that merge the chain, in order; runs none of them
  ./chain.py --merge-plan --up-to 14  # only the bottom of the chain up to #14; the PRs above stay open
  ./chain.py --merge                  # run the same plan and check every step; one "y" for all of it, or "s" to confirm every command
  ./chain.py --merge --up-to 14       # the same for the bottom of the chain up to #14
  ./chain.py --merge --up-to 14 --approved 12  # #12 is approved outside GitHub, for example in a call
  ./chain.py --merge --ignore-reviews # merge without looking at reviews; every other check stays
  ./chain.py --from-json prs.json     # read the PRs from a file instead of GitHub
  ./chain.py --self-test              # prove the chain logic on built-in examples
"""

import argparse
import contextlib
import io
import json
import subprocess
import sys
import time
from pathlib import Path

# handbook_config.py lies one folder above, both in the handbook and in a project the scripts are installed into.
sys.path.append(str(Path(__file__).resolve().parent.parent))
sys.dont_write_bytecode = True  # no __pycache__ in the project
import handbook_config  # noqa: E402

FIELDS = "number,title,headRefName,baseRefName,isDraft,reviewDecision,reviews"
APPROVED, CHANGES = "approved", "changes requested"
STEP_FIELDS = "number,state,isDraft,baseRefName,headRefOid,changedFiles,mergeable"
GOOD_CHECKS = ("SUCCESS", "SKIPPED", "NEUTRAL")
WAIT_SECONDS, POLL_SECONDS = 60, 3  # GitHub recalculates a PR some seconds after a merge


class Stop(Exception):
    """A reason not to go on with the merge; its text is the whole message."""


def fetch_prs(repo):
    """Reads the open PRs through gh."""
    cmd = ["gh", "pr", "list", "--state", "open", "--limit", "200", "--json", FIELDS]
    if repo:
        cmd += ["--repo", repo]
    try:
        out = subprocess.run(cmd, check=True, capture_output=True, text=True).stdout
    except FileNotFoundError:
        sys.exit("gh is not installed: https://cli.github.com")
    except subprocess.CalledProcessError as error:
        sys.exit(f"gh pr list failed; check `gh auth status`.\n{error.stderr.strip()}")
    return json.loads(out)


def fetch_merge_settings(repo):
    """Reads from GitHub the name of the repository and the two settings the merge plan depends on."""
    cmd = ["gh", "repo", "view"] + ([repo] if repo else []) + ["--json", "nameWithOwner,deleteBranchOnMerge,mergeCommitAllowed"]
    try:
        return json.loads(subprocess.run(cmd, check=True, capture_output=True, text=True).stdout)
    except subprocess.CalledProcessError as error:
        sys.exit(f"gh repo view failed; check `gh auth status`.\n{error.stderr.strip()}")


def review(pr):
    """What the reviewers decided: approved, changes requested, or an empty string while there is no decision."""
    if pr.get("approvedOutside"):
        return APPROVED
    decision = pr.get("reviewDecision")
    if decision:  # GitHub decides only where the branch rules require a review
        return {"APPROVED": APPROVED, "CHANGES_REQUESTED": CHANGES}.get(decision, "")
    # Otherwise the last word of every reviewer counts; a plain comment does not change it.
    last = {}
    for item in sorted(pr.get("reviews") or [], key=lambda i: i.get("submittedAt") or ""):
        if item["state"] in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            last[(item.get("author") or {}).get("login")] = item["state"]
    if "CHANGES_REQUESTED" in last.values():
        return CHANGES
    return APPROVED if "APPROVED" in last.values() else ""


def approve_outside(prs, approved):
    """Marks the PRs a person names as approved outside GitHub, and returns the lines that say so."""
    marked = []
    for pr in prs:
        if pr["number"] in approved and review(pr) != APPROVED:
            marked.append(f'#{pr["number"]} (GitHub: {review(pr) or "no approval"})')
            pr["approvedOutside"] = True
    lines = [f"Approved outside GitHub, by your word: {', '.join(marked)}."] if marked else []
    # After a stop the same command runs again, and by then some of the named PRs may be merged.
    gone = sorted(set(approved) - {pr["number"] for pr in prs})
    return lines + ([f"Not open, so --approved skips them: {', '.join(f'#{n}' for n in gone)}."] if gone else [])


def ignore_reviews(order):
    """Marks every PR that is going to be merged as approved, and returns the lines that say what is ignored."""
    waiting = [pr for pr in order if review(pr) != APPROVED]
    changes = [f'#{pr["number"]}' for pr in waiting if review(pr) == CHANGES]
    for pr in waiting:
        pr["approvedOutside"] = True
    return [f"Reviews are ignored: {len(waiting)} of {len(order)} PR(s) are not approved on GitHub"
            + (f", changes are requested in {', '.join(changes)}" if changes else "") + "."] if waiting else []


def approved_bottom(order):
    """The approved PRs from the bottom of a single chain up to the first one that is not approved."""
    ready = []
    for pr in order:
        if review(pr) != APPROVED or pr.get("isDraft"):
            break
        ready.append(pr)
    return ready


def path_to(result, number):
    """The PRs from the trunk up to the given one, or nothing when it is not in the chain."""
    by_head = {pr["headRefName"]: pr for pr in result["order"]}
    pr = next((pr for pr in result["order"] if pr["number"] == number), None)
    path = []
    while pr and pr not in path:
        path.insert(0, pr)
        pr = by_head.get(pr["baseRefName"])
    return path


def choose(result, trunk, settings, up_to=None):
    """The PRs to merge, bottom first, and no reasons; or no PRs and the reasons why nothing can be merged."""
    chain = result["order"]
    if not chain:
        return [], [f"Nothing to merge: no open pull request leads to {trunk}."]
    if up_to is None and len(result["tips"]) > 1:
        return [], ["The chain has branched, so there is no single merge order; run chain.py without options to see it.",
                "To merge one line of it, name its last PR with --up-to <number>."]
    order = chain if up_to is None else path_to(result, up_to)
    if not order:
        return [], [f"#{up_to} is not an open pull request of the chain from {trunk}."]
    if not settings["mergeCommitAllowed"]:
        return [], ["The repository does not allow merge commits, and squash or rebase merging rewrites the commits the next PR stands on.",
                "Allow merge commits for the chain, or rebase every next branch by hand."]
    drafts = [f'#{pr["number"]}' for pr in order if pr.get("isDraft")]
    if drafts:
        return [], [f"Still a draft: {', '.join(drafts)}. Mark it as ready for review first."]
    return order, []


def unapproved(order, chain):
    """The PRs that wait for an approval, or nothing in a repository where nobody reviews."""
    waiting = [pr for pr in order if review(pr) != APPROVED]
    return waiting if any(review(pr) for pr in chain) else []


def merge_plan(result, trunk, settings, up_to=None):
    """Returns the lines of the plan and True, or the reason why there is no plan and False."""
    order, reasons = choose(result, trunk, settings, up_to)
    if reasons:
        return reasons, False
    chain, repo = result["order"], settings["nameWithOwner"]
    last = order[-1]["number"]
    staying = [pr for pr in chain if pr not in order]
    lines = [f"Merge plan for {repo}: {len(order)} PR(s) into {trunk}. Nothing has been run."]
    if staying:
        lines.append(f"Stay open: {', '.join(numbers(staying))}.")

    # A repository where nobody reviews gets no warning; where somebody does, a missing approval is worth a stop.
    waiting = unapproved(order, chain)
    if waiting:
        lines += ["", "NOT APPROVED: " + ", ".join(f'#{pr["number"]}' + (f" ({CHANGES})" if review(pr) == CHANGES else "") for pr in waiting) + "."]
        ready = approved_bottom(order)
        lines.append(f'Approved from the bottom: up to #{ready[-1]["number"]}. For these only: --merge-plan --up-to {ready[-1]["number"]}'
                     if ready else "The lowest PR is not approved, so nothing can be merged yet.")

    lines += ["", f"First make sure #{last} is green: it holds everything this plan merges, so {trunk} will be like it."
              " Without CI, build and test its branch.", "",
              f"  gh pr checks {last} --repo {repo} --watch"]
    following = {pr["number"]: [child for child in chain if child["baseRefName"] == pr["headRefName"]] for pr in order}
    if any(following.values()):
        lines += ["", "GitHub retargets the next PR itself, because merged branches are deleted automatically."
                  if settings["deleteBranchOnMerge"] else
                  "Merged branches are not deleted automatically here, so the plan retargets every next PR by hand."]
    for index, pr in enumerate(order):
        lines += ["", f'{index + 1}. #{pr["number"]} {pr["title"]}', "", f'  gh pr merge {pr["number"]} --repo {repo} --merge']
        for child in following[pr["number"]]:
            if not settings["deleteBranchOnMerge"]:
                lines.append(f'  gh pr edit {child["number"]} --repo {repo} --base {trunk}')
            lines.append(f'  gh pr view {child["number"]} --repo {repo} --json baseRefName,changedFiles,mergeable')
    if any(following.values()):
        lines += ["", f"Go on only when the last command of a step shows {trunk} as the base and the same number of files as before."]
    if following[last]:
        lines.append(f"After #{last} stop: the PRs above it keep standing on each other, and the lowest of them now targets {trunk}.")
    lines += ["", f"At the end check {trunk}:", "", f"  gh run list --repo {repo} --branch {trunk} --limit 3"]
    return lines, True


def bad_checks(rollup):
    """Checks of a commit that are not green, by the newest result of each: (failed, still running)."""
    newest = {}
    for check in rollup or []:
        name = check.get("name") or check.get("context") or "?"
        started = check.get("startedAt") or check.get("createdAt") or ""
        key = (check.get("workflowName"), name)
        if key not in newest or started >= newest[key][0]:
            state = check.get("state") or (check.get("conclusion") if check.get("status") == "COMPLETED" else "PENDING")
            newest[key] = (started, name, state)
    waiting = [name for _, name, state in newest.values() if state in ("PENDING", "EXPECTED")]
    return [f"{name} ({state.lower()})" for _, name, state in newest.values()
            if state not in GOOD_CHECKS and name not in waiting], waiting


def gh(*args):
    """Runs gh and returns its output, or raises Stop with the reason."""
    out = subprocess.run(["gh", *args], capture_output=True, text=True)
    if out.returncode != 0:
        raise Stop(f"gh {' '.join(args[:3])} failed: {out.stderr.strip()}")
    return out.stdout


def drop_early_keys():
    """Forgets what was typed before the question appeared, so nobody confirms a command they have not seen."""
    if not sys.stdin.isatty():
        return
    try:
        import termios
    except ImportError:  # Windows
        return
    with contextlib.suppress(termios.error):
        termios.tcflush(sys.stdin, termios.TCIFLUSH)


def answer(question, options, read=input):
    """Asks until the answer is one of the options: a slip of the finger must not stop a merge halfway."""
    hint = ", ".join(options[:-1]) + " or " + options[-1]
    while True:
        drop_early_keys()
        said = read(question).strip().lower()
        said = {"yes": "y", "no": "n"}.get(said, said)
        if said in options:
            return said
        keyboard = "" if said.isascii() else " The letters are English, so check the keyboard layout."
        print(f'{f"I do not know the answer {said!r}" if said else "The answer is empty"}: type {hint}.{keyboard}')


def confirm(command):
    """Shows one command and waits for the answer of a person."""
    print(f"\n  {command}\n")
    return answer("Run it? [y/n] ", ("y", "n")) == "y"


def choose_mode(merges, changes, trunk):
    """Asks once how to go through the plan; returns "y" for all at once, "s" for step by step or "n"."""
    print(f"\n{merges} PR(s) into {trunk}, {changes} change(s) on GitHub."
          "\nEvery step is checked in both ways, and the merge stops if something is not as expected.\n"
          "\n  y  merge all of them without more questions; Ctrl+C stops it"
          "\n  s  step by step: ask before every change"
          "\n  n  stop, nothing is changed\n")
    return answer("Merge? [y/s/n] ", ("y", "s", "n"))


class Merger:
    """Runs a merge plan from the bottom up, confirmed as a whole or command by command, and stops at the first surprise.

    `run` talks to GitHub, `mode` and `ask` ask the person and `wait` pauses, so the self-test can replace them all.
    """

    def __init__(self, order, chain, trunk, settings, run=gh, ask=confirm, wait=time.sleep, mode=choose_mode):
        self.order, self.chain, self.trunk = order, chain, trunk
        self.repo, self.auto = settings["nameWithOwner"], settings["deleteBranchOnMerge"]
        self.run, self.ask, self.wait, self.mode = run, ask, wait, mode
        self.every = True  # ask before every change; False after one "y" for the whole plan
        self.current = None
        self.before = {}
        self.merged = []
        self.left = []  # commands without which a PR would stay on a merged branch

    def view(self, number, fields=STEP_FIELDS):
        return json.loads(self.run("pr", "view", str(number), "--repo", self.repo, "--json", fields))

    def change(self, *args):
        """The only place that writes to GitHub."""
        command = "gh " + " ".join(args)
        if not self.every:
            print(f"  {command}")
        elif not self.ask(command):
            raise Stop("Stopped: the command was not confirmed.")
        self.run(*args)

    def settled(self, number, ready):
        """Reads the PR until GitHub has recalculated it, and returns the last state either way."""
        for _ in range(WAIT_SECONDS // POLL_SECONDS):
            pr = self.view(number)
            if ready(pr):
                return pr
            self.wait(POLL_SECONDS)
        return self.view(number)

    def children(self, pr):
        return [child["number"] for child in self.chain if child["baseRefName"] == pr["headRefName"]]

    def check_start(self):
        """Everything that must be true before the first merge."""
        last = self.order[-1]["number"]
        print(f"Checking {len(self.order)} PR(s), nothing is changed yet…", flush=True)
        for pr in self.order:
            self.before[pr["number"]] = self.view(pr["number"])
        rollup = self.view(last, "statusCheckRollup")["statusCheckRollup"]
        failed, waiting = bad_checks(rollup)
        if failed:
            raise Stop(f"#{last} is not green: {', '.join(failed)}. It shows what {self.trunk} will be like, so nothing is merged.\n"
                       "If CI only got no machine, rerun it: gh run rerun <run> --failed.")
        if waiting:
            raise Stop(f"CI of #{last} has not finished: {', '.join(waiting)}. Wait for it: gh pr checks {last} --repo {self.repo} --watch")
        print(f"#{last} is green." if rollup else f"#{last} has no checks: make sure you have built and tested its branch.")

        head = self.before[last]["headRefOid"]
        for pr in self.order[:-1]:
            if self.behind(self.before[pr["number"]]["headRefOid"], head):
                raise Stop(f"#{last} does not contain the newest commits of #{pr['number']}. Merge them up the chain and wait for CI.")
        if self.behind(self.trunk, head):
            print(f"Note: {self.trunk} has commits that #{last} does not contain, so CI has not checked them together.")

    def behind(self, base, head):
        return int(self.run("api", f"repos/{self.repo}/compare/{base}...{head}", "--jq", ".behind_by")) > 0

    def same_diff(self, number):
        """Stops when a PR is not what it was at the start, or cannot be merged into the trunk."""
        old = self.before[number]
        pr = self.settled(number, lambda p: p["baseRefName"] == self.trunk and p["mergeable"] != "UNKNOWN"
                          and p["changedFiles"] == old["changedFiles"])
        problem = (f'it is {pr["state"].lower()}' if pr["state"] != "OPEN" else
                   f'its base is {pr["baseRefName"]}, not {self.trunk}' if pr["baseRefName"] != self.trunk else
                   "it has new commits" if pr["headRefOid"] != old["headRefOid"] else
                   f'it changes {pr["changedFiles"]} files instead of {old["changedFiles"]}' if pr["changedFiles"] != old["changedFiles"] else
                   "it has conflicts" if pr["mergeable"] == "CONFLICTING" else
                   "GitHub has not decided yet whether it can be merged" if pr["mergeable"] != "MERGEABLE" else "")
        if problem:
            raise Stop(f"#{number} is not as expected: {problem}.")

    def step(self, pr):
        number, children = pr["number"], self.children(pr)
        self.current = pr
        self.same_diff(number)
        self.change("pr", "merge", str(number), "--repo", self.repo, "--merge", "--match-head-commit", self.before[number]["headRefOid"])
        # Known before GitHub answers again, so a lost connection cannot hide what is left to do.
        self.left = self.retargets(pr)
        if self.settled(number, lambda p: p["state"] == "MERGED")["state"] != "MERGED":
            self.left = []
            raise Stop(f"#{number} is not merged yet; a merge queue or a branch rule may hold it. Look at it on GitHub before going on.")
        self.merged.append(number)
        print(f"#{number} is merged.")
        if not self.auto:
            for child in children:
                self.change("pr", "edit", str(child), "--repo", self.repo, "--base", self.trunk)
                self.left.pop(0)
        for child in children:
            if self.settled(child, lambda p: p["baseRefName"] == self.trunk)["baseRefName"] != self.trunk:
                self.left.append(f"gh pr edit {child} --repo {self.repo} --base {self.trunk}")
        if self.left:
            raise Stop(f"GitHub has not moved every next PR to {self.trunk}.")
        for child in children:
            print(f"#{child} now targets {self.trunk}.")

    def retargets(self, pr):
        """The commands that move the next PRs to the trunk; none when GitHub does it itself."""
        return [] if self.auto else [f"gh pr edit {child} --repo {self.repo} --base {self.trunk}" for child in self.children(pr)]

    def choose_way(self):
        """Asks how to go on: one answer for the whole plan or one for every change."""
        changes = len(self.order) + sum(len(self.retargets(pr)) for pr in self.order)
        if changes > 1:
            mode = self.mode(len(self.order), changes, self.trunk)
            if mode == "n":
                raise Stop("Stopped: nothing was changed.")
            self.every = mode == "s"

    def recheck(self):
        """Ctrl+C or a lost connection can hide a merge that GitHub has already done, so its state is read again."""
        pr = self.current
        if pr and pr["number"] not in self.merged and self.view(pr["number"])["state"] == "MERGED":
            self.merged.append(pr["number"])
            self.left = self.retargets(pr)

    def go(self):
        """Returns True when the whole plan is done."""
        try:
            self.check_start()
            self.choose_way()
            for index, pr in enumerate(self.order, 1):
                print(f'\n{index}/{len(self.order)}  #{pr["number"]} {pr["title"]}')
                self.step(pr)
        except (Stop, KeyboardInterrupt, EOFError) as reason:
            with contextlib.suppress(Stop):
                self.recheck()
            print(f"\n{reason or 'Stopped.'}", file=sys.stderr)
            print("Merged: " + (", ".join(f"#{n}" for n in self.merged) or "nothing") + ".", file=sys.stderr)
            if self.left:
                print("Run this before anything else, otherwise the next PR would be merged into an old branch:", file=sys.stderr)
                print("\n".join(f"  {command}" for command in self.left), file=sys.stderr)
            elif self.merged:
                print("After solving it, run the same command again: it goes on from the PRs that are still open.", file=sys.stderr)
            return False
        print(f"\nDone: {', '.join(f'#{n}' for n in self.merged)} merged into {self.trunk}. Check its CI:\n")
        print(f"  gh run list --repo {self.repo} --branch {self.trunk} --limit 3")
        return True


def merge(result, trunk, settings, up_to=None):
    """Runs the plan with a person at the terminal; returns the exit code."""
    order, reasons = choose(result, trunk, settings, up_to)
    waiting = unapproved(order, result["order"])
    if waiting:
        ready = approved_bottom(order)
        reasons = ["Not approved: " + ", ".join(numbers(waiting)) + "."]
        reasons.append(f'The approved bottom can be merged: --merge --up-to {ready[-1]["number"]}' if ready else
                       "The lowest PR is not approved, so nothing can be merged yet.")
        reasons.append(f'If the reviewer approved them outside GitHub, name them: --approved {" ".join(str(pr["number"]) for pr in waiting)}')
        reasons.append("To merge without looking at reviews at all: --ignore-reviews")
    if not reasons and not sys.stdin.isatty():
        reasons = ["--merge asks a person before it changes anything, so it needs a terminal. To only see the commands use --merge-plan."]
    if reasons:
        print("\n".join(reasons), file=sys.stderr)
        return 1
    staying = [pr for pr in result["order"] if pr not in order]
    print(f'{settings["nameWithOwner"]}: {" → ".join(numbers(order))} into {trunk}' + (f'; {", ".join(numbers(staying))} stay open.' if staying else "."))
    return 0 if Merger(order, result["order"], trunk, settings).go() else 1


def numbers(prs):
    return [f'#{pr["number"]}' for pr in prs]


def analyse(prs, trunk):
    """Splits the open PRs into the chain from the trunk, its tips and PRs that hang off a missing base.

    Returns a dict with:
      lines   - the drawn tree, one string per PR
      tips    - PRs on the chain that no other PR builds on
      orphans - PRs whose base is neither the trunk nor the head of an open PR
      order   - every PR reachable from the trunk, bottom first, which is the merge order of a single chain
    """
    by_base = {}
    for pr in prs:
        by_base.setdefault(pr["baseRefName"], []).append(pr)
    heads = {pr["headRefName"] for pr in prs}

    lines, order, seen = [], [], set()

    def walk(base, depth):
        for pr in sorted(by_base.get(base, []), key=lambda p: p["number"]):
            if pr["number"] in seen:
                continue
            seen.add(pr["number"])
            marks = "".join(f" [{mark}]" for mark in ("draft" if pr.get("isDraft") else "", review(pr)) if mark)
            lines.append(f'{"   " * depth}└─ #{pr["number"]} {pr["headRefName"]}{marks}  {pr["title"]}')
            order.append(pr)
            walk(pr["headRefName"], depth + 1)

    walk(trunk, 0)

    tips = [pr for pr in order if pr["headRefName"] not in by_base]
    orphans = [pr for pr in prs if pr["number"] not in seen and pr["baseRefName"] not in heads]
    return {"lines": lines, "tips": tips, "orphans": orphans, "order": order}


def report(result, trunk):
    """Prints the analysis for a person."""
    if not result["order"] and not result["orphans"]:
        print(f"No open pull requests: branch new work from {trunk}.")
        print()
        print(f"  git fetch origin && git switch -c <type>/<issue>-<short> origin/{trunk}")
        return

    print(trunk)
    for line in result["lines"]:
        print(line)

    for pr in result["orphans"]:
        print()
        print(f'#{pr["number"]} {pr["headRefName"]} targets {pr["baseRefName"]}, which has no open PR and is not {trunk}.')
        print("  Its base was merged or closed without retargeting; change the base of this PR before building on it.")

    tips = result["tips"]
    print()
    if len(tips) == 1:
        tip = tips[0]["headRefName"]
        print(f'Tip: {tip} (#{tips[0]["number"]}). New work starts from it, and its PR targets it:')
        print()
        print(f"  git fetch origin && git switch -c <type>/<issue>-<short> origin/{tip}")
        print(f"  gh pr create --base {tip}")
        print()
        print("Merge order, bottom first: " + " → ".join(numbers(result["order"])))
        ready = approved_bottom(result["order"])
        if ready:
            print(f'Approved from the bottom: {", ".join(numbers(ready))}. The plan for them: --merge-plan --up-to {ready[-1]["number"]}')
    elif tips:
        names = ", ".join(f'{pr["headRefName"]} (#{pr["number"]})' for pr in tips)
        print(f"Several tips: {names}.")
        print("The chain has branched; decide which branch the new work builds on, or whether it is independent and starts from the trunk.")


def self_test():
    """Checks the chain logic on fixed examples, so a change to the script cannot silently break it."""

    def pr(number, head, base, draft=False):
        return {"number": number, "title": f"PR {number}", "headRefName": head, "baseRefName": base, "isDraft": draft}

    cases = [
        ("empty", [], [], [], []),
        ("one PR on the trunk", [pr(1, "fix/1", "main")], ["fix/1"], [], [1]),
        (
            "a linear chain listed out of order",
            [pr(3, "fix/3", "fix/2"), pr(1, "fix/1", "main"), pr(2, "fix/2", "fix/1")],
            ["fix/3"], [], [1, 2, 3],
        ),
        (
            "a branched chain has two tips",
            [pr(1, "fix/1", "main"), pr(2, "fix/2", "fix/1"), pr(3, "fix/3", "fix/1")],
            ["fix/2", "fix/3"], [], [1, 2, 3],
        ),
        (
            "a PR whose base was merged away is an orphan",
            [pr(1, "fix/1", "main"), pr(5, "fix/5", "fix/4")],
            ["fix/1"], [5], [1],
        ),
        (
            "independent PRs on the trunk are separate tips",
            [pr(1, "fix/1", "main"), pr(2, "docs/2", "main")],
            ["fix/1", "docs/2"], [], [1, 2],
        ),
        (
            "PRs into another trunk are ignored by this one",
            [pr(1, "fix/1", "main"), pr(9, "release/9", "release")],
            ["fix/1"], [9], [1],
        ),
    ]

    failed = 0
    for name, prs, tips, orphans, order in cases:
        result = analyse(prs, "main")
        got = (
            [p["headRefName"] for p in result["tips"]],
            [p["number"] for p in result["orphans"]],
            [p["number"] for p in result["order"]],
        )
        if got != (tips, orphans, order):
            failed += 1
            print(f"FAIL {name}: tips, orphans, order = {got}, expected {(tips, orphans, order)}")

    chain = [pr(1, "fix/1", "main"), pr(2, "fix/2", "fix/1")]
    manual = {"nameWithOwner": "o/r", "deleteBranchOnMerge": False, "mergeCommitAllowed": True}
    retarget = "  gh pr edit 2 --repo o/r --base main"
    plans = [
        ("retargets by hand when branches stay", chain, manual, True, True),
        ("leaves retargeting to GitHub", chain, dict(manual, deleteBranchOnMerge=True), True, False),
        ("refuses when merge commits are off", chain, dict(manual, mergeCommitAllowed=False), False, False),
        ("refuses a branched chain", chain + [pr(3, "fix/3", "fix/1")], manual, False, False),
        ("refuses a draft", [pr(1, "fix/1", "main", True)], manual, False, False),
        ("refuses an empty chain", [], manual, False, False),
    ]
    for name, prs, settings, expected, retargets in plans:
        lines, ok = merge_plan(analyse(prs, "main"), "main", settings)
        merges = [line.split()[3] for line in lines if line.startswith("  gh pr merge")]
        if ok != expected or (retarget in lines) != retargets or merges != (["1", "2"] if expected else []):
            failed += 1
            print(f"FAIL merge plan {name}: {lines}")

    def said(*states):
        """Reviews in the order of time: (author, state)."""
        return [{"author": {"login": who}, "state": state, "submittedAt": f"2026-01-0{day}"} for day, (who, state) in enumerate(states, 1)]

    yes, no = ("ann", "APPROVED"), ("ann", "CHANGES_REQUESTED")
    reviews = [
        ("no review", {}, ""),
        ("an approval", {"reviews": said(yes)}, APPROVED),
        ("an approval after requested changes", {"reviews": said(no, yes)}, APPROVED),
        ("requested changes after an approval", {"reviews": said(yes, no)}, CHANGES),
        ("another reviewer still waits for changes", {"reviews": said(no, ("bob", "APPROVED"))}, CHANGES),
        ("a comment does not take an approval back", {"reviews": said(yes, ("ann", "COMMENTED"))}, APPROVED),
        ("a dismissed approval does not count", {"reviews": said(yes, ("ann", "DISMISSED"))}, ""),
        ("the rules of the branch win", {"reviewDecision": "REVIEW_REQUIRED", "reviews": said(yes)}, ""),
    ]
    for name, fields, expected in reviews:
        if review(dict(pr(1, "a", "main"), **fields)) != expected:
            failed += 1
            print(f"FAIL review: {name}")

    # Five PRs: two approved, one with requested changes, one approved above it, one without a review.
    five = [dict(pr(n, f"fix/{n}", f"fix/{n - 1}" if n > 1 else "main"), reviews=said(*state))
            for n, state in enumerate(([yes], [yes], [no], [yes], []), 1)]
    fork = pr(6, "fix/6", "fix/2")

    def partial(prs, up_to, settings=manual):
        lines, ok = merge_plan(analyse(prs, "main"), "main", settings, up_to)
        text = "\n".join(lines)
        return ok, [line.split()[3] for line in lines if line.startswith("  gh pr merge")], [line.split()[3] for line in lines if line.startswith("  gh pr edit")], text

    def spoken(approved):
        """The PRs that still wait and the printed lines, after a person named some as approved."""
        prs = [dict(p) for p in five]
        lines = approve_outside(prs, approved)
        return [p["number"] for p in unapproved(prs, prs)], lines

    def ignored(some):
        """The PRs that still wait and the printed lines, after the reviews are ignored."""
        prs = [dict(p) for p in some]
        lines = ignore_reviews(prs)
        return [p["number"] for p in unapproved(prs, prs)], lines

    ok, merges, edits, text = partial(five, 2)
    checks = [
        ("only the bottom is merged", ok and merges == ["1", "2"] and "Stay open: #3, #4, #5." in text),
        ("the first PR that stays is retargeted too", edits == ["2", "3"]),
        ("the last merged PR is checked, not the tip", "gh pr checks 2 " in text),
        ("an approved bottom has no warning", "NOT APPROVED" not in text),
        ("a gap in approvals is named", "NOT APPROVED: #3 (changes requested)." in partial(five, 4)[3] and "--up-to 2" in partial(five, 4)[3]),
        ("the whole plan names every missing approval", "NOT APPROVED: #3 (changes requested), #5." in partial(five, None)[3]),
        ("a repository without reviews has no warning", "NOT APPROVED" not in partial(chain, None)[3]),
        ("an unapproved lowest PR is named", "nothing can be merged yet" in partial([dict(five[0], reviews=[])] + five[1:], None)[3]),
        ("an unknown number is refused", partial(five, 77)[0] is False),
        ("a draft above does not block the bottom", partial(five[:4] + [dict(five[4], isDraft=True)], 2)[0]),
        ("one line of a branched chain can be merged", partial(five + [fork], 2)[:3] == (True, ["1", "2"], ["2", "3", "6"])),
        ("GitHub retargets when it deletes branches", partial(five, 2, dict(manual, deleteBranchOnMerge=True))[2] == []),
        ("a named PR counts as approved, the others do not", spoken([3])[0] == [5]),
        ("the word of a person is shown next to GitHub", spoken([3])[1] == ["Approved outside GitHub, by your word: #3 (GitHub: changes requested)."]),
        ("an approved PR needs no word", spoken([1])[1] == []),
        ("a named PR that is already merged is skipped", spoken([3, 77])[0] == [5] and "skips them: #77" in spoken([3, 77])[1][1]),
        ("ignored reviews leave nobody waiting and are counted", ignored(five[:4]) == (
            [], ["Reviews are ignored: 1 of 4 PR(s) are not approved on GitHub, changes are requested in #3."])),
        ("a missing review is ignored too", ignored(five[4:]) == ([], ["Reviews are ignored: 1 of 1 PR(s) are not approved on GitHub."])),
        ("an approved chain has nothing to ignore", ignored(five[:2]) == ([], [])),
        ("ignored reviews do not let a draft through", not partial([dict(five[0], isDraft=True, approvedOutside=True)], None)[0]),
        ("the approved bottom ends at the first gap", [p["number"] for p in approved_bottom(five)] == [1, 2]),
    ]
    for name, good in checks:
        if not good:
            failed += 1
            print(f"FAIL partial merge: {name}")
    runs = merge_tests(chain, five, manual)
    for name, good in runs:
        if not good:
            failed += 1
            print(f"FAIL merge: {name}")
    if failed:
        return 1
    print(f"chain self-test: all {len(cases) + len(plans) + len(reviews) + len(checks) + len(runs)} cases pass")
    return 0


class FakeGitHub:
    """Enough of GitHub for the self-test: it merges, retargets and remembers every write."""

    def __init__(self, prs, auto=False, checks=None, **quirks):
        self.prs = {pr["number"]: dict(pr, state="OPEN", headRefOid=f'sha{pr["number"]}', changedFiles=pr["number"], mergeable="MERGEABLE") for pr in prs}
        self.auto, self.checks, self.quirks, self.writes = auto, checks or [], quirks, []

    def __call__(self, *args):
        if args[0] == "api":
            base = args[1].split("/compare/")[1].split("...")[0]
            return "1" if base == self.quirks.get("behind") else "0"
        pr = self.prs[int(args[2])]
        if args[1] == "view":
            return json.dumps(dict(pr, statusCheckRollup=self.checks))
        self.writes.append((args[1], pr["number"]))
        if self.quirks.get("cut") and args[1] == "merge":
            pr["state"] = "MERGED"
            raise self.quirks["cut"]
        if args[1] == "edit":
            pr["baseRefName"] = args[-1]
            pr["changedFiles"] += self.quirks.get("extra_files", 0)
        elif not self.quirks.get("queue"):
            pr["state"] = "MERGED"
            for child in self.prs.values():
                if self.auto and child["baseRefName"] == pr["headRefName"]:
                    child["baseRefName"] = pr["baseRefName"]
        return ""


def merge_tests(chain, five, settings):
    """Runs merges against a fake GitHub; returns (name, passed) for every case."""

    def check(name, conclusion, started, status="COMPLETED"):
        return {"workflowName": "CI", "name": name, "status": status, "conclusion": conclusion, "startedAt": started}

    def play(prs, up_to=None, answers=None, auto=False, checks=None, mode="s", **quirks):
        github, asked = FakeGitHub(prs, auto, checks, **quirks), []
        result, left = analyse(prs, "main"), iter(answers or [])
        options = dict(settings, deleteBranchOnMerge=auto)
        order, _ = choose(result, "main", options, up_to)
        merger = Merger(order, result["order"], "main", options, run=github,
                        ask=lambda command: next(left, True), wait=lambda seconds: None,
                        mode=lambda *plan: asked.append(plan) or mode)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            done = merger.go()
        counts.append(asked)
        return done, github.writes, out.getvalue()

    def reply(*typed, options=("y", "n")):
        """What answer() returns for these lines, and what it says on the way."""
        lines, out = iter(typed), io.StringIO()
        with contextlib.redirect_stdout(out):
            return answer("? ", options, read=lambda question: next(lines)), out.getvalue()

    counts = []

    both = [("merge", 1), ("edit", 2), ("merge", 2)]
    red, green = check("Gate", "FAILURE", "1"), check("Gate", "SUCCESS", "2")
    done, writes, _ = play(chain)
    declined, declined_writes, said = play(chain, answers=[True, False])
    part, part_writes, _ = play(five, up_to=2)
    never = [False] * 9  # in the "all at once" way nobody may be asked, so a question would stop the merge
    cuts = [play(chain, mode="y", cut=reason) for reason in (KeyboardInterrupt(), Stop("no connection"))]
    return [
        ("the whole chain is merged and retargeted in order", done and writes == both),
        ("GitHub retargets when it deletes branches", play(chain, auto=True)[:2] == (True, [("merge", 1), ("merge", 2)])),
        ("only the bottom is merged and the next PR is retargeted", part and part_writes == both + [("edit", 3)]),
        ("nothing is written without a yes", play(chain, answers=[False])[:2] == (False, [])),
        ("a refusal after a merge names the command that is left", not declined and declined_writes == both[:1] and "gh pr edit 2 --repo o/r --base main" in said),
        ("a red PR stops everything", play(chain, checks=[red])[:2] == (False, [])),
        ("a rerun replaces the red result", play(chain, checks=[green, red])[0]),
        ("a running check stops everything", play(chain, checks=[check("Gate", "", "3", "IN_PROGRESS"), green])[:2] == (False, [])),
        ("a commit status counts too", play(chain, checks=[{"context": "ci", "state": "ERROR", "createdAt": "1"}])[:2] == (False, [])),
        ("a lagging tip stops everything", play(chain, behind="sha1")[:2] == (False, [])),
        ("a trunk that moved is only a note", play(chain, behind="main")[0] and "Note: main" in play(chain, behind="main")[2]),
        ("other files after retargeting stop the merge", play(chain, extra_files=3)[:2] == (False, both[:2])),
        ("a merge queue stops the next step", play(chain, queue=True)[:2] == (False, both[:1])),
        ("one yes merges the whole chain", play(chain, mode="y", answers=never)[:2] == (True, both)),
        ("the plan is counted before the question", counts[-1] == [(2, 3, "main")]),
        ("a no at the start changes nothing", play(chain, mode="n")[:2] == (False, [])),
        ("one yes does not hide a red PR", play(chain, mode="y", checks=[red])[:2] == (False, []) and counts[-1] == []),
        ("one yes still stops at other files", play(chain, mode="y", extra_files=3)[:2] == (False, both[:2])),
        ("one yes still stops at a merge queue", play(chain, mode="y", queue=True)[:2] == (False, both[:1])),
        ("a single change is asked only once", play(chain[:1])[0] and counts[-1] == []),
        ("Ctrl+C or a lost connection during a merge names the command that is left",
         all(not done and writes == both[:1] and "Merged: #1." in said and "gh pr edit 2 --repo o/r --base main" in said for done, writes, said in cuts)),
        ("a slip of the finger is asked again", reply("", "yy", "н", "Y")[0] == "y"),
        ("a slip is explained", "The answer is empty" in reply("", "n")[1] and "'yy'" in reply("yy", "n")[1] and "keyboard layout" in reply("н", "n")[1]),
        ("a no is a no", reply("no")[0] == "n" and reply("s", "n")[0] == "n" and reply("s", options=("y", "s", "n"))[0] == "s"),
    ]


def main():
    parser = argparse.ArgumentParser(description="Show the open PR chain and where new work starts.")
    parser.add_argument("--repo", help="owner/name; from handbook.toml or the current repository by default")
    parser.add_argument("--trunk", help="the branch the chain starts from; from handbook.toml or main by default")
    parser.add_argument("--tip", action="store_true", help="print only the tip branch, or the trunk when the chain is empty")
    parser.add_argument("--merge-plan", action="store_true", help="print the commands that merge the chain, bottom first; runs none of them")
    parser.add_argument("--merge", action="store_true", help="run the merge plan after one confirmation, or ask before every command")
    parser.add_argument("--up-to", type=int, metavar="PR", help="with --merge-plan or --merge: merge only the bottom of the chain up to this PR")
    parser.add_argument("--ignore-reviews", action="store_true", help="with --merge-plan or --merge: do not look at reviews; every other check stays")
    parser.add_argument("--approved", type=int, nargs="+", default=[], metavar="PR",
                        help="with --merge-plan or --merge: these PRs are approved outside GitHub; every other check stays")
    parser.add_argument("--from-json", metavar="FILE", help=f"read PRs from a file with the fields {FIELDS}")
    parser.add_argument("--self-test", action="store_true", help="run the built-in checks and exit")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    if args.up_to is not None and not (args.merge_plan or args.merge):
        parser.error("--up-to needs --merge-plan or --merge")
    if args.approved and not (args.merge_plan or args.merge):
        parser.error("--approved needs --merge-plan or --merge")
    if args.ignore_reviews and not (args.merge_plan or args.merge):
        parser.error("--ignore-reviews needs --merge-plan or --merge")
    if args.ignore_reviews and args.approved:
        parser.error("--ignore-reviews already covers every PR, so it does not go together with --approved")
    if args.merge and (args.merge_plan or args.tip or args.from_json):
        parser.error("--merge does not go together with --merge-plan, --tip or --from-json")

    settings = handbook_config.project(args.repo)
    repo = args.repo or settings.get("repo")
    trunk = args.trunk or settings.get("trunk", "main")

    if args.from_json:
        with open(args.from_json, encoding="utf-8") as file:
            prs = json.load(file)
    else:
        prs = fetch_prs(repo)

    for line in approve_outside(prs, args.approved):
        print(line)
    result = analyse(prs, trunk)
    if args.ignore_reviews:
        for line in ignore_reviews(result["order"] if args.up_to is None else path_to(result, args.up_to)):
            print(line)

    if args.tip:
        tips = result["tips"]
        if len(tips) > 1:
            print("several tips: " + " ".join(p["headRefName"] for p in tips), file=sys.stderr)
            return 1
        print(tips[0]["headRefName"] if tips else trunk)
        return 0

    if args.merge_plan:
        lines, ok = merge_plan(result, trunk, fetch_merge_settings(repo), args.up_to)
        print("\n".join(lines), file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1

    if args.merge:
        return merge(result, trunk, fetch_merge_settings(repo), args.up_to)

    report(result, trunk)
    return 0


if __name__ == "__main__":
    sys.exit(main())
