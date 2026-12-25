"""Read handbook.toml, the one file where a project keeps its settings for the handbook scripts.

The scripts look for it in the root of the Git repository they are run from, so nobody repeats the repository or the board on every command.
A command line option always wins over the file, and without the file the scripts work as before.

The file is a small part of TOML: [sections], strings in double quotes, whole numbers, and lists of strings on one line or several.
It is parsed here because Python's own tomllib needs 3.11, while the python3 that comes with macOS is 3.9.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

NAME = "handbook.toml"
SECTION = re.compile(r"^\[([A-Za-z0-9_-]+)\]$")
PAIR = re.compile(r"^([A-Za-z0-9_-]+)\s*=\s*(.+)$")
STRING = r'"[^"\\]*"'
VALUE = re.compile(rf"^({STRING}|\d+|\[\s*(?:{STRING}\s*(?:,\s*{STRING}\s*)*)?\])\s*(?:#.*)?$")
OPEN_LIST = re.compile(rf"^[A-Za-z0-9_-]+\s*=\s*\[\s*(?:{STRING}\s*,\s*)*(?:{STRING}\s*)?(?:#.*)?$")
COMMENT = re.compile(rf"^((?:[^\"#]|{STRING})*)#.*$")


def whole_list(line, rows):
    """Joins a list that goes on over several lines into one line, without its comments and the comma after the last item."""
    line = COMMENT.sub(r"\1", line)
    for _, raw in rows:
        line += " " + COMMENT.sub(r"\1", raw.strip())
        if raw.strip().startswith("]") or COMMENT.sub(r"\1", raw).rstrip().endswith("]"):
            break
    return re.sub(r",\s*\]\s*$", "]", line)


def parse(text):
    """Returns {section: {key: value}}; raises ValueError with the line number for anything unexpected."""
    result, section = {}, None
    rows = iter(enumerate(text.splitlines(), 1))
    for number, raw in rows:
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if OPEN_LIST.match(line):
            line = whole_list(line, rows)
        header = SECTION.match(re.sub(r"\s+#.*$", "", line))
        if header:
            section = result.setdefault(header.group(1), {})
            continue
        pair = PAIR.match(line)
        value = VALUE.match(pair.group(2)) if pair else None
        if section is None or value is None:
            raise ValueError(f"line {number}: expected [section] or key = \"text\", a number or [\"a\", \"b\"], got: {line}")
        if pair.group(1) in section:
            raise ValueError(f"line {number}: {pair.group(1)} is set twice")
        # Strings without escapes, whole numbers and one-line lists are written the same way in JSON.
        try:
            section[pair.group(1)] = json.loads(value.group(1))
        except ValueError:
            raise ValueError(f"line {number}: cannot read the value of {pair.group(1)}") from None
    return result


def find_root(folder="."):
    """The root of the Git repository around the folder, or None outside of one."""
    try:
        out = subprocess.run(["git", "-C", str(folder), "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    except FileNotFoundError:
        return None
    return Path(out.stdout.strip()) if out.returncode == 0 else None


def load(root=None):
    """The parsed file of the current repository, or an empty dict when there is none."""
    root = root or find_root()
    if root is None or not (root / NAME).is_file():
        return {}
    try:
        return parse((root / NAME).read_text(encoding="utf-8"))
    except (ValueError, OSError) as error:
        sys.exit(f"{root / NAME}: {error}")


def project(repo=None):
    """The [project] settings, or nothing when --repo names another repository than the file does.

    The trunk or the board of one project must never be applied to another.
    """
    settings = load().get("project", {})
    if repo and repo.lower() != str(settings.get("repo", "")).lower():
        return {}
    return settings
