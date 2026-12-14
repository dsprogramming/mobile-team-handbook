# Requirements analysis and product analytics

**English** · [Українська](README.uk.md)

> **This is general advice, not the documentation of a particular project.**
> The shop, the features, the figures and the texts are invented and only show the approach.

This section is about two halves of one job.
**Requirements analysis** answers the question "what exactly are we building, and how do we know it is done".
**Product analytics** answers the question "did it deliver what we built it for".
In a mobile team one person often does both, and even when there are two people, the output of one is the input of the other: an acceptance criterion becomes an event, an event becomes a metric, a metric becomes a decision.

## In short

- Requirements start with questions, not answers: a customer's request is not a requirement yet.
- Every rule has a number, and criteria, code, tests and analytics events refer to it.
- The API contract is agreed before the code, so the clients write against mocks without waiting for the backend.
- A mobile app has requirements of its own that the web does not: permissions, offline, versions in the stores, push.
- The success metric is defined before the release, otherwise after the release any number will look like success.
- Analytics is tested like a feature: an event nobody verified is data you cannot trust.

## Who does what

| | Business analyst (BA) | Product analyst |
|---|---|---|
| Main question | What we build and by which rules | Does what we built work |
| Input | Customer request, processes, constraints | Events, metrics, hypotheses |
| Output | Specification, user stories, criteria, API contract | Tracking plan, dashboards, A/B test conclusions |
| When most important | Before and during development | Before the release (tracking plan) and after it |
| Works most with | PO, backend, design, QA | PO, marketing, development, QA |
| Typical mistake | Describing only the happy path | Looking at a number without context and app version |

## The path of one feature

The whole section follows one feature — **a promo code in the cart**, the same example as the [epic on the board](../process/board-and-workflow.md#3-example-epic-a-promo-code-in-the-cart).
You can start reading at any step: every document links to its neighbours.

```
Marketing request "we want promo codes"
  │
  ├─ questions to the customer and backend → open questions log (PO-n, BE-n)
  ├─ goal, scope, rules, success criterion → feature specification
  ├─ stories, acceptance criteria, use case → User Story and Use Case (BR-n, AC-n, UC-n)
  ├─ request, response, rejection reasons  → API contract
  ├─ permissions, offline, versions, stores → mobile requirements
  │
  ├─ development and tests on the board    → process and board, tests
  │
  ├─ which events the app sends            → tracking plan
  ├─ which numbers tell success            → metrics
  ├─ where buyers drop off                 → funnels and dashboards
  └─ whether to change the behaviour       → A/B test and decision
```

## Contents

### Requirements analysis

| Document | What it covers |
|---|---|
| [Feature specification](requirements/feature-spec.md) | One document per feature: goal, terms, scope, rules, success criterion, Definition of Done |
| [User Story and Use Case](requirements/user-story-and-use-case.md) | Story, business rules, acceptance criteria, use case and traceability on the promo code example |
| [Open questions log](requirements/open-questions.md) | How to ask backend and product, follow a question to its answer and not build code on guesses |
| [The API contract from an analyst's point of view](requirements/api-contract.md) | Which fields, rejection reasons and edge cases the analyst has to agree, not only the developer |
| [Mobile requirements](requirements/mobile-requirements.md) | A checklist of what sets a mobile app apart from a website |

### Product analytics

| Document | What it covers |
|---|---|
| [Metrics](analytics/metrics.md) | Metric tree, North Star, mobile metrics, guardrails, a precise metric definition, traps |
| [Tracking plan](analytics/tracking-plan.md) | Event names, parameters, client and server events, privacy, offline, event verification by QA |
| [Funnels, cohorts and the dashboard](analytics/funnels-and-dashboards.md) | Where users drop off, whether they come back, and how to read the dashboard after a release |
| [A/B tests](analytics/ab-testing.md) | Test card, sample size, mobile specifics, traps, result and decision |

### Templates

Blank specification, questions log, tracking plan and A/B test card are in [templates/analysis/](../templates/README.md).

### From specification to project

A specification does not have to be only a document for people.
In [spec-to-project](https://github.com/dsprogramming/spec-to-project) a project description in Markdown has two halves: a header block the script reads (name, platform, minimum OS version, tests) and free text with the goal and constraints for an AI agent.
One command turns such a file into a built Xcode or Android project with tests and documentation.
It is the extreme case of the same principle as the feature specification: the more precisely the requirements are written down, the fewer decisions have to be guessed later.

## Where to start

- **Analyst:** [the specification](requirements/feature-spec.md), then [User Story and Use Case](requirements/user-story-and-use-case.md) and [the questions log](requirements/open-questions.md).
- **Product analyst:** [metrics](analytics/metrics.md), [the tracking plan](analytics/tracking-plan.md), then [the dashboard](analytics/funnels-and-dashboards.md) and [A/B tests](analytics/ab-testing.md).
- **PO:** the "Goal" and "Success criterion" sections of [the specification](requirements/feature-spec.md), then [the dashboard reading example](analytics/funnels-and-dashboards.md#example-how-to-read-the-dashboard).
- **Developer:** [the API contract](requirements/api-contract.md) and [mobile requirements](requirements/mobile-requirements.md).
- **QA:** the acceptance criteria in [User Story and Use Case](requirements/user-story-and-use-case.md#4-acceptance-criteria), [event verification](analytics/tracking-plan.md#event-verification-by-qa), then [bug reports](../process/qa-bug-reports.md).
