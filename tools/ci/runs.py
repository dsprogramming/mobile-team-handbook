#!/usr/bin/env python3
"""Show the CI runs of a branch in one short command: what runs now, how the last one ended and why it failed.

It works with GitHub Actions and never reruns or cancels anything.
Only --start changes something on GitHub: it starts a workflow, after a person has seen the command and answered "y".
Downloaded reports go to a temporary folder outside the project, so they never get into a commit.

Needs `gh` signed in; the repository comes from handbook.toml or from the clone it is run in.

Usage:
  ./runs.py                  # the current branch: what runs now and how the last run ended
  ./runs.py --watch          # wait for the runs of the pushed commit, then show the result and the report
  ./runs.py --watch --compact   # the same with only the running and failed steps
  ./runs.py --report         # the last finished run: failed steps, failed tests, the end of the log
  ./runs.py --list           # the last runs of all branches; type the number of one to see its report or to watch it
  ./runs.py --start          # start CI for the pushed commit of the branch after one "y", then wait for it
  ./runs.py --start --input runner=macos-15   # the same with an input of the workflow
  ./runs.py --branch main    # another branch or a tag, with any of the commands above
  ./runs.py --watch --last   # the newest run of any branch or tag, for example after pushing a tag; also with --report
  ./runs.py --run 123456789  # the report of a certain run; with --watch, wait for it first
  ./runs.py --self-test      # check the logic without GitHub

Exit code: 0 when the runs passed, 1 when something failed, 2 when there is nothing to show or the waiting time is over.
"""

import argparse
import contextlib
import io
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

