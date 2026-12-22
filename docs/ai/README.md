# AI-assisted development: Claude Code and Codex in a mobile project

**English** · [Українська](README.uk.md)

> **This is general advice, not the documentation of a particular project.**
> The projects, rules and commands in the examples are invented or generalised and only show the approach.

An AI agent writes code fast, but it does not remember yesterday's conversation, can miss a rule in a long instruction and does the right thing and the wrong thing with the same confidence.
So the quality of work with an agent is decided not by the model or a lucky prompt but by how the repository is set up: what the agent reads, what it is allowed to do, what is checked automatically and where it stops and asks a person.

This page describes such a setup for a mobile project using Claude Code as the example, with the Codex CLI equivalents.
Ready files to copy are in the [recipes](recipes.md).

## In short

- **A rule that exists only as text is not enforced.** Every rule a program can check is checked by a program: a script, a hook or a permission.
- Instructions for the model (rules, skills, commands, subagents) can be missed or reinterpreted; hooks and permissions are enforced by the harness regardless of what the model decides.
- The agent setup lives in Git next to the code and goes through review like code.
- The agent can read, build and test; a person publishes: commits, pushes, merges, board changes.
- A decision the documents do not cover is a stop and a question, not improvisation in code.
- The reviewer does not see the conversation in which the code was written and cannot change anything.
- Checks have tests of their own: a guard that does not catch a deliberate violation guarantees nothing.

## Six mechanisms

| Mechanism | Where it lives (Claude Code) | Who runs it | Context |
|---|---|---|---|
| **Rules** | `AGENTS.md`, imported by `CLAUDE.md` | Loaded at the start of every session | The main conversation |
| **Skills** | `.claude/skills/<name>/SKILL.md` | The model itself, when the task matches the `description` | The main conversation |
| **Commands** | `.claude/commands/<name>.md` | A person, as `/name` | The main conversation |
| **Subagents** | `.claude/agents/<name>.md` | The model delegates a task | **Separate, clean** |
| **Hooks** | `.claude/hooks/` + `settings.json` | The harness, on an event | Outside the model: an ordinary shell |
| **Permissions** | `.claude/settings.json` | The harness, on every tool call | Outside the model |

The line that explains everything else runs between the first four and the last two.
Rules, skills, commands and subagents are text for the model, and the model may not notice it.
A hook is code that always runs, and a permission is a rule the model cannot get around.
So an important rule is written down in text (so the model understands why) and in a mechanism (so it holds when the model makes a mistake).

### Rules: `AGENTS.md` and `CLAUDE.md`

`AGENTS.md` is the single contract every agent reads, whatever tool runs it.
`CLAUDE.md` is the line `@AGENTS.md` and only what is specific to Claude Code, for example its commands, agents and hooks.
A rule is never copied into both files: copies drift apart, and then nobody knows which one is true.
Claude Code loads `CLAUDE.md` at the start of every session, so the rules have to be short and practical, not an encyclopaedia.

| What to put in | What to move to `docs/` |
|---|---|
| Stack and versions, build and test commands | Explanations of the architecture |
| Layers and the direction of dependencies in one paragraph | Full dependency tables and examples |
| Prohibitions: what the agent never does | The history of decisions (ADR) |
| Where to look for answers: a table of documents | Feature specifications |
| Process rules: when to stop, how to print a commit | API references |

The most useful process rule: **a decision the documents do not cover is a stop, not improvisation**.
A decision silently made in code leaves no trace: a year later it can be neither found nor challenged.
The agent offers options with a recommendation, a person chooses, the decision is written into the decision log, and only then is the code written.

There is also a personal `~/.claude/CLAUDE.md` with one person's preferences: comment style, commit format.
The project file takes priority on project questions, and if it deliberately departs from the personal one, it says why.

### Skills: knowledge loaded on demand

A skill is an instruction for one kind of work: "how to build a new screen", "how to write a test", "how to add an endpoint".
The model sees only the name and the description and reads the whole file when the task matches the description.
So `CLAUDE.md` stays short, and the detailed rules appear in the context exactly when the matching file is being written.

