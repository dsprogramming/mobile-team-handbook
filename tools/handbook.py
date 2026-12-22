#!/usr/bin/env python3
"""Connect a project to the handbook: copy the script folders it needs, and update them later.

Run it from the project's repository; the scripts come from the handbook clone this file lies in.
Nothing is committed or sent anywhere: the result is ordinary changed files that go through a pull request.

Modules, each of them a folder:
  git    the chain of open pull requests and its merge plan
  ci     the failed tests from downloaded reports
  board  the GitHub board, tasks and bugs from a file
  ios    build, tests and guards for a project with Xcode

The project gets:
  handbook.toml             its settings, edited by people and never changed by `update`
  scripts/handbook/         the copied folders, replaced by `update`
  scripts/handbook/handbook.lock.json   which version is installed and the hash of every file

Usage, from the root of the project:
  python3 ../mobile-team-handbook/tools/handbook.py init --modules git,ci --dry-run
  python3 ../mobile-team-handbook/tools/handbook.py init --modules git,ci
  python3 ../mobile-team-handbook/tools/handbook.py status     # is there something newer; exit code 1 if so
  python3 ../mobile-team-handbook/tools/handbook.py update     # take the newer files, keep the ones changed here
  python3 ../mobile-team-handbook/tools/handbook.py doctor     # tools, access and settings
  python3 tools/handbook.py --self-test                        # in the handbook itself
"""

import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

TOOLS = Path(__file__).resolve().parent
sys.path.append(str(TOOLS))
sys.dont_write_bytecode = True
import handbook_config  # noqa: E402

MODULES = {
    "git": "the chain of open pull requests and its merge plan",
    "ci": "the failed tests from downloaded reports",
    "board": "the GitHub board, tasks and bugs from a file",
    "ios": "build, tests and guards for a project with Xcode",
}
NEEDS_GITHUB = {"git", "board"}
FOLDER = "scripts/handbook"
LOCK = "handbook.lock.json"
# Settings the project owns: created once when missing, never updated.
STARTERS = {"ios": {"config.example.sh": "ios-tools.config", "check-diff.rules": "check-diff.rules", "layers.rules": "layers.rules"}}
COMMANDS = {
    "git": ["python3 {folder}/git/chain.py", "python3 {folder}/git/chain.py --merge-plan"],
    "ci": ["python3 {folder}/ci/junit_failures.py <folder with reports>"],
    "board": ["python3 {folder}/board/create_issues.py --file bugs.md --dry-run", "python3 {folder}/board/board_report.py"],
    "ios": ["{folder}/ios/verify.sh"],
}
REPO = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
BRANCH = re.compile(r"^[A-Za-z0-9_./-]+$")


class Stop(Exception):
    """A problem the person has to solve; its text is the whole message."""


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


def readme(modules, folder):
    """The note that lies next to the copied scripts."""
    lines = ["# Handbook scripts", "",
             "These files are copied from the [Mobile Team Handbook](https://github.com/dsprogramming/mobile-team-handbook).",
             "Do not edit them here: propose the change in the handbook, and the next update brings it to every project.",
             "The settings of this project are in `handbook.toml` in the root of the repository.", ""]
    for module in modules:
        lines += [f"**{module}**: {MODULES[module]}.", "", "```bash", *(c.format(folder=folder) for c in COMMANDS[module]), "```", ""]
    lines += ["How to update: see [connecting a project](https://github.com/dsprogramming/mobile-team-handbook/blob/main/docs/process/connect-a-project.md)."]
    return "\n".join(lines) + "\n"


def wanted(modules, folder, tools=TOOLS):
    """Everything the handbook would install now: {path inside the folder: (content, executable)}."""
    files = {
        "handbook_config.py": ((tools / "handbook_config.py").read_bytes(), False),
        "LICENSE": ((TOOLS.parent / "LICENSE").read_bytes(), False),
        "README.md": (readme(modules, folder).encode(), False),
    }
    for module in modules:
        for path in sorted((tools / module).rglob("*")):
            name = path.name
            if not path.is_file() or "__pycache__" in path.parts or name.startswith((".", "README", "example-")):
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


def version():
    """The version of the handbook clone: the number and the exact commit."""
    number = (TOOLS / "VERSION").read_text(encoding="utf-8").strip()
    out = subprocess.run(["git", "-C", str(TOOLS), "describe", "--always", "--dirty", "--exclude", "*"], capture_output=True, text=True)
    return number, out.stdout.strip() or "unknown"


def apply(root, folder, files, lock, actions):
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
    number, commit = version()
    content = {"version": number, "commit": commit, "files": dict(sorted(known.items()))}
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
    if input("\nWrite these files? [y/N] ").strip().lower() in ("y", "yes"):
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


