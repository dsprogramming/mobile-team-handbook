#!/usr/bin/env python3
"""Connect a project to the handbook: copy the script folders it needs, and update them later.

This one file is enough to start: it takes the other files it needs from the latest release of the handbook on GitHub.
`init` copies it into the project, so later updates need neither a clone of the handbook nor another download.
Inside a clone of the handbook it uses the files of the clone, which is how a change is tried before its release.
Nothing is committed or sent anywhere: the result is ordinary changed files that go through a pull request.

Modules, each of them a folder:
  git      the chain of open pull requests and its merge plan
  ci       the CI runs of a branch, why they failed, and the failed tests
  board    the GitHub board, tasks and bugs from a file
  ios      build, tests and guards for a project with Xcode
  android  build, tests on a device and guards for a project with Gradle
  vendor   a copy of files from a released tag of another repository, with a check

The project gets:
  handbook.toml             its settings, edited by people and never changed by `update`
  scripts/handbook/         this file, the short command hb and the copied folders, replaced by `update`
  scripts/handbook/handbook.lock.json   which version is installed and the hash of every file

The first time, from the root of the project:
  gh release download --repo dsprogramming/mobile-team-handbook --pattern handbook.py
  python3 handbook.py init --modules git,ci --dry-run
  python3 handbook.py init --modules git,ci

Later:
  python3 scripts/handbook/handbook.py status     # is there something newer; exit code 1 if so
  python3 scripts/handbook/handbook.py update     # take the newer files, keep the ones changed here
  python3 scripts/handbook/handbook.py doctor     # tools, access and settings

In the handbook itself:
  python3 tools/handbook.py --self-test
"""

import argparse
import contextlib
import hashlib
import importlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path, PurePosixPath

TOOLS = Path(__file__).resolve().parent
sys.path.append(str(TOOLS))
sys.dont_write_bytecode = True
try:
    import handbook_config
except ModuleNotFoundError:
    handbook_config = None  # only this file was downloaded, so main() takes the module from the release

HANDBOOK = "dsprogramming/mobile-team-handbook"
# What every project needs, whatever modules it chooses.
BASE = ("tools/VERSION", "tools/handbook.py", "tools/handbook_config.py")
# Short names for the scripts; releases before 0.6.0 do not have it, and going back to them must still work.
SHORT = "tools/hb"

MODULES = {
    "git": "the chain of open pull requests and its merge plan",
    "ci": "the CI runs of a branch, why they failed, and the failed tests",
    "board": "the GitHub board, tasks and bugs from a file",
    "ios": "build, tests and guards for a project with Xcode",
    "android": "build, tests on a device and guards for a project with Gradle",
    "vendor": "a copy of files from a released tag of another repository, with a check",
}
NEEDS_GITHUB = {"git", "board"}
FOLDER = "scripts/handbook"
LOCK = "handbook.lock.json"
# Settings the project owns: created once when missing, never updated.
STARTERS = {"ios": {"config.example.sh": "ios-tools.config", "check-diff.rules": "check-diff.rules", "layers.rules": "layers.rules"},
            "android": {"config.example.sh": "android-tools.config"}}
COMMANDS = {
    "git": ["python3 {folder}/git/chain.py", "python3 {folder}/git/chain.py --merge-plan", "python3 {folder}/git/chain.py --merge-plan --up-to <PR>",
            "python3 {folder}/git/chain.py --merge"],
    "ci": ["python3 {folder}/ci/runs.py", "python3 {folder}/ci/runs.py --watch", "python3 {folder}/ci/runs.py --report",
           "python3 {folder}/ci/runs.py --list", "python3 {folder}/ci/runs.py --start"],
    "board": ["python3 {folder}/board/create_issues.py --file bugs.md --dry-run", "python3 {folder}/board/board_report.py",
              "python3 {folder}/board/set_status.py \"In Review\" <issue or PR>"],
    "ios": ["{folder}/ios/verify.sh"],
    "android": ["{folder}/android/verify.sh", "{folder}/android/device-tests.sh", "{folder}/android/maestro.sh"],
    "vendor": ["python3 {folder}/vendor/vendor.py", "python3 {folder}/vendor/vendor.py --update", "python3 {folder}/vendor/vendor.py --check"],
}
SHORT_EXAMPLES = {"git": "chain", "ci": "ci --watch", "board": "board", "ios": "verify", "android": "verify", "vendor": "vendor"}
REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
BRANCH = re.compile(r"^[A-Za-z0-9_./-]+$")


class Stop(Exception):
    """A problem the person has to solve; its text is the whole message."""


# ---------------------------------------------------------------------------
# Where the files come from


