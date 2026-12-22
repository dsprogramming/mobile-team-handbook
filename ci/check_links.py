#!/usr/bin/env python3
"""Check every relative link in the Markdown files of the repository, including #anchors.

A link to a missing file or to a heading that does not exist is reported with its file and line.
Anchors follow GitHub's rules: lower case, punctuation dropped, spaces become hyphens, repeated headings get -1, -2.
Links inside fenced code blocks and inline code are examples, not links, and are skipped.
External links (https:, mailto:) are not fetched: that would make the check slow and dependent on other sites.

Usage:
  ci/check_links.py            # the repository this file lives in
  ci/check_links.py <root>     # another folder
  ci/check_links.py --self-test
"""

import re
import sys
from pathlib import Path

# Links that point to a missing file on purpose, with the reason.
# tools/board/example-bugs.md shows what happens to a local screenshot path: the script reports it for manual upload.
EXPECTED_MISSING = {
    ("tools/board/example-bugs.md", "screens/promo-field.png"),
}

LINK = re.compile(r"!?\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
INLINE_CODE = re.compile(r"`+[^`]*`+")


def slug(heading):
    """Turns a heading into the anchor GitHub generates for it."""
    text = heading.strip().lower()
    text = re.sub(r"\]\([^)]*\)", "]", text)
    text = re.sub(r"[`*\[\]]", "", text)
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def prose_lines(text, keep_code=False):
    """Yields (line number, line) outside fenced code blocks, with inline code removed unless keep_code is set."""
    fence = None
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        if fence is None and (stripped.startswith("```") or stripped.startswith("~~~")):
            fence = stripped[:3]
            continue
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            continue
        yield number, line if keep_code else INLINE_CODE.sub("", line)


def anchors(text):
    result, seen = set(), {}
    # GitHub keeps the text of inline code in the anchor: "## The `next` field" becomes #the-next-field.
    for _, line in prose_lines(text, keep_code=True):
        match = re.match(r"^#{1,6}\s+(.*?)\s*#*\s*$", line)
        if not match:
            continue
        base = slug(match.group(1))
        count = seen.get(base, 0)
        seen[base] = count + 1
        result.add(base if count == 0 else f"{base}-{count}")
    return result


def check(root):
    """Returns the list of problems as strings."""
    problems = []
    cache = {}
    files = sorted(p for p in root.rglob("*.md") if ".git" not in p.parts)
    for path in files:
        rel = path.relative_to(root).as_posix()
        for number, line in prose_lines(path.read_text(encoding="utf-8")):
            for target in LINK.findall(line):
                if re.match(r"^[a-z][a-z0-9+.-]*:", target):
                    continue
                file_part, _, anchor = target.partition("#")
                if (rel, file_part) in EXPECTED_MISSING:
                    continue
                dest = (path.parent / file_part).resolve() if file_part else path
                if not dest.exists():
                    problems.append(f"{rel}:{number}: missing file {target}")
                    continue
                if anchor and dest.suffix == ".md":
                    if dest not in cache:
                        cache[dest] = anchors(dest.read_text(encoding="utf-8"))
                    if anchor not in cache[dest]:
                        problems.append(f"{rel}:{number}: missing anchor {target}")
    return problems, len(files)


def self_test():
    """Builds a small tree with known good and bad links and checks that exactly the bad ones are reported."""
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "docs").mkdir()
        (root / "docs/guide.md").write_text(
            "# Guide\n\n## Що охоплює (коротко)\n\n## Repeated\n\n## Repeated\n\n## The `next` field\n", encoding="utf-8"
        )
        (root / "README.md").write_text(
            "\n".join([
                "[ok file](docs/guide.md)",
                "[ok anchor](docs/guide.md#що-охоплює-коротко)",
                "[ok repeated](docs/guide.md#repeated-1)",
                "[ok code in heading](docs/guide.md#the-next-field)",
                "[ok external](https://example.org/missing)",
                "`[in inline code](missing.md)`",
                "```",
                "[in a fence](missing.md)",
                "```",
                "[bad file](docs/missing.md)",
                "[bad anchor](docs/guide.md#nowhere)",
                "![bad image](img/missing.png)",
            ]) + "\n",
            encoding="utf-8",
        )
        problems, _ = check(root)
        expected = [
            "README.md:10: missing file docs/missing.md",
            "README.md:11: missing anchor docs/guide.md#nowhere",
            "README.md:12: missing file img/missing.png",
        ]
        if problems != expected:
            print("FAIL link checker self-test")
            print("  got:      ", problems)
            print("  expected: ", expected)
            return 1
    print("link checker self-test: good links pass, code is skipped, 3 broken links are caught")
    return 0


def main():
    if sys.argv[1:] == ["--self-test"]:
        return self_test()
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    problems, count = check(root)
    for problem in problems:
        print(problem)
    print(f"links: {len(problems)} problem(s) in {count} Markdown files")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
