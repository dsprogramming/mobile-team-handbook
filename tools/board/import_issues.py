#!/usr/bin/env python3
"""Create GitHub issues from a Markdown backlog such as a code review.

Parses headings of the form:  ### <emoji> <ID>. <Title>
and creates one issue per item, titled "[ID] Title".

Issues land on the board on their own: the board's `Auto-add to project` workflow
watches `is:issue is:open` in the repository, so the script never needs Projects access.

The token is read from the system credential store via `git credential fill`,
so nothing has to be pasted or stored anywhere.

Severity emoji map onto the organization-wide `Priority` field vocabulary (Urgent / High / Medium / Low),
which is why the labels say `priority: urgent` and not `priority: critical`.

With handbook.toml in the project, `--repo` comes from there and can be left out.

Usage:
  ./import_issues.py --file example-backlog.md --repo <org>/<repo> --dry-run
  ./import_issues.py --file example-backlog.md --repo <org>/<repo> --dry-run --show-body --limit 1
  ./import_issues.py --file REVIEW.md --repo <org>/<repo> --labels-only
  ./import_issues.py --file REVIEW.md --repo <org>/<repo> --severity urgent,high
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

# handbook_config.py lies one folder above, both in the handbook and in a project the scripts are installed into.
sys.path.append(str(Path(__file__).resolve().parent.parent))
sys.dont_write_bytecode = True  # no __pycache__ in the project
import handbook_config  # noqa: E402

API = "https://api.github.com"

SEVERITY = {
    "\U0001F534": ("urgent", "b60205"),
    "\U0001F7E0": ("high", "d93f0b"),
    "\U0001F7E1": ("medium", "fbca04"),
    "\U0001F535": ("low", "0e8a16"),
}

# The letter of an item's ID is its area; edit this map to match your own prefixes.
AREA = {
    "S": ("security", "5319e7"),
    "B": ("bug", "d73a4a"),
    "A": ("architecture", "1d76db"),
    "Q": ("code-quality", "c5def5"),
    "T": ("build-release", "bfd4f2"),
    "P": ("product", "0052cc"),
    "G": ("repository", "e4e669"),
    "I": ("process", "006b75"),
}

# Known document names get a matching source label; anything else falls back to --source-label.
SOURCE = {
    "REVIEW.md": ("source: code-review", "ededed"),
    "IMPROVEMENTS.md": ("source: improvements", "ededed"),
}
SOURCE_COLOUR = "ededed"

HEADING = re.compile(r"^### ([\U0001F534\U0001F7E0\U0001F7E1\U0001F535]) ([A-Z])-(\d+)\.\s+(.*)$")
SECTION = re.compile(r"^## (.+)$")


def token():
    out = subprocess.run(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\n\n",
        capture_output=True, text=True, check=True,
    ).stdout
    for line in out.splitlines():
        if line.startswith("password="):
            return line.split("=", 1)[1]
    sys.exit("No GitHub token in the credential store. Run a `git fetch` first to populate it.")


def api(method, path, tok, body=None):
    req = urllib.request.Request(
        API + path,
        method=method,
        data=json.dumps(body).encode() if body else None,
        headers={
            "Authorization": f"Bearer {tok}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "backlog-import",
        },
    )
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read() or "{}")
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        raise SystemExit(f"{method} {path} -> HTTP {e.code}\n{detail}")


def parse(path):
    items, section, cur = [], "", None
    for line in open(path, encoding="utf-8"):
        m = HEADING.match(line.rstrip("\n"))
        if m:
            emoji, prefix, num, title = m.groups()
            if prefix not in AREA:
                sys.exit(f"Unknown prefix {prefix}- in “{line.strip()}”. Add it to AREA at the top of this file.")
            cur = {
                "id": f"{prefix}-{num}",
                "prefix": prefix,
                "severity": SEVERITY[emoji][0],
                "title": title.strip(),
                "section": section,
                "body": [],
            }
            items.append(cur)
            continue
        s = SECTION.match(line.rstrip("\n"))
        if s:
            section = s.group(1).strip()
            cur = None
            continue
        if cur is not None:
            cur["body"].append(line.rstrip("\n"))
    for it in items:
        body = "\n".join(it["body"]).strip()
        it["body"] = re.sub(r"\n*-{3,}\s*$", "", body).strip()
    return items


def labels_for(item, source_label):
    return [
        f"priority: {item['severity']}",
        f"area: {AREA[item['prefix']][0]}",
        source_label,
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    ap.add_argument("--repo", help="owner/name of the repository to create issues in; from handbook.toml by default")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--create-labels", action="store_true")
    ap.add_argument("--labels-only", action="store_true",
                    help="create the labels and stop, without touching issues")
    ap.add_argument("--severity", help="comma-separated subset, e.g. urgent,high")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--sleep", type=float, default=2.0)
    ap.add_argument("--show-body", action="store_true",
                    help="print the full issue body in a dry run")
    ap.add_argument("--source-label", default="source: code-review",
                    help="label marking where the items came from; "
                         "ignored for REVIEW.md and IMPROVEMENTS.md, which have their own")
    a = ap.parse_args()
    a.repo = a.repo or handbook_config.project().get("repo")
    if not a.repo:
        ap.error("--repo is required when there is no handbook.toml with a repo")

    fname = a.file.rsplit("/", 1)[-1]
    source_label, source_colour = SOURCE.get(fname, (a.source_label, SOURCE_COLOUR))

    if not os.path.exists(a.file):
        sys.exit(
            f"Cannot find {a.file} (looked in {os.getcwd()}).\n"
            "Run this from the folder that holds the backlog document, or pass a full path to --file."
        )

    items = parse(a.file)
    if a.severity:
        wanted = {s.strip() for s in a.severity.split(",")}
        items = [i for i in items if i["severity"] in wanted]
    # 0 is a legitimate limit, so test for None rather than truthiness.
    if a.limit is not None:
        items = items[: a.limit]
    if not items:
        sys.exit("Nothing to import.")

    tok = None if a.dry_run else token()

    if (a.create_labels or a.labels_only) and not a.dry_run:
        wanted = {}
        for name, colour in SEVERITY.values():
            wanted[f"priority: {name}"] = colour
        for name, colour in AREA.values():
            wanted[f"area: {name}"] = colour
        wanted[source_label] = source_colour
        existing = {l["name"] for l in api("GET", f"/repos/{a.repo}/labels?per_page=100", tok)}
        for name, colour in sorted(wanted.items()):
            if name in existing:
                print(f"  label exists: {name}")
                continue
            api("POST", f"/repos/{a.repo}/labels", tok, {"name": name, "color": colour})
            print(f"  label created: {name}")

    if a.labels_only:
        print("\nLabels only — no issues touched.")
        return

    existing_titles = set()
    if not a.dry_run:
        page = 1
        while True:
            batch = api("GET", f"/repos/{a.repo}/issues?state=all&per_page=100&page={page}", tok)
            if not batch:
                break
            existing_titles |= {i["title"] for i in batch}
            page += 1

    created = skipped = 0
    for it in items:
        title = f"[{it['id']}] {it['title']}"
        labels = labels_for(it, source_label)
        body = (
            f"{it['body']}\n\n---\n\n"
            f"*Imported from `{fname}`"
            + (f", section “{it['section']}”" if it["section"] else "")
            + f". Item `{it['id']}`.*"
        )

        if title in existing_titles:
            print(f"  skip (exists): {title}")
            skipped += 1
            continue

        if a.dry_run:
            print(f"\n{'=' * 78}\n{title}\n  labels: {', '.join(labels)}\n  body: {len(body)} chars")
            if a.show_body:
                print(f"{'-' * 78}\n{body}")
            created += 1
            continue

        issue = api("POST", f"/repos/{a.repo}/issues", tok,
                    {"title": title, "body": body, "labels": labels})
        print(f"  #{issue['number']}  {title}")
        created += 1
        time.sleep(a.sleep)

    verb = "would create" if a.dry_run else "created"
    print(f"\n{verb}: {created}, skipped: {skipped}")


if __name__ == "__main__":
    main()
