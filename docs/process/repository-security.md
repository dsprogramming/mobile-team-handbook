# Repository security and the review process

**English** · [Українська](repository-security.uk.md)

> **This is a general process, not the rules of a particular project.**
> Repository names, branch names and check names in the examples are invented.

A repository is where a change becomes visible and permanent, so the rules that protect it belong to the process, not to memory.
This document covers the repository settings and the review habits that keep changes reviewed, traceable and authentic, with or without an AI agent.
Each section ends with a check a person can run.

## The main branch is protected by a ruleset

A ruleset on `main` is the minimum protection.
It forbids deleting the branch and force-pushing, keeps history linear, lets changes in only through a pull request, requires the CI checks to pass and requires signed commits.
A ruleset is a GitHub setting, not a file in the repository, so a person changes it one step at a time and checks the result after each step.

**Check.** A direct push to `main` is refused, a force push is refused, and a pull request with green checks is the only way in.

## A pull request even for one person

A pull request is not only for teams: for one developer it records what was checked, runs CI before the merge and leaves a review trail.
The description says what changed, how it was tested and which risks remain.
The author merges after the required checks are green and, for a substantial change, after a reviewer has looked at it.

**Check.** Every change, including a one-line fix, arrives through a pull request whose description says what was checked.

## AI assistance in a pull request

The pull request template has an **AI assistance** section: what the agent did, which files it changed and what the person verified themselves.
The section is filled in even when no agent was involved: "No AI assistance" is a valid answer.
A reader must be able to see where the agent's work ended and the person's review began.

**Check.** The [pull request template](../templates/pull_request_template.md) has the AI assistance section, and a recent pull request names both the agent's work and the person's verification.

## Signed commits and tags

Commits and tags are signed with an SSH key, so anyone can verify who made them.
The same public key is added to GitHub as a **Signing Key** in Settings → SSH and GPG keys → New SSH key → Key type: Signing Key.

```bash
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
git config --global tag.gpgsign true
```

**Check.** `git log --show-signature -1` shows a good signature, and GitHub marks the commit as verified.

## Actions are pinned to a commit SHA

A workflow that references `actions/checkout@v7` follows a tag that can be moved.
Every `uses:` names the full commit SHA with the version in a comment: `uses: actions/checkout@<sha> # v7`.
The SHA is read from the tag:

```bash
gh api repos/actions/checkout/commits/v7 --jq .sha
```

**Check.** No workflow contains `uses:` with a version tag; every action names a full SHA and a version comment.

## Dependabot keeps the pins fresh

Dependabot watches `github-actions` and the project's package manager and opens a pull request weekly.
Dependabot opens a pull request for a pinned action when the same line carries its version comment.
It does not create Dependabot alerts for actions pinned to a SHA, so version updates keep those pins current.

**Check.** `.github/dependabot.yml` exists, and Dependabot pull requests appear for actions and dependencies.

## SECURITY.md and private vulnerability reporting

`SECURITY.md` says how to report a vulnerability and what the team promises: a contact, an expected response and a scope.
Private vulnerability reporting is enabled in the repository settings, so a researcher can report without opening a public issue.

**Check.** A reporter finds `SECURITY.md` and can open a private report, and the repository does not ask for a public issue.

## Least privilege in workflows

Every workflow starts with `permissions: contents: read` and grants more only to the job that needs it, with a comment that says why.
A workflow that must publish a release gets write permission in that job only, not for the whole workflow.

**Check.** Each workflow declares `permissions` at the top level, and a wider permission appears only on the job that needs it.

## A stable required check name

The ruleset requires a check by name, so the job name must not change with workflow inputs.
A name such as `Verify on ${{ inputs.runner }}` disappears when the runner changes; a constant name such as `Gate` stays.

**Check.** The required check has the same name in every run, including manual runs with different inputs.

## A threat model for everything public

A public site, API or app has a one-page threat model: assets, who might attack, how they would attack and what protects each asset.
The team accepts the remaining risks explicitly and names an owner and a date to review them.
The template is [threat-model.md](../templates/threat-model.md).

**Check.** Each public repository has a threat model that names its assets, attackers, attack paths and controls, and every accepted risk has an owner.

## Applying the settings

Not every repository needs the full set at once.
A solo documentation repository gains most from the cheap controls first: `SECURITY.md`, private vulnerability reporting, actions pinned to SHA and Dependabot.
A ruleset with pull requests and signed commits matters when the repository becomes evidence of readiness, receives outside contributions or has several maintainers.

The commands below assume the GitHub CLI is signed in as an administrator; replace `<owner>` and `<repo>` with the repository.
Run one command at a time and check the result before the next.

```bash
# Dependabot alerts: warn about known vulnerabilities in dependencies.
gh api -X PUT repos/<owner>/<repo>/vulnerability-alerts

# Dependabot security updates: open pull requests that fix those vulnerabilities.
gh api -X PUT repos/<owner>/<repo>/automated-security-fixes

# Check the security updates setting; expect "enabled".
gh api repos/<owner>/<repo> --jq '.security_and_analysis.dependabot_security_updates.status'

# Private vulnerability reporting: a researcher can report without a public issue.
gh api -X PUT repos/<owner>/<repo>/private-vulnerability-reporting

# Check private vulnerability reporting; expect true.
gh api repos/<owner>/<repo>/private-vulnerability-reporting --jq .enabled

# Check the ruleset after creating it in Settings -> Rules -> Rulesets -> New branch ruleset.
gh api repos/<owner>/<repo>/rulesets --jq '.[] | "\(.name) \(.enforcement)"'

# Sign commits and tags with an SSH key, once per machine.
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
git config --global tag.gpgsign true

# After adding the public key to GitHub as a Signing Key, check a new commit; expect G.
git log -1 --format='%G? %GS'
```

The `.github/dependabot.yml` file handles scheduled version updates; the commands above handle alerts and security updates.

The ruleset in the browser uses these fields:

- name `main`, enforcement Active, an empty bypass list and the default branch as the target;
- Restrict deletions, Block force pushes, Require linear history and Require signed commits;
- Require a pull request before merging, with 0 required approvals;
- Require status checks to pass with the CI job name, and Require branches to be up to date.

In this repository the job is named `Links, scripts and recipes` in [checks.yml](../../.github/workflows/checks.yml).
Copy [pull_request_template.md](../templates/pull_request_template.md) to `.github/pull_request_template.md` so every pull request has the AI assistance section.
The fields are described in more detail in [The main branch is protected by a ruleset](#the-main-branch-is-protected-by-a-ruleset).
