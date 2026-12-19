#!/usr/bin/env python3
"""Check that every document exists in English and Ukrainian and that the two versions mirror each other.

Convention: foo.md is English, foo.uk.md is Ukrainian, side by side in the same folder.
For every pair the check requires:
- both files exist;
- the language switcher sits right under the title: `**English** · [Українська](foo.uk.md)` in English, `[English](foo.md) · **Українська**` in Ukrainian;
- the same sequence of heading levels, the same number of code blocks and the same number of table rows, so neither version has a section, an example or a row the other lacks;
- links to other documents stay in their own language: English links to foo.md, Ukrainian to foo.uk.md wherever that pair exists.

Files written in one language on purpose (templates, script inputs, the terminology list) are listed in SINGLE_LANGUAGE.

Usage:
  ci/check_translations.py
  ci/check_translations.py --self-test
"""

import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# English-only files: they are copied into other repositories or read by scripts and agents, so they have no Ukrainian pair.
SINGLE_LANGUAGE = {
    ".github/pull_request_template.md",
    "AGENTS.md",
    "CLAUDE.md",
    "SECURITY.md",
    "docs/TERMINOLOGY.md",
    "docs/templates/bug-report.md",
    "docs/templates/pull_request_template.md",
    "docs/templates/threat-model.md",
    "docs/templates/analysis/ab-test.md",
    "docs/templates/analysis/epic.md",
    "docs/templates/analysis/feature-spec.md",
    "docs/templates/analysis/open-questions.md",
    "docs/templates/analysis/tracking-plan.md",
    "tools/board/example-backlog.md",
    "tools/board/example-bugs.md",
    "tools/board/example-epic.md",
}

LINK = re.compile(r"\]\(([^)\s#]+\.md)(?:#[^)\s]*)?\)")


def shape(text):
    """Returns the heading levels, the number of code blocks and table rows, and the links outside code."""
    headings, blocks, rows, links = [], 0, 0, []
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        if fence is None and stripped.startswith(("```", "~~~")):
            fence = re.match(r"[`~]+", stripped).group(0)
            blocks += 1
            continue
        if fence is not None:
            if stripped.startswith(fence) and stripped.strip() == fence:
                fence = None
            continue
        heading = re.match(r"^(#{1,6})\s", line)
        if heading:
            headings.append(len(heading.group(1)))
        if stripped.startswith("|"):
            rows += 1
        for target in LINK.findall(re.sub(r"`[^`]*`", "", line)):
            if not re.match(r"^[a-z]+:", target):
                links.append((number, target))
    return headings, blocks, rows, links


def switcher_ok(text, english, name):
    """The switcher is the first non-empty line after the title, or anywhere in the first 30 lines for a README with a header block."""
    if english:
        expected = re.compile(r"\[[^\]]*Українська\]\(" + re.escape(name[:-3]) + r"\.uk\.md\)")
    else:
        expected = re.compile(r"\[[^\]]*English\]\(" + re.escape(name[:-6]) + r"\.md\)")
    head = text.splitlines()[:30]
    return any(expected.search(line) for line in head)


def check(root):
    problems = []
    all_md = sorted(p.relative_to(root).as_posix() for p in root.rglob("*.md") if ".git" not in p.parts)
    present = set(all_md)
    for rel in all_md:
        if rel in SINGLE_LANGUAGE:
            continue
        if rel.endswith(".uk.md"):
            if rel[:-6] + ".md" not in present:
                problems.append(f"{rel}: no English version {rel[:-6]}.md")
            continue
        uk_rel = rel[:-3] + ".uk.md"
        if uk_rel not in present:
            problems.append(f"{rel}: no Ukrainian version {uk_rel}")
            continue

        en_text = (root / rel).read_text(encoding="utf-8")
        uk_text = (root / uk_rel).read_text(encoding="utf-8")
        name = Path(rel).name
        if not switcher_ok(en_text, True, name):
            problems.append(f"{rel}: no switcher to [Українська]({name[:-3]}.uk.md) under the title")
        if not switcher_ok(uk_text, False, Path(uk_rel).name):
            problems.append(f"{uk_rel}: no switcher to [English]({name}) under the title")

        en_head, en_blocks, en_rows, en_links = shape(en_text)
        uk_head, uk_blocks, uk_rows, uk_links = shape(uk_text)
        if en_head != uk_head:
            problems.append(f"{rel}: heading levels differ from {uk_rel} ({len(en_head)} vs {len(uk_head)} headings)")
        if en_blocks != uk_blocks:
            problems.append(f"{rel}: {en_blocks} code blocks, {uk_rel} has {uk_blocks}")
        if en_rows != uk_rows:
            problems.append(f"{rel}: {en_rows} table rows, {uk_rel} has {uk_rows}")

        for path_rel, links, english in ((rel, en_links, True), (uk_rel, uk_links, False)):
            base = (root / path_rel).parent
            for number, target in links:
                dest = (base / target).resolve()
                try:
                    dest_rel = dest.relative_to(root.resolve()).as_posix()
                except ValueError:
                    continue
                if english and dest_rel.endswith(".uk.md") and dest_rel[:-6] + ".md" != rel:
                    problems.append(f"{path_rel}:{number}: English text links to the Ukrainian {target}")
                if not english and not dest_rel.endswith(".uk.md") and dest_rel[:-3] + ".uk.md" in present and dest_rel != rel:
                    problems.append(f"{path_rel}:{number}: Ukrainian text links to the English {target}; use the .uk.md pair")
    return problems


def self_test():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "a.md").write_text("# A\n\n**English** · [Українська](a.uk.md)\n\n## One\n\n[b](b.md)\n", encoding="utf-8")
        (root / "a.uk.md").write_text("# А\n\n[English](a.md) · **Українська**\n\n## Один\n\n[b](b.uk.md)\n", encoding="utf-8")
        (root / "b.md").write_text("# B\n\n**English** · [Українська](b.uk.md)\n\n## One\n\n```\nx\n```\n", encoding="utf-8")
        (root / "b.uk.md").write_text("# Б\n\n[English](b.md) · **Українська**\n\n## Один\n\n### Зайвий\n\n[a](a.md)\n", encoding="utf-8")
        (root / "c.md").write_text("# C only\n", encoding="utf-8")
        got = check(root)
        expected = [
            "b.md: heading levels differ from b.uk.md (2 vs 3 headings)",
            "b.md: 1 code blocks, b.uk.md has 0",
            "b.uk.md:9: Ukrainian text links to the English a.md; use the .uk.md pair",
            "c.md: no Ukrainian version c.uk.md",
        ]
        if got != expected:
            print("FAIL translation check self-test")
            for line in got:
                print("  got:      " + line)
            for line in expected:
                print("  expected: " + line)
            return 1
    print("translation check self-test: a good pair passes; a missing pair, a missing section, a missing example and a wrong-language link are caught")
    return 0


def main():
    if sys.argv[1:] == ["--self-test"]:
        return self_test()
    problems = check(ROOT)
    for problem in problems:
        print(problem)
    print(f"translations: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
