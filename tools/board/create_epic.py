#!/usr/bin/env python3
"""File an epic with its sub-issues from one Markdown file and put it on the roadmap.

The first block of the file is the epic: a front matter block between two `---` lines, then the epic text.
Every next block is a sub-issue in a team's repository:

    ---
    title: Promo code in the cart
    repo: <org>/<epics-repo>
    type: Feature
    priority: High
    start: 2027-02-01
    target: 2027-02-28
    ---

    ## Request
    …

    ## Attached tasks

    <!-- attached-tasks -->

    ---
    title: "[iOS] Promo code in the cart"
    repo: <org>/<ios-repo>
    team: iOS
    ---

    Sub-issue text…

The script then:

1. creates the epic and every sub-issue that does not exist yet (the same title in the same repository counts as existing);
2. links every sub-issue to the epic;
3. replaces `<!-- attached-tasks -->` in the epic with the "Attached tasks" table:
   one row per sub-issue with its link, and one "link pending" row per team named in the optional `pending` key, for a team whose sub-issue comes later;
4. sets the organisation issue fields `Priority`, `Start date` and `Target date` of the epic, which the Roadmap view reads.

Everything is checked before anything is written: front matter keys, dates, the priority option, the organisation fields and duplicates.
A run that stopped half-way can simply be repeated: existing issues and links are reused, not created again.
The epic text is always taken from the file, so a repeated run also updates it.

Linking a sub-issue needs write access to the sub-issue's repository.
Without it GitHub refuses the link and silently drops the issue type, and the script reports both.

Needs `gh` signed in.

Usage:
  ./create_epic.py --file epic.md --offline           # check the file only, no GitHub calls
  ./create_epic.py --file epic.md --dry-run           # also read GitHub and print what would be done
  ./create_epic.py --file epic.md --lang uk           # the table in Ukrainian
"""

import argparse
import json
import re
import subprocess
import sys

MARKER = "<!-- attached-tasks -->"
EPIC_KEYS = {"title", "repo", "type", "priority", "start", "target", "pending"}
SUB_KEYS = {"title", "repo", "type", "team"}
KEY_LINE = re.compile(r"^([a-z_]+):\s*(.*)$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PREFIX = re.compile(r"^\[([^\]]+)\]\s*")

LABELS = {
    "en": {"team": "Team", "task": "Task", "state": "State", "attached": "✅ attached",
           "not_attached": "⚠️ created, not attached", "pending": "⏳ link pending"},
    "uk": {"team": "Команда", "task": "Задача", "state": "Стан", "attached": "✅ прикріплено",
           "not_attached": "⚠️ створено, не прикріплено", "pending": "⏳ посилання очікується"},
}


def gh(*args, parse=True, stdin=None):
    result = subprocess.run(["gh", *args], capture_output=True, text=True, input=stdin)
    if result.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])} … failed: {result.stderr.strip()}")
    return json.loads(result.stdout) if parse and result.stdout.strip() else result.stdout.strip()


def graphql(query, **variables):
    args = ["api", "graphql", "-f", f"query={query}"]
    for name, value in variables.items():
        args += ["-F", f"{name}={value}"]
    return gh(*args)["data"]


# ---------------------------------------------------------------------------
# File


def unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    return value


def front_matter_end(lines, start):
    """Index of the closing `---` if lines[start] opens a front matter block with a title, else None."""
    if lines[start].strip() != "---":
        return None
    keys = set()
    for index in range(start + 1, len(lines)):
        line = lines[index].strip()
        if line == "---":
            return index if "title" in keys else None
        match = KEY_LINE.match(line)
        if not match:
            return None
        keys.add(match.group(1))
    return None


def unquoted_colons(path):
    """Values with `: ` that are not in quotes: YAML rejects them, and GitHub then cannot show the file."""
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    problems = []
    for start in range(len(lines)):
        end = front_matter_end(lines, start)
        if end is None:
            continue
        for number in range(start + 1, end):
            value = KEY_LINE.match(lines[number].strip()).group(2).strip()
            if ": " in value and unquote(value) == value:
                problems.append(f'line {number + 1}: put the value in quotes, it contains ": " ({value})')
    return problems