A good skill is a working card, not an article: steps, required files, prohibitions, an example, and a section "what the documents do not define — ask".
The `description` is written as a trigger condition: "Use before creating or moving any Swift type."

### Commands: the work loop a person starts

A command is a script that only a person starts: `/next-step`, `/verify`, `/status`.
The difference from a skill is fundamental.
If the project forbids moving on to the next step automatically, then the "do the next step" loop has to be a command: a skill the model starts by itself would break the very rule it serves.

### Subagents: reviewers and writers

A subagent works in a separate context and returns only the result to the main conversation.
It has two roles: a **reviewer** reads and returns a verdict, and a **writer** writes tests in its own folders.
Both are useful for the same reason: the subagent has not seen the conversation in which the code was written.

#### Reviewer

The first role is **reviewer**, and two decisions make it useful:

1. **It has not seen the conversation in which the code was written.**
   The author knows why every line is the way it is and tends to count the intent as the result.
   The reviewer looks only at the code and the documents: if they do not show that an item is done, it is not done.
2. **It has no tools for writing.**
   Its product is a verdict, not a fix.
   Whoever fixes what they found tends to declare it fixed, and the finding, the most valuable part of a review, disappears.

Four more rules worth giving every reviewer:

- **When in doubt, fail.** A false alarm costs one check; a missed problem costs much more.
- **Do not invent rules.** Every requirement of the reviewer has a source in the documents; "looks bad" without a broken rule is a separate note, not a failure.
- **Say what was not checked.** A report "everything passed" without a list of checks looks the same as a review in which nothing was done.
- **Do not repeat expensive runs, read their logs.** But a missing log is a failed item: there is no evidence.

#### Writer

A test written by the same agent that wrote the code repeats the code's assumptions; a separate writer tests the stated behavior instead.
A writer agent writes only tests, and four rules keep it useful:

- **It writes only in its own folders**, such as `Tests/` or `tests/e2e/`, and never touches production code.
- **It runs the tests it wrote** and returns their output; a test that was never run is not written.
- **It never reviews its own work**; after the writer an independent reviewer runs.
- **It receives the behavior description**, a behavior number `B-n` or acceptance criteria, not the conversation in which the code was written.

#### Rules for delegation

