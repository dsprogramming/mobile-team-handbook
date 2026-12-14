# A/B test: <short name>

**Owner:** <analyst> · **Feature flag:** <name> · **Status:** draft · **Dates:** <start> – <end>

<!--
Everything above "Result" is written and agreed before the test starts.
Sample size, mobile specifics and pitfalls: docs/analysis/analytics/ab-testing.md in the team handbook.
-->

## Card

| Item | Value |
|---|---|
| **Observation** | What we saw in the data or research |
| **Hypothesis** | If …, then <metric> will change, because … |
| **A (control)** | |
| **B (variant)** | |
| **Audience** | Platforms, minimum app version, who enters the test |
| **Exposure event** | The event that puts a user into the test, e.g. `experiment_exposed` |
| **Split** | 50 / 50 by `user_id` |
| **Primary metric** | |
| **Guardrails** | |
| **Minimum detectable effect** | |
| **Sample size per group** | |
| **Duration** | Whole weeks |
| **Decision rule** | Ship B if …, and guardrails stay within … |

## Before the start

- [ ] Both variants are in the build and switch from the server
- [ ] The exposure event is in the tracking plan and verified by QA
- [ ] The variant is tied to `user_id` and stored on the server
- [ ] The dashboard checks that the split is even

## Result

| Metric | A | B | Difference (interval) | Conclusion |
|---|---|---|---|---|
| Users in the test | | | — | Split even? |
| | | | | |

## Decision

<!--
What we do now, who agreed it, and the next hypothesis.
A test without a winner is a result too.
-->
