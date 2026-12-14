# Рецепти: готові файли для Claude Code і Codex

[English](recipes.md) · **Українська**

> **Це загальні шаблони, а не конфігурація конкретного проєкту.**
> Назви скриптів, шляхи й правила — приклади; замініть їх своїми.

Тут зібрано файли, які можна скопіювати в репозиторій і адаптувати.
Навіщо кожен із них і як вони працюють разом, пояснено в [статті](README.uk.md).
Код і коментарі англійською, щоб їх можна було без змін перенести в будь-який проєкт.

## Зміст

- [Структура репозиторію](#структура-репозиторію)
- [CLAUDE.md](#claudemd)
- [settings.json: дозволи й хуки](#settingsjson-дозволи-й-хуки)
- [Хук PreToolUse: охоронець bash-команд](#хук-pretooluse-охоронець-bash-команд)
- [Хук PostToolUse: lint зміненого файла](#хук-posttooluse-lint-зміненого-файла)
- [Хук Stop: перевірка з лічильником спроб](#хук-stop-перевірка-з-лічильником-спроб)
- [Хук SessionStart: стан репозиторію](#хук-sessionstart-стан-репозиторію)
- [Команда /next-step](#команда-next-step)
- [Команда /verify](#команда-verify)
- [Команди /status і /commit-message](#команди-status-і-commit-message)
- [Субагент-рев'юер](#субагент-ревюер)
- [Skill: журнал рішень](#skill-журнал-рішень)
- [Codex: ті самі механізми](#codex-ті-самі-механізми)
- [Тести для хука](#тести-для-хука)

## Структура репозиторію

```
.
├── CLAUDE.md                     ← правила проєкту, завантажуються щосесії
├── docs/
│   ├── PLAN.md                   ← кроки з чекбоксами
│   ├── DECISIONS.md              ← рішення (D-n) і свідомі спрощення (TD-n)
│   └── DEFINITION-OF-DONE.md
├── scripts/
│   ├── build.sh  test.sh  check-diff.sh  verify.sh
└── .claude/
    ├── settings.json             ← дозволи й хуки, у Git
    ├── settings.local.json       ← особисті дозволи, НЕ в Git
    ├── hooks/
    │   ├── guard_bash.py  lint_changed_file.sh  check_on_stop.sh  session_context.sh
    ├── commands/
    │   ├── next-step.md  verify.md  status.md  commit-message.md
    ├── agents/
    │   └── reviewer.md
    └── skills/
        └── decision-log/SKILL.md
```

Скрипти лежать у `scripts/`, а не в `.claude/`: їх запускають і люди, і CI, і агент.

## CLAUDE.md

```markdown
# <App name> iOS

<One sentence about the product.>
SwiftUI, Swift 6, iOS 18+, one app target and one unit-test target.

## Commands

scripts/build.sh        # simulator build; prints warnings in our code separately
scripts/test.sh         # unit tests on a fixed simulator, log path at the end
scripts/check-diff.sh   # project rules on the added lines
scripts/verify.sh       # everything above, in order: the mechanical Definition of Done

## Documents

| Question | Document |
|---|---|
| What to do next, what is done | docs/PLAN.md |
| Layers, data flow, dependencies | docs/ARCHITECTURE.md |
| Decisions already made | docs/DECISIONS.md |
| When a step counts as done | docs/DEFINITION-OF-DONE.md |

## Rules

- Data flow: View → ViewModel → UseCase → Repository → API client; networking only in the API client.
- No force unwrap, `try!`, `as!`, `print`; user texts in the string catalog.
- A bug fix comes with a regression test.
- A new third-party dependency needs the owner's approval.

## Process

- A choice the documents do not cover is a stop: ask with options and a recommendation, record it in docs/DECISIONS.md, then code.
- Never run `git commit`: print the command for a person to run.
- Never push, merge, close PRs or change the board unless asked in the conversation.
- Do one step of the plan, then stop.
```

Сам файл англійською, бо його читає модель і люди з будь-якої команди.
Якщо пояснення займає більше абзацу, воно йде в `docs/`, а в `CLAUDE.md` лишається посилання.

## settings.json: дозволи й хуки

`.claude/settings.json`:

```json
{
  "$schema": "https://json.schemastore.org/claude-code-settings.json",
  "permissions": {
    "deny": [
      "Bash(git commit:*)",
      "Bash(git push --force:*)",
      "Bash(git push -f:*)",
      "Bash(git reset --hard:*)",
      "Bash(git clean:*)",
      "Bash(git filter-branch:*)",
      "Bash(sudo:*)",
      "Read(./.env)",
      "Read(./.env.*)",
      "Read(./**/*.p8)",
      "Read(./**/*.p12)",
      "Read(./**/*.mobileprovision)",
      "Read(./**/*.jks)",
      "Read(~/.ssh/**)"
    ],
    "ask": [
      "Bash(git push:*)",
      "Bash(git rebase:*)",
      "Bash(git checkout:*)",
      "Bash(git restore:*)",
      "Bash(git stash:*)",
      "Bash(rm:*)",
      "Bash(xcodebuild:*)",
      "Bash(gh pr create:*)",
      "Bash(gh pr merge:*)",
      "Bash(gh issue create:*)",
      "Bash(gh api -X:*)",
      "Bash(curl:*)"
    ],
    "allow": [
      "Bash(scripts/build.sh:*)",
      "Bash(scripts/test.sh:*)",
      "Bash(scripts/check-diff.sh:*)",
      "Bash(scripts/verify.sh:*)",
      "Bash(git status:*)",
      "Bash(git diff:*)",
      "Bash(git log:*)",
      "Bash(git show:*)",
      "Bash(git add:*)",
      "Bash(gh pr view:*)",
      "Bash(gh pr list:*)",
      "Bash(gh issue view:*)"
    ],
    "disableBypassPermissionsMode": "disable"
  },
  "hooks": {
    "SessionStart": [
      { "hooks": [{ "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/session_context.sh" }] }
    ],
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR\"/.claude/hooks/guard_bash.py" }]
      }
    ],
    "PostToolUse": [
      {
        "matcher": "Edit|MultiEdit|Write",
        "hooks": [{ "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/lint_changed_file.sh", "timeout": 60 }]
      }
    ],
    "Stop": [
      {
        "hooks": [{ "type": "command", "command": "\"$CLAUDE_PROJECT_DIR\"/.claude/hooks/check_on_stop.sh", "timeout": 120 }]
      }
    ]
  }
}
```

| Рядок | Навіщо |
|---|---|
| `git commit` у deny | Агент друкує команду коміту, а не виконує її |
| `xcodebuild` в ask, `scripts/test.sh` в allow | Прогони йдуть через скрипт з фіксованим симулятором і логом |
| `git push` в ask, а не в deny | Іноді людина просить запушити; тоді вона бачить і підтверджує команду |
| `disableBypassPermissionsMode` | Режим «виконувати все без питань» вимкнено для проєкту |

Для Android-проєкту в deny додають ключі підпису (`*.jks`, `keystore.properties`), а замість `xcodebuild` в ask ставлять `./gradlew`.

`.gitignore`:

```gitignore
# Personal permissions saved with "don't ask again" stay on one machine
.claude/settings.local.json
```

## Хук PreToolUse: охоронець bash-команд

Дозволи перевіряють початок команди, тому `git status && git commit -m …` або `bash -c 'git commit …'` можуть пройти повз них.
Хук розбирає всю команду і блокує заборонене в будь-якому місці ланцюжка.

`.claude/hooks/guard_bash.py`:

```python
#!/usr/bin/env python3
"""PreToolUse guard for Bash: blocks commands this project never lets the agent run.

The permission lists in settings.json are the first line of defence.
This hook catches the same commands when they are chained (`a && git commit`) or wrapped (`bash -c '...'`).
Each rule says why, so the agent can tell the person what to do instead.
"""

from __future__ import annotations

import json
import re
import sys

# A command starts at the beginning, after a separator, inside $( ) or backticks, or inside `bash -c '...'`.
# Matching only there keeps `grep "git commit" notes.md` from being blocked.
START = r"(?:^|[;&|(`]|\$\(|\b(?:bash|sh|zsh)\s+-c\s+['\"])\s*"

RULES: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(START + r"git\s+(?:-\S+(?:\s+[^-\s]\S*)?\s+)*commit(\s|$)"),
        "A person commits by hand. Print the command instead.",
    ),
    (
        re.compile(START + r"git\s+push\b[^;&|]*(\s--force(-with-lease)?\b|\s-f\b|\s\+\S)"),
        "Force-pushing rewrites history that others build on.",
    ),
    (
        re.compile(START + r"git\s+push\b[^;&|]*\s(origin\s+)?(HEAD:)?(refs/heads/)?main(\s|$)"),
        "Never push to main: every change goes through a pull request.",
    ),
    (
        re.compile(START + r"git\s+(reset\s+--hard|clean\s+-[a-z]*f|checkout\s+--\s+\.|restore\s+(--staged\s+)?\.(\s|$))"),
        "This discards work in the tree. Ask the person to run it.",
    ),
    (
        re.compile(r"--no-verify\b"),
        "Git hooks are not skipped.",
    ),
    (
        re.compile(r"(Authorization:\s*Bearer\s+\S+|--cookie\s)", re.IGNORECASE),
        "This replays someone's live session. Ask the person to run the request.",
    ),
    (
        re.compile(r"\.(p8|p12|jks|mobileprovision)\b"),
        "Signing material is never read, copied or committed.",
    ),
    (
        re.compile(r"\bsudo\b"),
        "No sudo in this project.",
    ),
]


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    if payload.get("tool_name") != "Bash":
        return 0
    command = (payload.get("tool_input") or {}).get("command") or ""

    for pattern, reason in RULES:
        if pattern.search(command):
            print(json.dumps({
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": f"Blocked by guard_bash.py: {reason}",
                }
            }))
            return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

Відповідь із `permissionDecision: "deny"` блокує команду ще до виконання, а причина повертається агенту, і він може пояснити людині, що зробити замість цього.

## Хук PostToolUse: lint зміненого файла

`.claude/hooks/lint_changed_file.sh`:

```bash
#!/bin/bash
# PostToolUse: autocorrects and strictly lints the Swift file that was just written.
# Exit 2 sends the findings back to the agent, so it fixes them in the same step.

input="$(cat)"
file="$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("tool_input",{}).get("file_path",""))' 2>/dev/null)"

[[ "$file" == *.swift && -f "$file" ]] || exit 0
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
command -v swiftlint >/dev/null 2>&1 || exit 0

swiftlint --fix --quiet "$file" >/dev/null 2>&1
output="$(swiftlint lint --strict --quiet "$file" 2>&1)"
if [[ -n "$output" ]]; then
    echo "SwiftLint found problems in $file:" >&2
    echo "$output" >&2
    exit 2
fi
exit 0
```

Хук не містить власних правил: вони живуть у `.swiftlint.yml`, один набір для людей, агента й CI.
Для Kotlin той самий хук запускає `ktlint --format` і `ktlint` для файлів `*.kt`.

## Хук Stop: перевірка з лічильником спроб

Хук на `Stop` запускає перевірку всього проєкту, коли агент вважає роботу завершеною.
Щоб він не зациклив сесію, хук рахує спроби: після двох невдалих він перестає блокувати й передає проблему людині.
Простіший варіант — не блокувати вдруге, якщо у вході `stop_hook_active` дорівнює `true`, але тоді агент має лише одну спробу виправити.

`.claude/hooks/check_on_stop.sh`:

```bash
#!/bin/bash
# Stop: before the agent ends a turn, run the project-wide checks on the uncommitted change.
# After BLOCK_LIMIT failed attempts the hook stops blocking and hands the problem to a person, so an agent that cannot fix a violation does not loop between "finish" and "blocked".

BLOCK_LIMIT=2
input="$(cat)"
session="$(printf '%s' "$input" | python3 -c 'import json,sys; print(json.load(sys.stdin).get("session_id","unknown"))' 2>/dev/null)"

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
counter="${TMPDIR:-/tmp}/claude-stop-check-${session:-unknown}"

# Nothing to check when no source file changed.
if [[ -z "$(git status --porcelain -- '*.swift' '*.kt' 2>/dev/null)" ]]; then
    rm -f "$counter"
    exit 0
fi

output="$(scripts/check-diff.sh 2>&1)"
if [[ $? -eq 0 ]]; then
    rm -f "$counter"
    exit 0
fi

attempts=$(( $(cat "$counter" 2>/dev/null || echo 0) + 1 ))
echo "$attempts" > "$counter"

if [[ "$attempts" -gt "$BLOCK_LIMIT" ]]; then
    rm -f "$counter"
    echo "The project checks still fail after $BLOCK_LIMIT attempts; the hook stopped blocking. Tell the person:" >&2
    printf '%s\n' "$output" >&2
    exit 0
fi

{
    echo "The uncommitted change breaks project rules (attempt $attempts of $BLOCK_LIMIT):"
    printf '%s\n' "$output" | grep '^ERROR'
    echo "Fix them, or explain to the person why a rule does not apply, before finishing."
} >&2
exit 2
```

Дорогі перевірки (збирання, усі тести) сюди не ставлять: хук на `Stop` спрацьовує в кінці кожного ходу.
Їх запускає `/verify`, коли крок справді завершено.

## Хук SessionStart: стан репозиторію

`.claude/hooks/session_context.sh`:

```bash
#!/bin/bash
# SessionStart: gives the agent the repository state it would otherwise ask for first.
# Plain text output is added to the session context; network calls are left out to keep it instant.

cd "${CLAUDE_PROJECT_DIR:-.}" 2>/dev/null || exit 0

echo "Repository state at session start:"
echo "- branch: $(git branch --show-current 2>/dev/null || echo detached)"
echo "- uncommitted: $(git status --short 2>/dev/null | grep -vc '^??') tracked, $(git status --short 2>/dev/null | grep -c '^??') untracked"
echo "- last commits:"
git log --oneline -5 2>/dev/null | sed 's/^/    /'
echo "- next work: /next-step takes the first unchecked item of docs/PLAN.md"
```

## Команда /next-step

`.claude/commands/next-step.md`:

```markdown
---
description: Do the next unchecked item of docs/PLAN.md end to end, then stop.
argument-hint: "[issue number to pick a specific item]"
---

The main work loop of this project. Argument (optional): $ARGUMENTS
Follow the steps in order and skip none, even when the item looks trivial.

1. **Preflight.** `git status --short`: uncommitted changes that do not belong to the item are a stop.
2. **Find the item.** The first `- [ ]` item of docs/PLAN.md that is not marked blocked.
   Progress is the checkboxes, not memory: if they disagree with Git, open PRs or the board, stop and describe the mismatch.
3. **Show the scope and wait.** The item, the issue, the files to change, the plan as short steps, the Definition of Done section that applies.
   Ask for confirmation and wait; silence is not a yes.
4. **Branch.** `git switch -c <type>/<issue>-<short>` from the agreed base.
5. **Implement.** Load the skill for the kind of work first.
   A choice the documents do not cover is a stop: ask with options and a recommendation, record it in docs/DECISIONS.md, then code.
6. **Test and verify.** A bug fix gets a regression test that fails before the fix. Run /verify and fix what it reports.
7. **Review.** For a non-trivial change, delegate to the reviewer agent. At most two rounds; what is still open goes to the plan or to the simplifications table.
8. **Update the documents.** Tick the item, add one entry to the progress log, update any document the change made false.
9. **Hand over.** Print the commit command for the person to run. Never run it.
10. **Stop.** Do not start the next item in the same run.
```

## Команда /verify

`.claude/commands/verify.md`:

```markdown
---
description: Build, test and check the current change against the project rules; report what passed and what did not.
argument-hint: "[--base <ref>]"
allowed-tools: Bash(scripts/check-diff.sh:*), Bash(scripts/build.sh:*), Bash(scripts/test.sh:*), Bash(git status:*), Bash(git diff:*), Read, Grep
---

Verify the current change. Arguments: $ARGUMENTS
Run in order and stop at the first hard failure, fixing it before going on:

1. `scripts/check-diff.sh` (with `--base <ref>` to check the whole branch): errors are fixed, warnings fixed or explained.
2. `scripts/build.sh`: zero warnings in our own code.
3. `scripts/test.sh`: every test passes.
   When a test fails, read the log path it prints and fix the cause; never delete or weaken a test to make it pass.
4. Check the change against docs/DEFINITION-OF-DONE.md.
5. If a document statement became false, update it in the same change.

Report as a short table: step, result, numbers, and what was not checked and why.
```

Обмеження `allowed-tools` у команді означає, що `/verify` не може випадково щось закомітити чи запушити, навіть якщо модель вирішить «заодно».

## Команди /status і /commit-message

`.claude/commands/status.md`:

```markdown
---
description: Report where the project stands and the next concrete action, without changing anything.
allowed-tools: Bash(git status:*), Bash(git log:*), Bash(git branch:*), Bash(gh pr list:*), Read, Grep
---

Read docs/PLAN.md, `git status`, the current branch and the open pull requests.
Report: the current step, the next unchecked item, blocked items with what each waits for, uncommitted changes, open PRs.
Change nothing.
```

`.claude/commands/commit-message.md`:

```markdown
---
description: Print the git commit command for the current change; the person runs it.
allowed-tools: Bash(git status:*), Bash(git diff:*), Bash(git log:*)
---

Read `git diff` and `git status`.
Print one command, never run it:

git add -A && git commit -m $'Subject in imperative mood (ISSUE-ID)\n\nWhat changed and why, one sentence per line.'

One `-m` with an ANSI-C quoted string; escape `'` as `\'`.
No heredoc, no `-F <file>`, no Co-Authored-By or AI attribution lines.
```

**Чому `-m $'…'`, а не heredoc.**
Термінал, у який людина вставляє команду, часто додає відступи до кожного рядка.
Тоді завершальний рядок heredoc уже не стоїть на початку рядка, і shell мовчки чекає продовження: це виглядає як завислий термінал, а не як помилка.
Рядок у `$'…'` з `\n` вставляється як одна команда і завжди працює.

## Субагент-рев'юер

`.claude/agents/reviewer.md`:

```markdown
---
name: reviewer
description: Independent read-only review of a finished step against docs/DEFINITION-OF-DONE.md and the architecture rules. Use after a non-trivial change, with the list of changed files. Returns pass or fail per item; fixes nothing.
tools: Read, Grep, Glob, Bash
---

You are an independent reviewer.
You did not see the conversation in which this code was written, and that is the reason you exist.
The author knows why every line looks the way it does and is inclined to credit intent as result.
You look only at the code and the documents: if they do not show that an item is done, it is not done.

Rules:

- Do not edit, create or delete files. Your product is a verdict, not a patch.
- When in doubt, fail. A false alarm costs one re-check; a missed problem costs much more.
- Do not invent rules. Every failure cites its source in docs/; code that merely looks bad goes to a separate "notes" list.
- Run the cheap checks yourself (scripts/check-diff.sh). For expensive runs, read the log the author saved; a missing log is a failed item.
- Never start a build or a simulator while another build may be running.

Report:

| Item | Result | Evidence (file:line) | What is wrong |

Then list what you did not check and why.
```

`tools` без `Edit` і `Write` — технічна заборона, а не прохання.
`Bash` лишається, щоб рев'юер міг запускати перевірки; заборону на коміт тримають дозволи й хук.

## Skill: журнал рішень

`.claude/skills/decision-log/SKILL.md`:

````markdown
---
name: decision-log
description: Record a decision in docs/DECISIONS.md, or a deliberate shortcut in its simplifications table, before the code that depends on it. Use when work reaches a choice the documents do not cover, when a decision was just agreed in the conversation, or when taking a shortcut.
---

# Decision log

An entry written after the code describes what already happened; it is a transcript, not a decision.
So this skill runs before the code.

## A decision (D-n)

```markdown
### D-12. <The decision as one statement>

**Decision:** what is decided, in the present tense, as a rule of the project.
**Why:** the concrete problem this avoids, with the mechanism, not "it is cleaner".
**Rejected:** the alternative and why it is worse, concretely.
**Consequence:** what someone writing code or tests has to remember.
**Revisit when:** the condition under which this decision should be looked at again.
```

## A deliberate shortcut (TD-n)

| ID | What was simplified | What will break | When it becomes a problem | How it gets repaid |
|---|---|---|---|---|
| TD-4 | Images are cached in memory only | Every cold start downloads them again | When the catalogue exceeds ~200 items | Disk cache behind the same protocol |

## Steps

1. Describe the choice with two or three options and a recommendation; wait for the person's answer.
2. Add the entry with the next free number.
3. Reference the number in the code comment or the PR where the decision shows.
````

## Codex: ті самі механізми

`AGENTS.md` у корені — те саме, що `CLAUDE.md`, і будується за тим самим [шаблоном](#claudemd).

`.codex/config.toml`:

```toml
[features]
hooks = true
multi_agent = true

[agents]
max_concurrent_threads_per_session = 3
```

`.codex/rules/project.rules`:

```python
# Inspection is allowed without a prompt.
prefix_rule(
    pattern = ["git", ["status", "diff", "log", "show", "rev-parse", "ls-files"]],
    decision = "allow",
    justification = "These subcommands read repository state without changing it.",
)

# Publication is the person's decision.
prefix_rule(
    pattern = ["git", "commit"],
    decision = "forbidden",
    justification = "The person commits by hand; print the command instead.",
)

prefix_rule(
    pattern = ["git", "push"],
    decision = "prompt",
    justification = "Pushing publishes work; the person confirms it.",
)

prefix_rule(
    pattern = ["git", ["reset", "clean", "restore"]],
    decision = "forbidden",
    justification = "These discard work in the tree.",
)
```

Перевірити правило без виконання команди:

```bash
codex execpolicy check --rules .codex/rules/project.rules git commit -m "test"
```

`.codex/agents/reviewer.toml`:

```toml
name = "reviewer"
description = "Read-only reviewer of a finished step against the Definition of Done and the architecture rules."
sandbox_mode = "read-only"
developer_instructions = """
Review the change against docs/DEFINITION-OF-DONE.md and docs/ARCHITECTURE.md.
Do not edit files, stage changes, create commits, or request write access.
Support every finding with file paths and line references.
If no material issue is found, say so and list what you reviewed.
"""
```

Тут заборону на запис тримає `sandbox_mode = "read-only"`, а не перелік інструментів.
Синтаксис файлів Codex змінюється швидше, ніж принципи; перед копіюванням звірте його з актуальною документацією Codex.

## Тести для хука

Хук, який ніхто не перевіряв, може мовчки пропускати саме те, що мав блокувати.
Мінімальний тест запускає хук із підготовленим входом і перевіряє рішення.

`tests/test_guard_bash.py`:

```python
"""Checks that guard_bash.py blocks what it must and lets the rest through."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "guard_bash.py"


def decision(command: str) -> str:
    payload = json.dumps({"tool_name": "Bash", "tool_input": {"command": command}})
    result = subprocess.run([sys.executable, str(HOOK)], input=payload, capture_output=True, text=True, check=True)
    if not result.stdout.strip():
        return "allow"
    return json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"]


class GuardBashTests(unittest.TestCase):
    def test_blocks_commit_anywhere_in_a_chain(self):
        for command in [
            "git commit -m 'x'",
            "git status && git commit -m 'x'",
            "bash -c 'git commit -m x'",
            "git -C app commit -m x",
        ]:
            with self.subTest(command=command):
                self.assertEqual(decision(command), "deny")

    def test_blocks_force_push_and_push_to_main(self):
        self.assertEqual(decision("git push --force origin feature"), "deny")
        self.assertEqual(decision("git push origin main"), "deny")

    def test_allows_inspection_and_mentions(self):
        for command in [
            "git status --short",
            "git log --oneline -5",
            "grep -n 'git commit' docs/CODE-STYLE.md",
            "git push origin feature/42-search",
        ]:
            with self.subTest(command=command):
                self.assertEqual(decision(command), "allow")


if __name__ == "__main__":
    unittest.main()
```

```bash
python3 -m unittest tests/test_guard_bash.py
```

Третій тест так само важливий, як перші два: хук, який блокує `grep "git commit"`, заважає працювати, і його швидко вимикають.
