#!/usr/bin/env python3
"""Create a GitHub Projects (v2) board with the handbook's status and field layout.

What it does:
  1. creates the project under an organization or a user
  2. rewrites the built-in Status field to six states, in order, with colours and descriptions
     (it reuses the first existing option's id, so the `Default` flag and the
      `Item added to project` workflow binding survive the rewrite)
  3. creates the custom fields: Work type, Area, Blocked by, and Figma for a design board
  4. connects the organization issue fields Priority, Effort, Start date and Target date
  5. adds a Board view whose cards show Priority, Effort and Area
     (a new project starts with a Table view only)

Steps 4 and 5 use newer GraphQL mutations; if GitHub refuses one, the script says so
and moves it to the list of manual steps instead of stopping.

The fifth status is where a change is checked, and its name depends on the team:
  iOS "In TestFlight", Android "Internal testing", web "In Staging", backend "Deployed to staging",
  design "Design review" (with --kind design, which also rewrites the status descriptions).

What it cannot do, because GitHub exposes no API to switch workflows on, so finish them in the browser:
  * `Auto-add to project` workflow for the repository
  * `Pull request merged` → the fifth status, not `Done` (a code board only)
  * `Code changes requested` / `Item reopened` → `In Progress` (both ship disabled)
  * paste the board README into Project settings → README

Needs `gh` signed in with the `project` scope:  gh auth refresh -s project

Usage:
  ./create_board.py --owner <org> --title "Android" --test-status "Internal testing" --dry-run
  ./create_board.py --owner <org> --title "Android" --test-status "Internal testing" --repo <repo>
  ./create_board.py --owner <org> --title "Design" --kind design --repo <repo> --dry-run
"""

import argparse
import json
import subprocess
import sys

# Colour runs grey → blue → yellow → orange → purple → green,
# so the board reads left to right without reading the labels.
STATUS_COLOURS = ["GRAY", "BLUE", "YELLOW", "ORANGE", "PURPLE", "GREEN"]

# The fifth status for each kind when --test-status is not given.
DEFAULT_TEST_STATUS = {"code": "In TestFlight", "design": "Design review"}

# Organization issue fields shared by every board; the Roadmap is built from the two dates.
DEFAULT_ORG_FIELDS = ["Priority", "Effort", "Start date", "Target date"]


def statuses(kind, test_status):
    if kind == "design":
        return [
            ("Backlog",     "Captured, not scheduled"),
            ("Ready",       "The epic's acceptance criteria and the scope of the mock-ups are agreed"),
            ("In Progress", "A designer is drawing the mock-ups"),
            ("In Review",   "Another designer reviews the mock-ups"),
            (test_status,   "The platform team leads check that it can be built as drawn"),
            ("Done",        "Approved: the Figma link is final, and the platforms can start"),
        ]
    return [
        ("Backlog",     "Captured, not scheduled"),
        ("Ready",       "Acceptance criteria and design are in place"),
        ("In Progress", "Someone is writing code"),
        ("In Review",   "PR is open, waiting for review"),
        (test_status,   "Merged and available where testers can check it"),
        ("Done",        "Verified on a build or on staging"),
    ]


# Generic mobile areas; replace them with your app's feature folders through --areas.
# A design board uses the same list, so one filter by Area finds the design and the code of a feature.
DEFAULT_AREAS = [
    "Auth", "Networking", "Catalog", "Profile", "Notifications",
    "Architecture", "Build & Release", "Design System",
]


def fields(kind, areas):
    # `Type` is reserved by GitHub's built-in issue types, hence `Work type`.
    # `Priority` and `Effort` are deliberately absent: they are organization issue fields, connected in step 4.
    result = [
        ("Work type", "SINGLE_SELECT", ["Bug", "Feature", "Chore", "Refactor", "Spike"]),
        ("Area", "SINGLE_SELECT", areas),
        ("Blocked by", "TEXT", None),
    ]
    if kind == "design":
        result.append(("Figma", "TEXT", None))
    return result


def card_fields(kind):
    # What a card on the Board view shows under its title.
    return ["Assignees", "Priority", "Effort", "Area"] + (["Figma"] if kind == "design" else [])


def run_gh(*args, stdin=None):
    out = subprocess.run(["gh", *args], capture_output=True, text=True, input=stdin)
    return out.returncode == 0, out.stdout if out.returncode == 0 else out.stderr.strip()


def gh(*args, parse=True, stdin=None):
    ok, out = run_gh(*args, stdin=stdin)
    if not ok:
        sys.exit(f"gh {' '.join(args)} failed:\n{out}")
    return json.loads(out) if parse and out.strip() else out


def graphql(query, **variables):
    """Run a GraphQL request; returns (data, None) or (None, error) instead of stopping."""
    # Variables may be lists of objects, which `gh api -f` would send as one string,
    # so the whole request goes in as a JSON body instead.
    ok, out = run_gh("api", "graphql", "--input", "-",
                     stdin=json.dumps({"query": query, "variables": variables}))
    if not ok:
        return None, out
    body = json.loads(out)
    if body.get("errors"):
        return None, "; ".join(e.get("message", "") for e in body["errors"])
    return body["data"], None


def plan(a, status, extra_fields):
    print(f"Project       {a.title}  (owner: {a.owner}, kind: {a.kind})")
    print(f"Auto-add repo {a.repo or '— not given; set it in the browser'}  (manual step)")
    print("\nStatus")
    for (name, desc), colour in zip(status, STATUS_COLOURS):
        print(f"  {name:<18} {colour:<7} {desc}")
    print("\nFields")
    for name, kind, options in extra_fields:
        print(f"  {name:<12} {kind}" + (f": {', '.join(options)}" if options else ""))
    print(f"\nOrganization fields  {', '.join(a.org_fields) or '— none'}")
    print(f"Board view           cards show {', '.join(card_fields(a.kind))}")


