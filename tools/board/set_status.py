#!/usr/bin/env python3
"""Move issues and pull requests to another status of a GitHub board in one call.

An item that is not on the board yet is added first; adding it again is harmless.
The statuses are read from the board, so nothing has to be changed here when the team renames one.
Everything is checked before the first change: an unknown status or a missing issue changes nothing.

Needs `gh` signed in with the `project` scope.
The repository and the board are set once in handbook.toml, see docs/process/connect-a-project.md in the handbook.

Usage:
  ./set_status.py "In Progress" 109 96                                       # issues or PRs of the repository
  ./set_status.py "In Review" https://github.com/<owner>/<name>/pull/140     # by address, also from another repository
  ./set_status.py "In Review" 64 --dry-run                                   # check everything, change nothing
  ./set_status.py --list                                                     # the statuses of the board
  ./set_status.py "Done" 5 --repo <owner>/<name> --project 2                 # without handbook.toml
  ./set_status.py --self-test                                                # check the logic without GitHub
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

# handbook_config.py lies one folder above, both in the handbook and in a project the scripts are installed into.
sys.path.append(str(Path(__file__).resolve().parent.parent))
sys.dont_write_bytecode = True  # no __pycache__ in the project
import handbook_config  # noqa: E402

ADDRESS = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)/(?:issues|pull)/(\d+)/?(?:[?#].*)?$")


class Stop(Exception):
    """A problem the person has to solve; its text is the whole message."""


def gh(*args):
    """Runs gh and returns its parsed answer."""
    try:
        out = subprocess.run(["gh", *args], capture_output=True, text=True)
    except FileNotFoundError:
        raise Stop("gh is not installed: https://cli.github.com") from None
    if out.returncode != 0:
        raise Stop(f"gh {' '.join(args[:2])} failed: {out.stderr.strip()}")
    return json.loads(out.stdout)


def status_field(run, owner, number, name):
    """The id of the status field and its options, {name: id} in the order of the board."""
    fields = run("project", "field-list", str(number), "--owner", owner, "--limit", "100", "--format", "json")["fields"]
    for field in fields:
        if field["name"] == name and field.get("options"):
            return field["id"], {option["name"]: option["id"] for option in field["options"]}
    raise Stop(f"The board {number} of {owner} has no field {name} with a list of values")


def pick(options, wanted):
    """The exact name of a status, whatever the case it was typed in."""
    for name in options:
        if name.lower() == wanted.strip().lower():
            return name
    raise Stop(f"Unknown status: {wanted}. The board has: {', '.join(options)}")


def resolve(run, repo, target):
    """The address of an issue or a pull request given by its number or address; stops when it does not exist."""
    match = ADDRESS.match(target)
    if match:
        repo, number = match.groups()
    elif re.fullmatch(r"#?\d+", target):
        number = target.lstrip("#")
        if not repo:
            raise Stop(f"{target} is only a number: set repo in handbook.toml, pass --repo or give the whole address")
    else:
        raise Stop(f"Not a number or an address of an issue or a pull request: {target}")
    # Issues and pull requests share their numbers, and this answer has the right address for both.
    return run("api", f"repos/{repo}/issues/{number}")["html_url"]


def card(run, owner, number, url):
    """The id of the card on the board, which is added when it is missing."""
    try:
        return run("project", "item-add", str(number), "--owner", owner, "--url", url, "--format", "json")["id"]
    except Stop as problem:
        # The board's own Auto-add workflow may have added the card a moment ago, and then GitHub refuses the second one.
        items = run("project", "item-list", str(number), "--owner", owner, "--limit", "5000", "--format", "json")["items"]
        for item in items:
            if (item.get("content") or {}).get("url") == url:
                return item["id"]
        raise problem


def move(run, owner, number, field_name, wanted, repo, targets, dry_run):
    """Checks everything, then moves the cards; returns the lines of the report."""
    field, options = status_field(run, owner, number, field_name)
    status = pick(options, wanted)
    urls = list(dict.fromkeys(resolve(run, repo, target) for target in targets))
    if dry_run:
        return [f"{url} -> {status}" for url in urls] + ["Dry run: nothing was changed."]
    project = run("project", "view", str(number), "--owner", owner, "--format", "json")["id"]
    lines = []
    for url in urls:
        try:
            run("project", "item-edit", "--project-id", project, "--id", card(run, owner, number, url),
                "--field-id", field, "--single-select-option-id", options[status], "--format", "json")
        except Stop as problem:
            raise Stop("\n".join(lines + [f"{url} was not moved: {problem}"])) from None
        lines.append(f"{url} -> {status}")
    return lines


def self_test():
    """Checks the decisions on a made-up GitHub."""
    base = "https://github.com/example-org/shop"
    calls, failed = [], []

    def fake(*args):
        calls.append(args)
        if args[:2] == ("project", "field-list"):
            return {"fields": [{"name": "Title", "id": "T"},
                               {"name": "Status", "id": "F", "options": [{"name": "Ready", "id": "r"}, {"name": "In Review", "id": "v"}]}]}
        if args[:2] == ("project", "view"):
            return {"id": "P"}
        if args[0] == "api":
            number = args[1].rsplit("/", 1)[1]
            if number == "404":
                raise Stop("gh api failed: HTTP 404")
            repo = args[1][len("repos/"):].split("/issues/")[0]
            return {"html_url": f"https://github.com/{repo}/{'pull' if number == '14' else 'issues'}/{number}"}
        if args[:2] == ("project", "item-add"):
            url = args[args.index("--url") + 1]
            if url.endswith(("/7", "/8")):
                raise Stop("Content already exists in this project")
            return {"id": f"card-{url.rsplit('/', 1)[1]}"}
        if args[:2] == ("project", "item-list"):
            return {"items": [{"id": "draft", "content": {"title": "no address"}}, {"id": "other", "content": {"url": "https://github.com/example-org/api/issues/7"}},
                              {"id": "found", "content": {"url": f"{base}/issues/7"}}]}
        return {}

    def run(status, *targets, repo="example-org/shop", dry_run=False):
        calls.clear()
        try:
            return "\n".join(move(fake, "example-org", 2, "Status", status, repo, targets, dry_run))
        except Stop as stop:
            return f"STOP {stop}"

    def edits():
        return [(c[c.index("--id") + 1], c[c.index("--single-select-option-id") + 1]) for c in calls if c[:2] == ("project", "item-edit")]

    def expect(name, condition):
        if not condition:
            failed.append(name)

    expect("numbers are moved, in any case of the status", "issues/5 -> In Review" in run("in review", "5", "#6") and edits() == [("card-5", "v"), ("card-6", "v")])
    expect("a number of a pull request works", f"{base}/pull/14 -> Ready" in run("Ready", "14"))
    expect("the same card is moved once", run("Ready", "14", f"{base}/pull/14") and edits() == [("card-14", "r")])
    expect("an address of another repository works", "example-org/api/issues/3" in run("Ready", "https://github.com/example-org/api/issues/3#comment"))
    expect("a card that was just added is found by its address", run("Ready", "7") and edits() == [("found", "r")])
    expect("the reason stays visible when a card is not found", "already exists" in run("Ready", "5", "8") and edits() == [("card-5", "r")])
    expect("an unknown status changes nothing", "The board has: Ready, In Review" in run("Shipped", "5") and not edits())
    expect("one missing issue changes nothing", "404" in run("Ready", "5", "404") and not edits() and not any(c[1] == "item-add" for c in calls))
    expect("a wrong address is refused", all("Not a number" in run("Ready", bad) for bad in ("abc", "https://example.com/issues/5", "-1")))
    expect("a number needs a repository", "only a number" in run("Ready", "5", repo=None))
    expect("a dry run changes nothing", "Dry run" in run("Ready", "5", dry_run=True) and not any(c[1] in ("item-add", "item-edit") for c in calls))
    for name in failed:
        print(f"FAIL {name}")
    if not failed:
        print("set_status self-test: statuses, numbers, addresses, repeated cards and refusals work")
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser(description="Move issues and pull requests to another status of a GitHub board.")
    parser.add_argument("status", nargs="?", help='a status of the board, for example "In Review"')
    parser.add_argument("targets", nargs="*", metavar="number-or-address", help="issues or pull requests")
    parser.add_argument("--repo", help="owner/name that the numbers belong to; from handbook.toml by default")
    parser.add_argument("--project", type=int, help="board number from its address; from handbook.toml by default")
    parser.add_argument("--owner", help="board owner; from handbook.toml or the owner of the repository by default")
    parser.add_argument("--field", default="Status", help="the field with the statuses (default: Status)")
    parser.add_argument("--list", action="store_true", help="print the statuses of the board")
    parser.add_argument("--dry-run", action="store_true", help="check everything and change nothing")
    parser.add_argument("--self-test", action="store_true", help="run the built-in checks and exit")
    args = parser.parse_args()
    if args.self_test:
        return self_test()

    settings = handbook_config.project(args.repo)
    repo = args.repo or settings.get("repo")
    owner = args.owner or settings.get("board_owner") or (repo or "").split("/")[0]
    # The board of the project belongs to its own owner, so with another --owner the number must be given.
    number = args.project or (None if args.owner else settings.get("board"))
    if not owner or not number:
        parser.error("give --owner and --project, or set repo and board in handbook.toml")
    if args.list:
        print("\n".join(status_field(gh, owner, number, args.field)[1]))
        return 0
    if not args.status or not args.targets:
        parser.error('give a status and at least one issue or pull request, for example: "In Review" 64')
    print("\n".join(move(gh, owner, number, args.field, args.status, repo, args.targets, args.dry_run)))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as stop:
        sys.exit(str(stop))
