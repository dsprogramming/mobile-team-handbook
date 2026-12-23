# Roadmap

**English** · [Українська](ROADMAP.uk.md)

Chapters planned for the handbook, in the order they are likely to appear.
Each one continues chapters that already exist; when a chapter is published, it leaves this list.

| Chapter | What it will cover | Builds on |
|---|---|---|
| **Releases and delivery** | CI/CD from a merged PR to the stores: building and signing, fastlane, TestFlight and Google Play internal testing, version numbers, phased rollout, hotfixes and a release checklist | [Definition of Done per team](process/board-and-workflow.md#4-definition-of-done-per-team), [CI for tests](testing/README.md#7-ci) |
| **Monitoring in production** | Crash reporting, alerts, what to do when crash-free sessions drop, and how a crash becomes a bug report | [Metrics](analysis/analytics/metrics.md), [bug reports](process/qa-bug-reports.md) |
| **Code review** | What a reviewer checks, pull request size, response time and how to disagree in a review | [Stacked pull requests](process/stacked-prs.md) |
| **Planning and estimation** | Iteration planning, estimates, team capacity and what to do when the plan slips | [Rituals](process/board-and-workflow.md#2-rituals) |
| **Repository security for a solo maintainer** | Which settings protect a one-person repository, which can wait for a team, and a command checklist with what each command does | [Repository security](process/repository-security.md#applying-the-settings) |

## The site

What to improve on the [site with the RouteReady example](https://dsprogramming.github.io/mobile-team-handbook/):

- **A straight left edge:** a line that starts with a command name stands 5 px to the right of the others because of the padding of its background, and a long command can break between two lines.
- **Dark teal as the color of the handbook:** it replaces the violet, with the shades of RouteReady: `#0B6E69` for the light theme, `#0D2422` as the ground and `#7FDCCB` as the accent for the dark one; the contrast of text is checked in both.

## Direction

The handbook grew out of mobile teams, and part of its text still reflects that start.
The next changes make it a general engineering handbook without losing the mobile depth:

- **One specification for every client:** bring this idea forward in the requirements and testing chapters, with a web client as a complete example next to iOS and Android.
- **Platform-neutral framing:** the titles and introductions of the chapters on tests, AI and analytics speak about clients and platforms rather than only iOS and Android, while the mobile-specific parts stay and are marked as such.
- **Trackers as one option:** the move from Trello to GitHub Projects becomes a case study inside the process chapter rather than a starting point, and the board guidance stays tool-neutral where it can.
- **Scripts beyond iOS:** a web counterpart of `tools/ios` with build, tests, layer boundaries and one verify script for a TypeScript project.
- **A title that matches the scope:** once the chapters above are reframed, a broader name, with the old repository address kept working.