1. The main agent makes the production edits; reviewers only read.
2. Writer agents write only in their own folders, and two writers never work on the same files in parallel.
3. The number of child agents is limited: in Codex by `[agents] max_concurrent_threads_per_session = 3` in `.codex/config.toml` (see the example in the [recipes](recipes.md#codex-the-same-mechanisms)), in Claude Code by a rule in `AGENTS.md`.
4. The main agent waits for every reviewer and only then reports.
5. Only one agent at a time runs a build or simulator tests: two parallel runs on one simulator fail, and the failure looks like a bug in the code.

### Hooks: checks that do not depend on the model

A hook is a command the harness runs on an event.
If a hook exits with code `2`, the action is blocked, and its message goes back to the model as feedback it has to take into account.

| Event | When | What to put there | Example |
|---|---|---|---|
| `SessionStart` | The start of a session | The repository state, so the agent does not ask about it | Branch, uncommitted changes, last commits |
| `PreToolUse` | Before a tool call | Prohibitions that permissions do not catch | `git commit` inside `a && git commit` or `bash -c '…'` |
| `PostToolUse` | After a file edit | A quick check of one file | SwiftLint or ktlint on the file just changed |
| `Stop` | When the agent considers the work done | A check of the whole project | Layer boundaries, rules on added lines |

**Why lint on `PostToolUse` and not on `PreToolUse`.**
After the edit the file is already on disk, so the linter has something to read and the autofix has something to fix.
Before the edit a hook could only guess the text that is about to be written.

**Why layer boundaries on `Stop` and not after every file.**
In the middle of the work half the files do not exist yet: a new type is already used, but its file has not been written yet.
A check on every edit would give false alarms every other time.
`Stop` is the moment the agent claims the work is done, and that is exactly when the project must be consistent.

**Protection against loops.**
A `Stop` hook receives the `stop_hook_active` field: if the agent has already been stopped by this hook once, the hook must not block forever.
An attempt counter is even more reliable: after two failed attempts the hook stops blocking and shows the problem to a person.
Otherwise an agent that cannot fix the violation spins between "finish" and "blocked".

**Fail closed.**
A guard refuses the action rather than allowing it when it cannot be sure what is about to run:

- the input is broken JSON or has no `command` field;
- the command cannot be parsed, for example an unclosed quote, a nested `bash -c` or `$(…)`;
- the file path cannot be determined.

A guard that guesses is a green light that means nothing.

### Permissions: policy, not convenience

| Level | What to put there | Why |
|---|---|---|
| **deny** | `git commit`, `git push --force`, `git reset --hard`, `git clean`, `sudo`, reading `.env`, signing keys, `~/.ssh` | Publishing, destroying work and secrets |
| **ask** | `git push`, `rm`, `git checkout`, `git restore`, creating PRs and issues, network requests | The action is visible to others or irreversible, but sometimes needed |
| **allow** | Build, test and check scripts, `git status`, `git diff`, `git log`, viewing PRs and issues | Viewing and checks that should go through without questions |

Four decisions here are policy:

- **`git commit` in deny.** The agent does not commit but prints a ready command, and a person sees exactly what goes into the history.
  The "do not commit" rule becomes enforced, not just written.
- **Bare `xcodebuild` in ask, and the test script in allow.** Then runs go through the script, which fixes the simulator, turns off parallel clones and writes the log to disk: the permission does not only forbid, it also directs the work.
- **`.claude/settings.local.json` is in `.gitignore`.** The shared policy lives in Git, and a permission one person gave themselves with the "don't ask again" button must not silently become team policy.
- **`disableBypassPermissionsMode`.** A project can forbid the mode in which the agent runs everything without asking.

#### Two modes of handing a change to Git

| Mode | What the agent does | When |
|---|---|---|
| Ordinary | Prints `git add -A && git commit -m …` | A personal project, where the working tree contains only this step's changes |
| Strict | Stages nothing; prints `git add -- <files>` with the list and the commit command separately | A team or regulated project, and any working tree with unrelated changes |

The strict mode is safer because `git add -A` takes everything into the commit, including a file the agent created by accident or someone else's uncommitted work.
In the strict mode `git add` moves from `allow` to `ask`, so the person confirms which files are staged.
The [recipes](recipes.md#the-status-and-commit-message-commands) show both commit-message commands.

Permissions do not catch commands wrapped in a chain or in `bash -c`.
So the most important prohibitions are duplicated with a `PreToolUse` hook that parses the whole command: [an example in the recipes](recipes.md).

## What may reach the model provider

Everything the agent reads goes to the model provider, so the data boundary is what the agent is allowed to read.

- Forbidden: secrets, keys, tokens, personal data of citizens, production data, database dumps and logs with personal data.
- Test data is synthetic and lives in the repository.
- A project with sensitive data uses only a plan or contract that does not store the data and does not train on it, and records that decision in the decision log.
- Reading files with secrets is blocked in `permissions.deny` (`.env`, `*.pem`, `*.key`, `*.p8`, `*.p12`, `~/.ssh`, `~/.aws`), not only forbidden in the text.
- If the agent finds a secret, it stops and tells the person, and the secret is treated as compromised and rotated.

The ready section to copy into `AGENTS.md` is in [the recipes](recipes.md#agentsmd-and-claudemd).

## The work loop: one step of the plan

A loop that works well for a mobile project rests on three documents: a plan with checkboxes, a decision log and the Definition of Done.

```
/next-step
  ├─ reads the plan, takes the first unchecked and unblocked item
  ├─ if the plan disagrees with Git, PRs or the board — stops and describes the mismatch
  ├─ shows the scope: task, files, plan, Definition of Done → waits for "yes"
  ├─ branch and task status on the board
  ├─ tests, then code; a decision outside the documents — stop and ask
  ├─ /verify: rules, build, tests, warnings
  ├─ reviewer subagent → fixes                       [no more than two rounds]
  ├─ updates the plan, the progress log, the documents
  ├─ prints the commit command                       [does not run it]
  └─ stops
```

**Why stop after every step.**
The end of a step is the place where a person decides what comes next: review, commit, change the plan.
An agent that moves on by itself turns ten small decisions into one big one that can no longer be reviewed.

**Why no more than two review rounds.**
Without a ceiling the loop does not converge: each round finds smaller things but costs as much as the first.
What remains after the second round goes into the plan or the tech debt table instead of a third round.

**Why progress is checkboxes and not the agent's memory.**
The agent does not remember the previous session.
The state has to be in files and checked against Git: "the item is ticked, but there is no PR" is a stop, not a guess.

### Review findings as a backlog

A large review produces more findings than one change can answer.
They go into `docs/REVIEW-TODO.md`, each with a number R-n, a severity, the files it touches and acceptance criteria.
The backlog lives in Git, not in the memory of a session, so the findings survive the conversation in which they appeared.
`/fix-review` takes the first open finding, `/fix-review R3` takes a specific one, and `/fix-review all` takes the whole highest-severity group.
One severity group is one commit.

## Checks that check themselves

The strongest setups rest not on the AI layer but on ordinary scripts the AI layer calls.
Ready scripts for iOS are in [tools/ios/](../../tools/ios/README.md), and for Android in [tools/android/](../../tools/android/README.md).
The files in the [recipes](recipes.md) are not just text either: the [handbook's CI](../../ci/README.md#recipes-that-actually-work) builds a project from them and runs the hooks and their tests.

| Script | What it guarantees |
|---|---|
| **Build** | A signed simulator build; warnings split into "ours" and "foreign" (macros, packages), with zero of "ours" |
| **Tests** | A fixed simulator, no parallel clones, the full log on disk, its path at the end of the output |
| **Rules on added lines** | Forbidden constructs are checked only in new lines, so a rule can be introduced into an old project without a mass fix |
| **Architecture guard** | Imports between layers, forbidden dependencies, rules the compiler does not see |
| **Full check** | One run of everything above in the right order: a mechanical Definition of Done |

Two techniques make an architecture guard reliable:

- **`--self-test`.** The script creates a deliberately broken tree and checks that every rule fires, while a clean tree gives no findings.
  A guard nobody has checked is a green light that means nothing.
- **A visible exception.** A violation can be allowed only by a marker on the same line, for example `// invariant:allow — reason`.
  The exception stays visible in review instead of hiding in configuration.

The same scripts are worth plugging in twice: as a hook for the agent and as a build phase or CI.
Then the rule works regardless of who wrote the code and with what.

## Documents an agent can work from

An agent starts each session with no memory, so the repository itself has to answer the questions it would otherwise ask a person.
The minimum set below is enough for it to find the purpose, the next step, the rules and the proof that the work is done.

| Document | What is in it | Example |
|---|---|---|
| `README.md` | Purpose, how to run it, results, known limitations, a map of the documentation | RouteReady-web |
| `docs/README.md` | Index: which document answers which question | RouteReady |
| `docs/PLAN.md` | Plan with checkboxes, decisions D-n, deliberate shortcuts TD-n | RouteReady |
| `docs/ARCHITECTURE.md` | Layers, direction of dependencies, invariants | RouteReady |
| `docs/TESTING.md` | What is checked with what, a behavior-to-test map | RouteReady-web |
| `docs/DEFINITION-OF-DONE.md` | Checklist for a step and a release | RouteReady |
| `docs/AI-WORKFLOW.md` | How the agent works: skills, commands, agents, hooks | RouteReady |
| `docs/DELIVERY.md` | CI, releases, publishing, what to do when it fails | RouteReady-web |
| `CHANGELOG.md` | The Keep a Changelog format, an `[Unreleased]` section | RouteReady |

## Claude Code and Codex

The mechanisms are almost the same in both tools; the files and details differ.

| What | Claude Code | Codex CLI |
|---|---|---|
| Project rules | `AGENTS.md`, imported by `CLAUDE.md` | `AGENTS.md` |
| Configuration | `.claude/settings.json` | `.codex/config.toml` |
| Command permissions | `permissions` in `settings.json`: deny, ask, allow | `.codex/rules/*.rules`: allow, prompt, forbidden |
| Hooks | `hooks` in `settings.json` | `.codex/hooks.json` and scripts |
| Subagents | `.claude/agents/*.md` with a `tools` list | `.codex/agents/*.toml` with `sandbox_mode = "read-only"` |
| Skills | `.claude/skills/<name>/SKILL.md` | `.agents/skills/<name>/SKILL.md` |
| Commands | `.claude/commands/*.md`, `/name` | Skills with explicit invocation: `$name` |
| Personal settings | `.claude/settings.local.json`, `~/.claude/` | `~/.codex/` |

What to know about Codex separately:

- The project configuration takes effect only after a person has marked the repository as trusted, and hooks are trusted separately by content hash: a changed hook has to be reviewed and trusted again.
- Command rules can be checked without running anything: `codex execpolicy check --rules .codex/rules/project.rules git status`.
- The repository does not choose the model, the keys or the sandbox mode: those are the individual developer's settings.

Hooks and rules have tests of their own: a separate suite checks that a forbidden command is really blocked and an allowed one goes through.
It is the same principle as the guard's `--self-test`.

## Limits

Hooks and permissions are safety catches, not a complete security system.
Some actions can slip past a tool's filter, and no hook replaces a sandbox, confirmations and human review.

What each mechanism enforces depends on where it runs:

| Mechanism | Claude Code | Codex | A person without an agent | CI |
|---|---|---|---|---|
| `permissions` and Claude hooks | ✅ | ❌ | ❌ | ❌ |
| `.codex/rules` and Codex hooks | ❌ | ✅ | ❌ | ❌ |
| Scripts (`verify.sh`, guards) | ✅ | ✅ | ✅ | ✅ |

The shared gate is the scripts and CI; hooks only return an error to the agent earlier.

An allow list of commands is not an isolation boundary.
Allowed commands such as `npm run`, `xcodebuild` and `swift test` execute code the agent can edit itself: a script in `package.json`, a build phase or a test.
So the sandbox is the main isolation, and permissions are the second line.

### Sandbox

Claude Code can run Bash commands in a sandbox: at the operating-system level they write only to the working tree and `$TMPDIR`, and network traffic goes through a proxy with a list of allowed domains.
The project enables it in `.claude/settings.json`:

| Key | Value | Why |
|---|---|---|
| `sandbox.enabled` | `true` | Turn on Bash isolation |
| `sandbox.allowUnsandboxedCommands` | `false` | Strict mode: the agent cannot rerun a blocked command outside the sandbox |
| `sandbox.failIfUnavailable` | `true` | Do not run commands without isolation when the sandbox is unavailable |
| `sandbox.network.allowedDomains` | only the hosts needed, for example `registry.npmjs.org` | A network allow list |
| `sandbox.network.strictAllowlist` | `true` | Refuse, not ask, for hosts outside the list |
| `sandbox.excludedCommands` | a list as short as possible | What does not work in the sandbox; every exception needs a reason |

The Claude Code documentation says directly that the sandbox is not a security boundary, and it does not close everything:

- Without `allowUnsandboxedCommands: false` the agent can rerun a blocked command outside the sandbox.
- The Read, Edit and Write tools, hooks and MCP servers work outside the sandbox, so the `permissions.deny` entries that block reading secrets stay mandatory.
- Environment variables and the Keychain are not isolated.
- For a real security boundary, as in a government project or with sensitive data, the agent works in a separate virtual machine or container without access to the person's keys.

Codex takes the sandbox mode and the network setting from the developer's personal configuration, so the project's `AGENTS.md` states the expected mode: `sandbox_mode = "workspace-write"` with the network disabled.

It is just as worth writing down **what the setup deliberately lacks**, and why:

| What is missing | Why |
|---|---|
| MCP servers and plugins in the repository | Every integration adds permissions, keys and one more place data can leak to |
| Automatic commits and pushes | Publishing is a person's decision |
| A full check after every turn | Build and tests take minutes; `/verify` or a `Stop` hook runs them, not every edit |
| Choosing the model in the repository | That is a developer's setting, not the project's |

## How to introduce it into an existing project

There is no need to start with all six mechanisms.

1. **Permissions:** `git commit` and destructive commands in deny, viewing in allow.
   Five minutes and the biggest effect.
2. **Build and test scripts** with a fixed simulator and a log on disk.
3. **A short `AGENTS.md`, imported by `CLAUDE.md`:** stack, commands, prohibitions, a table of documents.
4. **A check of rules on added lines** and a `Stop` hook that runs it.
5. **A `/verify` command**, then `/next-step` together with a plan with checkboxes.
6. **A reviewer subagent** with read-only access.

Until the team has agreed on a shared setup, it can be tried locally: `.claude/`, `AGENTS.md` and `CLAUDE.md` go into `.gitignore`.
Then the shared documents, commits and PRs mention nothing of this setup and give the ordinary equivalent instead: `xcodebuild …` instead of a script, `gh pr list` instead of a custom command.
When the team agrees, the setup is committed, and only `settings.local.json` stays personal.

## Live examples

The author's public learning projects in which these mechanisms work in real code:

| Project | What to look at there |
|---|---|
| [RouteReady](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code) | Claude Code: 11 architecture invariants with `--self-test`, `verify.sh` as a release gate, hooks on `PreToolUse`, `PostToolUse` and `Stop`, a Bash guard against chained and wrapped commands, read-only reviewers and test-writer agents, the `REVIEW-TODO` backlog with `/fix-review`, CI on two Xcode versions, an honest "what is missing" table |
| [RouteReady for the web](https://github.com/dsprogramming/typescript-server-driven-onboarding-playwright) | Claude Code in a TypeScript project: `AGENTS.md` shared by every agent, a parity auditor that checks the port against the iOS specification, a Bash guard against commits and network calls, every hook proven by `npm run test:hooks`, an executable layer boundary guard |
| [RestaurantReservation](https://github.com/dsprogramming/claude-code-swiftui-ddd-restaurant-reservation) | Claude Code: a Definition of Done checking subagent, a decision log skill with an ADR template, the layer boundary guard as a hook and as a build phase, an attempt counter on `Stop` |
| [Pagination & Async Images](https://github.com/dsprogramming/swiftui-pagination-async-images) | Codex CLI: `AGENTS.md`, command rules, a hook policy with tests, three reviewers with `sandbox_mode = "read-only"`, an offline full check |
| [spec-to-project](https://github.com/dsprogramming/spec-to-project) | A Markdown specification becomes a building Xcode or Android project; Claude Code commands for the full cycle |

## Common mistakes

| Mistake | Better |
|---|---|
| All the rules in one long `CLAUDE.md` | A short `CLAUDE.md`, details in skills and `docs/` |
| "Do not commit" only in text | `git commit` in deny and a hook for command chains |
| A reviewer that fixes things itself | The reviewer only reads and returns a verdict |
| A full check on every edit | Quick things on `PostToolUse`, expensive ones on `Stop` or `/verify` |
| A `Stop` hook without loop protection | `stop_hook_active` and an attempt counter |
| A check without tests of itself | `--self-test` and hook tests |
| Personal permissions in Git | `settings.local.json` in `.gitignore` |
| The agent moves on to the next step by itself | A command that ends with a stop |
| The same agent writes the code and its tests | A writer agent that sees the behavior, not the implementation |

## Checking the setup

- [ ] The agent cannot commit, push, reset changes or read secrets
- [ ] The prohibitions work inside command chains too
- [ ] `AGENTS.md` says which data may reach the model provider, and `deny` blocks reading secrets
- [ ] Bash runs in a sandbox; permissions are the second line, not the only one
- [ ] `AGENTS.md` is shorter than a few screens and refers to `docs/`
- [ ] Rules live in `AGENTS.md`; `CLAUDE.md` imports it and repeats nothing
- [ ] Each document in the table exists or the README says why not
- [ ] There is one command that checks everything: rules, build, tests, warnings
- [ ] The reviewer has no tools for writing
- [ ] A `Stop` hook cannot put the session into a loop
- [ ] The checks have tests or a `--self-test`
- [ ] Personal settings do not get into Git