def github(path, raw=False):
    """Reads from GitHub through gh: the parsed answer, or the bytes of a file."""
    accept = "application/vnd.github.raw+json" if raw else "application/vnd.github+json"
    try:
        out = subprocess.run(["gh", "api", path, "-H", f"Accept: {accept}"], capture_output=True)
    except FileNotFoundError:
        raise Stop("gh is not installed: take it from https://cli.github.com and run `gh auth login`") from None
    if out.returncode != 0:
        reason = out.stderr.decode(errors="replace").strip()
        raise Stop(f"GitHub did not answer {path}\n{reason}\nCheck the network and `gh auth status`")
    return out.stdout if raw else json.loads(out.stdout)


def installable(name):
    """Guides and examples stay in the handbook, and hidden files are never copied."""
    return not name.startswith((".", "README", "example-"))


class Clone:
    """The clone of the handbook this file lies in."""

    def __init__(self):
        self.tools = TOOLS
        self.number = (TOOLS / "VERSION").read_text(encoding="utf-8").strip()
        out = subprocess.run(["git", "-C", str(TOOLS), "describe", "--always", "--dirty", "--exclude", "*"], capture_output=True, text=True)
        self.commit = out.stdout.strip() or "unknown"

    def take(self, modules):
        """Everything is already here."""


class Release:
    """One release on GitHub: only the files the project needs are downloaded, into a temporary folder."""

    def __init__(self, ref, temp):
        ref = ref or github(f"repos/{HANDBOOK}/releases/latest")["tag_name"]
        if not BRANCH.match(ref) or ".." in ref:
            raise Stop(f"Not a release: {ref}")
        # One exact commit, so a release that appears meanwhile cannot mix two versions.
        sha = github(f"repos/{HANDBOOK}/commits/{ref}")["sha"]
        tree = github(f"repos/{HANDBOOK}/git/trees/{sha}?recursive=1")["tree"]
        self.blobs = {e["path"]: e for e in tree if e["type"] == "blob" and e["mode"] in ("100644", "100755")}
        self.root = Path(temp)
        self.tools = self.root / "tools"
        missing = [name for name in BASE if name not in self.blobs]
        if missing:
            raise Stop(f"{ref} has no {', '.join(missing)}: choose another release")
        self.download([*BASE, *([SHORT] if SHORT in self.blobs else [])])
        self.number = (self.tools / "VERSION").read_text(encoding="utf-8").strip()
        self.commit = sha[:7]

    def take(self, modules):
        folders = tuple(f"tools/{m}/" for m in modules)
        self.download([p for p in self.blobs if p.startswith(folders) and installable(PurePosixPath(p).name)])

    def download(self, paths):
        def one(path):
            blob = self.blobs[path]
            data = github(f"repos/{HANDBOOK}/git/blobs/{blob['sha']}", raw=True)
            # Git names a file by the hash of its content, so a damaged download cannot get into the project.
            if hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() != blob["sha"]:
                raise Stop(f"{path} was damaged during the download: run the command again")
            write(inside(self.root, path), data, blob["mode"] == "100755")

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(one, paths))


def open_source(release, temp):
    """The clone around this file, or a release when there is no clone or a release is asked for."""
    if not release and TOOLS.name == "tools" and (TOOLS / "VERSION").is_file():
        return Clone()
    return Release(release, temp)


def refuse_older(lock, source, release):
    """An update must not quietly bring back an older version."""
    def parts(text):
        return [int(n) for n in text.split(".")] if re.fullmatch(r"\d+(\.\d+)*", text) else []

    installed = str(lock.get("version", ""))
    if not release and parts(installed) > parts(source.number):
        raise Stop(f"The project has {installed}, which is newer than {source.number}.\n"
                   f"Update your clone of the handbook, or go back on purpose with --release v{source.number}")


# ---------------------------------------------------------------------------
# Files


