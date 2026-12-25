#!/usr/bin/env python3
"""Keep files of another repository as a copy in this one: from one released tag, with a check that the copy is still that tag.

It fits an API contract, JSON schemas, fixtures or a specification that several applications share.
The project builds and tests with its own copy, so it needs neither the network nor the other repository.
The guide compares this way with a monorepo, a package and a Git submodule: docs/process/shared-files.md in the handbook.

The settings are in handbook.toml, one section for each source; the name after vendor- is yours:
  [vendor-contract]
  source = "https://github.com/example-org/shop-contracts"
  tag = "v1.0.0"
  copy = [
    "contract -> Specification/contract",
    "examples/orders.json -> Tests/Fixtures/orders.json",
  ]

The source is an address Git can read, or a path to a clone; the left side of the arrow is a folder or a file in it, and the right side is a place in this project.
A folder on the right side belongs to the copy: a file that did not come from the source is a mistake there.
vendor.lock.json remembers the exact commit and the hash of every file; it goes into the commit together with the copy.

Usage:
  ./vendor.py                # what is copied and whether anybody changed it here; works without a network
  ./vendor.py --update       # take the files of the tag from handbook.toml; a copy changed by hand stops it before anything is written
  ./vendor.py --check        # compare the copy with the tag itself; made for CI
  ./vendor.py --update --from contract=../shop-contracts   # the same tag from a clone on this computer, without a network
  ./vendor.py --self-test    # check the logic on made-up repositories

Nothing is committed: the result is ordinary changed files that go through a pull request.

Exit code: 0 when the copy is right, 1 when it differs, 2 when the check could not be done.
"""

import argparse
import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

# handbook.py and handbook_config.py lie one folder above, both in the handbook and in a project the scripts are installed into.
sys.path.append(str(Path(__file__).resolve().parent.parent))
sys.dont_write_bytecode = True  # no __pycache__ in the project
import handbook_config  # noqa: E402
from handbook import Stop, digest, inside, write  # noqa: E402

LOCK = "vendor.lock.json"
PREFIX = "vendor-"
TAG = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.+/-]*$")
ADDRESS = re.compile(r"^([a-z]+://|[A-Za-z0-9_.-]+@[A-Za-z0-9_.-]+:)")
FILE_MODES = ("100644", "100755")
JUNK = {".DS_Store"}


