#!/usr/bin/env python3
"""Prove that the files printed in docs/ai/recipes.md work, not only read well.

Every file in the recipes is introduced by its path on its own line, followed by a code block:

    `.claude/hooks/guard_bash.py`:

    ```python
    ...
    ```

The script writes each of them into a temporary project and checks it by type:
- JSON and TOML must parse;
- shell scripts must pass `bash -n`, and shellcheck when it is installed;
- Python must compile, and the recipe's own unit tests must pass;
- Markdown with frontmatter (commands, agents, skills) must close it and carry a description;
- the Stop hook must block twice on a failing check and then hand over to a person, as the text promises.

Usage:
  ci/check_recipes.py               # check docs/ai/recipes.md of this repository
  ci/check_recipes.py --keep <dir>  # also leave the extracted project in <dir> to look at
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RECIPES = ROOT / "docs" / "ai" / "recipes.md"
# The Ukrainian version must carry exactly the same files: only the prose around them is translated.
RECIPES_UK = ROOT / "docs" / "ai" / "recipes.uk.md"

# A path line, a blank line, then a fence of three or more backticks with a language.
FILE_BLOCK = re.compile(r"^`([^`\s]+)`:\n\n(`{3,})[a-z]*\n(.*?)\n\2$", re.S | re.M)


def extract(text):
    files = {}
    for path, _, body in FILE_BLOCK.findall(text):
        files[path] = body + "\n"
    return files


class Checks:
    def __init__(self):
        self.failures = []
        self.passed = 0

    def ok(self, condition, message):
        if condition:
            self.passed += 1
        else:
            self.failures.append(message)


def run(cmd, cwd, stdin=None, env=None):
    return subprocess.run(cmd, cwd=cwd, input=stdin, capture_output=True, text=True, env=env)


def check_files(project, files, checks):
    shellcheck = shutil.which("shellcheck")
    for rel in files:
        path = project / rel
        if rel.endswith(".json"):
            try:
                json.loads(path.read_text(encoding="utf-8"))
                checks.ok(True, "")
            except json.JSONDecodeError as error:
                checks.ok(False, f"{rel}: invalid JSON: {error}")
        elif rel.endswith(".toml"):
            try:
                tomllib.loads(path.read_text(encoding="utf-8"))
                checks.ok(True, "")
            except tomllib.TOMLDecodeError as error:
                checks.ok(False, f"{rel}: invalid TOML: {error}")
        elif rel.endswith(".sh"):
            result = run(["bash", "-n", str(path)], project)
            checks.ok(result.returncode == 0, f"{rel}: bash -n failed: {result.stderr.strip()}")
            if shellcheck:
                result = run([shellcheck, "--severity=warning", str(path)], project)
                checks.ok(result.returncode == 0, f"{rel}: shellcheck:\n{result.stdout.strip()}")
        elif rel.endswith(".py") or rel.endswith(".rules"):
            # Codex rules are Starlark, whose syntax is a subset of Python, so compiling catches typos there too.
            try:
                compile(path.read_text(encoding="utf-8"), rel, "exec")
                checks.ok(True, "")
            except SyntaxError as error:
                checks.ok(False, f"{rel}: syntax error: {error}")
        elif rel.endswith(".md"):
            text = path.read_text(encoding="utf-8")
            if text.startswith("---\n"):
                end = text.find("\n---\n", 4)
                checks.ok(end > 0, f"{rel}: frontmatter is not closed")
                checks.ok(end > 0 and "\ndescription:" in "\n" + text[4:end], f"{rel}: frontmatter has no description")


def check_guard_tests(project, checks):
    result = run([sys.executable, "-m", "unittest", "tests/test_guard_bash.py"], project)
    checks.ok(result.returncode == 0, f"tests/test_guard_bash.py failed:\n{result.stderr.strip()}")


def check_stop_hook(project, checks):
    """The hook must block (exit 2) on a failing check, give up after two attempts, and start counting again."""
    env = dict(os.environ, CLAUDE_PROJECT_DIR=str(project), TMPDIR=str(project))
    git = ["git", "-c", "user.name=ci", "-c", "user.email=ci@localhost"]
    run(["git", "init", "-q"], project)
    run(git + ["add", "-A"], project)
    run(git + ["commit", "-qm", "init"], project)

    scripts = project / "scripts"
    scripts.mkdir(exist_ok=True)
    (scripts / "check-diff.sh").write_text('#!/bin/bash\necho "ERROR   App.swift:1: print - use the logger"\nexit 1\n')
    (scripts / "check-diff.sh").chmod(0o755)
    (project / "App.swift").write_text('print("x")\n')

    hook = str(project / ".claude/hooks/check_on_stop.sh")
    payload = json.dumps({"session_id": "ci", "stop_hook_active": False})
    codes = [run([hook], project, payload, env).returncode for _ in range(4)]
    checks.ok(codes == [2, 2, 0, 2], f"check_on_stop.sh exit codes {codes}, expected [2, 2, 0, 2]")

    (project / "App.swift").unlink()
    code = run([hook], project, payload, env).returncode
    checks.ok(code == 0, f"check_on_stop.sh blocks with no changed source file (exit {code})")


def main():
    keep = None
    if sys.argv[1:2] == ["--keep"] and len(sys.argv) > 2:
        keep = Path(sys.argv[2]).resolve()

    files = extract(RECIPES.read_text(encoding="utf-8"))
    checks = Checks()
    if RECIPES_UK.exists():
        uk_files = extract(RECIPES_UK.read_text(encoding="utf-8"))
        differ = sorted(name for name in set(files) | set(uk_files) if files.get(name) != uk_files.get(name))
        checks.ok(not differ, f"docs/ai/recipes.md and docs/ai/recipes.uk.md carry different files: {', '.join(differ)}")
    for required in [".claude/settings.json", ".claude/hooks/guard_bash.py", ".claude/hooks/check_on_stop.sh", "tests/test_guard_bash.py"]:
        checks.ok(required in files, f"docs/ai/recipes.md no longer contains {required} in the expected form")

    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        for rel, body in files.items():
            path = project / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(body, encoding="utf-8")
            if rel.endswith((".sh", ".py")):
                path.chmod(0o755)

        check_files(project, files, checks)
        if "tests/test_guard_bash.py" in files and ".claude/hooks/guard_bash.py" in files:
            check_guard_tests(project, checks)
        if ".claude/hooks/check_on_stop.sh" in files:
            check_stop_hook(project, checks)

        if keep:
            shutil.rmtree(keep, ignore_errors=True)
            shutil.copytree(project, keep)

    for failure in checks.failures:
        print(f"FAIL {failure}")
    shellcheck_note = "" if shutil.which("shellcheck") else " (shellcheck not installed, shell scripts got bash -n only)"
    print(f"recipes: {len(files)} files extracted, {checks.passed} checks passed, {len(checks.failures)} failed{shellcheck_note}")
    return 1 if checks.failures else 0


if __name__ == "__main__":
    sys.exit(main())
