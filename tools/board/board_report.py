#!/usr/bin/env python3
"""Print GitHub Projects boards as Markdown, grouped by status.

Fetches each board itself, so it needs no prepared input.

Needs `gh` signed in with the `read:project` scope.

Usage:
  ./board_report.py --owner <org> 2             # one board
  ./board_report.py --owner <org> 2 1           # several boards
  ./board_report.py --owner <org> 2 > board.md
"""

import argparse
import collections
import json
import subprocess
import sys

# Column order across teams; anything unknown sinks to the bottom, "no status" last.
ORDER = [
    "Backlog",
    "Ready",
    "Todo",
    "In Progress",
    "In Review",
    "Review",
    "Ready for test",
    "Testing",
    "In TestFlight",
    "Internal testing",
    "In Staging",
    "Deployed to staging",
    "Bug",
    "Done",
    None,
]


def gh_json(*args):
    out = subprocess.run(["gh", *args], capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"gh {' '.join(args)} failed:\n{out.stderr.strip()}")
    return json.loads(out.stdout)


def render(owner, number):
    project = gh_json("project", "view", str(number), "--owner", owner, "--format", "json")
    items = gh_json("project", "item-list", str(number), "--owner", owner,
                    "--limit", "1000", "--format", "json")["items"]
    by_status = collections.defaultdict(list)
    for it in items:
        by_status[it.get("status")].append(it)

    print(f"\n## {project.get('title', f'Board {number}')} — {len(items)} items ({project.get('url', '')})\n")

    keys = sorted(by_status, key=lambda k: ORDER.index(k) if k in ORDER else 50)
    for k in keys:
        print(f"\n### {k or 'No status'} ({len(by_status[k])})\n")
        rows = sorted(
            by_status[k],
            key=lambda i: (i.get("content", {}).get("repository", ""),
                           i.get("content", {}).get("number", 0)),
        )
        for it in rows:
            c = it.get("content", {})
            repo = (c.get("repository") or "").split("/")[-1]
            num = c.get("number")
            title = it.get("title") or c.get("title")
            extra = [x for x in (it.get("priority"), it.get("effort"),
                                 it.get("work type"), it.get("area")) if x]
            assignees = it.get("assignees") or []
            line = f"- {repo}#{num} {title}" if num else f"- (draft) {title}"
            if extra:
                line += " — " + " · ".join(extra)
            if assignees:
                line += " — @" + ", @".join(assignees)
            print(line)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", required=True, help="organization or user that owns the boards")
    ap.add_argument("numbers", nargs="+", type=int, help="board numbers from the project URL")
    a = ap.parse_args()
    for number in a.numbers:
        render(a.owner, number)


if __name__ == "__main__":
    main()
