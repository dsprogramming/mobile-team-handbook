# Bug report file

Copy this file, fill it in, and create all bugs at once:
python3 create_issues.py --file bugs.md --repo <org>/<repo> --project <number> --dry-run
The guide with every field explained: docs/process/qa-bug-reports.md in the team handbook.
Text above the first `---` block, like this note, is not published.

<!--
The first block has no title: its values apply to every bug below.
Set here what is the same for the whole test run, and override any of it in a single bug.
-->

---
form: bug
build: 1.4.0 (212)
environment: Dev
device: iPhone 15, iOS 18.1
work type: Bug
status: Backlog
---

<!-- ─────────────── Bug 1 ─────────────── -->

---
title: What is broken, and where
severity: Major
reproducibility: Always
area: Catalog
---

### Preconditions

Test account qa.buyer+1@… (no password here), two items in the cart.

### Steps to reproduce

1. Open …
2. Tap …
3. …

### Expected

…

### Actual

…

### Screenshot or video

![What the screenshot shows](https://…)

<!-- ─────────────── Bug 2: copy the block above from `---` to here ─────────────── -->
