#!/usr/bin/env python3
"""Check that every sentence in the Markdown files starts on its own line.

One sentence per line keeps diffs small and makes a translation line up with the original line by line.
A list item continues on the next line, indented under its text, so the item stays one item.
A long sentence is never broken in the middle: this check only looks for a second sentence on the same line.

Skipped: fenced code, tables, headings, blockquotes and HTML.
A line counts as holding two sentences when . ! or ? is followed by a space and a capital letter, outside inline code, link text and bold, and not after a known abbreviation.

Usage:
  ci/check_sentences.py              # every Markdown file of the repository
  ci/check_sentences.py <file>...    # only these files
  ci/check_sentences.py --fix [...]  # split the lines in place
  ci/check_sentences.py --self-test
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-ZА-ЯЇІЄҐ«\"*`\[(])")
ABBREV = re.compile(r"\b(?:напр|див|т\.\s?ч|т\.\s?д|п\.\s?п|п|ст|e\.g|i\.e|vs|etc|No|Mr|Dr)\.$")
LIST = re.compile(r"^(\s*)([-*]|\d+\.)(\s+)")


def split_points(text):
    """Offsets of the gaps between sentences, outside `code`, [link text](url) and **bold**."""
    points = []
    for match in SPLIT.finditer(text):
        before = text[: match.start()]
        if before.count("`") % 2:
            continue
        if before.count("[") != before.count("]") or before.count("(") > before.count(")"):
            continue
        if before.count("**") % 2:
            continue
        if ABBREV.search(before):
            continue
        points.append((match.start(), match.end()))
    return points


def split_line(line):
    """Returns the line split into one line per sentence, indented so a list item stays one item."""
    match = LIST.match(line)
    if match:
        head, body, indent = match.group(0), line[match.end():], " " * len(match.group(0))
    else:
        lead = re.match(r"^\s*", line).group(0)
        head, body, indent = lead, line[len(lead):], lead
    points = split_points(body)
    if not points:
        return [line]
    parts, last = [], 0
    for start, end in points:
        parts.append(body[last:start])
        last = end
    parts.append(body[last:])
    return [head + parts[0]] + [indent + part for part in parts[1:]]


def process(text):
    """Returns the fixed text and the 1-based numbers of the lines that held more than one sentence."""
    out, bad, fence = [], [], None
    for number, line in enumerate(text.split("\n"), 1):
        stripped = line.lstrip()
        if fence is None and stripped.startswith(("```", "~~~")):
            fence = stripped[:3]
            out.append(line)
            continue
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            out.append(line)
            continue
        if not stripped or stripped.startswith(("|", "#", ">", "<", "!")):
            out.append(line)
            continue
        lines = split_line(line)
        if len(lines) > 1:
            bad.append(number)
        out.extend(lines)
    return "\n".join(out), bad


def self_test():
    cases = [
        ("Один рядок, одне речення.", []),
        ("Перше речення. Друге речення.", [1]),
        ("- Пункт списку. Друге речення пункту.", [1]),
        ("- **Мітка.** Одне речення після жирної мітки.", []),
        ("Версія 2.3.0 і число 8,4% не ділять речення.", []),
        ("Код `a. B` у лапках і [посилання. Текст](x.md) не ділять.", []),
        ("Наприклад, див. Розділ 3, це не нове речення.", []),
        ("```\nКод. У блоці коду. Не перевіряється.\n```", []),
        ("| Таблиця. Не перевіряється. |", []),
        ("Sentence one. Sentence two!", [1]),
    ]
    failed = 0
    for text, expected in cases:
        _, bad = process(text)
        if bad != expected:
            failed += 1
            print(f"FAIL {text!r}: lines {bad}, expected {expected}")
    fixed, _ = process("1. Перше. Друге.")
    if fixed != "1. Перше.\n   Друге.":
        failed += 1
        print(f"FAIL the fix does not keep the list item together: {fixed!r}")
    if failed:
        return 1
    print(f"sentence check self-test: all {len(cases) + 1} cases pass")
    return 0


def main():
    args = sys.argv[1:]
    if args == ["--self-test"]:
        return self_test()
    fix = "--fix" in args
    names = [a for a in args if a != "--fix"]
    files = [Path(n) for n in names] or sorted(p for p in ROOT.rglob("*.md") if ".git" not in p.parts)

    total = 0
    for path in files:
        text = path.read_text(encoding="utf-8")
        fixed, bad = process(text)
        if not bad:
            continue
        total += len(bad)
        shown = path.relative_to(ROOT) if path.resolve().is_relative_to(ROOT) else path
        for number in bad:
            print(f"{shown}:{number}: more than one sentence on the line")
        if fix:
            path.write_text(fixed, encoding="utf-8")
    verb = "split" if fix else "found"
    print(f"sentences: {total} line(s) with more than one sentence {verb} in {len(files)} files")
    return 0 if fix or total == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