def init(root, args):
    if (root / handbook_config.NAME).exists():
        raise Stop(f"{handbook_config.NAME} already exists: change the modules in it and run `update`")
    modules = list(dict.fromkeys(m.strip() for m in args.modules.split(",") if m.strip()))
    check_modules(modules)
    folder = PurePosixPath(args.folder or default_folder(root)).as_posix()
    inside(root, folder)

    host, repo = detect_repo(root)
    repo = args.repo or repo
    if not args.repo and host != "github.com" and NEEDS_GITHUB & set(modules):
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

    files, lock = wanted(modules, folder), read_lock(root, folder)
    actions = compare(root, folder, files, lock)
    if "keep" in actions.values():
        show(folder, {n: a for n, a in actions.items() if a == "keep"})
        raise Stop(f"{folder} already has other files with these names: choose another --folder")
    starters = {target: TOOLS / module / source for module in modules for source, target in STARTERS.get(module, {}).items()
                if not inside(root, target).exists()}

    print(f"Connecting {repo or root.name} to the handbook {' '.join(version())}\n")
    print(f"  + add    {handbook_config.NAME}")
    for target in starters:
        print(f"  + add    {target}  fill it in for this project")
    show(folder, actions)
    print("\n" + "\n".join("  | " + line for line in text.splitlines()))
    if not confirm(args):
        return 0
    apply(root, folder, files, lock, actions)
    for target, source in starters.items():
        write(inside(root, target), source.read_bytes())
    write(inside(root, handbook_config.NAME), text.encode())

    print("\nDone. Check the result with `git status` and send it as an ordinary pull request.")
    print("\nFor AGENTS.md or the README of the project:\n")
    print(f"- The scripts in `{folder}` come from the Mobile Team Handbook: do not edit them here.")
    if "git" in modules:
        print(f"- Before a new branch run `python3 {folder}/git/chain.py`: the branch starts from the tip, and its PR targets the tip.")
        print("- Inside a chain write `Related: #N`, not `Closes #N`; the chain is merged from the bottom with merge commits.")
    if "ci" in modules:
        print(f"- To list the failed tests of downloaded reports run `python3 {folder}/ci/junit_failures.py <folder>`.")
    if "ios" in modules:
        print(f"- Before a pull request run `{folder}/ios/verify.sh`.")
    return 0


def update(root, args):
    modules, folder = read_settings(root)
    files, lock = wanted(modules, folder), read_lock(root, folder)
    actions = compare(root, folder, files, lock)
    print(f"Installed: {lock.get('version', 'nothing')} {lock.get('commit', '')}\nHandbook:  {' '.join(version())}\n")
    show(folder, actions)
    kept = "keep" in actions.values()
    if set(actions.values()) <= {"keep"}:
        print("Nothing new to install." if kept else "Everything is up to date.")
    elif confirm(args):
        apply(root, folder, files, lock, actions)
        print("\nDone. Look through `git diff` and send the update as an ordinary pull request.")
    if kept:
        print("\nTo take the handbook version of a kept file, delete the file and run `update` again.")
        print("If the change is useful to others, propose it in the handbook instead of keeping it here.")
    return 1 if kept else 0


def status(root, _args):
    modules, folder = read_settings(root)
    lock = read_lock(root, folder)
    actions = compare(root, folder, wanted(modules, folder), lock)
    print(f"Installed: {lock.get('version', 'nothing')} {lock.get('commit', '')}\nHandbook:  {' '.join(version())}\n")
    show(folder, actions)
    print("There are differences: see them with `update --dry-run`." if actions else "Everything is up to date.")
    return 1 if actions else 0


def doctor(root, _args):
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
    if set(modules) & (NEEDS_GITHUB | {"ci"}):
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
    print("\nThe project is ready." if not failed else "\nFix the lines marked FAIL and run `doctor` again.")
    return 1 if failed else 0


# ---------------------------------------------------------------------------
# Self-test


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
        expect("an unknown module is refused", "Unknown" in str(run("init", "--modules", "git,android", "--yes")))
        expect("a folder outside the project is refused", "Unsafe" in str(run("init", "--modules", "git", "--folder", "../x", "--yes")))

        expect("init works", run("init", "--modules", "git,ios", "--yes") == 0)
        config = handbook_config.load(root)
        expect("the repository comes from origin", config["project"] == {"repo": "example-org/shop", "trunk": "main"})
        expect("only the chosen folders are installed", chain.is_file() and not (base / "ci").exists() and not (base / "board").exists())
        expect("scripts stay executable", os.access(base / "ios/verify.sh", os.X_OK))
        expect("starter settings are created", (root / "ios-tools.config").is_file())
        installed = subprocess.run([sys.executable, "-I", str(chain), "--self-test"], cwd=root, capture_output=True)
        expect("an installed script finds the shared config", installed.returncode == 0)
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
        (root / "handbook.toml").unlink()
        (root / "Scripts").mkdir()
        run("init", "--modules", "ci", "--yes")
        expect("an existing Scripts folder keeps its spelling", handbook_config.load(root)["handbook"]["folder"] == "Scripts/handbook")

    good = handbook_config.parse('[a] # note\nx = "1 # 2" # note\ny = 3\nz = ["p", "q"]\n')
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
        print("handbook self-test: connecting, updating, local changes, unsafe paths and the config parser work")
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
        if name in ("init", "update"):
            command.add_argument("--dry-run", action="store_true", help="show what would change and write nothing")
            command.add_argument("--yes", action="store_true", help="do not ask before writing")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if not args.command:
        parser.error("choose a command: init, status, update or doctor")
    root = handbook_config.find_root(args.root or ".")
    if root is None:
        raise Stop("This is not a Git repository: run the command from the project's folder")
    if root.resolve() == TOOLS.parent:
        raise Stop("This is the handbook itself: run the command from the project's folder")
    return {"init": init, "update": update, "status": status, "doctor": doctor}[args.command](root, args)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as stop:
        sys.exit(str(stop))