def digest(data):
    """The hash of a file, the same with Windows line endings, which Git may add on checkout."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def inside(root, relative):
    """The path of a file in the project; refuses anything that would leave it, also through a symbolic link."""
    pure = PurePosixPath(relative)
    if pure.is_absolute() or ".." in pure.parts or "\\" in str(relative) or ":" in str(relative) or not pure.parts:
        raise Stop(f"Unsafe path: {relative}")
    path = root.joinpath(*pure.parts)
    if path.is_symlink() or root.resolve() not in path.resolve().parents:
        raise Stop(f"{relative} is a symbolic link or leads outside the project")
    return path


def readme(modules, folder, number):
    """The note that lies next to the copied scripts."""
    lines = ["# Handbook scripts", "",
             "These files are copied from the [Mobile Team Handbook](https://github.com/dsprogramming/mobile-team-handbook).",
             "Do not edit them here: propose the change in the handbook, and the next update brings it to every project.",
             "The settings of this project are in `handbook.toml` in the root of the repository.", ""]
    for module in modules:
        lines += [f"**{module}**: {MODULES[module]}.", "", "```bash", *(c.format(folder=folder) for c in COMMANDS[module]), "```", ""]
    lines += [f"The short way: `{folder}/hb` lists its commands, such as `{folder}/hb {SHORT_EXAMPLES[modules[0]]}`.", ""]
    lines += ["How to take a newer version:", "", "```bash", f"python3 {folder}/handbook.py update", "```", "",
              "More: [connecting a project](https://github.com/dsprogramming/mobile-team-handbook/blob/main/docs/process/connect-a-project.md).", "",
              "## License", "",
              "Copyright (c) 2026 Oleksandr Abakumov.",
              "The scripts are under the [PolyForm Noncommercial License 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0), "
              "the other files under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/legalcode).",
              "They are free for noncommercial use, including volunteer projects; an organization's regular commercial work needs a permission.",
              f"All the terms: [LICENSE of the handbook {number}](https://github.com/{HANDBOOK}/blob/v{number}/LICENSE)."]
    return "\n".join(lines) + "\n"


def wanted(modules, folder, source):
    """Everything the handbook would install now: {path inside the folder: (content, executable)}."""
    source.take(modules)
    tools = source.tools
    files = {
        "handbook.py": ((tools / "handbook.py").read_bytes(), True),
        "handbook_config.py": ((tools / "handbook_config.py").read_bytes(), False),
        # Links to the terms instead of a second LICENSE, which would look like the license of the project.
        "README.md": (readme(modules, folder, source.number).encode(), False),
    }
    short = source.tools / PurePosixPath(SHORT).name
    if short.is_file():
        files[short.name] = (short.read_bytes(), True)
    for module in modules:
        for path in sorted((tools / module).rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts or not installable(path.name):
                continue
            files[f"{module}/{path.relative_to(tools / module).as_posix()}"] = (path.read_bytes(), os.access(path, os.X_OK))
    return files


def write(path, data, executable=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    if executable:
        path.chmod(path.stat().st_mode | 0o111)


# ---------------------------------------------------------------------------
# The project


def read_settings(root):
    """The modules and the folder from handbook.toml, checked."""
    if not (root / handbook_config.NAME).is_file():
        raise Stop(f"No {handbook_config.NAME} here: connect the project with `init` first")
    settings = handbook_config.load(root).get("handbook", {})
    modules, folder = settings.get("modules"), settings.get("folder", FOLDER)
    check_modules(modules if isinstance(modules, list) else [])
    if not isinstance(folder, str):
        raise Stop("folder in handbook.toml must be a text")
    inside(root, folder)
    return modules, folder


def check_modules(modules):
    unknown = [m for m in modules if m not in MODULES]
    if unknown or not modules:
        raise Stop(f"Unknown or missing modules: {', '.join(map(str, unknown)) or 'none given'}. Choose from {', '.join(MODULES)}")


def read_lock(root, folder):
    path = inside(root, f"{folder}/{LOCK}")
    if not path.is_file():
        return {"files": {}}
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
        files = lock["files"]
        if not all(isinstance(k, str) and isinstance(v, str) for k, v in files.items()):
            raise TypeError
        return lock
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Stop(f"{folder}/{LOCK} is damaged: restore it from Git") from None


def compare(root, folder, files, lock):
    """Decides what to do with every file: returns {path: add | update | remove | keep}, without the files that are the same.

    "keep" means that the file was changed in the project, so the handbook does not touch it.
    """
    actions = {}
    for name, (data, _) in files.items():
        path = inside(root, f"{folder}/{name}")
        if not path.exists():
            actions[name] = "add"
        elif not path.is_file():
            raise Stop(f"{folder}/{name} is a folder, but the handbook has a file there")
        elif digest(path.read_bytes()) != digest(data):
            actions[name] = "update" if digest(path.read_bytes()) == lock["files"].get(name) else "keep"
    for name, known in lock["files"].items():
        path = inside(root, f"{folder}/{name}")
        if name not in files and path.is_file():
            actions[name] = "remove" if digest(path.read_bytes()) == known else "keep"
    return actions


def apply(root, folder, files, lock, actions, source):
    """Writes the files and the lock."""
    known = dict(lock["files"])
    for name, (data, executable) in files.items():
        action = actions.get(name)
        if action in ("add", "update"):
            write(inside(root, f"{folder}/{name}"), data, executable)
        if action != "keep":
            known[name] = digest(data)
    for name in lock["files"]:
        if name not in files and actions.get(name) != "keep":
            if actions.get(name) == "remove":
                inside(root, f"{folder}/{name}").unlink()
            known.pop(name, None)
    content = {"version": source.number, "commit": source.commit, "files": dict(sorted(known.items()))}
    write(inside(root, f"{folder}/{LOCK}"), (json.dumps(content, indent=2) + "\n").encode())


def show(folder, actions):
    signs = {"add": "+ add   ", "update": "~ update", "remove": "- remove", "keep": "! keep  "}
    for name, action in sorted(actions.items()):
        note = "  changed in this project, not touched" if action == "keep" else ""
        print(f"  {signs[action]} {folder}/{name}{note}")


def confirm(args):
    """Asks before writing; --yes answers in advance, --dry-run never writes."""
    if args.dry_run:
        print("\nDry run: nothing was changed.")
        return False
    if args.yes:
        return True
    if not sys.stdin.isatty():
        raise Stop("Nothing was changed: there is nobody to ask, so repeat with --yes")
    print()
    while (said := input("Write these files? [y/n] ").strip().lower()) not in ("y", "yes", "n", "no"):
        print("I do not know this answer: type y or n.")
    if said in ("y", "yes"):
        return True
    print("Nothing was changed.")
    return False


# ---------------------------------------------------------------------------
# Commands


def git_out(root, *args):
    out = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return out.stdout.strip() if out.returncode == 0 else ""


def detect_repo(root):
    """Returns (host, owner/name) from the origin remote, or empty strings."""
    url = git_out(root, "remote", "get-url", "origin")
    match = re.match(r"^(?:[a-z+]+://(?:[^@/]*@)?|[^@/:]+@)([^/:]+)(?::\d+)?[/:](.+?)(?:\.git)?/?$", url)
    return (match.group(1).lower(), match.group(2)) if match else ("", "")


def default_folder(root):
    """scripts/handbook, or Scripts/handbook when the project already spells the folder that way.

    macOS does not tell the two apart and Linux does, so a second spelling would split the folder in CI.
    """
    first, rest = FOLDER.split("/", 1)
    spelled = [p.name for p in root.iterdir() if p.is_dir() and p.name.lower() == first]
    return f"{spelled[0]}/{rest}" if spelled and first not in spelled else FOLDER


def init(root, args, source):
    if (root / handbook_config.NAME).exists():
        raise Stop(f"{handbook_config.NAME} already exists: change the modules in it and run `update`")
    modules = list(dict.fromkeys(m.strip() for m in args.modules.split(",") if m.strip()))
    check_modules(modules)
    folder = PurePosixPath(args.folder or default_folder(root)).as_posix()
    inside(root, folder)

    host, repo = detect_repo(root)
    repo = args.repo or repo
    if not args.repo and host != "github.com" and NEEDS_GITHUB & set(modules):
        if not git_out(root, "remote", "get-url", "origin"):
            raise Stop("The project has no origin remote yet: create the repository on GitHub first, or name it with --repo <owner>/<name>")
        raise Stop(f"origin is on {host or 'an unknown host'}, and the modules git and board work only with GitHub.\n"
                   "Install the others, or name the GitHub repository with --repo <owner>/<name>")
    if repo and not REPO.match(repo) and (args.repo or host == "github.com"):
        raise Stop(f"Not an owner/name: {repo}")
    head = git_out(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    trunk = args.trunk or (head.split("/", 1)[1] if "/" in head else "main")
    if not BRANCH.match(trunk):
        raise Stop(f"Not a branch name: {trunk}")

    config = ["# Settings for the handbook scripts. A command line option always wins over this file.", "",
              "[handbook]",
              "# The folders to install; after changing the list run `handbook.py update`.",
              f"modules = [{', '.join(json.dumps(m) for m in modules)}]",
              f"folder = {json.dumps(folder)}", "",
              "[project]"]
    if repo and REPO.match(repo):
        config.append(f'repo = "{repo}"')
    config.append(f'trunk = "{trunk}"')
    if args.board:
        config.append(f"board = {args.board}")
    elif "board" in modules:
        config += ["# The number from github.com/orgs/<owner>/projects/<number>.", "# board = 1",
                   "# Only when the board belongs to somebody other than the owner of the repository.", '# board_owner = "example-org"']
    text = "\n".join(config) + "\n"
    handbook_config.parse(text)

    files, lock = wanted(modules, folder, source), read_lock(root, folder)
    actions = compare(root, folder, files, lock)
    if "keep" in actions.values():
        show(folder, {n: a for n, a in actions.items() if a == "keep"})
        raise Stop(f"{folder} already has other files with these names: choose another --folder")
    starters = {target: source.tools / module / name for module in modules for name, target in STARTERS.get(module, {}).items()
                if not inside(root, target).exists()}

    print(f"Connecting {repo or root.name} to the handbook {source.number} {source.commit}\n")
    print(f"  + add    {handbook_config.NAME}")
    for target in starters:
        print(f"  + add    {target}  fill it in for this project")
    show(folder, actions)
    print("\n" + "\n".join("  | " + line for line in text.splitlines()))
    if not confirm(args):
        return 0
    apply(root, folder, files, lock, actions, source)
    for target, path in starters.items():
        write(inside(root, target), path.read_bytes())
    write(inside(root, handbook_config.NAME), text.encode())

    # The downloaded file has done its work: the project now has its own copy.
    own = Path(__file__).resolve()
    if own.parent == root.resolve() and not git_out(root, "ls-files", "--", own.name):
        own.unlink()
        print(f"\n{own.name} moved to {folder}/{own.name}")

    print("\nDone. Check the result with `git status` and send it as an ordinary pull request.")
    print("\nFor AGENTS.md or the README of the project:\n")
    print(f"- The scripts in `{folder}` come from the Mobile Team Handbook: do not edit them here, take a newer version with `python3 {folder}/handbook.py update`.")
    if "git" in modules:
        print(f"- Before a new branch run `python3 {folder}/git/chain.py`: the branch starts from the tip, and its PR targets the tip.")
        print("- Inside a chain write `Related: #N`, not `Closes #N`; the chain is merged from the bottom with merge commits.")
    if "ci" in modules:
        print(f"- To list the failed tests of downloaded reports run `python3 {folder}/ci/junit_failures.py <folder>`.")
    if "ios" in modules:
        print(f"- Before a pull request run `{folder}/ios/verify.sh`.")
    if "vendor" in modules:
        print(f"- The files listed in `vendor.lock.json` come from another repository: do not edit them here, change `tag` in `handbook.toml` and run `python3 {folder}/vendor/vendor.py --update`.")
    return 0


def update(root, args, source):
    modules, folder = read_settings(root)
    lock = read_lock(root, folder)
    refuse_older(lock, source, args.release)
    files = wanted(modules, folder, source)
    actions = compare(root, folder, files, lock)
    print(f"Installed: {lock.get('version', 'nothing')} {lock.get('commit', '')}\nHandbook:  {source.number} {source.commit}\n")
    show(folder, actions)
    kept = "keep" in actions.values()
    if set(actions.values()) <= {"keep"}:
        print("Nothing new to install." if kept else "Everything is up to date.")
    elif confirm(args):
        apply(root, folder, files, lock, actions, source)
        print(f"\nWhat changed: https://github.com/{HANDBOOK}/releases")
        if isinstance(source, Release) and actions.get("handbook.py") == "update":
            # This run still followed the rules of the old handbook.py, so the new one, which was just accepted, finishes the work.
            # It shows its own list and asks again.
            print("handbook.py itself is newer now and checks what else has changed:\n", flush=True)
            command = [sys.executable, str(inside(root, f"{folder}/handbook.py")), "update", "--root", str(root)]
            command += ["--release", args.release] if args.release else []
            return subprocess.run(command + (["--yes"] if args.yes else [])).returncode
        print("Done. Look through `git diff` and send the update as an ordinary pull request.")
    if kept:
        print("\nTo take the handbook version of a kept file, delete the file and run `update` again.")
        print("If the change is useful to others, propose it in the handbook instead of keeping it here.")
    return 1 if kept else 0


def status(root, args, source):
    modules, folder = read_settings(root)
    lock = read_lock(root, folder)
    refuse_older(lock, source, args.release)
    actions = compare(root, folder, wanted(modules, folder, source), lock)
    print(f"Installed: {lock.get('version', 'nothing')} {lock.get('commit', '')}\nHandbook:  {source.number} {source.commit}\n")
    show(folder, actions)
    print("There are differences: see them with `update --dry-run`." if actions else "Everything is up to date.")
    return 1 if actions else 0


def doctor(root, _args, _source):
    modules, folder = read_settings(root)
    settings = handbook_config.load(root).get("project", {})
    failed = False

    def check(name, good, fix):
        nonlocal failed
        failed = failed or not good
        print(f"  {'ok  ' if good else 'FAIL'} {name}" + ("" if good else f": {fix}"))

    def works(*command):
        try:
            return subprocess.run(command, capture_output=True, text=True, cwd=root).returncode == 0
        except FileNotFoundError:
            return False

    check("handbook.toml is readable", True, "")
    check("python3 is 3.9 or newer", sys.version_info >= (3, 9), "install a newer Python")
    lock = read_lock(root, folder)
    missing = [n for n in lock["files"] if not inside(root, f"{folder}/{n}").is_file()]
    check("the installed files are in place", bool(lock["files"]) and not missing, "run `update`")
    installed = shutil.which("gh") is not None
    check("gh is installed", installed, "https://cli.github.com")
    if installed:
        signed = works("gh", "auth", "status")
        check("gh is signed in", signed, "gh auth login")
        repo = str(settings.get("repo", ""))
        if signed and NEEDS_GITHUB & set(modules):
            check(f"the repository {repo or '(not set)'} opens", bool(REPO.match(repo)) and works("gh", "repo", "view", repo),
                  "check repo in handbook.toml and your access")
    if "board" in modules:
        check("the board number is set", isinstance(settings.get("board"), int), "add board = <number> to [project]")
    if "ios" in modules:
        check("xcodebuild is available", works("xcodebuild", "-version"), "install Xcode")
        config = root / "ios-tools.config"
        filled = config.is_file() and "MyApp" not in re.sub(r"(?m)^\s*#.*$", "", config.read_text(encoding="utf-8"))
        check("ios-tools.config is filled in", filled, "set the project and the scheme")
    if "android" in modules:
        check("the Gradle wrapper is in the root", (root / "gradlew").is_file(), "run `gradle wrapper` in the root of the project")
        check("android-tools.config is in place", (root / "android-tools.config").is_file(), f"copy {folder}/android/config.example.sh to it")
    if "vendor" in modules:
        check("a source of copied files is set", any(name.startswith("vendor-") for name in handbook_config.load(root)), "add a [vendor-<name>] section to handbook.toml")
    print("\nThe project is ready." if not failed else "\nFix the lines marked FAIL and run `doctor` again.")
    return 1 if failed else 0


# ---------------------------------------------------------------------------
# Self-test


FAKE_GH = """#!{python}
import json, pathlib, sys
here = pathlib.Path(__file__).parent
if sys.argv[1] != "api":
    sys.exit(0)
