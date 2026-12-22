#!/usr/bin/env python3
"""Create GitHub issues from one Markdown file — one bug or ten — and put them on a Projects (v2) board.

The file holds one or more issues.
Each issue starts with a front matter block between two `---` lines, and its text follows the block:

    ---
    title: Checkout crashes after tapping "Place order"
    severity: Blocker
    reproducibility: Always
    area: Checkout
    ---

    ### Steps to reproduce
    1. …

    ### Expected
    …

    ### Actual
    …

A block without `title` at the very top of the file sets shared values for every issue below it,
so the build, the device and the labels of a test run are written once.

With `form: bug` the issue follows the repository's issue form (`.github/ISSUE_TEMPLATE/bug.yml`):
every field of the form can be set in the front matter (one line) or as a `### <field label>` section (any length).
The script checks required fields and dropdown values against the form and renders the body exactly as
GitHub renders a submitted form, so a bug filed from a file looks the same as a bug filed in the browser.
Without `form` the text is published as it is, which suits features and tasks.

Before it creates anything the script checks the whole file: front matter keys, required form fields,
dropdown values, labels in the repository, options of the board fields, parent issues and duplicate titles.
If any issue has a problem, nothing is created and every problem is listed with its line number.
An issue whose title already exists in the repository is skipped, so a run that stopped half-way can simply be repeated.

GitHub has no API for uploading attachments, so images are links:
a public `https://` image link is published as it is, and a local path such as `screens/crash.png` is replaced
with a note, and the run ends with a list of issues to attach those files to in the browser.

Needs `gh` signed in; `--project` also needs the `project` scope:  gh auth refresh -s project

With handbook.toml in the project, `--repo` and `--project` come from there and can be left out.

Usage:
  ./create_issues.py --file bugs.md --repo <org>/<repo> --project <number> --dry-run
  ./create_issues.py --file bugs.md --repo <org>/<repo> --project <number> --dry-run --show-body --only 2
  ./create_issues.py --file bugs.md --repo <org>/<repo> --project <number> --report created.md
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

# handbook_config.py lies one folder above, both in the handbook and in a project the scripts are installed into.
sys.path.append(str(Path(__file__).resolve().parent.parent))
sys.dont_write_bytecode = True  # no __pycache__ in the project
import handbook_config  # noqa: E402

# Front matter keys that are not form fields.
ISSUE_KEYS = {"title", "labels", "assignees", "form", "parent"}
LIST_KEYS = {"labels", "assignees"}
# Front matter key → board field name.
BOARD_KEYS = {"status": "Status", "work type": "Work type", "area": "Area"}
BLOCKED_BY_KEY, BLOCKED_BY_FIELD = "blocked by", "Blocked by"
GENERIC_KEYS = ISSUE_KEYS | set(BOARD_KEYS) | {BLOCKED_BY_KEY}

NO_RESPONSE = "_No response_"  # what GitHub writes for an empty optional field of a submitted form
KEY_LINE = re.compile(r"^([A-Za-z][A-Za-z0-9 _-]*):\s*(.*)$")
SECTION = re.compile(r"^###\s+(.+?)\s*$")
COMMENT = re.compile(r"<!--.*?-->", re.S)
IMAGE = re.compile(r"!\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)|<img\b[^>]*\bsrc=[\"']([^\"']+)[\"'][^>]*>", re.I)
# Links that open a web page rather than the image itself, so they show as a broken image in an issue.
SHARE_PAGES = ("drive.google.com/file/", "photos.app.goo.gl", "dropbox.com/s/", "1drv.ms", "icloud.com/photos")
SLEEP_SECONDS = 1.0


class Problems(Exception):
    pass


# ---------------------------------------------------------------------------
# GitHub CLI


def gh(*args, parse=True, stdin=None):
    result = subprocess.run(["gh", *args], capture_output=True, text=True, input=stdin)
    if result.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])} … failed: {result.stderr.strip()}")
    return json.loads(result.stdout) if parse else result.stdout.strip()


# ---------------------------------------------------------------------------
# Issue forms (.github/ISSUE_TEMPLATE/*.yml)


def unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def load_form(path):
    """Read the subset of GitHub's issue form syntax the script needs: labels and fields with their options.

    The standard library has no YAML parser, and issue forms use a small, regular part of YAML,
    so this reads them line by line and skips block scalars (`placeholder: |`) whose text could look like keys.
    """
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    labels, fields, field = [], [], None
    block_indent = options_indent = None
    for line in lines:
        stripped = line.strip()
        indent = len(line) - len(line.lstrip())
        if block_indent is not None:
            if stripped and indent <= block_indent:
                block_indent = None
            else:
                continue
        if not stripped or stripped.startswith("#"):
            continue
        if options_indent is not None:
            if indent > options_indent and stripped.startswith("- "):
                field["options"].append(unquote(stripped[2:]))
                continue
            options_indent = None
        if indent == 0 and stripped.startswith("labels:"):
            labels = [unquote(item) for item in stripped[len("labels:"):].strip(" []").split(",") if item.strip()]
            continue
        item = re.match(r"^-\s+type:\s*(\S+)", stripped)
        if item:
            field = {"type": item.group(1), "id": None, "label": None, "required": False, "options": [], "render": None}
            fields.append(field)
            continue
        if field is None:
            continue
        key, _, value = stripped.partition(":")
        value = value.strip()
        if value in ("|", ">", "|-", ">-"):
            block_indent = indent
        elif key == "id":
            field["id"] = unquote(value)
        elif key == "label":
            field["label"] = unquote(value)
        elif key == "required":
            field["required"] = value == "true"
        elif key == "render":
            field["render"] = unquote(value)
        elif key == "options":
            options_indent = indent
    return {"labels": labels, "fields": [f for f in fields if f["type"] != "markdown" and f["id"]]}


def find_form(forms_dir, name):
    for extension in (".yml", ".yaml"):
        path = os.path.join(forms_dir, name + extension)
        if os.path.exists(path):
            return path
    return None


def default_forms_dir():
    in_repo = os.path.join(os.getcwd(), ".github", "ISSUE_TEMPLATE")
    if os.path.isdir(in_repo):
        return in_repo
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "templates", "ISSUE_TEMPLATE")


# ---------------------------------------------------------------------------
# The Markdown file


def front_matter_end(lines, start):
    """If lines[start] opens a front matter block, return the index of its closing `---`, else None."""
    if lines[start].strip() != "---":
        return None
    has_key = False
    for index in range(start + 1, len(lines)):
        stripped = lines[index].strip()
        if stripped == "---":
            return index if has_key else None
        if not stripped or stripped.startswith("#"):
            continue
        if not KEY_LINE.match(stripped):
            return None
        has_key = True
    return None


def split_file(path):
    """Return the shared defaults and a list of raw issues: front matter with line numbers, and body lines."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()

    blocks, index = [], 0
    while index < len(lines):
        end = front_matter_end(lines, index)
        if end is None:
            # Text before the first block is a note for people (what the file is, how to run it) and is not published.
            if blocks:
                blocks[-1]["body"].append((index + 1, lines[index]))
            index += 1
            continue
        meta = {}
        for number in range(index + 1, end):
            stripped = lines[number].strip()
            if stripped and not stripped.startswith("#"):
                key, value = KEY_LINE.match(stripped).groups()
                meta[key.strip().lower()] = (value.strip(), number + 1)
        blocks.append({"meta": meta, "line": index + 1, "body": []})
        index = end + 1

    # The first block is the shared defaults only when it has neither a title nor any text of its own;
    # a first block with text and no title is an issue that takes its title from a `# Heading`.
    defaults = {}
    if blocks and "title" not in blocks[0]["meta"]:
        own_text = COMMENT.sub("", "\n".join(line for _, line in blocks[0]["body"])).strip()
        if not own_text:
            defaults = blocks.pop(0)["meta"]
    return defaults, blocks


