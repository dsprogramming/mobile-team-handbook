---
title: <Feature name from the user's point of view>
repo: <org>/<epics-repo>
type: Feature
priority: Medium
start: YYYY-MM-DD
target: YYYY-MM-DD
pending: "Backend, Web, Design, QA: final check"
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