path = sys.argv[2]
with open(here / "asked", "a") as log:
    log.write(path + "\\n")
answers = json.loads((here / "answers.json").read_text())
if path not in answers:
    sys.exit("HTTP 404")
sys.stdout.buffer.write(bytes.fromhex(answers[path]))
"""


def test_releases(temp, expect):
    """A computer that has only handbook.py: connects a project and updates it from releases of a made-up GitHub."""
    fake, root = temp / "bin", temp / "app"
    fake.mkdir()
    write(fake / "gh", FAKE_GH.format(python=sys.executable).encode(), executable=True)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "remote", "add", "origin", "git@github.com:example-org/shop.git"], check=True)
    environment = {**os.environ, "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}"}
    api, answers = f"repos/{HANDBOOK}", {}

    def publish(number, changes):
        """Makes the current files, with some of them changed, the latest release."""
        files = {f"tools/{p.relative_to(TOOLS).as_posix()}": p for p in TOOLS.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
        tree = []
        for name, path in files.items():
            data = {"tools/VERSION": f"{number}\n".encode(), **changes}.get(name, path.read_bytes())
            sha = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
            answers[f"{api}/git/blobs/{sha}"] = data.hex()
            tree.append({"path": name, "type": "blob", "mode": "100755" if os.access(path, os.X_OK) else "100644", "sha": sha})
        commit = digest(number.encode())[:40]
        for path, answer in ((f"{api}/releases/latest", {"tag_name": f"v{number}"}), (f"{api}/commits/v{number}", {"sha": commit}),
                             (f"{api}/git/trees/{commit}?recursive=1", {"tree": tree})):
            answers[path] = json.dumps(answer).encode().hex()
        (fake / "answers.json").write_text(json.dumps(answers))

    def run(script, *command):
        return subprocess.run([sys.executable, "-I", str(script), *command], cwd=root, env=environment, capture_output=True, text=True)

    first, base = root / "handbook.py", root / FOLDER
    installed, chain, lock_path = base / "handbook.py", base / "git/chain.py", base / LOCK
    shutil.copy(TOOLS / "handbook.py", first)
    (fake / "answers.json").write_text("{}")
    expect("without a release nothing is written", run(first, "init", "--modules", "git", "--yes").returncode != 0 and not base.exists())

    publish("5.0.0", {})
    expect("a dry run keeps the downloaded file", run(first, "init", "--modules", "git", "--dry-run").returncode == 0 and first.exists())
    expect("one file is enough to connect", run(first, "init", "--modules", "git", "--yes").returncode == 0 and chain.is_file())
    expect("the downloaded file moves into the project", not first.exists() and os.access(installed, os.X_OK))
    expect("the lock names the release", json.loads(lock_path.read_text())["version"] == "5.0.0")
    asked = (fake / "asked").read_text().split()
    boards = [e["sha"] for e in json.loads(bytes.fromhex(answers[next(a for a in answers if "/trees/" in a)]))["tree"] if "/board/" in e["path"]]
    expect("files of other modules are not downloaded", not any(sha in path for sha in boards for path in asked))
    expect("the installed copy sees no news", run(installed, "status").returncode == 0)

    # The new handbook.py writes another README, which only the new one can know.
    newer = (TOOLS / "handbook.py").read_bytes().replace(b'"# Handbook scripts"', b'"# New title"')
    publish("5.10.0", {"tools/git/chain.py": b"new\n", "tools/handbook.py": newer})
    expect("the installed copy sees a new release", run(installed, "status").returncode == 1)
    updated = run(installed, "update", "--yes")
    expect("the installed copy updates the project", updated.returncode == 0 and chain.read_bytes() == b"new\n")
    expect("a new handbook.py finishes the update by its own rules", (base / "README.md").read_text().startswith("# New title"))
    expect("one update leaves nothing to do", run(installed, "status").returncode == 0)
    expect("the installed copy updates itself", installed.read_bytes() == newer)

    publish("5.9.0", {})
    expect("an older release is refused", "newer than 5.9.0" in run(installed, "update", "--yes").stderr and chain.read_bytes() == b"new\n")
    expect("an older release can be chosen", run(installed, "update", "--release", "v5.0.0", "--yes").returncode == 0
           and json.loads(lock_path.read_text())["version"] == "5.0.0")

    publish("6.0.0", {"tools/git/chain.py": b"good\n"})
    before = chain.read_bytes()
    for path in answers:
        if answers[path] == b"good\n".hex():
            answers[path] = b"evil\n".hex()
    (fake / "answers.json").write_text(json.dumps(answers))
    expect("a damaged download changes nothing", "damaged" in run(installed, "update", "--yes").stderr and chain.read_bytes() == before)


def self_test():
    """Connects and updates throwaway repositories; needs only git."""
    failed = []

    def expect(name, condition):
        if not condition:
            failed.append(name)

    def run(*command):
        """Runs a command quietly and returns its exit code, or the text of a Stop."""
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                return main([*command, "--root", str(root)])
            except Stop as stop:
                return str(stop)

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp, "app")
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        subprocess.run(["git", "-C", str(root), "remote", "add", "origin", "git@github.com:example-org/shop.git"], check=True)
        base = root / FOLDER
        chain, lock_path = base / "git/chain.py", base / LOCK

        run("init", "--modules", "git", "--dry-run")
        expect("a dry run writes nothing", not (root / "handbook.toml").exists() and not base.exists())
        expect("an unknown module is refused", "Unknown" in str(run("init", "--modules", "git,windows", "--yes")))
        expect("a folder outside the project is refused", "Unsafe" in str(run("init", "--modules", "git", "--folder", "../x", "--yes")))

        expect("init works", run("init", "--modules", "git,ios", "--yes") == 0)
        config = handbook_config.load(root)
        expect("the repository comes from origin", config["project"] == {"repo": "example-org/shop", "trunk": "main"})
        expect("only the chosen folders are installed", chain.is_file() and not (base / "ci").exists() and not (base / "board").exists())
        note = (base / "README.md").read_text()
        expect("the terms are linked, not copied", "/LICENSE)" in note and "polyformproject.org" in note and not (base / "LICENSE").exists())
        expect("scripts stay executable", os.access(base / "ios/verify.sh", os.X_OK))
        expect("starter settings are created", (root / "ios-tools.config").is_file())
        installed = subprocess.run([sys.executable, "-I", str(chain), "--self-test"], cwd=root, capture_output=True)
        expect("an installed script finds the shared config", installed.returncode == 0)
        inner = root / "app/src"
        inner.mkdir(parents=True)

        def short(*command):
            out = subprocess.run([str(base / "hb"), *command], cwd=inner, capture_output=True, text=True)
            return out.returncode, out.stdout + out.stderr

        expect("hb starts a script from any folder and passes its options", short("chain", "--self-test")[0] == 0)
        expect("hb lists only what is installed", "merge " in short()[1] and "--watch" not in short()[1])
        expect("hb names the missing module", short("ci")[0] == 2 and 'no module "ci"' in short("ci")[1])
        expect("hb refuses an unknown command", short("merg")[0] == 2)
        expect("a second init is refused", "already exists" in str(run("init", "--modules", "git", "--yes")))
        expect("status is clean after init", run("status") == 0)

        original = chain.read_bytes()
        chain.write_bytes(original.replace(b"\n", b"\r\n"))
        expect("Windows line endings are not a change", run("status") == 0)

        # An older version: the file and its hash in the lock both differ from the handbook.
        lock = json.loads(lock_path.read_text())
        chain.write_bytes(b"old\n")
        (base / "git/gone.py").write_bytes(b"gone\n")
        lock["files"].update({"git/chain.py": digest(b"old\n"), "git/gone.py": digest(b"gone\n")})
        lock_path.write_text(json.dumps(lock))
        (root / "ios-tools.config").write_text("mine\n")
        expect("status sees an update", run("status") == 1)
        expect("update works", run("update", "--yes") == 0)
        expect("update replaces an old file", chain.read_bytes() == original)
        expect("update removes a file the handbook dropped", not (base / "git/gone.py").exists())
        expect("update leaves the project's settings alone", (root / "ios-tools.config").read_text() == "mine\n")

        chain.write_bytes(b"my change\n")
        expect("a local change is reported", run("update", "--yes") == 1)
        expect("a local change is kept", chain.read_bytes() == b"my change\n")
        chain.unlink()
        expect("a deleted file is restored", run("update", "--yes") == 0 and chain.read_bytes() == original)

        text = (root / "handbook.toml").read_text()
        (root / "handbook.toml").write_text(text.replace('["git", "ios"]', '["git", "ci"]'))
        run("update", "--yes")
        expect("modules can be swapped", (base / "ci/junit_failures.py").is_file() and not (base / "ios/verify.sh").exists())

        victim = Path(temp, "victim")
        victim.write_bytes(b"x")
        lock = json.loads(lock_path.read_text())
        lock["files"]["../../../victim"] = digest(b"x")
        lock_path.write_text(json.dumps(lock))
        expect("a lock cannot reach outside the project", "Unsafe" in str(run("update", "--yes")) and victim.exists())

        subprocess.run(["git", "-C", str(root), "remote", "set-url", "origin", "https://user@gitlab.com/group/sub/shop.git"], check=True)
        shutil.rmtree(base)
        (root / "handbook.toml").unlink()
        expect("GitLab is refused for the chain", "only with GitHub" in str(run("init", "--modules", "git", "--yes")))
        expect("GitLab is fine for reports", run("init", "--modules", "ci", "--yes") == 0)

        shutil.rmtree(root / "scripts")
        subprocess.run(["git", "-C", str(root), "remote", "remove", "origin"], check=True)
        (root / "handbook.toml").unlink()
        expect("a project without origin is told what to do", "no origin remote yet" in str(run("init", "--modules", "git", "--yes")))
        expect("a project without origin can name its repository", run("init", "--modules", "git", "--repo", "example-org/shop", "--yes") == 0)
        shutil.rmtree(root / "scripts")
        (root / "handbook.toml").unlink()
        (root / "Scripts").mkdir()
        run("init", "--modules", "ci", "--yes")
        expect("an existing Scripts folder keeps its spelling", handbook_config.load(root)["handbook"]["folder"] == "Scripts/handbook")

    with tempfile.TemporaryDirectory() as temp:
        test_releases(Path(temp), expect)

    good = handbook_config.parse('[a] # note\nx = "1 # 2" # note\ny = 3\nz = ["p", "q"]\n')
    long = handbook_config.parse('[a]\nx = [ # note\n  "p # 1", # "no"\n  # note\n  "q -> r]",\n]\ny = ["s",\n  "t"]\nz = 1\n')
    expect("a list may take several lines", long == {"a": {"x": ["p # 1", "q -> r]"], "y": ["s", "t"], "z": 1}})
    expect("the config parser reads its subset", good == {"a": {"x": "1 # 2", "y": 3, "z": ["p", "q"]}})
    for bad in ("x = 1", "[a]\nx = yes", '[a]\nx = "1', "[a]\nx = 1\nx = 2", "[a]\nx = 01"):
        try:
            handbook_config.parse(bad)
            failed.append(f"the config parser accepts {bad!r}")
        except ValueError:
            pass

    for name in failed:
        print(f"FAIL {name}")
    if not failed:
        print("handbook self-test: connecting, updating, releases, local changes, unsafe paths and the config parser work")
    return 1 if failed else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Connect a project to the handbook and keep its scripts up to date.")
    parser.add_argument("--self-test", action="store_true", help="check the logic on throwaway repositories")
    commands = parser.add_subparsers(dest="command")
    for name, text in (("init", "connect this project"), ("update", "take newer files from the handbook"),
                       ("status", "show what differs; exit code 1 when something does"), ("doctor", "check tools, access and settings")):
        command = commands.add_parser(name, help=text)
        command.add_argument("--root", help="the project; the current Git repository by default")
        if name == "init":
            command.add_argument("--modules", required=True, help=f"comma-separated: {', '.join(MODULES)}")
            command.add_argument("--folder", help=f"where to put the scripts (default: {FOLDER})")
            command.add_argument("--repo", help="owner/name; from the origin remote by default")
            command.add_argument("--trunk", help="the main branch; from the origin remote by default")
            command.add_argument("--board", type=int, help="board number from its address")
        if name != "doctor":
            command.add_argument("--release", help="a certain release, such as v0.2.0; the latest one by default")
        if name in ("init", "update"):
            command.add_argument("--dry-run", action="store_true", help="show what would change and write nothing")
            command.add_argument("--yes", action="store_true", help="do not ask before writing")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.command:
        parser.error("choose a command: init, status, update or doctor")
    with tempfile.TemporaryDirectory() as temp:
        return connect(args, temp)


def connect(args, temp):
    """Finds the project and the source of the files, and runs the command."""
    global handbook_config
    release, source = getattr(args, "release", None), None
    if handbook_config is None:
        source = open_source(release, temp)
        sys.path.append(str(source.tools))
        handbook_config = importlib.import_module("handbook_config")
    root = handbook_config.find_root(args.root or ".")
    if root is None:
        raise Stop("This is not a Git repository: run the command from the project's folder")
    if source is None and args.command != "doctor":
        source = open_source(release, temp)
    if isinstance(source, Clone) and root.resolve() == TOOLS.parent:
        raise Stop("This is the handbook itself: run the command from the project's folder")
    return {"init": init, "update": update, "status": status, "doctor": doctor}[args.command](root, args, source)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as stop:
        sys.exit(str(stop))
