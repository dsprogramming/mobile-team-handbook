#!/usr/bin/env python3
"""Show the chain of open pull requests from the trunk to its tip, and where new work starts.

In a stacked-PR workflow every new branch starts from the newest branch of the chain, and its PR targets that branch.
This script reads the open PRs, draws the chain, names the tip, prints the merge order and the commands for the next branch.
It only reads from GitHub and never changes anything.

Needs `gh` signed in; run it inside a clone, or pass --repo.
The repository and the trunk can be set once in handbook.toml, see docs/process/connect-a-project.md in the handbook.

Usage:
  ./chain.py                          # the chain of the current repository
  ./chain.py --repo <owner>/<name>    # another repository
  ./chain.py --trunk develop          # a trunk other than main
  ./chain.py --tip                    # print only the tip branch, for scripts and hooks
  ./chain.py --merge-plan             # print the commands that merge the chain, in order; runs none of them
  ./chain.py --merge-plan --up-to 14  # only the bottom of the chain up to #14; the PRs above stay open
  ./chain.py --from-json prs.json     # read the PRs from a file instead of GitHub
  ./chain.py --self-test              # prove the chain logic on built-in examples
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

# handbook_config.py lies one folder above, both in the handbook and in a project the scripts are installed into.
sys.path.append(str(Path(__file__).resolve().parent.parent))
sys.dont_write_bytecode = True  # no __pycache__ in the project
import handbook_config  # noqa: E402

FIELDS = "number,title,headRefName,baseRefName,isDraft,reviewDecision,reviews"
APPROVED, CHANGES = "approved", "changes requested"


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


def merge_plan(result, trunk, settings, up_to=None):
    """Returns the lines of the plan and True, or the reason why there is no plan and False."""
    chain, repo = result["order"], settings["nameWithOwner"]
    if not chain:
        return [f"Nothing to merge: no open pull request leads to {trunk}."], False
    if up_to is None and len(result["tips"]) > 1:
        return ["The chain has branched, so there is no single merge order; see the chain without --merge-plan.",
                "To merge one line of it, name its last PR: --merge-plan --up-to <number>."], False
    order = chain if up_to is None else path_to(result, up_to)
    if not order:
        return [f"#{up_to} is not an open pull request of the chain from {trunk}."], False
    if not settings["mergeCommitAllowed"]:
        return ["The repository does not allow merge commits, and squash or rebase merging rewrites the commits the next PR stands on.",
                "Allow merge commits for the chain, or rebase every next branch by hand."], False
    drafts = [f'#{pr["number"]}' for pr in order if pr.get("isDraft")]
    if drafts:
        return [f"Still a draft: {', '.join(drafts)}. Mark it as ready for review first."], False

    last = order[-1]["number"]
    staying = [pr for pr in chain if pr not in order]
    lines = [f"Merge plan for {repo}: {len(order)} PR(s) into {trunk}. Nothing has been run."]
    if staying:
        lines.append(f"Stay open: {', '.join(numbers(staying))}.")

    # A repository where nobody reviews gets no warning; where somebody does, a missing approval is worth a stop.
    waiting = [pr for pr in order if review(pr) != APPROVED]
    if waiting and any(review(pr) for pr in chain):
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
        ("the approved bottom ends at the first gap", [p["number"] for p in approved_bottom(five)] == [1, 2]),
    ]
    for name, good in checks:
        if not good:
            failed += 1
            print(f"FAIL partial merge: {name}")
    if failed:
        return 1
    print(f"chain self-test: all {len(cases) + len(plans) + len(reviews) + len(checks)} cases pass")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Show the open PR chain and where new work starts.")
    parser.add_argument("--repo", help="owner/name; from handbook.toml or the current repository by default")
    parser.add_argument("--trunk", help="the branch the chain starts from; from handbook.toml or main by default")
    parser.add_argument("--tip", action="store_true", help="print only the tip branch, or the trunk when the chain is empty")
    parser.add_argument("--merge-plan", action="store_true", help="print the commands that merge the chain, bottom first; runs none of them")
    parser.add_argument("--up-to", type=int, metavar="PR", help="with --merge-plan: merge only the bottom of the chain up to this PR")
    parser.add_argument("--from-json", metavar="FILE", help=f"read PRs from a file with the fields {FIELDS}")
    parser.add_argument("--self-test", action="store_true", help="run the built-in checks and exit")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    if args.up_to is not None and not args.merge_plan:
        parser.error("--up-to needs --merge-plan")

    settings = handbook_config.project(args.repo)
    repo = args.repo or settings.get("repo")
    trunk = args.trunk or settings.get("trunk", "main")

    if args.from_json:
        with open(args.from_json, encoding="utf-8") as file:
            prs = json.load(file)
    else:
        prs = fetch_prs(repo)

    result = analyse(prs, trunk)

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

    report(result, trunk)
    return 0


if __name__ == "__main__":
    sys.exit(main())