def git(*command, data=None):
    """Runs git away from the project: a Git hook sets GIT_DIR, and without this the project's own repository would be used."""
    environment = {key: value for key, value in os.environ.items() if key not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    # Nobody can answer a question about a password in CI, so a private source fails there instead of waiting.
    environment["GIT_TERMINAL_PROMPT"] = "0"
    try:
        out = subprocess.run(["git", *command], input=data, capture_output=True, env=environment)
    except FileNotFoundError:
        raise Stop("git is not installed") from None
    if out.returncode != 0:
        raise Stop(out.stderr.decode(errors="replace").strip() or f"git {command[0]} failed")
    return out.stdout


# ---------------------------------------------------------------------------
# Settings and the lock file


def read_settings(root):
    """{name: {source, tag, copy}} from handbook.toml, checked; `copy` is a list of pairs (from, to)."""
    result = {}
    for section, values in handbook_config.load(root).items():
        if not section.startswith(PREFIX):
            continue
        name, source, tag, copy = section[len(PREFIX):], values.get("source"), values.get("tag"), values.get("copy")
        if not isinstance(source, str) or not source or source.startswith("-"):
            raise Stop(f"[{section}] needs source = \"<address or path of the repository>\"")
        if not isinstance(tag, str) or not TAG.match(tag):
            raise Stop(f"[{section}] needs tag = \"<released tag>\", for example \"v1.0.0\"")
        if not isinstance(copy, list) or not copy:
            raise Stop(f"[{section}] needs copy = [\"<from> -> <to>\"]")
        pairs = []
        for item in copy:
            sides = [side.strip().rstrip("/") for side in item.split("->")]
            if len(sides) != 2 or not all(sides):
                raise Stop(f"[{section}] copy is written as \"<from> -> <to>\", got: {item}")
            inside(root, sides[1])
            if PurePosixPath(sides[1]).parts[0].lower() == ".git":
                raise Stop(f"[{section}] cannot write into .git")
            pairs.append(tuple(sides))
        result[name] = {"source": source, "tag": tag, "copy": pairs}
    return result


def read_lock(root):
    path = root / LOCK
    if not path.is_file():
        return {}
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
        for entry in lock.values():
            if not all(isinstance(entry[key], str) for key in ("source", "tag", "commit")) or not isinstance(entry["copy"], list):
                raise ValueError
            for name in entry["files"]:
                inside(root, name)
        return lock
    except (ValueError, KeyError, TypeError, AttributeError):
        raise Stop(f"{LOCK} is damaged: restore it from Git") from None


def written(pairs):
    return [f"{source} -> {target}" for source, target in pairs]


# ---------------------------------------------------------------------------
# The source


def fetch(root, name, wanted, clone=None):
    """The commit of the tag and its files as {path in the project: (bytes, executable)}."""
    source = clone or wanted["source"]
    if not ADDRESS.match(source):
        source = str((Path.cwd() if clone else root) / Path(source).expanduser())
    with tempfile.TemporaryDirectory(prefix="vendor-") as temp:
        git("init", "-q", "--bare", temp)
        tag = f'refs/tags/{wanted["tag"]}'
        try:
            git("-C", temp, "fetch", "-q", "--no-tags", "--depth", "1", "--", source, f"{tag}:{tag}")
        except Stop as stop:
            raise Stop(f'{name}: cannot take the tag {wanted["tag"]} from {source}\n{stop}') from None
        commit = git("-C", temp, "rev-parse", f"{tag}^{{commit}}").decode().strip()
        # The names are read with -z, because Git puts quotes around unusual ones otherwise.
        tree = {}
        for row in git("-C", temp, "ls-tree", "-r", "-z", commit).decode("utf-8", "surrogateescape").split("\0"):
            if row:
                about, path = row.split("\t", 1)
                mode, _, sha = about.split()
                tree[path] = (mode, sha)
        chosen = {}
        for begin, target in wanted["copy"]:
            found = {path: target if path == begin else f"{target}/{path if begin == '.' else path[len(begin) + 1:]}"
                     for path in tree if begin in (".", path) or path.startswith(f"{begin}/")}
            if not found:
                raise Stop(f'{name}: {wanted["tag"]} has no {begin}')
            for path, place in found.items():
                if tree[path][0] not in FILE_MODES:
                    raise Stop(f"{name}: {path} is a symbolic link or a submodule, and only ordinary files can be copied")
                if place in chosen:
                    raise Stop(f"{name}: two files go to {place}")
                inside(root, place)
                chosen[place] = tree[path]
        return commit, blobs(temp, chosen)


def blobs(folder, chosen):
    """The content of every chosen file, asked from one git process."""
    data = git("-C", folder, "cat-file", "--batch", data="".join(f"{sha}\n" for _, sha in chosen.values()).encode())
    result, place = {}, 0
    for path, (mode, _) in chosen.items():
        end = data.index(b"\n", place)
        size = int(data[place:end].split()[2])
        result[path] = (data[end + 1:end + 1 + size], mode == "100755")
        place = end + size + 2  # every content is followed by one more line break
    return result


# ---------------------------------------------------------------------------
# The copy


def local_problems(root, lock):
    """How the files in the project differ from what the lock file remembers."""
    problems = []
    known = {name for entry in lock.values() for name in entry["files"]}
    for entry in lock.values():
        for name, sha in entry["files"].items():
            path = inside(root, name)
            if not path.is_file():
                problems.append(f"missing          {name}")
            elif digest(path.read_bytes()) != sha:
                problems.append(f"changed by hand  {name}")
        for item in entry["copy"]:
            folder = inside(root, item.split("->")[1].strip())
            if folder.is_dir():
                for path in sorted(folder.rglob("*")):
                    name = path.relative_to(root).as_posix()
                    if (path.is_file() or path.is_symlink()) and name not in known and path.name not in JUNK:
                        problems.append(f"not from source  {name}")
    return list(dict.fromkeys(problems))


def settings_problems(wanted, lock):
    """How handbook.toml differs from what was copied the last time."""
    problems = []
    for name, entry in wanted.items():
        old = lock.get(name)
        if not old:
            problems.append(f"{name}: not copied yet")
        elif old["tag"] != entry["tag"]:
            problems.append(f'{name}: handbook.toml asks for {entry["tag"]}, and the copy is {old["tag"]}')
        elif old["copy"] != written(entry["copy"]) or old["source"] != entry["source"]:
            problems.append(f"{name}: source or copy in handbook.toml changed after the last update")
    return problems + [f"{name}: copied, but no longer in handbook.toml" for name in lock if name not in wanted]


def say(settings, files=()):
    """Prints the problems with a way out of each kind; returns the exit code."""
    for problem in [*settings, *files]:
        print(f"  ✗ {problem}")
    if settings:
        print("\nIf handbook.toml is right, run --update.")
    if files:
        print("\nThe copy is not edited by hand: restore it from Git, or change the source, release a new tag and run --update.")
    return 1 if settings or files else 0


def describe(name, entry):
    return f'{name}: {entry["tag"]} ({entry["commit"][:7]}), {len(entry["files"])} file(s) from {entry["source"]}'


def status(root, wanted, lock):
    for name, entry in lock.items():
        print(describe(name, entry))
    code = say(settings_problems(wanted, lock), local_problems(root, lock))
    if not code:
        print("Nobody changed the copy here. Compare it with the source: add --check")
    return code


def check(root, wanted, lock, clones):
    """Compares the copy with the source itself, so neither the files nor the lock file have to be believed."""
    settings, problems = settings_problems(wanted, lock), []
    if not settings:
        problems = local_problems(root, lock)
        for name, entry in wanted.items():
            commit, files = fetch(root, name, entry, clones.get(name))
            old = lock[name]
            if commit != old["commit"]:
                problems.append(f'{name}: the tag {entry["tag"]} was moved from {old["commit"][:7]} to {commit[:7]} after the copy was made')
            elif {path: digest(data) for path, (data, _) in files.items()} != old["files"]:
                problems.append(f'{name}: {LOCK} does not describe the files of {entry["tag"]}')
            else:
                print(f'{describe(name, old)}: compared with the source')
    code = say(settings, problems)
    if not code:
        print("The copy is identical to the source.")
    return code


def update(root, wanted, lock, clones):
    """Reads every source and looks for conflicts first; only then the first file is written."""
    fresh, new_lock = {}, {}
    for name, entry in wanted.items():
        commit, files = fetch(root, name, entry, clones.get(name))
        old = lock.get(name, {})
        if (old.get("source"), old.get("tag")) == (entry["source"], entry["tag"]) and old["commit"] != commit:
            raise Stop(f'{name}: the tag {entry["tag"]} was moved from {old["commit"][:7]} to {commit[:7]}, and a released tag must not change.\n'
                       f"Ask the owner of the source for a new tag, or remove {name} from {LOCK} to accept the move")
        twice = sorted(set(files) & set(fresh))
        if twice:
            raise Stop(f"{name}: another source already writes {twice[0]}")
        fresh.update(files)
        new_lock[name] = {"source": entry["source"], "tag": entry["tag"], "commit": commit, "copy": written(entry["copy"]),
                          "files": {path: digest(data) for path, (data, _) in sorted(files.items())}}

    before = {path: sha for entry in lock.values() for path, sha in entry["files"].items()}
    after = {path: sha for entry in new_lock.values() for path, sha in entry["files"].items()}
    conflicts = []
    for name in sorted({*before, *after}):
        path = inside(root, name)
        if path.is_dir():
            conflicts.append(f"{name}  is a folder here")
        elif path.is_file() and digest(path.read_bytes()) not in (before.get(name), after.get(name)):
            conflicts.append(f'{name}  {"was changed by hand" if name in before else "was here before the copy"}')
        elif any(parent.is_file() for parent in path.parents if root in parent.parents):
            conflicts.append(f"{name}  needs a folder where a file is")
    if conflicts:
        raise Stop("Nothing was written, because these files would be lost:\n  " + "\n  ".join(conflicts)
                   + "\nRestore them from Git or delete them, and run --update again")

    changes = []
    for name, (data, executable) in sorted(fresh.items()):
        path = inside(root, name)
        there = path.is_file()
        if not there or digest(path.read_bytes()) != after[name]:
            write(path, data, executable)
            changes.append(f'{"~" if there else "+"} {name}')
    for name in sorted(set(before) - set(after)):
        path = inside(root, name)
        if path.is_file():
            path.unlink()
            changes.append(f"- {name}")
            for parent in path.parents:
                if parent == root or any(parent.iterdir()):
                    break
                parent.rmdir()
    # The lock file is the last: after a failure in the middle the next run still sees the old state.
    text = json.dumps(new_lock, indent=2, ensure_ascii=False) + "\n"
    if new_lock != lock:
        write(root / LOCK, text.encode())
    for change in changes:
        print(f"  {change}")
    print("" if not changes else "\n" + "Look through `git diff` and send it as an ordinary pull request.\n", end="")
    for name, entry in new_lock.items():
        print(describe(name, entry))
    return say([], local_problems(root, new_lock))


# ---------------------------------------------------------------------------
# Self-test


def self_test():
    wrong = []

    def expect(name, condition):
        if not condition:
            wrong.append(name)

    with tempfile.TemporaryDirectory() as temp:
        # A symbolic link in the path of a temporary folder, as on macOS, must not look like a way out of the project.
        source, root = Path(temp).resolve() / "contracts", Path(temp).resolve() / "app"
        root.mkdir()

        def there(*command):
            subprocess.run(["git", "-C", str(source), "-c", "user.name=Test", "-c", "user.email=test@example.org", "-c", "commit.gpgsign=false",
                            "-c", "tag.gpgsign=false", *command], check=True, capture_output=True)

        def release(tag, files, removed=()):
            for name, data in files.items():
                write(source / name, data)
            for name in removed:
                (source / name).unlink()
            there("add", "-A")
            there("commit", "-q", "-m", tag)
            there("tag", "-a", tag, "-m", tag)

        def settings(tag, *copy, at="../contracts"):
            rows = "".join(f'  "{item}",\n' for item in copy or ("contract -> Spec/contract", "examples/a.json -> Tests/a.json"))
            (root / handbook_config.NAME).write_text(f'[project]\nrepo = "o/r"\n\n[vendor-contract]\nsource = "{at}"\ntag = "{tag}"\ncopy = [\n{rows}]\n')

        def run(action, clones=None):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                try:
                    wanted, lock = read_settings(root), read_lock(root)
                    code = action(root, wanted, lock) if action is status else action(root, wanted, lock, clones or {})
                except Stop as stop:
                    return 2, str(stop)
            return code, out.getvalue()

        source.mkdir()
        there("init", "-q")
        release("v1.0.0", {"contract/flow.json": b"one\n", "contract/deep/ключ.json": b"\x00\xff", "examples/a.json": b"", "README.md": b"no\n"})
        flow, lock_path = root / "Spec/contract/flow.json", root / LOCK

        settings("v1.0.0")
        expect("a copy that was never made is not a success", run(status)[0] == 1 and run(check)[0] == 1)
        write(flow, b"mine\n")
        code, text = run(update)
        expect("a file that was here before is not lost", code == 2 and "was here before" in text and flow.read_bytes() == b"mine\n" and not lock_path.exists())
        flow.unlink()
        expect("a folder and a file are copied", run(update)[0] == 0 and flow.read_bytes() == b"one\n" and (root / "Tests/a.json").read_bytes() == b"")
        expect("bytes and unusual names survive", (root / "Spec/contract/deep/ключ.json").read_bytes() == b"\x00\xff")
        expect("only the chosen files are copied", not list(root.rglob("README.md")))
        expect("the copy is identical to the tag", run(check)[0] == 0 and run(status)[0] == 0)
        saved = lock_path.read_bytes()
        code, text = run(update)
        expect("a second update changes nothing", code == 0 and "+" not in text and "~" not in text and lock_path.read_bytes() == saved)

        write(flow, b"edited\n")
        expect("a change by hand is found without a network", run(status)[0] == 1 and "changed by hand" in run(status)[1])
        expect("an update does not overwrite a change by hand", run(update)[0] == 2 and flow.read_bytes() == b"edited\n")
        forged = json.loads(saved)
        forged["contract"]["files"]["Spec/contract/flow.json"] = digest(b"edited\n")
        lock_path.write_text(json.dumps(forged))
        expect("a lock file changed together with the copy does not deceive the check", run(status)[0] == 0 and run(check)[0] == 1)
        lock_path.write_bytes(saved)
        write(flow, b"one\r\n")
        expect("Windows line endings are not a change", run(check)[0] == 0)
        write(flow, b"one\n")
        write(root / "Spec/contract/extra.json", b"x")
        expect("a file that is not from the source is found", "not from source  Spec/contract/extra.json" in run(check)[1])
        (root / "Spec/contract/extra.json").unlink()
        write(root / "Spec/contract/.DS_Store", b"x")
        expect("a file of Finder is ignored", run(check)[0] == 0)
        (root / "Spec/contract/.DS_Store").unlink()
        (root / "Tests/a.json").unlink()
        expect("a missing file is found and brought back", run(check)[0] == 1 and run(update)[0] == 0 and run(check)[0] == 0)

        write(source / "contract/flow.json", b"not released\n")
        expect("changes in the clone that are not released do not matter", run(check)[0] == 0)
        release("v1.1.0", {"contract/flow.json": b"two\n", "contract/new.json": b"n\n"}, removed=["contract/deep/ключ.json"])
        settings("v1.1.0")
        expect("a new tag in the settings needs an update", run(check)[0] == 1 and "asks for v1.1.0" in run(status)[1])
        code, text = run(update)
        expect("an update changes, adds and removes", code == 0 and all(row in text for row in ("~ Spec/contract/flow.json", "+ Spec/contract/new.json", "- Spec/contract/deep/")))
        expect("an empty folder does not stay", not (root / "Spec/contract/deep").exists() and run(check)[0] == 0)

        settings("v1.1.0", at="https://example.invalid/contracts")
        expect("a changed address needs an update", run(status)[0] == 1)
        expect("a clone replaces the address for one run", run(update, {"contract": str(source)})[0] == 0 and run(check, {"contract": str(source)})[0] == 0)
        expect("the lock file keeps the address, not the clone", json.loads(lock_path.read_text())["contract"]["source"] == "https://example.invalid/contracts")
        settings("v1.1.0")
        run(update)

        there("tag", "-f", "-a", "v1.1.0", "-m", "moved", "v1.0.0")
        expect("a moved tag is found", run(check)[0] == 1 and "was moved" in run(check)[1])
        expect("a moved tag is not taken quietly", run(update)[0] == 2 and flow.read_bytes() == b"two\n")
        settings("v9.9.9")
        expect("a missing tag is explained", run(update)[0] == 2 and "cannot take the tag v9.9.9" in run(update)[1])

        for name, copy in (("a path outside the project", "contract -> ../x"), ("an absolute path", "contract -> /x"), ("the Git folder", "contract -> .git/hooks"),
                           ("a pair without an arrow", "contract"), ("a missing folder of the source", "nothing -> Spec")):
            settings("v1.0.0", copy)
            expect(f"{name} is refused", run(update)[0] == 2)
        settings("v1.0.0", "contract -> A", "contract/flow.json -> A/flow.json")
        expect("two files for one place are refused", "two files go to" in run(update)[1])
        (source / "contract/link.json").symlink_to("flow.json")
        release("v2.0.0", {})
        settings("v2.0.0")
        expect("a symbolic link is refused", "symbolic link" in run(update)[1])

        settings("v1.0.0", "contract -> Moved")
        expect("a new place moves the files", run(update)[0] == 0 and not flow.exists() and (root / "Moved/flow.json").is_file())
        (root / handbook_config.NAME).write_text('[project]\nrepo = "o/r"\n')
        expect("a source removed from the settings is noticed", "no longer in handbook.toml" in run(status)[1])
        expect("its files are removed", run(update)[0] == 0 and not (root / "Moved").exists() and run(status)[0] == 0)
        lock_path.write_text('{"contract": {"files": {"../x": "1"}}}')
        expect("a damaged lock file stops everything", run(update)[0] == 2 and "damaged" in run(status)[1])

    for name in wrong:
        print(f"FAIL {name}")
    if not wrong:
        print("vendor self-test: copying, updating, checking, moved tags and refusals work")
    return 1 if wrong else 0


def main():
    parser = argparse.ArgumentParser(description="Keep files of another repository as a copy from a released tag, and check the copy.")
    what = parser.add_mutually_exclusive_group()
    what.add_argument("--update", action="store_true", help="copy the files of the tag that handbook.toml names")
    what.add_argument("--check", action="store_true", help="compare the copy with the tag in the source; for CI")
    parser.add_argument("--from", dest="clones", action="append", default=[], metavar="NAME=PATH", help="read this source from a clone on this computer; can be repeated")
    parser.add_argument("--self-test", action="store_true", help="run the built-in checks and exit")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if args.clones and not (args.update or args.check):
        parser.error("--from works with --update and --check")

    root = handbook_config.find_root()
    if root is None:
        raise Stop("This is not a Git repository")
    root = root.resolve()
    wanted, lock = read_settings(root), read_lock(root)
    if not wanted and not lock:
        raise Stop(f"{handbook_config.NAME} has no [{PREFIX}<name>] section, so there is nothing to copy; an example is at the top of this script")
    clones = {}
    for item in args.clones:
        name, _, path = item.partition("=")
        if name not in wanted or not path:
            parser.error(f"--from is written as NAME=PATH, and the names are: {', '.join(wanted) or 'none'}")
        clones[name] = path
    if args.update:
        return update(root, wanted, lock, clones)
    return check(root, wanted, lock, clones) if args.check else status(root, wanted, lock)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as stop:
        print(stop, file=sys.stderr)
        sys.exit(2)