def merged(defaults, own):
    """Own values win; labels and assignees add up."""
    result = dict(defaults)
    for key, (value, line) in own.items():
        if key in LIST_KEYS and key in defaults:
            result[key] = (defaults[key][0] + ", " + value, line)
        else:
            result[key] = (value, line)
    return result


def split_list(value):
    seen, items = set(), []
    for item in (part.strip() for part in value.split(",")):
        if item and item not in seen:
            seen.add(item)
            items.append(item)
    return items


def option_for(field, value):
    """Accept the whole option or its short name before " — ", in any letter case."""
    wanted = value.strip().lower()
    for option in field["options"]:
        if option.lower() == wanted or option.split(" — ")[0].strip().lower() == wanted:
            return option
    return None


def local_images(text):
    """Replace links to local files with a note; return the new text and the files to attach by hand."""
    files = []

    def replace(match):
        target = match.group(2) or match.group(3)
        if re.match(r"^https?://", target):
            return match.group(0)
        files.append(target)
        return f"📎 *Attach by hand: `{os.path.basename(target)}`*"

    return IMAGE.sub(replace, text), files


def share_page_links(text):
    return [m.group(2) or m.group(3) for m in IMAGE.finditer(text)
            if any(page in (m.group(2) or m.group(3)) for page in SHARE_PAGES)]