def split_blocks(path):
    """Return [(meta, body, line)] for every front matter block of the file."""
    with open(path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    starts = []
    index = 0
    while index < len(lines):
        end = front_matter_end(lines, index)
        if end is not None:
            starts.append((index, end))
            index = end + 1
        else:
            index += 1
    blocks = []
    for number, (start, end) in enumerate(starts):
        meta = {}
        for line in lines[start + 1:end]:
            key, value = KEY_LINE.match(line.strip()).groups()
            meta[key] = unquote(value)
        stop = starts[number + 1][0] if number + 1 < len(starts) else len(lines)
        body = "\n".join(lines[end + 1:stop]).strip() + "\n"
        blocks.append((meta, body, start + 1))
    return blocks


def parse(path):
    blocks = split_blocks(path)
    problems = unquoted_colons(path)
    if not blocks:
        return None, [], [f"{path}: no front matter block with a title"]
    meta, body, line = blocks[0]
    for key in sorted(set(meta) - EPIC_KEYS):
        problems.append(f"line {line}: unknown key `{key}` in the epic")
    for key in ("title", "repo"):
        if not meta.get(key):
            problems.append(f"line {line}: the epic has no `{key}`")
    for key in ("start", "target"):
        if meta.get(key) and not DATE.match(meta[key]):
            problems.append(f"line {line}: `{key}` must be a date like 2027-01-31, not «{meta[key]}»")
    if meta.get("start") and meta.get("target") and meta["start"] > meta["target"]:
        problems.append(f"line {line}: `start` is after `target`")
    if MARKER not in body:
        body = body.rstrip() + f"\n\n## Attached tasks\n\n{MARKER}\n"
    epic = {
        "title": meta.get("title", ""), "repo": meta.get("repo", ""), "type": meta.get("type", "Feature"),
        "priority": meta.get("priority", ""), "start": meta.get("start", ""), "target": meta.get("target", ""),
        "pending": [item.strip() for item in meta.get("pending", "").split(",") if item.strip()],
        "body": body, "line": line,
    }
    subs = []
    for meta, body, line in blocks[1:]:
        for key in sorted(set(meta) - SUB_KEYS):
            problems.append(f"line {line}: unknown key `{key}` in a sub-issue")
        if not meta.get("repo"):
            problems.append(f"line {line}: the sub-issue has no `repo`")
        prefix = PREFIX.match(meta["title"])
        team = meta.get("team") or (prefix.group(1) if prefix else meta.get("repo", "").split("/")[-1])
        subs.append({"title": meta["title"], "repo": meta.get("repo", ""), "type": meta.get("type", "Feature"),
                     "team": team, "body": body, "line": line})
    titles = [(sub["repo"], sub["title"]) for sub in subs]
    for repo_title in {item for item in titles if titles.count(item) > 1}:
        problems.append(f"the sub-issue «{repo_title[1]}» appears twice in {repo_title[0]}")
    return epic, subs, problems


# ---------------------------------------------------------------------------
# GitHub


def find_issue(repo, title):
    """The issue with exactly this title in the repository, or None."""
    found = gh("issue", "list", "--repo", repo, "--state", "all", "--limit", "100",
               "--search", f"{title} in:title", "--json", "number,title,url")
    for issue in found:
        if issue["title"] == title:
            data = gh("api", f"repos/{repo}/issues/{issue['number']}")
            return {"number": data["number"], "id": data["id"], "node_id": data["node_id"],
                    "url": data["html_url"], "type": (data.get("type") or {}).get("name")}
    return None


def org_fields(org):
    query = """query($org: String!) { organization(login: $org) { issueFields(first: 50) { nodes {
      ... on IssueFieldSingleSelect { id name options { id name } }
      ... on IssueFieldDate { id name } } } } }"""
    nodes = graphql(query, org=org)["organization"]["issueFields"]["nodes"]
    return {node["name"]: node for node in nodes if node.get("name")}


def check_remote(epic, subs, args):
    problems = []
    fields = {}
    org = epic["repo"].split("/")[0]
    wanted = [(args.priority_field, epic["priority"]), (args.start_field, epic["start"]),
              (args.target_field, epic["target"])]
    if any(value for _, value in wanted):
        fields = org_fields(org)
        for name, value in wanted:
            if value and name not in fields:
                problems.append(f"the organisation {org} has no issue field «{name}»")
        priority = fields.get(args.priority_field)
        if epic["priority"] and priority:
            names = [option["name"] for option in priority.get("options", [])]
            if epic["priority"] not in names:
                problems.append(f"priority «{epic['priority']}» is not one of: {', '.join(names)}")
    epic["existing"] = find_issue(epic["repo"], epic["title"])
    for sub in subs:
        sub["existing"] = find_issue(sub["repo"], sub["title"])
    return fields, problems


def create_issue(repo, title, body, issue_type):
    payload = json.dumps({"title": title, "body": body, "type": issue_type})
    data = gh("api", f"repos/{repo}/issues", "--method", "POST", "--input", "-", stdin=payload)
    created = {"number": data["number"], "id": data["id"], "node_id": data["node_id"],
               "url": data["html_url"], "type": (data.get("type") or {}).get("name")}
    if issue_type and created["type"] != issue_type:
        print(f"  ! {repo}#{created['number']}: type «{issue_type}» was dropped; write access to {repo} is needed")
    return created


def children(repo, number):
    return {item["id"] for item in gh("api", f"repos/{repo}/issues/{number}/sub_issues", "--paginate")}


def attach(epic_repo, epic_number, sub):
    try:
        gh("api", f"repos/{epic_repo}/issues/{epic_number}/sub_issues", "--method", "POST",
           "-F", f"sub_issue_id={sub['id']}")
        return True
    except RuntimeError as error:
        print(f"  ! could not attach {sub['url']}: {error}")
        print(f"    linking needs write access to {sub['url'].split('/issues/')[0]}")
        return False


def set_field(node_id, field, value):
    entry = f'fieldId: "{field["id"]}", '
    if "options" in field:
        option = next(option["id"] for option in field["options"] if option["name"] == value)
        entry += f'singleSelectOptionId: "{option}"'
    else:
        entry += f'dateValue: "{value}"'
    graphql(f'mutation {{ setIssueFieldValue(input: {{issueId: "{node_id}", issueFields: [{{{entry}}}]}}) '
            '{ clientMutationId } }')


def table(subs, pending, labels):
    rows = [f"| {labels['team']} | {labels['task']} | {labels['state']} |", "|---|---|---|"]
    for sub in subs:
        link = f"[{sub['title']}]({sub['url']})" if sub.get("url") else sub["title"]
        state = labels["attached"] if sub.get("attached") else labels["not_attached"]
        rows.append(f"| {sub['team']} | {link} | {state} |")
    for team in pending:
        rows.append(f"| {team} | — | {labels['pending']} |")
    return "\n".join(rows)


# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--file", required=True, help="the epic file, see docs/templates/analysis/epic.md")
    parser.add_argument("--dry-run", action="store_true", help="read GitHub and print the plan, write nothing")
    parser.add_argument("--offline", action="store_true", help="check the file only, no GitHub calls")
    parser.add_argument("--lang", choices=sorted(LABELS), default="en", help="language of the table")
    parser.add_argument("--priority-field", default="Priority")
    parser.add_argument("--start-field", default="Start date")
    parser.add_argument("--target-field", default="Target date")
    args = parser.parse_args()
    labels = LABELS[args.lang]

    epic, subs, problems = parse(args.file)
    if not problems and not args.offline:
        fields, remote_problems = check_remote(epic, subs, args)
        problems += remote_problems
    if problems:
        print("Nothing was created:")
        for problem in problems:
            print(f"  - {problem}")
        return 1

    print(f"Epic «{epic['title']}» in {epic['repo']}")
    for sub in subs:
        print(f"  sub-issue «{sub['title']}» in {sub['repo']} → {sub['team']}")
    for team in epic["pending"]:
        print(f"  pending: {team}")
    if args.offline:
        print("The file is valid; run without --offline to check GitHub.")
        return 0

    def state(item):
        return f"exists: {item['existing']['url']}" if item["existing"] else "will be created"

    if args.dry_run:
        print(f"\nEpic: {state(epic)}")
        if epic["existing"]:
            print("  its text will be replaced with the text from the file")
        for sub in subs:
            print(f"  {sub['title']}: {state(sub)}")
        for name, value in ((args.priority_field, epic["priority"]), (args.start_field, epic["start"]),
                            (args.target_field, epic["target"])):
            if value:
                print(f"  set {name} = {value}")
        print("\nDry run: nothing was written.")
        return 0

    issue = epic["existing"] or create_issue(epic["repo"], epic["title"], epic["body"], epic["type"])
    print(f"\nEpic: {issue['url']}")
    linked = children(epic["repo"], issue["number"])
    for sub in subs:
        sub.update(sub["existing"] or create_issue(sub["repo"], sub["title"], sub["body"], sub["type"]))
        sub["attached"] = sub["id"] in linked or attach(epic["repo"], issue["number"], sub)
        print(f"  {sub['url']}: {'attached' if sub['attached'] else 'NOT attached'}")

    body = epic["body"].replace(MARKER, table(subs, epic["pending"], labels))
    current = gh("api", f"repos/{epic['repo']}/issues/{issue['number']}")["body"] or ""
    if current.strip() != body.strip():
        gh("api", f"repos/{epic['repo']}/issues/{issue['number']}", "--method", "PATCH",
           "--input", "-", stdin=json.dumps({"body": body}))
        print("  epic text and the Attached tasks table updated")

    for name, value in ((args.priority_field, epic["priority"]), (args.start_field, epic["start"]),
                        (args.target_field, epic["target"])):
        if value:
            set_field(issue["node_id"], fields[name], value)
            print(f"  {name} = {value}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
