#!/usr/bin/env python3
"""Show the CI runs of a branch in one short command: what runs now, how the last one ended and why it failed.

It works with GitHub Actions, only reads from GitHub and never starts, reruns or cancels anything.
Downloaded reports go to a temporary folder outside the project, so they never get into a commit.

Needs `gh` signed in; the repository comes from handbook.toml or from the clone it is run in.

Usage:
  ./runs.py                  # the current branch: what runs now and how the last run ended
  ./runs.py --watch          # wait for the runs of the pushed commit, then show the result and the report
  ./runs.py --report         # the last finished run: failed steps, failed tests, the end of the log
  ./runs.py --branch main    # another branch, with any of the commands above
  ./runs.py --run 123456789  # the report of a certain run
  ./runs.py --self-test      # check the logic without GitHub

Exit code: 0 when the runs passed, 1 when something failed, 2 when there is nothing to show or the waiting time is over.
"""

import argparse
import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

# handbook_config.py lies one folder above, both in the handbook and in a project the scripts are installed into.
sys.path.append(str(Path(__file__).resolve().parent.parent))
sys.path.append(str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True  # no __pycache__ in the project
import handbook_config  # noqa: E402
import junit_failures  # noqa: E402

FIELDS = "databaseId,status,conclusion,workflowName,event,headSha,displayTitle,createdAt,startedAt,updatedAt,url"
GOOD = ("success", "skipped", "neutral")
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


def newest(runs):
    """The newest run of every workflow: an older one was replaced and says nothing about the code any more.

    Dependabot looks for newer versions on its own schedule, so its runs are not a result of this code either.
    """
    result = {}
    for run in sorted((r for r in runs if r["workflowName"] != "Dependabot Updates"), key=lambda r: r["createdAt"], reverse=True):
        result.setdefault((run["workflowName"], run["event"]), run)
    return list(result.values())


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

    def runs(self, branch, commit=None):
        command = ["gh", "run", "list", "--repo", self.repo, "--branch", branch, "--limit", "30", "--json", FIELDS]
        return json.loads(self.run(*command, *(["--commit", commit] if commit else [])))

    def view(self, number):
        return json.loads(self.run("gh", "run", "view", str(number), "--repo", self.repo, "--json", f"{FIELDS},jobs"))

    def pushed_commit(self, branch):
        """The commit GitHub has for the branch; stops when the local branch has something it does not."""
        remote = json.loads(self.run("gh", "api", f"repos/{self.repo}/branches/{branch}"))["commit"]["sha"]
        if self.local("branch", "--show-current") == branch and self.local("log", "--format=%H", f"{remote}..HEAD"):
            raise Stop("The last commit is not pushed yet, so CI does not know about it: git push")
        return remote


def overview(project, branch, now):
    """What runs now and how the last run ended."""
    runs = project.runs(branch)
    if not runs:
        print(f"{project.repo}, branch {branch}: there are no runs yet.")
        return 2
    print(f"{project.repo}, branch {branch}\n")
    active = [run for run in newest(runs) if run["status"] != "completed"]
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
    if active:
        print("\nWait for the result: add --watch")
    if any(map(failed, done)):
        print("\nWhy it failed: add --report")
        return 1
    return 0 if done else 2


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


def pause(text, start, sleep, clock):
    """Waits until the next question to GitHub; in a terminal the last line keeps showing the time."""
    if not sys.stdout.isatty():
        sleep(POLL_SECONDS)
        return
    try:
        for _ in range(POLL_SECONDS):
            row = f"  {span(clock() - start):>7}  … {text}"
            print("\r\x1b[K" + row[:shutil.get_terminal_size().columns - 1], end="", flush=True)
            sleep(1)
    finally:
        print("\r\x1b[K", end="", flush=True)


def watch(project, branch, minutes, sleep=time.sleep, clock=time.monotonic):
    """Waits until every run of the pushed commit has finished and shows every new step; returns those runs."""
    commit = project.pushed_commit(branch)
    print(f"{project.repo}, branch {branch}, commit {commit[:7]}: waiting for CI", flush=True)
    start, seen, quiet = clock(), {}, False

    def tell(key, text):
        if seen.get(key) != text:
            seen[key] = text
            print(f"  {span(clock() - start):>7}  {text}", flush=True)

    while True:
        runs = newest(project.runs(branch, commit))
        now = []
        for run in runs:
            number, over = run["databaseId"], run["status"] == "completed"
            state = run["conclusion"] if over else run["status"]
            title = f'{run["workflowName"]}: {state.replace("_", " ")}'
            if over and seen.get(number) == title:
                continue
            try:
                jobs = project.view(number)["jobs"]
            except Stop:
                jobs = []  # only the progress is lost; the result comes from the list of runs
            if not over:
                tell(number, title)
            for job in jobs:
                tell(("job", job["databaseId"]), "  " + progress(job))
            if over:
                tell(number, title)
            now += [progress(job) for job in jobs if job["status"] != "completed"]
        done = bool(runs) and all(run["status"] == "completed" for run in runs)
        # One more look, because a second workflow may appear a moment after the first one.
        if done and quiet:
            return runs
        quiet = done
        waited = clock() - start
        if not runs and waited > APPEAR_SECONDS:
            raise Stop(f"No run appeared for {commit[:7]} in {span(waited)}: the workflow may not run on this branch")
        if waited > minutes * 60:
            raise Stop(f"Still not finished after {minutes} min; look later without --watch, or give more time with --minutes")
        idle = "checking that nothing else starts" if done else "waiting for the next job" if runs else "waiting for GitHub to create the run"
        pause("; ".join(now) or idle, start, sleep, clock)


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


def self_test():
    """Checks the decisions on a made-up GitHub."""
    wrong = []
    now = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)

    def made(number, status, conclusion="", workflow="CI", minute=0, event="push", sha="a" * 40):
        moment = f"2026-01-01T11:{minute:02}:00Z"
        return {"databaseId": number, "status": status, "conclusion": conclusion, "workflowName": workflow, "event": event, "headSha": sha,
                "displayTitle": "Add promo\x1b[31m", "createdAt": moment, "startedAt": moment, "updatedAt": "2026-01-01T11:50:00Z", "url": f"https://ci/{number}"}

    class Fake(Project):
        """Answers instead of gh and git; `steps` are the answers to repeated questions about runs."""

        def __init__(self, steps=(), jobs=(), artifacts=(), xml="", ahead="", log=""):
            self.repo, self.steps, self.jobs, self.artifacts, self.xml, self.ahead, self.log = "o/r", list(steps), jobs, artifacts, xml, ahead, log
            self.commands = []

        def run(self, *command):
            self.commands.append(command)
            text = " ".join(command)
            if text.startswith("gh run list"):
                return json.dumps(self.steps.pop(0) if len(self.steps) > 1 else self.steps[0])
            if "/branches/" in text:
                return json.dumps({"commit": {"sha": "a" * 40}})
            if text.startswith("git branch"):
                return "main\n"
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

    screen, ticks = Terminal(), [0]
    with contextlib.redirect_stdout(screen):
        pause("Gate: Run tests", 0, lambda seconds: ticks.__setitem__(0, ticks[0] + seconds), lambda: ticks[0])
    expect("the time goes on in a terminal", "3s  … Gate" in screen.getvalue() and "9s  … Gate" in screen.getvalue() and screen.getvalue().endswith("\r\x1b[K"))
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
        print("runs self-test: the overview, waiting, reports and refusals work")
    return 1 if wrong else 0


