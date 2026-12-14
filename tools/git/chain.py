#!/usr/bin/env python3
"""Show the chain of open pull requests from the trunk to its tip, and where new work starts.

In a stacked-PR workflow every new branch starts from the newest branch of the chain, and its PR targets that branch.
This script reads the open PRs, draws the chain, names the tip, prints the merge order and the commands for the next branch.
It only reads from GitHub and never changes anything.

Needs `gh` signed in; run it inside a clone, or pass --repo.

Usage:
  ./chain.py                          # the chain of the current repository
  ./chain.py --repo <owner>/<name>    # another repository
  ./chain.py --trunk develop          # a trunk other than main
  ./chain.py --tip                    # print only the tip branch, for scripts and hooks
  ./chain.py --from-json prs.json     # read the PRs from a file instead of GitHub
  ./chain.py --self-test              # prove the chain logic on built-in examples
"""

import argparse
import json
import subprocess
import sys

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
    if failed:
        return 1
    print(f"chain self-test: all {len(cases)} cases pass")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Show the open PR chain and where new work starts.")
    parser.add_argument("--repo", help="owner/name; the current repository by default")
    parser.add_argument("--trunk", default="main", help="the branch the chain starts from (default: main)")
    parser.add_argument("--tip", action="store_true", help="print only the tip branch, or the trunk when the chain is empty")
    parser.add_argument("--from-json", metavar="FILE", help=f"read PRs from a file with the fields {FIELDS}")
    parser.add_argument("--self-test", action="store_true", help="run the built-in checks and exit")
    args = parser.parse_args()

    if args.self_test:
        return self_test()

    if args.from_json:
        with open(args.from_json, encoding="utf-8") as file:
            prs = json.load(file)
    else:
        prs = fetch_prs(args.repo)

    result = analyse(prs, args.trunk)

    if args.tip:
        tips = result["tips"]
        if len(tips) > 1:
            print("several tips: " + " ".join(p["headRefName"] for p in tips), file=sys.stderr)
            return 1
        print(tips[0]["headRefName"] if tips else args.trunk)
        return 0

    report(result, args.trunk)
    return 0


if __name__ == "__main__":
    sys.exit(main())
