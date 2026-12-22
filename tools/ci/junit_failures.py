#!/usr/bin/env python3
"""List the failed tests from JUnit XML reports, for example those downloaded with `gh run download`.

Android's instrumented tests, Maestro, Playwright, Appium runners and xcbeautify can all write JUnit XML.
This script reads every such file it finds and prints only what failed: the test, the file and the start of the message.
It reads local files only: it talks to nobody and changes nothing.

Needs Python 3 and nothing else.

Usage:
  ./junit_failures.py <folder or file>...   # folders are searched for *.xml, subfolders included
  ./junit_failures.py out --lines 40        # show up to 40 lines of each message (default 15, 0 for all)
  ./junit_failures.py --self-test           # prove the logic on built-in examples

Exit code: 0 when every test passed, 1 when something failed, 2 when there are no results or a file is unreadable.
"""

import argparse
import contextlib
import io
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path


def find_files(paths):
    """Expands folders into the *.xml files inside them; returns the files and the paths that do not exist."""
    files, missing = [], []
    for path in map(Path, paths):
        if path.is_dir():
            files += sorted(p for p in path.rglob("*.xml") if p.is_file())
        elif path.is_file():
            files.append(path)
        else:
            missing.append(path)
    return files, missing


def read_report(path):
    """Returns the (name, status, message) of every test in one file, or None when the file is not a JUnit report."""
    data = path.read_bytes()
    # JUnit reports never declare entities, and expanding hostile ones can exhaust the memory.
    if b"<!ENTITY" in data:
        raise ValueError("the file declares XML entities, which a JUnit report never does")
    root = ET.fromstring(data)
    if root.tag not in ("testsuites", "testsuite"):
        return None
    tests = []
    for case in root.iter("testcase"):
        name = " › ".join(part for part in (case.get("classname"), case.get("name")) if part) or "(unnamed test)"
        problems = case.findall("failure") + case.findall("error")
        if problems:
            message = "\n".join((p.text or "").strip() or p.get("message") or "(no message)" for p in problems)
            tests.append((name, "failed", message))
        else:
            tests.append((name, "skipped" if case.find("skipped") is not None else "passed", ""))
    return tests


def shorten(message, limit):
    """Keeps the first lines of a message and says how many were left out."""
    lines = message.splitlines()
    if limit and len(lines) > limit:
        lines = lines[:limit] + [f"... {len(lines) - limit} more line(s), see --lines"]
    return "\n".join("    " + line for line in lines)


def report(paths, limit):
    """Prints the failures and a summary; returns the exit code."""
    files, missing = find_files(paths)
    counts = {"passed": 0, "failed": 0, "skipped": 0}
    reports, broken = 0, bool(missing)
    for path in missing:
        print(f"No such file or folder: {path}", file=sys.stderr)
    for path in files:
        try:
            tests = read_report(path)
        except (ET.ParseError, ValueError, OSError) as error:
            print(f"Cannot read {path}: {error}", file=sys.stderr)
            broken = True
            continue
        if tests is None:
            continue
        reports += 1
        for name, status, message in tests:
            counts[status] += 1
            if status == "failed":
                print(f"FAILED {name}\n  in {path}\n{shorten(message, limit)}\n")

    total = sum(counts.values())
    print(f"{total} test(s) in {reports} report(s): {counts['failed']} failed, {counts['skipped']} skipped, {counts['passed']} passed")
    if counts["failed"]:
        return 1
    if total == 0:
        print("No test results found: the run may have failed before the tests started.", file=sys.stderr)
    return 2 if broken or total == 0 else 0


def self_test():
    """Checks the exit code and the statuses on small built-in reports."""
    passed = '<testsuite><testcase classname="Cart" name="opens"/></testsuite>'
    failed = '<testsuites><testsuite><testcase classname="Cart" name="promo"><failure>expected 90\nwas 100</failure></testcase></testsuite></testsuites>'
    error = '<testsuite><testcase name="crash"><error message="boom"/></testcase></testsuite>'
    skipped = '<testsuite><testcase name="later"><skipped/></testcase></testsuite>'
    cases = [
        ("all passed", {"a.xml": passed}, 0),
        ("a failure in a subfolder", {"a.xml": passed, "deep/b.xml": failed}, 1),
        ("an error counts as a failure", {"a.xml": error}, 1),
        ("skipped is not failed", {"a.xml": skipped}, 0),
        ("other XML is ignored", {"a.xml": passed, "lint.xml": "<issues/>"}, 0),
        ("no reports at all", {"lint.xml": "<issues/>"}, 2),
        ("an empty suite proves nothing", {"a.xml": "<testsuite/>"}, 2),
        ("a cut-off file is not a success", {"a.xml": passed, "b.xml": "<testsuite>"}, 2),
        ("entities are refused", {"a.xml": '<!DOCTYPE t [<!ENTITY x "y">]><testsuite/>'}, 2),
    ]
    bad = 0
    for title, files, expected in cases:
        with tempfile.TemporaryDirectory() as folder:
            for name, text in files.items():
                target = Path(folder, name)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                code = report([folder], 15)
        if code != expected:
            bad += 1
            print(f"FAIL {title}: exit code {code}, expected {expected}")
    if shorten("a\nb\nc", 2) != "    a\n    b\n    ... 1 more line(s), see --lines" or shorten("a\nb", 0) != "    a\n    b":
        bad += 1
        print("FAIL long messages are not shortened as promised")
    if bad:
        return 1
    print(f"junit_failures self-test: all {len(cases) + 1} cases pass")
    return 0


def main():
    parser = argparse.ArgumentParser(description="List the failed tests from JUnit XML reports.")
    parser.add_argument("paths", nargs="*", help="folders or JUnit XML files")
    parser.add_argument("--lines", type=int, default=15, help="lines of each message to show, 0 for all (default 15)")
    parser.add_argument("--self-test", action="store_true", help="check the logic on built-in examples")
    args = parser.parse_args()
    if args.self_test:
        return self_test()
    if not args.paths:
        parser.error("give a folder or a file with JUnit XML")
    if args.lines < 0:
        parser.error("--lines cannot be negative")
    return report(args.paths, args.lines)


if __name__ == "__main__":
    sys.exit(main())
