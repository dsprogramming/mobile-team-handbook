---
title: <Feature name from the user's point of view>
repo: <org>/<epics-repo>
type: Feature
priority: Medium
start: YYYY-MM-DD
target: YYYY-MM-DD
---

## Request

Who asked for the feature, what problem it solves and for whom.
One short paragraph; the full reasoning lives in the [feature spec](feature-spec.md).

## Entry point

Where the user finds the feature: screen, button, push.
A link to the Figma frame and, if there is one, a picture from the `design/` folder of the epics repository.

## User flow

The path from the entry point to the result, including the "no" branches: no network, no permission, nothing found.

## User stories

1. As a <role>, I want <action>, so that <value>.

## Acceptance criteria

The same for every platform, so QA checks every app with one scenario.

1. Given …, when …, then ….

## Business rules

| Rule | Value |
|---|---|
| … | … |

## Analytics

| Event | When |
|---|---|
| `feature_opened` | … |

Success metric: ….

## Technical options

Two or three options with their trade-offs; the decision is made in a spike during Discovery.

## API contract (draft)

| Method | Path | What it does |
|---|---|---|
| GET | `/…` | … |

## Out of scope

- …

## Dependencies

- …

## Open questions

1. …

## Attached tasks

<!-- attached-tasks -->

<!--
Every block below is a sub-issue that create_epic.py creates in the team's repository and links to the epic.
A team whose sub-issue comes later goes into an optional `pending: "Team"` line of the epic's front matter instead.
-->

---
title: "[iOS] <Feature name>"
repo: <org>/<ios-repo>
---

The iOS part of the epic; the acceptance criteria are the epic's.

---
title: "[Android] <Feature name>"
repo: <org>/<android-repo>
---

The Android part of the epic; the acceptance criteria are the epic's.

---
title: "[Backend] <What the backend provides>"
repo: <org>/<backend-repo>
---

The endpoint or change the clients need, with the API contract above.

---
title: "[Web] <Feature name>"
repo: <org>/<web-repo>
---

The website part of the epic; the acceptance criteria are the epic's.

---
title: "[Design] <Screens and states>"
repo: <org>/<design-repo>
---

The screens and every state from the user flow, for every platform.

---
title: "[QA] Final check: <feature name>"
repo: <org>/<epics-repo>
---

One scenario from the acceptance criteria on every platform.