def connect_org_fields(owner, project_id, wanted):
    """Connects the organization issue fields; returns the names it could not connect, with the reason."""
    data, error = graphql("""query($org: String!) { organization(login: $org) { issueFields(first: 50) { nodes {
        ... on IssueFieldSingleSelect { id name } ... on IssueFieldDate { id name }
        ... on IssueFieldText { id name } ... on IssueFieldNumber { id name } } } } }""", org=owner)
    if error or not (data or {}).get("organization"):
        return [(name, "the owner is not an organization or its issue fields are not readable") for name in wanted]
    available = {n["name"]: n["id"] for n in data["organization"]["issueFields"]["nodes"] if n.get("name")}
    missing = []
    for name in wanted:
        if name not in available:
            missing.append((name, "no organization field with this name"))
            continue
        _, error = graphql("""mutation($project: ID!, $field: ID!) {
            createProjectV2IssueField(input: {projectId: $project, issueFieldId: $field}) { clientMutationId } }""",
                           project=project_id, field=available[name])
        if error:
            missing.append((name, error))
        else:
            print(f"  organization field: {name}")
    return missing


def add_board_view(owner, number, project_id, kind):
    """Adds the Board view; returns None on success or the reason it failed."""
    existing = gh("project", "field-list", str(number), "--owner", owner,
                  "--limit", "100", "--format", "json")["fields"]
    ids = {f["name"]: f["id"] for f in existing}
    visible = [ids[name] for name in ["Title", *card_fields(kind)] if name in ids]
    _, error = graphql("""mutation($project: ID!, $fields: [ID!]) {
        createProjectV2View(input: {projectId: $project, name: "Board", layout: BOARD_LAYOUT,
                                    configuration: {visibleFieldIds: $fields}}) { clientMutationId } }""",
                       project=project_id, fields=visible)
    if error:
        return error
    shown = [name for name in card_fields(kind) if name in ids]
    print(f"  view: Board, cards show {', '.join(shown)}")
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--owner", required=True, help="organization or user login")
    ap.add_argument("--title", required=True)
    ap.add_argument("--kind", choices=["code", "design"], default="code",
                    help="design: statuses for mock-ups, a Figma field and no pull request workflows")
    ap.add_argument("--test-status",
                    help='name of the fifth status; defaults to "In TestFlight", or "Design review" with --kind design')
    ap.add_argument("--areas", help="comma-separated Area options; defaults to a generic mobile list")
    ap.add_argument("--org-fields", default=",".join(DEFAULT_ORG_FIELDS),
                    help="comma-separated organization issue fields to connect; empty to skip")
    ap.add_argument("--repo", help="repository the Auto-add workflow should watch; "
                                   "only printed in the follow-up list, since workflows have no API")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    a.test_status = a.test_status or DEFAULT_TEST_STATUS[a.kind]
    a.org_fields = [x.strip() for x in a.org_fields.split(",") if x.strip()]
    status = statuses(a.kind, a.test_status)
    areas = [x.strip() for x in a.areas.split(",")] if a.areas else DEFAULT_AREAS
    extra_fields = fields(a.kind, areas)

    plan(a, status, extra_fields)
    if a.dry_run:
        print("\nDry run — nothing created.")
        return

    print("\nCreating project…")
    project = gh("project", "create", "--owner", a.owner, "--title", a.title, "--format", "json")
    number = project["number"]
    project_id = project.get("id") or gh("project", "view", str(number), "--owner", a.owner,
                                         "--format", "json")["id"]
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
    _, error = graphql("mutation($field:ID!,$options:[ProjectV2SingleSelectFieldOptionInput!]){"
                       "updateProjectV2Field(input:{fieldId:$field,singleSelectOptions:$options})"
                       "{projectV2Field{... on ProjectV2SingleSelectField{options{name}}}}}",
                       field=status_field["id"], options=options)
    if error:
        sys.exit(f"Rewriting Status failed:\n{error}")
    print("  " + " → ".join(name for name, _ in status))

    for name, kind, opts in extra_fields:
        args = ["project", "field-create", str(number), "--owner", a.owner,
                "--name", name, "--data-type", kind]
        if opts:
            args += ["--single-select-options", ",".join(opts)]
        gh(*args, parse=False)
        print(f"  field: {name}")

    manual = []
    for name, reason in connect_org_fields(a.owner, project_id, a.org_fields):
        manual.append(f"Table view → + in the header row → add the organization field `{name}`  ({reason})")
    error = add_board_view(a.owner, number, project_id, a.kind)
    if error:
        manual.append(f"New view → Board, then show {', '.join(card_fields(a.kind))} on the cards  ({error})")

    manual += [f"Workflows → Auto-add to project → {a.repo or '<repo>'}, is:issue is:open"]
    if a.kind == "code":
        manual += [f"Workflows → Pull request merged → {a.test_status}  (ships as Done)",
                   "Workflows → Code changes requested / Item reopened → In Progress  (both ship disabled)"]
    else:
        manual += ["Workflows → Item reopened → In Progress  (ships disabled)",
                   "Workflows → leave Pull request linked, Pull request merged and Code changes requested off"]
    manual += ["Settings → README → paste the board README",
               "Settings → Short description",
               "Settings → Manage access → Base role Read, so the whole organization sees the board"]

    print(f"\nDone: {project.get('url')}\n\nStill manual:")
    for step in manual:
        print(f"  * {step}")


if __name__ == "__main__":
    main()
