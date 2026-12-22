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

FIELDS = "number,title,headRefName,baseRefName,isDraft"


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


def merge_plan(result, trunk, settings):
    """Returns the lines of the plan and True, or the reason why there is no plan and False."""
    order, repo = result["order"], settings["nameWithOwner"]
    if not order:
        return [f"Nothing to merge: no open pull request leads to {trunk}."], False
    if len(result["tips"]) > 1:
        return ["The chain has branched, so there is no single merge order; see the chain without --merge-plan."], False
    if not settings["mergeCommitAllowed"]:
        return ["The repository does not allow merge commits, and squash or rebase merging rewrites the commits the next PR stands on.",
                "Allow merge commits for the chain, or rebase every next branch by hand."], False
    drafts = [f'#{pr["number"]}' for pr in order if pr.get("isDraft")]
    if drafts:
        return [f"Still a draft: {', '.join(drafts)}. Mark it as ready for review first."], False

    tip = order[-1]["number"]
    lines = [f"Merge plan for {repo}: {len(order)} PR(s) into {trunk}. Nothing has been run.", "",
             f"First make sure the tip, #{tip}, is green: it holds the whole chain.", "",
             f"  gh pr checks {tip} --repo {repo} --watch"]
    if len(order) > 1:
        lines += ["", "GitHub retargets the next PR itself, because merged branches are deleted automatically."
                  if settings["deleteBranchOnMerge"] else
                  "Merged branches are not deleted automatically here, so the plan retargets every next PR by hand."]
    for index, pr in enumerate(order):
        lines += ["", f'{index + 1}. #{pr["number"]} {pr["title"]}', "", f'  gh pr merge {pr["number"]} --repo {repo} --merge']
        if index + 1 < len(order):
            following = order[index + 1]["number"]
            if not settings["deleteBranchOnMerge"]:
                lines.append(f"  gh pr edit {following} --repo {repo} --base {trunk}")
            lines.append(f"  gh pr view {following} --repo {repo} --json baseRefName,changedFiles,mergeable")
    if len(order) > 1:
        lines += ["", f"Go on only when the last command of a step shows {trunk} as the base and the same number of files as before."]
    lines += ["", f"At the end check {trunk}:", "", f"  gh run list --repo {repo} --branch {trunk} --limit 3"]
    return lines, True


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
            draft = " [draft]" if pr.get("isDraft") else ""
            lines.append(f'{"   " * depth}└─ #{pr["number"]} {pr["headRefName"]}{draft}  {pr["title"]}')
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
        print("Merge order, bottom first: " + " → ".join(f'#{pr["number"]}' for pr in result["order"]))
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
    if failed:
        return 1
    print(f"chain self-test: all {len(cases) + len(plans)} cases pass")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Show the open PR chain and where new work starts.")
    parser.add_argument("--repo", help="owner/name; from handbook.toml or the current repository by default")
    parser.add_argument("--trunk", help="the branch the chain starts from; from handbook.toml or main by default")
    parser.add_argument("--tip", action="store_true", help="print only the tip branch, or the trunk when the chain is empty")
    parser.add_argument("--merge-plan", action="store_true", help="print the commands that merge the chain, bottom first; runs none of them")
    parser.add_argument("--from-json", metavar="FILE", help=f"read PRs from a file with the fields {FIELDS}")
    parser.add_argument("--self-test", action="store_true", help="run the built-in checks and exit")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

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
        lines, ok = merge_plan(result, trunk, fetch_merge_settings(repo))
        print("\n".join(lines), file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1

    report(result, trunk)
    return 0


if __name__ == "__main__":
    sys.exit(main())