def main():
    parser = argparse.ArgumentParser(description="Show the CI runs of a branch, wait for them and explain a failure.")
    parser.add_argument("--branch", help="the current branch by default")
    parser.add_argument("--repo", help="owner/name; from handbook.toml or the current repository by default")
    what = parser.add_mutually_exclusive_group()
    what.add_argument("--watch", action="store_true", help="wait for the runs of the pushed commit, then show the report if they failed")
    what.add_argument("--report", action="store_true", help="explain the last finished run")
    what.add_argument("--run", type=int, metavar="ID", help="explain a certain run")
    parser.add_argument("--minutes", type=int, default=60, help="how long --watch waits (default 60)")
    parser.add_argument("--self-test", action="store_true", help="run the built-in checks and exit")
    args = parser.parse_args()
    if args.self_test:
        return self_test()

    project = Project(args.repo or handbook_config.project().get("repo"))
    if args.run:
        return report(project, args.run, datetime.now(timezone.utc))
    # With another repository the local branch means nothing, so the branch has to be named.
    branch = args.branch or ("" if args.repo else project.local("branch", "--show-current"))
    if not branch:
        parser.error("name the branch with --branch")
    if args.watch:
        runs = watch(project, branch, args.minutes)
    elif args.report:
        runs = newest([run for run in project.runs(branch) if run["status"] == "completed"])
        if not runs:
            raise Stop(f"No finished runs on {branch} yet")
    else:
        return overview(project, branch, datetime.now(timezone.utc))

    now = datetime.now(timezone.utc)
    bad = [run for run in runs if failed(run)]
    if args.watch and not bad:
        print("\n" + "\n".join(f'{line(run, now)}\n  {run["url"]}' for run in runs))
        return 0
    code = 0
    for run in bad or runs:
        print()
        code = max(code, report(project, run["databaseId"], now))
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as stop:
        print(stop, file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        sys.exit("\nStopped waiting; the run itself goes on.")
