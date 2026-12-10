#!/usr/bin/env python3
"""Create a GitHub Projects (v2) board with the handbook's status and field layout.

What it does:
  1. creates the project (board layout) under an organization or a user
  2. rewrites the built-in Status field to six states, in order, with colours and descriptions
     (it reuses the first existing option's id, so the `Default` flag and the
      `Item added to project` workflow binding survive the rewrite)
  3. creates the custom fields: Work type, Area, Blocked by

The fifth status is where a change is tested, and its name depends on the team:
  iOS "In TestFlight", Android "Internal testing", web "In Staging", backend "Deployed to staging".

What it cannot do, because GitHub exposes no API for these, so finish them in the browser:
  * add the organization-wide `Priority` and `Effort` issue fields (Settings → Fields → + → tick them)
  * `Auto-add to project` workflow for the repository
  * `Pull request merged` → the fifth status, not `Done`
  * `Code changes requested` / `Item reopened` → `In Progress` (both ship disabled)
  * paste the board README into Project settings → README

Needs `gh` signed in with the `project` scope:  gh auth refresh -s project

Usage:
  ./create_board.py --owner <org> --title "Android" --test-status "Internal testing" --dry-run
  ./create_board.py --owner <org> --title "Android" --test-status "Internal testing" --repo <repo>
"""

import argparse
import json
import subprocess
import sys

# Colour runs grey → blue → yellow → orange → purple → green,
# so the board reads left to right without reading the labels.
STATUS_COLOURS = ["GRAY", "BLUE", "YELLOW", "ORANGE", "PURPLE", "GREEN"]


def statuses(test_status):
    return [
        ("Backlog",     "Captured, not scheduled"),
        ("Ready",       "Acceptance criteria and design are in place"),
        ("In Progress", "Someone is writing code"),
        ("In Review",   "PR is open, waiting for review"),
        (test_status,   "Merged and available where testers can check it"),
        ("Done",        "Verified on a build or on staging"),
    ]


# Generic mobile areas; replace them with your app's feature folders through --areas.
DEFAULT_AREAS = [
    "Auth", "Networking", "Catalog", "Profile", "Notifications",
    "Architecture", "Build & Release", "Design System",
]


def fields(areas):
    # `Type` is reserved by GitHub's built-in issue types, hence `Work type`.
    # `Priority` and `Effort` are deliberately absent: they are organization-wide issue fields, added in the browser.
    return [
        ("Work type", "SINGLE_SELECT", ["Bug", "Feature", "Chore", "Refactor", "Spike"]),
        ("Area", "SINGLE_SELECT", areas),
        ("Blocked by", "TEXT", None),
    ]


def gh(*args, parse=True, stdin=None):
    out = subprocess.run(["gh", *args], capture_output=True, text=True, input=stdin)
    if out.returncode != 0:
        sys.exit(f"gh {' '.join(args)} failed:\n{out.stderr.strip()}")
    return json.loads(out.stdout) if parse and out.stdout.strip() else out.stdout


def plan(a, status, extra_fields):
    print(f"Project       {a.title}  (owner: {a.owner})")
    print(f"Auto-add repo {a.repo or '— not given; set it in the browser'}  (manual step)")
    print("\nStatus")
    for (name, desc), colour in zip(status, STATUS_COLOURS):
        print(f"  {name:<18} {colour:<7} {desc}")
    print("\nFields")
    for name, kind, options in extra_fields:
        print(f"  {name:<12} {kind}" + (f": {', '.join(options)}" if options else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", required=True, help="organization or user login")
    ap.add_argument("--title", required=True)
    ap.add_argument("--test-status", default="In TestFlight",
                    help='name of the fifth status, e.g. "Internal testing" for Android')
    ap.add_argument("--areas", help="comma-separated Area options; defaults to a generic mobile list")
    ap.add_argument("--repo", help="repository the Auto-add workflow should watch; "
                                   "only printed in the follow-up list, since workflows have no API")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    status = statuses(a.test_status)
    areas = [x.strip() for x in a.areas.split(",")] if a.areas else DEFAULT_AREAS
    extra_fields = fields(areas)

    plan(a, status, extra_fields)
    if a.dry_run:
        print("\nDry run — nothing created.")
        return

    print("\nCreating project…")
    project = gh("project", "create", "--owner", a.owner, "--title", a.title, "--format", "json")
    number = project["number"]
    print(f"  #{number}  {project.get('url')}")

    existing_fields = gh("project", "field-list", str(number), "--owner", a.owner,
                         "--limit", "50", "--format", "json")["fields"]
    status_field = next((f for f in existing_fields if f["name"] == "Status"), None)
    if not status_field:
        sys.exit("No Status field on the new project — nothing to rewrite.")

    # Reuse the first existing option id for Backlog: that option carries the `Default` flag
    # and the `Item added to project` workflow points at it.
    existing = [o["id"] for o in status_field.get("options", [])]
    options = []
    for i, ((name, desc), colour) in enumerate(zip(status, STATUS_COLOURS)):
        opt = {"name": name, "color": colour, "description": desc}
        if i < len(existing):
            opt["id"] = existing[i]
        options.append(opt)

    print("Rewriting Status…")
    # The options are a list of objects, which `gh api -f` would send as one string,
    # so the whole request goes in as a JSON body instead.
    request = {
        "query": "mutation($field:ID!,$options:[ProjectV2SingleSelectFieldOptionInput!]){"
                 "updateProjectV2Field(input:{fieldId:$field,singleSelectOptions:$options})"
                 "{projectV2Field{... on ProjectV2SingleSelectField{options{name}}}}}",
        "variables": {"field": status_field["id"], "options": options},
    }
    gh("api", "graphql", "--input", "-", stdin=json.dumps(request), parse=False)
    print("  " + " → ".join(name for name, _ in status))

    for name, kind, opts in extra_fields:
        args = ["project", "field-create", str(number), "--owner", a.owner,
                "--name", name, "--data-type", kind]
        if opts:
            args += ["--single-select-options", ",".join(opts)]
        gh(*args, parse=False)
        print(f"  field: {name}")

    print(f"""
Done: {project.get('url')}

Still manual (no API for these):
  * Settings → Fields → + → add the organization fields `Priority` and `Effort`
  * Workflows → Auto-add to project → {a.repo or '<repo>'}, is:issue is:open
  * Workflows → Pull request merged → {a.test_status}  (ships as Done)
  * Workflows → Code changes requested / Item reopened → In Progress  (both ship disabled)
  * Settings → README → paste the board README
  * Settings → Short description""")


if __name__ == "__main__":
    main()