def build_issue(raw, defaults, forms_dir, path):
    """Turn one raw block into an issue, or raise Problems with every problem found."""
    problems, warnings = [], []
    meta = merged(defaults, raw["meta"])
    where = lambda line: f"{path}:{line}"

    title = meta.get("title", ("", raw["line"]))[0]
    if not title:
        problems.append(f"{where(raw['line'])}: the block has no `title`")

    form_name = meta.get("form", ("", 0))[0]
    form = None
    if form_name:
        form_path = find_form(forms_dir, form_name)
        if not form_path:
            problems.append(f"{where(meta['form'][1])}: no form `{form_name}.yml` in {forms_dir}")
        else:
            form = load_form(form_path)

    by_name = {}
    if form:
        for field in form["fields"]:
            by_name[field["id"].lower()] = field
            by_name[field["label"].lower()] = field

    values = {}  # form field id → (text, line)
    for key, (value, line) in meta.items():
        if key in GENERIC_KEYS:
            continue
        field = by_name.get(key) or by_name.get(key.replace(" ", "_"))
        if field:
            values[field["id"]] = (value, line)
        elif form:
            problems.append(f"{where(line)}: `{key}` is not a field of the `{form_name}` form; "
                            f"fields: {', '.join(f['id'] for f in form['fields'])}")
        else:
            problems.append(f"{where(line)}: unknown key `{key}`; without `form` the keys are: "
                            f"{', '.join(sorted(GENERIC_KEYS))}")

    body_lines = [(n, l) for n, l in raw["body"]]
    text = COMMENT.sub("", "\n".join(l for _, l in body_lines)).strip()

    if form:
        current, chunk, chunk_line = None, [], 0
        sections = []
        for number, line in body_lines:
            heading = SECTION.match(line)
            if heading:
                if current is not None:
                    sections.append((current, chunk, chunk_line))
                current, chunk, chunk_line = heading.group(1), [], number
            elif current is None:
                if COMMENT.sub("", line).strip():
                    problems.append(f"{where(number)}: text outside a `### <field>` section; "
                                    f"with a form every text belongs to a field")
            else:
                chunk.append(line)
        if current is not None:
            sections.append((current, chunk, chunk_line))

        for name, chunk, line in sections:
            field = by_name.get(name.lower())
            if not field:
                problems.append(f"{where(line)}: `### {name}` is not a field of the `{form_name}` form; "
                                f"fields: {', '.join(f['label'] for f in form['fields'])}")
                continue
            if field["id"] in values:
                problems.append(f"{where(line)}: `{field['label']}` is set twice "
                                f"(front matter line {values[field['id']][1]} and this section)")
            values[field["id"]] = (COMMENT.sub("", "\n".join(chunk)).strip(), line)

        rendered = []
        for field in form["fields"]:
            value, line = values.get(field["id"], ("", raw["line"]))
            if field["type"] == "dropdown" and value:
                option = option_for(field, value)
                if not option:
                    short = [o.split(" — ")[0] for o in field["options"]]
                    problems.append(f"{where(line)}: `{field['label']}` cannot be `{value}`; "
                                    f"choose one of: {', '.join(short)}")
                value = option or value
            if field["required"] and not value:
                problems.append(f"{where(raw['line'])}: required field `{field['label']}` is empty "
                                f"(add `{field['id']}:` to the front matter or a `### {field['label']}` section)")
            if value and field["render"] and not value.startswith("```"):
                value = f"```{field['render']}\n{value}\n```"
            rendered.append(f"### {field['label']}\n\n{value or NO_RESPONSE}")
        body = "\n\n".join(rendered)
    else:
        body = text
        if not title:
            heading = re.match(r"^# (.+)\n?", body)
            if heading:
                title = heading.group(1).strip()
                body = body[heading.end():].strip()
                problems[:] = [p for p in problems if "has no `title`" not in p]
        if not body:
            problems.append(f"{where(raw['line'])}: the issue has no text")

    body, attach = local_images(body)
    for link in share_page_links(body):
        warnings.append(f"`{title}`: {link} looks like a share page, not an image file; "
                        f"it will show as a broken image — use a direct image link or attach the file by hand")

    labels = split_list(meta.get("labels", ("", 0))[0])
    if form:
        labels = split_list(", ".join(form["labels"] + labels))

    parent = meta.get("parent", ("", 0))
    parent_number = None
    if parent[0]:
        digits = parent[0].lstrip("#")
        if not digits.isdigit():
            problems.append(f"{where(parent[1])}: `parent` must be an issue number such as #42")
        else:
            parent_number = int(digits)

    if problems:
        raise Problems(problems)

    return {
        "title": title,
        "line": raw["line"],
        "body": body + "\n",
        "labels": labels,
        "assignees": split_list(meta.get("assignees", ("", 0))[0]),
        "fields": {BOARD_KEYS[key]: meta[key][0] for key in BOARD_KEYS if meta.get(key, ("", 0))[0]},
        "blocked_by": meta.get(BLOCKED_BY_KEY, ("", 0))[0],
        "parent": parent_number,
        "attach": attach,
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# Checks against GitHub


def board(owner, number):
    project = gh("project", "view", str(number), "--owner", owner, "--format", "json")
    fields = {}
    for field in gh("project", "field-list", str(number), "--owner", owner, "--format", "json")["fields"]:
        fields[field["name"]] = {
            "id": field["id"],
            "options": {option["name"]: option["id"] for option in field.get("options", [])},
        }
    return project["id"], fields


def check_remote(issues, args, owner):
    problems = []

    labels = {label["name"] for label in gh("label", "list", "--repo", args.repo, "--limit", "1000", "--json", "name")}
    missing = {}
    for issue in issues:
        for label in issue["labels"]:
            if label not in labels:
                missing.setdefault(label, []).append(str(issue["position"]))
    for label, positions in missing.items():
        problems.append(f"label `{label}` does not exist in {args.repo} (issues {', '.join(positions)}); "
                        f"create it or fix the file")

    for login in sorted({login for issue in issues for login in issue["assignees"]}):
        try:
            gh("api", f"repos/{args.repo}/assignees/{login}", parse=False)
        except RuntimeError:
            problems.append(f"`{login}` cannot be assigned in {args.repo}: wrong login, or not a collaborator")

    existing = {}
    for found in gh("issue", "list", "--repo", args.repo, "--state", "all", "--limit", "5000",
                    "--json", "number,title,url"):
        existing.setdefault(found["title"].strip(), found)
    seen = {}
    for issue in issues:
        if issue["title"] in seen:
            problems.append(f"`{issue['title']}` appears twice in the file (lines {seen[issue['title']]} and {issue['line']})")
        seen[issue["title"]] = issue["line"]
        issue["exists"] = existing.get(issue["title"])

    project_id, fields = None, {}
    if any(issue["fields"] or issue["blocked_by"] for issue in issues) and not args.project:
        problems.append("the file sets board fields (status, work type, area, blocked by), so pass --project <number>")
    elif args.project:
        project_id, fields = board(owner, args.project)
        for issue in issues:
            for name, value in issue["fields"].items():
                field = fields.get(name)
                if not field:
                    problems.append(f"`{issue['title']}`: the board has no field `{name}`")
                elif value not in field["options"]:
                    problems.append(f"`{issue['title']}`: `{name}` has no option `{value}`; "
                                    f"options: {', '.join(field['options'])}")
            if issue["blocked_by"] and BLOCKED_BY_FIELD not in fields:
                problems.append(f"`{issue['title']}`: the board has no field `{BLOCKED_BY_FIELD}`")

    parents = {}
    for number in sorted({issue["parent"] for issue in issues if issue["parent"]}):
        try:
            parents[number] = gh("api", f"repos/{args.repo}/issues/{number}")["id"]
        except RuntimeError:
            problems.append(f"parent issue #{number} does not exist in {args.repo}")

    return problems, project_id, fields


# ---------------------------------------------------------------------------
# Creating


def create(issue, args, owner, project_id, fields):
    command = ["issue", "create", "--repo", args.repo, "--title", issue["title"], "--body-file", "-"]
    for label in issue["labels"]:
        command += ["--label", label]
    for assignee in issue["assignees"]:
        command += ["--assignee", assignee]
    url = gh(*command, parse=False, stdin=issue["body"]).splitlines()[-1]
    number = int(url.rstrip("/").rsplit("/", 1)[-1])

    if issue["parent"]:
        child_id = gh("api", f"repos/{args.repo}/issues/{number}")["id"]
        gh("api", "-X", "POST", f"repos/{args.repo}/issues/{issue['parent']}/sub_issues",
           "-F", f"sub_issue_id={child_id}", parse=False)

    if args.project:
        # Adding is harmless when the board's Auto-add workflow has already picked the issue up.
        item = gh("project", "item-add", str(args.project), "--owner", owner, "--url", url, "--format", "json")["id"]
        for name, value in issue["fields"].items():
            gh("project", "item-edit", "--project-id", project_id, "--id", item,
               "--field-id", fields[name]["id"], "--single-select-option-id", fields[name]["options"][value], parse=False)
        if issue["blocked_by"]:
            gh("project", "item-edit", "--project-id", project_id, "--id", item,
               "--field-id", fields[BLOCKED_BY_FIELD]["id"], "--text", issue["blocked_by"], parse=False)
    return number, url


def summary(rows, repo):
    lines = ["| # | Issue | Result |", "|---|---|---|"]
    for index, issue, result in rows:
        lines.append(f"| {index} | {issue['title']} | {result} |")
    # Skipped issues were reported when they were created, so only this run's issues need attachments.
    attach = [(issue, result) for _, issue, result in rows if issue["attach"] and not issue["exists"]]
    if attach:
        lines += ["", "Attach these files by hand (drag them into a comment or into the issue text in the browser):", ""]
        for issue, result in attach:
            lines.append(f"- {result}: {', '.join(f'`{name}`' for name in issue['attach'])}")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Create GitHub issues from one Markdown file and put them on a board.")
    ap.add_argument("--file", required=True, help="Markdown file with one or more issues")
    ap.add_argument("--repo", help="owner/name of the repository; from handbook.toml by default")
    ap.add_argument("--project", type=int, help="board number from github.com/orgs/<owner>/projects/<number>; from handbook.toml by default")
    ap.add_argument("--owner", help="board owner; defaults to the repository owner")
    ap.add_argument("--forms-dir", help="folder with issue forms; defaults to .github/ISSUE_TEMPLATE of the current "
                                        "folder, else the handbook's docs/templates/ISSUE_TEMPLATE")
    ap.add_argument("--only", help="comma-separated positions of issues in the file, e.g. 1,3")
    ap.add_argument("--dry-run", action="store_true", help="check everything and print the plan, create nothing")
    ap.add_argument("--show-body", action="store_true", help="with --dry-run, print each body as it will be published")
    ap.add_argument("--report", help="also write the result table to this Markdown file")
    args = ap.parse_args()

    settings = handbook_config.project(args.repo)
    args.repo = args.repo or settings.get("repo")
    if not args.repo:
        ap.error("--repo is required when there is no handbook.toml with a repo")
    args.project = args.project or settings.get("board")
    owner = args.owner or settings.get("board_owner") or args.repo.split("/")[0]
    forms_dir = os.path.abspath(args.forms_dir or default_forms_dir())

    if not os.path.exists(args.file):
        sys.exit(f"Cannot find {args.file}")
    defaults, raws = split_file(args.file)
    if not raws:
        sys.exit(f"{args.file}: no issues found; every issue starts with a `---` block that has a `title:` line")

    positions = list(range(1, len(raws) + 1))
    if args.only:
        positions = [int(p) for p in args.only.split(",") if p.strip()]
        wrong = [p for p in positions if not 1 <= p <= len(raws)]
        if wrong:
            sys.exit(f"--only: the file has {len(raws)} issues, there is no {', '.join(map(str, wrong))}")

    issues, problems = [], []
    for position in positions:
        try:
            issue = build_issue(raws[position - 1], defaults, forms_dir, args.file)
            issue["position"] = position
            issues.append(issue)
        except Problems as found:
            problems += found.args[0]
    if problems:
        sys.exit("Nothing was created. Fix these in the file:\n  - " + "\n  - ".join(problems))

    try:
        remote_problems, project_id, fields = check_remote(issues, args, owner)
    except RuntimeError as error:
        sys.exit(f"Nothing was created: {error}")
    if remote_problems:
        sys.exit("Nothing was created. Fix these first:\n  - " + "\n  - ".join(remote_problems))

    print(f"{len(issues)} issue(s) from {args.file} → {args.repo}" + (f", board {owner} #{args.project}" if args.project else ""))
    for issue in issues:
        state = f"skip, exists as #{issue['exists']['number']}" if issue["exists"] else "create"
        print(f"\n{issue['position']}. {issue['title']}  [{state}]")
        print(f"   labels: {', '.join(issue['labels']) or '—'}")
        if issue["assignees"]:
            print(f"   assignees: {', '.join(issue['assignees'])}")
        for name, value in issue["fields"].items():
            print(f"   {name}: {value}")
        if issue["blocked_by"]:
            print(f"   {BLOCKED_BY_FIELD}: {issue['blocked_by']}")
        if issue["parent"]:
            print(f"   sub-issue of #{issue['parent']}")
        if issue["attach"]:
            print(f"   attach by hand: {', '.join(issue['attach'])}")
        for warning in issue["warnings"]:
            print(f"   warning: {warning}")
        if args.dry_run and args.show_body:
            print("\n" + "\n".join("   │ " + line for line in issue["body"].rstrip().splitlines()))

    to_create = [issue for issue in issues if not issue["exists"]]
    if args.dry_run:
        print(f"\nDry run: {len(to_create)} to create, {len(issues) - len(to_create)} to skip, nothing created.")
        return

    rows = []
    for count, issue in enumerate(issues):
        if issue["exists"]:
            rows.append((issue["position"], issue, f"skipped, exists as #{issue['exists']['number']}"))
            continue
        try:
            number, url = create(issue, args, owner, project_id, fields)
        except RuntimeError as error:
            rows.append((issue["position"], issue, f"**failed**: {error}"))
            print("\n" + summary(rows, args.repo))
            sys.exit("Stopped. Fix the problem and run the same command again: created issues will be skipped.")
        rows.append((issue["position"], issue, f"[#{number}]({url})"))
        print(f"Created #{number}: {issue['title']}")
        if count < len(issues) - 1:
            time.sleep(SLEEP_SECONDS)  # stays clear of GitHub's secondary rate limit for creating content

    table = summary(rows, args.repo)
    print("\n" + table)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(table)
        print(f"Report written to {args.report}")


if __name__ == "__main__":
    main()
