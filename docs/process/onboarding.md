# Onboarding: a working computer on the first day

**English** · [Українська](onboarding.uk.md)

> **This is a general process, not the rules of a particular project.**
> Organisation and repository names in the examples are invented: replace `example-org` and `design` with your own.

This guide takes a new team member from an empty computer to the first task in a team repository.
It suits developers, QA, designers and team leads alike: the tools are the same, only the repositories differ.
Each step ends with a check, so a problem shows up at the step that caused it.

## Contents

1. [Tools](#1-tools)
2. [Access to GitHub](#2-access-to-github)
3. [The team's repositories](#3-the-teams-repositories)
4. [An AI assistant](#4-an-ai-assistant)
5. [The handbook scripts](#5-the-handbook-scripts)
6. [First-day checklist](#6-first-day-checklist)
7. [If something goes wrong](#7-if-something-goes-wrong)

## 1. Tools

Everything runs in an ordinary terminal: Terminal on macOS, PowerShell on Windows.
Four tools are needed: a package manager, `git`, the GitHub CLI `gh` and Python 3.

**macOS.**
The command line tools from Apple bring `git` and `python3`:

```bash
xcode-select --install
```

Homebrew installs everything else; the install command is on https://brew.sh.
Then:

```bash
brew install gh
```

**Windows.**
`winget` comes with Windows 10 and 11:

```bash
winget install --id Git.Git -e
```

```bash
winget install --id GitHub.cli -e
```

```bash
winget install --id Python.Python.3.12 -e
```

Open a new terminal after installing, so that it sees the new commands.

**Check.**

```bash
git --version && gh --version && python3 --version
```

Each command prints a version; on Windows the last one may be `python --version`.

## 2. Access to GitHub

Ask the team lead to add your GitHub account to the organisation and to the team that owns the repositories you need.
Then sign in from the terminal:

```bash
gh auth login
```

Choose GitHub.com, HTTPS and "Login with a web browser", and allow `gh` to set up Git with the same login.
The board scripts also need the `project` scope:

```bash
gh auth refresh -s project
```

**Check.**

```bash
gh auth status
```

The output shows your login and, among the scopes, `repo` and `project`.

```bash
gh repo view example-org/design
```

If this prints the repository's description, you have access; `Could not resolve to a Repository` means the invitation is not accepted yet or is missing.

## 3. The team's repositories

Keep the team's repositories in one folder, so that a script, an agent and a person all find them in the same place:

```bash
mkdir -p ~/Projects && cd ~/Projects && gh repo clone example-org/design
```

`gh repo clone` uses the login from the previous step, so no separate SSH key or password is needed.
A repository without code, such as the design team's one, is still worth cloning: its README, issue forms and `AGENTS.md` are what the AI assistant reads.

**Check.**

```bash
cd ~/Projects/design && git status
```

The output says `On branch main` and `nothing to commit`.

## 4. An AI assistant

An AI assistant works inside a cloned repository and follows the rules written there.
Install the one the team uses; the installers change over time, so the official page is the source of truth.

| Assistant | Install | Official page |
|---|---|---|
| Claude Code | `brew install --cask claude-code` | https://docs.claude.com/en/docs/claude-code/setup |
| Codex CLI | `brew install --cask codex` | https://developers.openai.com/codex/cli |

Start it from the repository's folder, not from the home folder:

```bash
cd ~/Projects/design && claude
```

The first start opens a browser to sign in with the account the team gave you.

**What the assistant reads first.**
`AGENTS.md` in the repository holds the rules for every agent: what the project is, what the agent may not do and how to check its work.
Claude Code reads it through `CLAUDE.md`; Codex reads it directly.
If a repository has no `AGENTS.md`, ask the team lead before giving the agent a task: without rules it decides everything by itself.
How these files are built is described in [AI-assisted development](../ai/README.md).

**Safe defaults.**

- Leave the permission mode at its default: the agent asks before it runs a command or changes a file.
- The agent prepares changes; a person commits, pushes and publishes.
- Do not paste passwords, tokens or personal data into a chat with the agent.

**Check.**
Ask the assistant: "What is this repository and what are you not allowed to do here?"
The answer should retell the README and the prohibitions from `AGENTS.md`.

## 5. The handbook scripts

The scripts that file bugs, design tasks and epics live in this handbook, so clone it next to the team's repositories:

```bash
cd ~/Projects && gh repo clone dsprogramming/mobile-team-handbook
```

Every script has `--dry-run`: it checks the input and shows what would be created, without creating anything.
A first safe run, from the scripts folder, with the repository where the issues would live:

```bash
cd ~/Projects/mobile-team-handbook/tools/board && python3 create_issues.py --file example-bugs.md --repo example-org/design --project <number> --dry-run
```

`<number>` is the board number from its address, `github.com/orgs/<org>/projects/<number>`.
The output lists the issues the file would create, or the lines that need fixing.
What each script does is described in [Board scripts](../../tools/board/README.md); the QA guide is [Bug reports](qa-bug-reports.md).

## 6. First-day checklist

- [ ] `git`, `gh` and `python3` print their versions
- [ ] `gh auth status` shows the `repo` and `project` scopes
- [ ] Every repository you need opens with `gh repo view`
- [ ] The repositories are cloned into one folder, and `git status` is clean
- [ ] The AI assistant starts from a repository's folder and retells its rules
- [ ] A handbook script runs with `--dry-run` without errors
- [ ] You know the team's board and where your first task is

## 7. If something goes wrong

| Message | Cause and fix |
|---|---|
| `command not found: gh` | The terminal was opened before the install: open a new one |
| `xcrun: error: invalid active developer path` | The command line tools are missing: `xcode-select --install` |
| `gh auth … failed` or `HTTP 401` | Not signed in: `gh auth login` |
| `missing required scopes [project]` | `gh auth refresh -s project` |
| `Could not resolve to a Repository` | No access yet: ask the team lead to check the invitation |
| `Permission denied (publickey)` | The repository was cloned over SSH without a key: clone it again with `gh repo clone` |
| The agent asks for a permission you do not understand | Decline it and ask the team lead: a refusal is always safe |