# handbook_config.py lies one folder above, both in the handbook and in a project the scripts are installed into.
sys.path.append(str(Path(__file__).resolve().parent.parent))
sys.path.append(str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the project
import handbook_config  # noqa: E402
import junit_failures  # noqa: E402

FIELDS = "databaseId,status,conclusion,workflowName,event,headBranch,headSha,displayTitle,createdAt,startedAt,updatedAt,url"
GOOD = ("success", "skipped", "neutral")
BY_HAND = "workflow_dispatch"
POLL_SECONDS = 10
APPEAR_SECONDS = 120  # GitHub creates a run some seconds after a push
BIG_ARTIFACT = 100 * 1024 * 1024
LOG_LINES = 30
CONTROL = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|[\x00-\x08\x0b-\x1f\x7f]")


class Stop(Exception):
    """A problem the person has to solve; its text is the whole message."""


def call(*command):
    """Runs a command and returns its output, or raises Stop with the reason."""
    try:
        out = subprocess.run(command, capture_output=True, text=True, errors="replace")
    except FileNotFoundError:
        raise Stop(f"{command[0]} is not installed" + (": https://cli.github.com" if command[0] == "gh" else "")) from None
    if out.returncode != 0:
        raise Stop(f"{' '.join(command[:3])} failed: {out.stderr.strip()}")
    return out.stdout


def clean(text):
    """Text from a log without colours and control characters, which could change what the terminal shows."""
    return CONTROL.sub("", text)


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def span(seconds):
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f"{seconds}s"
    if seconds < 3600:
        return f"{seconds // 60}m {seconds % 60:02}s"
    if seconds < 86400:
        return f"{seconds // 3600}h {seconds % 3600 // 60:02}m"
    return f"{seconds // 86400}d"


def failed(run):
    return run["status"] == "completed" and run["conclusion"] not in GOOD


def of_code(runs):
    """The runs that check the code: Dependabot looks for newer versions on its own schedule, so its runs say nothing about it."""
    return [run for run in runs if run["workflowName"] != "Dependabot Updates"]


def newest(runs):
    """The newest run of every workflow: an older one was replaced and says nothing about the code any more.

    A push and a pull request can start the same workflow side by side, so the newest run of each event counts.
    A run started by hand is the same check once more, so of it and the other finished runs of the workflow only the latest counts.
    """
    kept = []
    for run in sorted(of_code(runs), key=lambda r: r["createdAt"], reverse=True):
        later = [other["event"] for other in kept if other["workflowName"] == run["workflowName"]]
        again = run["status"] == "completed" and later and BY_HAND in (run["event"], *later)
        if run["event"] not in later and not again:
            kept.append(run)
    return kept


def line(run, now):
    """One run in one line."""
    title = f'{run["workflowName"]}  {run["headSha"][:7]} {clean(run["displayTitle"])}'
    started = when(run.get("startedAt") or run["createdAt"])
    if run["status"] != "completed":
        return f'… {title}  ({run["status"].replace("_", " ")}, {span((now - started).total_seconds())})'
    ended = when(run["updatedAt"])
    sign = "✗" if failed(run) else "✓"
    return f'{sign} {title}  ({run["conclusion"]}, took {span((ended - started).total_seconds())}, {span((now - ended).total_seconds())} ago)'


class Project:
    """One repository on GitHub and the local clone, if the script is run in one."""

    def __init__(self, repo, run=call):
        self.run = run
        self.repo = repo or json.loads(run("gh", "repo", "view", "--json", "nameWithOwner"))["nameWithOwner"]

    def local(self, *args):
        try:
            return self.run("git", *args).strip()
        except Stop:
            return ""

    def runs(self, branch=None, commit=None, limit=30):
        """The last runs of a branch or a tag, or of the whole repository without one."""
        command = ["gh", "run", "list", "--repo", self.repo, "--limit", str(limit), "--json", FIELDS]
        return json.loads(self.run(*command, *(["--branch", branch] if branch else []), *(["--commit", commit] if commit else [])))

    def view(self, number):
        return json.loads(self.run("gh", "run", "view", str(number), "--repo", self.repo, "--json", f"{FIELDS},jobs"))

    def last(self, branch=None):
        """The id of the newest run that checks the code, whatever branch or tag it belongs to."""
        runs = of_code(self.runs(branch))
        if not runs:
            raise Stop(f"{self.repo}: there are no runs yet")
        return max(runs, key=lambda run: run["createdAt"])["databaseId"]

    def pushed_commit(self, branch):
        """The commit GitHub has for the branch or the tag; stops when the local branch has something it does not."""
        try:
            remote = json.loads(self.run("gh", "api", f"repos/{self.repo}/branches/{branch}"))["commit"]["sha"]
        except Stop as stop:
            if "HTTP 404" not in str(stop):
                raise
            return self.tagged_commit(branch)
        if self.local("branch", "--show-current") == branch and self.local("log", "--format=%H", f"{remote}..HEAD"):
            raise Stop("The last commit is not pushed yet, so CI does not know about it: git push")
        return remote

    def tagged_commit(self, tag):
        """The commit of a tag; an annotated tag is an object of its own, which names the commit behind it."""
        try:
            found = json.loads(self.run("gh", "api", f"repos/{self.repo}/git/ref/tags/{tag}"))["object"]
            while found["type"] == "tag":
                found = json.loads(self.run("gh", "api", f'repos/{self.repo}/git/tags/{found["sha"]}'))["object"]
            return found["sha"]
        except Stop as stop:
            if "HTTP 404" not in str(stop):
                raise
            raise Stop(f"{self.repo} has no branch or tag {tag} on GitHub: push it first, git push -u origin {tag}") from None


def overview(project, branch, now):
    """What runs now and how the last run ended."""
    runs = project.runs(branch)
    if not runs:
        print(f"{project.repo}, branch {branch}: there are no runs yet.")
        return 2
    print(f"{project.repo}, branch {branch}\n")
    active = [run for run in of_code(runs) if run["status"] != "completed"]
    print("Now:")
    for run in active:
        print(f'  {line(run, now)}\n    {run["url"]}')
    if not active:
        print("  nothing is running")
    done = newest([run for run in runs if run["status"] == "completed"])
    print("\nLast finished:")
    for run in done:
        print(f'  {line(run, now)}\n    {run["url"]}')
    if not done:
        print("  none yet")
    print()
    if active:
        print("Wait for the result: add --watch")
    if any(map(failed, done)):
        print("Why it failed: add --report")
    print("Choose another run: add --list")
    if any(map(failed, done)):
        return 1
    return 0 if done else 2


def table(runs, now):
    """The runs as aligned rows, one for each; the mark is first and the title, which can be long, is last."""
    rows = []
    for number, run in enumerate(runs, 1):
        over = run["status"] == "completed"
        begin, end = when(run.get("startedAt") or run["createdAt"]), when(run["updatedAt"]) if over else now
        mark = "…" if not over else "-" if run["conclusion"] == "skipped" else "✗" if failed(run) else "✓"
        rows.append([mark, str(number), (run["conclusion"] if over else run["status"]).replace("_", " "), clean(run["headBranch"] or ""), run["headSha"][:7],
                     clean(run["workflowName"]), span((end - begin).total_seconds()), f"{span((now - end).total_seconds())} ago" if over else "now",
                     str(run["databaseId"]), clean(run["displayTitle"])])
    widths = [max(map(len, column)) for column in zip(*rows)]
    return ["  ".join(cell.rjust(width) if place == 1 else cell.ljust(width) for place, (cell, width) in enumerate(zip(row, widths))).rstrip() for row in rows]


def pick(runs, read=input):
    """Asks for one run of the list, by its row or by its id; returns None when the person only wanted to look."""
    while True:
        try:
            said = read("\nWhich one? Type its number, or press Enter to leave: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        if said.lower() in ("", "q", "n"):
            return None
        if said.isascii() and said.isdigit():
            number = int(said)
            if 1 <= number <= len(runs):
                return runs[number - 1]
            for run in runs:
                if run["databaseId"] == number:
                    return run
        print(f"There is no run {said!r} in the list: type a number from 1 to {len(runs)}.")


def choose(project, branch, limit, minutes, compact, now, read=input):
    """Shows the last runs; in a terminal also asks for one, then reports it, or waits for it when it still goes on."""
    runs = project.runs(branch, limit=limit)
    if not runs:
        print(f"{project.repo}: there are no runs yet.")
        return 2
    print(f"{project.repo}, " + (f"branch {branch}" if branch else "all branches") + "\n")
    rows = table(runs, now)
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        print("\n".join(rows) + "\n\nThe report of one of them: add --run and its long number")
        return 0
    screen, width = Screen(), shutil.get_terminal_size().columns
    print("\n".join(screen.paint(row[:width - 1]) for row in rows))
    run = pick(runs, read)
    if not run:
        return 0
    print()
    if run["status"] == "completed":
        return report(project, run["databaseId"], now)
    return outcome(project, watch(project, "", minutes, run["databaseId"], compact), True)


def progress(job):
    """What a job is doing now, in a few words."""
    name = clean(job["name"])
    if job["status"] == "completed":
        return f'{"✓" if job["conclusion"] in GOOD else "✗"} {name}  ({job["conclusion"]})'
    if job["status"] != "in_progress":
        return f"{name}: waiting for a machine"
    steps = job.get("steps") or []
    for number, step in enumerate(steps, 1):
        if step["status"] != "completed":
            return f'{name}: {clean(step["name"])} ({number}/{len(steps)})'
    return f"{name}: starting" if not steps else f"{name}: finishing"


def lasted(item, now):
    """How long a job or a step took, or takes so far; GitHub writes the year 1 for a time that is not known yet."""
    begin, end = item.get("startedAt") or "", item.get("completedAt") or ""
    if not begin or begin.startswith("0001"):
        return ""
    finish = when(end) if item["status"] == "completed" and end and not end.startswith("0001") else now
    return span((finish - when(begin)).total_seconds())


def sign(item):
    if item["status"] == "completed":
        return "-" if item["conclusion"] == "skipped" else "✓" if item["conclusion"] in GOOD else "✗"
    return "▸" if item["status"] == "in_progress" else "·"


def board(views, now, height=None, compact=False):
    """The rows with every run, job and step; with a height, the least interesting rows are folded until it fits."""
    def rows(level):
        result = []
        for run, jobs in views:
            result += [line(run, now), f'  {run["url"]}'] + ([""] if jobs else [])
            passed = [job for job in jobs if job["status"] == "completed" and job["conclusion"] in GOOD]
            if level >= 3 and passed:
                result.append(f"  ✓ {len(passed)} job(s) passed or skipped")
            for job in jobs:
                if level >= 3 and job in passed:
                    continue
                note = lasted(job, now) if job["status"] in ("completed", "in_progress") else "waiting for a machine"
                result.append(f'  {sign(job)} {clean(job["name"])}' + (f"  {note}" if note else ""))
                steps = job.get("steps") or []
                if job in passed and level >= 1:
                    continue
                shown = steps if level < 2 else [step for step in steps if sign(step) in "▸✗"]
                for step in shown:
                    time_ = lasted(step, now) if sign(step) in "▸✓✗" else ""
                    result.append(f'      {sign(step)} {clean(step["name"])}' + (f"  {time_}" if time_ else ""))
                if len(shown) < len(steps):
                    ready = sum(step["status"] == "completed" for step in steps)
                    result.append(f"        {ready} of {len(steps)} steps are done")
            result.append("")
        return result[:-1]

    first = 2 if compact else 0
    result = rows(first)
    for level in range(first + 1, 4):
        if height is None or len(result) <= height:
            return result
        result = rows(level)
    if len(result) > height:
        result = result[:max(0, height - 1)] + [f"… {len(result) - height + 1} more row(s): make the window taller"]
    return result


class Screen:
    """A separate screen of the terminal, as in `less`, where the list is redrawn from the top.

    Moving up over the previous list instead would leave stray rows behind when the window is resized.
    """

    COLOURS = {"✓": "32", "✗": "31", "▸": "33", "…": "33", "·": "2", "-": "2"}

    def __init__(self):
        self.opened = False
        self.colour = "NO_COLOR" not in os.environ

    def paint(self, row):
        mark = row.lstrip()[:1]
        if not self.colour or mark not in self.COLOURS:
            return row
        return row.replace(mark, f"\x1b[{self.COLOURS[mark]}m{mark}\x1b[0m", 1)

    def draw(self, rows):
        size = shutil.get_terminal_size()
        # Wrapping is off while drawing, so that a row never takes two lines.
        begin = "\x1b[?7l\x1b[H" if self.opened else "\x1b[?1049h\x1b[?7l\x1b[H"
        self.opened = True
        body = "\r\n".join(f"{self.paint(row[:size.columns - 1])}\x1b[K" for row in rows[:size.lines])
        print(f"{begin}{body}\x1b[J\x1b[?7h", end="", flush=True)

    def close(self):
        """Returns to the ordinary screen with everything that was there before."""
        if self.opened:
            print("\x1b[?7h\x1b[?1049l", end="", flush=True)
            self.opened = False


def pause(views, note, screen, compact, start, sleep, clock):
    """Waits until the next question to GitHub; in a terminal the list is redrawn every second."""
    if not screen:
        sleep(POLL_SECONDS)
        return
    # GitHub allows 5000 questions an hour, and every running workflow costs one more.
    active = sum(run["status"] != "completed" for run, _ in views)
    for _ in range(5 if active <= 2 else POLL_SECONDS):
        height = shutil.get_terminal_size().lines - 3
        rows = board(views, datetime.now(timezone.utc), height, compact)
        screen.draw(rows + ([""] if rows else []) + [f"{note}, {span(clock() - start)}. Ctrl+C stops waiting, not the run."])
        sleep(1)


def watch(project, branch, minutes, only=None, compact=False, sleep=time.sleep, clock=time.monotonic):
    """Waits until every run of the pushed commit has finished, or only one run; returns those runs.

    A terminal shows a living list of jobs and steps; a file or a pipe gets one line for every new step.
    """
    screen = Screen() if sys.stdout.isatty() else None
    try:
        views = follow(project, branch, minutes, only, compact, screen, sleep, clock)
    finally:
        if screen:
            screen.close()
    if screen:
        print("\n".join(map(screen.paint, board(views, datetime.now(timezone.utc), compact=compact))))
    return [run for run, _ in views]


def follow(project, branch, minutes, only, compact, screen, sleep, clock):
    """Asks GitHub again and again until the runs have finished; returns the runs with their jobs."""
    commit = None if only else project.pushed_commit(branch)
    print(f"{project.repo}, " + (f"run {only}" if only else f"branch {branch}, commit {commit[:7]}") + ": waiting for CI", flush=True)
    start, seen, quiet, known = clock(), {}, False, {}

    def tell(key, text):
        if seen.get(key) != text:
            seen[key] = text
            if not screen:
                print(f"  {span(clock() - start):>7}  {text}", flush=True)

    while True:
        runs = [project.view(only)] if only else newest(project.runs(branch, commit))
        for run in runs:
            number, over = run["databaseId"], run["status"] == "completed"
            state = run["conclusion"] if over else run["status"]
            title = f'{run["workflowName"]}: {state.replace("_", " ")}'
            if over and seen.get(number) == title:
                continue
            try:
                jobs = project.view(number)["jobs"]
            except Stop:
                jobs = known.get(number, [])  # only the progress is late; the result comes from the list of runs
            known[number] = jobs
            if not over:
                tell(number, title)
            for job in jobs:
                tell(("job", job["databaseId"]), "  " + progress(job))
            if over:
                tell(number, title)
        views = [(run, known.get(run["databaseId"], [])) for run in runs]
        done = bool(runs) and all(run["status"] == "completed" for run in runs)
        # One more look, because a second workflow may appear a moment after the first one.
        if done and (quiet or only):
            return views
        quiet = done
        waited = clock() - start
        if not runs and waited > APPEAR_SECONDS:
            raise Stop(f"No run appeared for {commit[:7]} in {span(waited)}: the workflow may not run on this branch")
        if waited > minutes * 60:
            raise Stop(f"Still not finished after {minutes} min; look later without --watch, or give more time with --minutes")
        note = "Checking that nothing else starts" if done else "Waiting for CI" if runs else "Waiting for GitHub to create the run"
        pause(views, note, screen, compact, start, sleep, clock)


def startable(text):
    """Whether a workflow file lets a person start it: workflow_dispatch has to stand under `on:`, not in a condition of a job."""
    inside = False
    for row in text.splitlines():
        row = re.sub(r"(^|\s)#.*", "", row)
        if re.match(r"[^\s-]", row):
            inside = bool(re.match(r"""["']?on["']?\s*:""", row))
        if inside and re.search(rf"\b{BY_HAND}\b", row):
            return True
    return False


def workflow_to_start(project, branch, wanted):
    """The only workflow of the branch that can be started by hand, or the wanted one."""
    found = []
    for item in json.loads(project.run("gh", "workflow", "list", "--repo", project.repo, "--json", "name,path")):
        if not item["path"].startswith(".github/workflows/"):
            continue  # made by GitHub itself, for example for Dependabot
        try:
            text = project.run("gh", "api", f'repos/{project.repo}/contents/{quote(item["path"])}?ref={quote(branch, safe="")}',
                               "-H", "Accept: application/vnd.github.raw")
        except Stop as stop:
            if "HTTP 404" in str(stop):
                continue  # this branch does not have the file
            raise
        if startable(text):
            found.append(item)
    names = ", ".join(f'{clean(item["name"])} ({Path(item["path"]).name})' for item in found)
    if not found:
        raise Stop(f"No workflow of {branch} can be started by hand: one needs `{BY_HAND}:` under `on:`, on this branch and on the default one")
    if wanted:
        found = [item for item in found if wanted.lower() in (item["name"].lower(), Path(item["path"]).name.lower())]
        if not found:
            raise Stop(f"{wanted} cannot be started by hand on {branch}; these can: {names}")
    if len(found) > 1:
        raise Stop(f"Several workflows can be started, name one with --workflow: {names}")
    return found[0]


def drop_early_keys():
    """Forgets what was typed before the question appeared, so nobody confirms a command they have not seen."""
    if not sys.stdin.isatty():
        return
    try:
        import termios
    except ImportError:  # Windows
        return
    with contextlib.suppress(termios.error):
        termios.tcflush(sys.stdin, termios.TCIFLUSH)


def agreed(question, read=input):
    """Asks until the answer is clear; Ctrl+C is a no."""
    while True:
        drop_early_keys()
        try:
            said = read(question).strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            return False
        if said in ("y", "yes", "n", "no"):
            return said[0] == "y"
        print("Type y or n." + ("" if said.isascii() else " The letters are English, so check the keyboard layout."))


def start(project, branch, wanted=None, inputs=(), person=None, read=input, sleep=time.sleep):
    """Starts a workflow for the pushed commit after a person has agreed; returns the id of the new run, or None after a no."""
    commit = project.pushed_commit(branch)
    workflow = workflow_to_start(project, branch, wanted)
    before = project.runs(branch, commit)
    command = ["gh", "workflow", "run", Path(workflow["path"]).name, "--ref", branch, "--repo", project.repo]
    for item in inputs:
        command += ["-f", item]
    print(f"{project.repo}, branch {branch}, commit {commit[:7]}")
    if project.local("branch", "--show-current") == branch and project.local("log", "-1", "--format=%H", commit) and project.local("status", "--porcelain"):
        print("Note: the changes that are not committed yet will not be checked.")
    for run in before:
        if run["status"] != "completed" and run["workflowName"] == workflow["name"]:
            print(f'Note: this commit is already being checked: {run["url"]}')
    print(f"\n  {shlex.join(command)}\n")
    if not (sys.stdin.isatty() if person is None else person):
        raise Stop("--start asks a person before it starts anything, so it needs a terminal. Nothing was started.")
    if not agreed("Start it? [y/n] ", read):
        print("Nothing was started.")
        return None
    # A new gh prints the address of the run; with an older one the run is found in the list.
    link = re.search(r"/actions/runs/(\d+)", project.run(*command))
    known = {run["databaseId"] for run in before}
    for _ in range(APPEAR_SECONDS // 3):
        if link:
            with contextlib.suppress(Stop):
                return project.view(int(link[1]))["databaseId"]
        else:
            for run in project.runs(branch, commit):
                if run["event"] == BY_HAND and run["workflowName"] == workflow["name"] and run["databaseId"] not in known:
                    return run["databaseId"]
        sleep(3)
    raise Stop("GitHub took the command, but the run is not there yet: look a little later with --list")


def reasons(project, job):
    """The messages GitHub attached to a job, for example that no machine was free."""
    try:
        notes = json.loads(project.run("gh", "api", f'repos/{project.repo}/check-runs/{job["databaseId"]}/annotations'))
    except Stop:
        return []
    return [clean(note["message"]).strip() for note in notes if note.get("annotation_level") == "failure"]


def download(project, number):
    """Downloads the artifacts of a run into a temporary folder; returns it, or None when there is nothing to download."""
    answer = json.loads(project.run("gh", "api", f"repos/{project.repo}/actions/runs/{number}/artifacts?per_page=100"))
    names = []
    for item in answer["artifacts"]:
        if item["expired"]:
            print(f'  {clean(item["name"])}: expired on GitHub')
        elif item["size_in_bytes"] > BIG_ARTIFACT:
            print(f'  {clean(item["name"])}: skipped, {item["size_in_bytes"] // 1024 // 1024} MB')
        else:
            names.append(item["name"])
    if not names:
        return None
    folder = Path(tempfile.mkdtemp(prefix=f"ci-run-{number}-"))
    for name in dict.fromkeys(names):
        target = folder / re.sub(r"[^A-Za-z0-9._-]", "_", name).lstrip(".")
        project.run("gh", "run", "download", str(number), "--repo", project.repo, f"--name={name}", "--dir", str(target))
    return folder


def log_tail(project, number):
    """The last lines of the failed steps."""
    try:
        text = project.run("gh", "run", "view", str(number), "--repo", project.repo, "--log-failed")
    except Stop:
        return []
    # Every line is "job<TAB>step<TAB>time text".
    lines = [re.sub(r"^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ?", "", row.split("\t", 2)[-1]) for row in text.splitlines()]
    return [clean(row) for row in lines if row.strip()][-LOG_LINES:]


def report(project, number, now):
    """Everything known about one run; returns the exit code."""
    run = project.view(number)
    print(f'{line(run, now)}\n  {run["url"]}')
    if run["status"] != "completed":
        print("\nIt is still running: the report is ready when it ends.")
        return 2
    started = True
    print("\nJobs:")
    for job in run["jobs"]:
        bad = job["conclusion"] not in GOOD
        print(f'  {"✗" if bad else "✓"} {clean(job["name"])}  ({job["conclusion"]})')
        if not bad:
            continue
        for step in job.get("steps") or []:
            if step["conclusion"] not in GOOD and step["conclusion"]:
                print(f'      step: {clean(step["name"])}')
        for message in reasons(project, job):
            print(f"      {message}")
        started = started and bool(job.get("steps"))

    print("\nTests:")
    folder = download(project, number)
    output = io.StringIO()
    code = 2
    if folder:
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(io.StringIO()):
            code = junit_failures.report([folder], 15)
    has_tests = folder is not None and not output.getvalue().startswith("0 test(s)")
    print("\n".join("  " + clean(row) for row in output.getvalue().splitlines()) if has_tests else "  no JUnit reports in this run")
    if folder:
        print(f"  Files of the run: {folder}")

    if not failed(run):
        return 0
    if not started:
        print("\nA job had no steps, so your code was not checked: this is usually not a problem of the code.")
        print(f"Run it again:\n\n  gh run rerun {number} --failed --repo {project.repo}")
    elif code != 1:
        rows = log_tail(project, number)
        if rows:
            print(f"\nThe end of the log of the failed steps:\n\n" + "\n".join("  " + row for row in rows))
        print(f"\nThe whole log:\n\n  gh run view {number} --log-failed --repo {project.repo}")
    return 1


def outcome(project, runs, watched=False):
    """Explains the runs that failed, or the finished ones when none did; returns the exit code."""
    now = datetime.now(timezone.utc)
    bad = [run for run in runs if failed(run)]
    if watched and not bad:
        if not sys.stdout.isatty():
            print("\n" + "\n".join(f'{line(run, now)}\n  {run["url"]}' for run in runs))
        return 0
    code = 0
    for run in bad or runs:
        print()
        code = max(code, report(project, run["databaseId"], now))
    return code


def self_test():
    """Checks the decisions on a made-up GitHub."""
    wrong = []
    now = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)

    def made(number, status, conclusion="", workflow="CI", minute=0, event="push", sha="a" * 40, branch="main"):
        moment = f"2026-01-01T11:{minute:02}:00Z"
        return {"databaseId": number, "status": status, "conclusion": conclusion, "workflowName": workflow, "event": event, "headSha": sha, "headBranch": branch,
                "displayTitle": "Add promo\x1b[31m", "createdAt": moment, "startedAt": moment, "updatedAt": "2026-01-01T11:50:00Z", "url": f"https://ci/{number}"}

    class Fake(Project):
        """Answers instead of gh and git; `steps` are the answers to repeated questions about runs."""

        def __init__(self, steps=(), jobs=(), artifacts=(), xml="", ahead="", log="", files=None, started="", tag=False):
            self.files, self.started, self.tag = files or {}, started, tag
            self.repo, self.steps, self.jobs, self.artifacts, self.xml, self.ahead, self.log = "o/r", list(steps), jobs, artifacts, xml, ahead, log
            self.commands = []

        def run(self, *command):
            self.commands.append(command)
            text = " ".join(command)
            if text.startswith("gh run list"):
                return json.dumps(self.steps.pop(0) if len(self.steps) > 1 else self.steps[0])
            if text.startswith("gh workflow list"):
                return json.dumps([{"name": name.upper(), "path": f".github/workflows/{name}.yml"} for name in self.files])
            if "/contents/" in text:
                return self.files[re.search(r"workflows/(\w+)\.yml", text)[1]]
            if text.startswith("gh workflow run"):
                return self.started
            if text.startswith("git status"):
                return " M file\n"
            if "/branches/" in text and self.tag is not False:
                raise Stop("gh: Branch not found (HTTP 404)")
            if "/git/ref/tags/" in text:
                if not self.tag:
                    raise Stop("gh: Not Found (HTTP 404)")
                return json.dumps({"object": {"type": "tag", "sha": "e" * 40}})
            if "/git/tags/" in text:
                return json.dumps({"object": {"type": "commit", "sha": self.tag}})
            if "/branches/" in text:
                return json.dumps({"commit": {"sha": "a" * 40}})
            if text.startswith("git branch"):
                return "main\n"
            if text.startswith("git log -1"):
                return "a" * 40
            if text.startswith("git log"):
                return self.ahead
            if "/annotations" in text:
                return json.dumps([{"annotation_level": "failure", "message": "no free machine"}, {"annotation_level": "warning", "message": "old node"}])
            if "/artifacts" in text:
                return json.dumps({"artifacts": self.artifacts})
            if text.startswith("gh run download"):
                target = Path(command[command.index("--dir") + 1])
                target.mkdir(parents=True)
                (target / "report.xml").write_text(self.xml)
                return ""
            if "--log-failed" in command:
                return self.log
            return json.dumps(dict(self.steps[0][0], jobs=self.jobs))

    def said(function, *args, **extra):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try:
                result = function(*args, **extra)
            except Stop as stop:
                result = f"STOP {stop}"
        return result, out.getvalue()

    def expect(name, condition):
        if not condition:
            wrong.append(name)

    red, green, live = made(1, "completed", "failure", minute=1), made(2, "completed", "success", minute=2), made(3, "in_progress", minute=3)
    code, text = said(overview, Fake([[live, green, red]]), "main", now)
    expect("the current and the last finished run are shown", code == 0 and "ci/3" in text and "ci/2" in text and "--watch" in text)
    expect("a replaced failure is not reported", "ci/1" not in text and "--report" not in text)
    expect("colours from a title are removed", "\x1b" not in text)
    code, text = said(overview, Fake([[red]]), "main", now)
    expect("a failed last run is red", code == 1 and "nothing is running" in text and "--report" in text)
    code, _ = said(overview, Fake([[made(4, "completed", "failure", "Lint", 1), green]]), "main", now)
    expect("another workflow cannot hide a failure", code == 1)
    code, text = said(overview, Fake([[green, made(7, "completed", "failure", "Dependabot Updates", 5, "dynamic")]]), "main", now)
    expect("a Dependabot run is not a result of the code", code == 0 and "Dependabot" not in text)
    expect("no runs is not a success", said(overview, Fake([[]]), "main", now)[0] == 2)
    expect("a cancelled run is not a success", said(overview, Fake([[made(5, "completed", "cancelled")]]), "main", now)[0] == 1)

    # What a person starts by hand is the same check again, so an old attempt must not speak for a newer run.
    stale, manual = made(8, "completed", "cancelled", minute=1, event=BY_HAND, sha="c" * 40), made(9, "completed", "success", minute=5, event=BY_HAND)
    code, text = said(overview, Fake([[green, stale]]), "main", now)
    expect("an old manual run does not speak for a newer push", code == 0 and "ci/8" not in text)
    expect("a later manual run replaces a failed push", [r["databaseId"] for r in newest([red, manual])] == [9])
    expect("a push does not hide a failed pull request", len(newest([made(1, "completed", "failure", event="pull_request"), green])) == 2)
    expect("a run that still goes on is not replaced", [r["databaseId"] for r in newest([live, manual])] == [9, 3])
    expect("every run that goes on is shown", all(f"ci/{n}" in said(overview, Fake([[live, made(4, "queued", minute=1)]]), "main", now)[1] for n in (3, 4)))

    rows = table([live, green, dict(red, headBranch="feature/long-name", displayTitle="Fix")], now)
    expect("the list has one aligned row for every run", [row[0] for row in rows] == ["…", "✓", "✗"] and len({row.index("aaaaaaa") for row in rows}) == 1)
    expect("the list has no colours from a title", "\x1b" not in "".join(rows))

    def picked(*typed):
        lines = iter(typed)
        return said(pick, [live, green, red], read=lambda question: next(lines))

    expect("a run is chosen by its row", picked("2")[0] is green)
    expect("a wrong number is asked again", picked("7", "x", "3")[0] is red and picked("7", "")[1].count("There is no run") == 1)
    expect("Enter only leaves", picked("")[0] is None)
    code, text = said(choose, Fake([[live, green]]), None, 10, 60, False, now)
    expect("without a terminal the list asks nothing", code == 0 and "add --run" in text and "all branches" in text)
    expect("an empty list is not a success", said(choose, Fake([[]]), None, 10, 60, False, now)[0] == 2)

    expect("a manual trigger is found in every way to write it", all(map(startable, (
        "on:\n  push:\n  workflow_dispatch:\n", "on: [push, workflow_dispatch]\n", "'on':\n- push\n- workflow_dispatch\n", "name: CI\non: workflow_dispatch\n"))))
    expect("other mentions are not a trigger", not any(map(startable, (
        "on: push\njobs:\n  a:\n    if: github.event_name == 'workflow_dispatch'\n", "on:\n  push:\n  # workflow_dispatch:\n"))))

    hand, off = "on:\n  workflow_dispatch:\n", "on: push\n"
    fresh = made(12, "queued", minute=9, event=BY_HAND)

    def starting(*typed, steps=([green],), files=None, started="", person=True, **options):
        lines, fake = iter(typed), Fake(steps, files=files or {"ci": hand, "lint": off}, started=started, ahead=options.pop("ahead", ""))
        result, text = said(start, fake, "main", person=person, read=lambda question: next(lines), sleep=lambda seconds: None, **options)
        return result, text, [" ".join(c) for c in fake.commands if c[:3] == ("gh", "workflow", "run")]

    result, text, done = starting("y", steps=([green], [green], [green, fresh]), inputs=["runner=macos-15"])
    expect("a yes starts the workflow and finds its run", result == 12 and done == ["gh workflow run ci.yml --ref main --repo o/r -f runner=macos-15"])
    expect("the command is shown before the question", done[0] in text and "not committed" in text)
    expect("the address from gh names the run", starting("y", steps=([fresh],), started="https://github.com/o/r/actions/runs/12\n")[0] == 12)
    expect("a no starts nothing", starting("n")[0] is None and starting("n")[2] == [])
    expect("an unclear answer is asked again", starting("", "н", "n")[2] == [] and "keyboard layout" in starting("н", "n")[1])
    expect("without a person nothing is started", "needs a terminal" in starting(person=False)[0] and starting(person=False)[2] == [])
    expect("an unpushed commit is not started", "git push" in starting("y", ahead="b" * 40)[0] and starting("y", ahead="b" * 40)[2] == [])
    expect("a run that already checks the commit is named", "already being checked: https://ci/3" in starting("n", steps=([live],))[1])
    expect("a project without a manual trigger is explained", "workflow_dispatch" in starting("y", files={"lint": off})[0])
    both = {"ci": hand, "nightly": hand}
    expect("several workflows need a name", "--workflow" in starting("y", files=both)[0] and starting("y", files=both)[2] == [])
    expect("a workflow is named by its file or its name", all("nightly.yml" in starting("n", files=both, wanted=name)[1] for name in ("nightly.yml", "Nightly")))
    expect("a run that does not appear is not a success", "not there yet" in starting("y")[0])

    def waiting(steps, minutes=60, **extra):
        ticks = [0]

        def sleep(seconds):
            ticks[0] += seconds

        return said(watch, Fake(steps, **extra), "main", minutes, sleep=sleep, clock=lambda: ticks[0])

    result, text = waiting([[], [], [live], [live], [dict(live, status="completed", conclusion="success")]])
    expect("waiting survives the pause after a push", [r["databaseId"] for r in result] == [3] and text.count("in progress") == 1)
    busy = [{"databaseId": 9, "name": "Gate", "status": "in_progress", "conclusion": "", "steps": [
        {"name": "Set up", "status": "completed", "conclusion": "success"}, {"name": "Run tests", "status": "in_progress", "conclusion": ""}]}]
    _, text = waiting([[live], [live], [live]], minutes=1, jobs=busy)
    expect("the current step is shown once", text.count("Gate: Run tests (2/2)") == 1)
    expect("a job without a machine is shown", "waiting for a machine" in progress(dict(busy[0], status="queued")))

    class Terminal(io.StringIO):
        def isatty(self):
            return True

    def job(name, status, conclusion="", steps=()):
        return {"databaseId": name, "name": name, "status": status, "conclusion": conclusion, "startedAt": "2026-01-01T11:58:00Z",
                "completedAt": "2026-01-01T11:59:00Z" if status == "completed" else "0001-01-01T00:00:00Z", "steps": list(steps)}

    step_rows = [job("Set up", "completed", "success"), job("Run tests", "in_progress"), dict(job("Upload", "pending"), startedAt="0001-01-01T00:00:00Z")]
    views = [(live, [job("Lint", "completed", "success", step_rows[:1]), job("Gate", "in_progress", steps=step_rows), job("Release", "queued")])]
    rows = board(views, now)
    expect("every job and step is on the screen", all(row in rows for row in (
        "  ✓ Lint  1m 00s", "      ✓ Set up  1m 00s", "  ▸ Gate  2m 00s", "      ▸ Run tests  2m 00s", "      · Upload", "  · Release  waiting for a machine")))
    for height in range(1, len(rows) + 1):
        expect(f"the list fits into {height} rows", len(board(views, now, height)) <= height)
    expect("the running step stays when rows are folded", any("▸ Run tests" in row for row in board(views, now, 8)))
    short = board(views, now, compact=True)
    expect("the compact list keeps the running step only", "      ▸ Run tests  2m 00s" in short and "      · Upload" not in short and "        1 of 3 steps are done" in short)
    fake = Fake([[green]])
    result, _ = said(watch, fake, "", 60, only=2)
    expect("a certain run is watched without a branch", [r["databaseId"] for r in result] == [2] and all("--branch" not in c for c in fake.commands))
    terminal, ticks = Terminal(), [0]

    def tick(seconds):
        ticks[0] += seconds

    fake = Fake([[], [live], [live], [dict(live, status="completed", conclusion="success")]], jobs=views[0][1])
    with contextlib.redirect_stdout(terminal):
        result = watch(fake, "main", 60, sleep=tick, clock=lambda: ticks[0])
    drawn = terminal.getvalue()
    expect("a terminal gets a list redrawn in place", [r["databaseId"] for r in result] == [3] and "Run tests" in drawn and drawn.count("\x1b[H") > 5)
    expect("the list stays on the ordinary screen afterwards", drawn.count("\x1b[?1049h") == 1 and "Run tests" in drawn.split("\x1b[?7h\x1b[?1049l")[-1])
    terminal = Terminal()
    with contextlib.redirect_stdout(terminal), contextlib.suppress(Stop):
        watch(Fake([[live]]), "main", 1, sleep=tick, clock=lambda: ticks[0])
    expect("the ordinary screen comes back after a stop", terminal.getvalue().endswith("\x1b[?1049l"))
    tagged = dict(live, headBranch="v1", status="completed", conclusion="success")
    fake = Fake([[live], [tagged]], tag="d" * 40)
    result, _ = said(watch, fake, "v1", 60, sleep=lambda seconds: None, clock=lambda: 0)
    expect("a tag is watched like a branch", [r["databaseId"] for r in result] == [3] and all("d" * 40 in c for c in fake.commands if c[:3] == ("gh", "run", "list")))
    expect("a name that is neither a branch nor a tag is explained", "no branch or tag v1" in said(watch, Fake([[]], tag=""), "v1", 60)[0])
    robot = made(20, "completed", "success", "Dependabot Updates", 9, "dynamic")
    fake = Fake([[robot, green, dict(live, headBranch="v1")]])
    expect("the last run is the newest one of the code, on any branch", fake.last() == 3 and "--branch" not in fake.commands[-1])
    expect("no last run is explained", "no runs yet" in said(Fake([[robot]]).last)[0])
    late = made(6, "completed", "failure", "Lint", 4)
    result, _ = waiting([[green], [green, late]])
    expect("a workflow that appears later is waited for", {r["databaseId"] for r in result} == {2, 6})
    expect("waiting ends when no run appears", "No run appeared" in waiting([[]])[0])
    expect("waiting ends when the time is over", "Still not finished" in waiting([[live]], minutes=1)[0])
    expect("an unpushed commit is noticed", "git push" in waiting([[green]], ahead="b" * 40)[0])

    test = '<testsuite><testcase classname="Cart" name="promo"><failure>expected 90</failure></testcase></testsuite>'
    step = [{"name": "Run tests", "conclusion": "failure"}, {"name": "Upload", "conclusion": "skipped"}]
    broken = [{"databaseId": 9, "name": "Gate", "conclusion": "failure", "steps": step}]
    files = [{"name": "reports", "expired": False, "size_in_bytes": 10}, {"name": "video", "expired": False, "size_in_bytes": BIG_ARTIFACT + 1},
             {"name": "old", "expired": True, "size_in_bytes": 10}]
    fake = Fake([[red]], broken, files, test, log="Gate\tRun tests\t2026-01-01T11:00:00.1Z boom\n")
    code, text = said(report, fake, 1, now)
    expect("failed steps and tests are named", code == 1 and "step: Run tests" in text and "FAILED Cart › promo" in text and "step: Upload" not in text)
    expect("big and expired files are not downloaded", sum(c[:3] == ("gh", "run", "download") for c in fake.commands) == 1 and "skipped, 100 MB" in text)
    code, text = said(report, Fake([[red]], broken, log="Gate\tRun tests\t2026-01-01T11:00:00.1Z \x1b[31mboom\n"), 1, now)
    expect("without test reports the log is shown", code == 1 and "\n  boom\n" in text)
    code, text = said(report, Fake([[red]], [dict(broken[0], steps=[])]), 1, now)
    expect("a job without a machine is told apart", code == 1 and "no free machine" in text and "old node" not in text and "gh run rerun 1 --failed" in text)
    good = [{"databaseId": 9, "name": "Gate", "conclusion": "success", "steps": []}]
    code, text = said(report, Fake([[green]], good, files, test.replace("<failure>expected 90</failure>", "")), 2, now)
    expect("a green run has a report too", code == 0 and "1 test(s) in 1 report(s): 0 failed" in text)
    expect("a running run has no report yet", said(report, Fake([[live]]), 3, now)[0] == 2)

    for name in wrong:
        print(f"FAIL {name}")
    if not wrong:
        print("runs self-test: the overview, the list, starting, waiting, reports and refusals work")
    return 1 if wrong else 0


def main():
    parser = argparse.ArgumentParser(description="Show the CI runs of a branch, wait for them and explain a failure.")
    parser.add_argument("--branch", metavar="NAME", help="a branch or a tag; the current branch by default")
    parser.add_argument("--repo", help="owner/name; from handbook.toml or the current repository by default")
    what = parser.add_mutually_exclusive_group()
    what.add_argument("--watch", action="store_true", help="wait for the runs of the pushed commit, then show the report if they failed")
    what.add_argument("--report", action="store_true", help="explain the last finished run")
    what.add_argument("--list", action="store_true", help="show the last runs of all branches, or of --branch, and choose one of them")
    what.add_argument("--start", action="store_true", help="start CI for the pushed commit after one confirmation, then wait for it")
    parser.add_argument("--run", type=int, metavar="ID", help="explain a certain run, or wait for it with --watch")
    parser.add_argument("--last", action="store_true", help="the newest run of any branch or tag, or of --branch: explain it, or wait for it with --watch")
    parser.add_argument("--compact", action="store_true", help="while waiting: only the running and failed steps")
    parser.add_argument("--minutes", type=int, default=120, help="how long to wait for a run (default 120)")
    parser.add_argument("--limit", type=int, default=10, metavar="N", help="with --list: how many runs to show (default 10)")
    parser.add_argument("--workflow", metavar="NAME", help="with --start: the name or the file of the workflow, when several can be started")
    parser.add_argument("--input", action="append", default=[], metavar="KEY=VALUE", help="with --start: an input of the workflow; can be repeated")
    parser.add_argument("--self-test", action="store_true", help="run the built-in checks and exit")
    args = parser.parse_args()
    if args.self_test:
        return self_test()

    project = Project(args.repo or handbook_config.project().get("repo"))
    if args.compact and not (args.watch or args.start or args.list):
        parser.error("--compact works with --watch, --start and --list")
    if (args.run or args.last) and (args.list or args.start):
        parser.error("--run and --last work with --watch and --report")
    if args.run and args.last:
        parser.error("choose either --run or --last")
    if (args.workflow or args.input) and not args.start:
        parser.error("--workflow and --input work with --start")
    if any(not re.match(r"[^=\s]+=", item) for item in args.input):
        parser.error("--input is written as KEY=VALUE")
    if not 1 <= args.limit <= 100:
        parser.error("--limit is from 1 to 100")
    if args.last:
        args.run = project.last(args.branch)
    if args.run and not args.watch:
        return report(project, args.run, datetime.now(timezone.utc))
    if args.list:
        return choose(project, args.branch, args.limit, args.minutes, args.compact, datetime.now(timezone.utc))
    # With another repository the local branch means nothing, so the branch has to be named.
    branch = args.branch or ("" if args.repo else project.local("branch", "--show-current"))
    if not branch and not args.run:
        parser.error("name the branch or the tag with --branch, or take the newest run with --last")
    if args.start:
        number = start(project, branch, args.workflow, args.input)
        if number is None:
            return 2
        print()
        return outcome(project, watch(project, branch, args.minutes, number, args.compact), True)
    if args.watch:
        return outcome(project, watch(project, branch, args.minutes, args.run, args.compact), True)
    if args.report:
        runs = newest([run for run in project.runs(branch) if run["status"] == "completed"])
        if not runs:
            raise Stop(f"No finished runs on {branch} yet")
        return outcome(project, runs)
    return overview(project, branch, datetime.now(timezone.utc))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as stop:
        print(stop, file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        sys.exit("\nStopped waiting; the run itself goes on.")
