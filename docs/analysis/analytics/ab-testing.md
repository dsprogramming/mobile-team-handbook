# A/B tests in a mobile app

**English** · [Українська](ab-testing.uk.md)

> **This is general advice, not the document of a particular project.**
> The hypothesis, the traffic and the results are invented and only show the approach.

An A/B test answers a question that neither a dashboard nor a designer's opinion can: did the change itself improve the number, or did the number change because of the season, advertising or chance.
Part of the users see the old version (A), part see the new one (B), and the difference between the groups can be attributed to the change itself.

The example continues the [promo code in the cart](../requirements/feature-spec.md) and its [metrics](metrics.md).

## In short

- A test starts with a hypothesis and a decision rule, written down before the launch.
- The sample size and the duration are calculated in advance, and the test is not stopped as soon as the result "looks good".
- The duration is whole weeks, so weekdays and weekends are equally present in both groups.
- In a mobile app both variants must be in the build before the launch: a new variant cannot be delivered without a release.
- A user always sees one variant, on every device and after reinstalling.
- The result is a decision, even if there is no difference.

## When an A/B test is not needed

| Situation | What instead of a test |
|---|---|
| A bug fix | Just ship it |
| Little traffic: the test would take months | Qualitative research, interviews, a usability test |
| A legal or mandatory change | Just ship it |
| A change so large it cannot be compared with a small one | A gradual rollout and metric monitoring |

## Test card

A blank card is in [templates/analysis/ab-test.md](../../templates/analysis/ab-test.md).

| Item | Example for the promo code |
|---|---|
| **Observation** | 96% of buyers have no code but see an empty promo code field above the pay button; some go to look for a code on the internet |
| **Hypothesis** | If the field is collapsed into a "I have a promo code" link, then the cart-to-order conversion will grow, because buyers without a code will not be distracted |
| **A (control)** | The promo code field is expanded, as now |
| **B (variant)** | An "I have a promo code" link, the field opens after tapping |
| **Audience** | iOS and Android buyers on version 5.4 and newer who opened the cart |
| **Split** | 50 / 50 by `user_id` |
| **Main metric** | Conversion from cart to order |
| **Guardrails** | Share of orders with a code; cart crash-free; average order value |
| **Minimum effect** | +1 percentage point of conversion (from 31% to 32%) |
| **Sample size** | ~34,000 buyers in each group |
| **Duration** | 2 full weeks |
| **Decision rule** | We ship B if conversion grew with statistical significance and the share of orders with a code fell by no more than 1 percentage point |

The decision rule is written down before the launch.
After the launch there is a temptation to find a slice in which B "won", and any test can be "won" if you search long enough.

## Sample size and duration

For conversion there is a rough rule for a 5% significance level and 80% power:

```
n per group ≈ 16 × p × (1 − p) / δ²

p = 0.31   current conversion
δ = 0.01   the minimum effect we want to detect (1 percentage point)

n ≈ 16 × 0.31 × 0.69 / 0.0001 ≈ 34,200 buyers in each group
```

If 6,000 app buyers open the cart per day, both groups need ~68,400 people, which is ~12 days.
The duration is rounded up to whole weeks: **2 weeks**.

The smaller the effect we want to detect, the larger the sample: an effect half the size needs four times as many people.
For an exact calculation, use a sample size calculator or an experimentation tool; the rule above is for telling within a minute whether the test is realistic at all.

## Mobile specifics

| Specific | What to do about it |
|---|---|
| A new variant cannot be delivered without a release | Both variants in the build in advance, switched on through remote config or a feature flag |
| Users on old versions do not have variant B | The test only for versions that have both variants; the audience is limited by a minimum version |
| Store review and staged rollout | The test is launched when the needed version is already with most users, not on the release day |
| One user, several devices and platforms | The variant is tied to `user_id`, not to the device |
| Reinstalling the app | The variant is stored on the server, not only on the phone |
| Events arrive late | Analyse a few days after the end of the test |
| iOS and Android have different audiences | Look at the result both together and separately for each platform |

**The exposure event.**
Only those who actually saw the place of the change count in the test: they opened the cart on version 5.4+.
A buyer who did not open the cart could not react to the change, and including them dilutes the effect.
This needs an event like `experiment_exposed` with the test name and the variant, added to the [tracking plan](tracking-plan.md).

## Traps

| Trap | What happens | How to avoid it |
|---|---|---|
| **Peeking** | The test is stopped on the day B "won"; over time this happens by chance with almost any test | Size and duration in advance; the decision only at the end |
| **Sample ratio mismatch (SRM)** | Instead of 50/50 the split came out 52/48; the variant breaks something in the build or the event | Check the split first; if it is uneven, the result cannot be trusted |
| **Novelty effect** | People tap the new link out of curiosity in the first days | At least two weeks; compare the first and the second week |
| **Many metrics** | Out of 20 metrics, one is "significant" by chance | One main metric; the rest are guardrails and explanations |
| **Segment hunting** | "B won among new Android users at weekends" | Segments written down before the launch, or a new test for the segment hypothesis |
| **Mixed groups** | A buyer sees A in the app and B on the website | One variant per `user_id` on every platform, or a test in the apps only |

## Result and decision

| Metric | A | B | Difference | Conclusion |
|---|---|---|---|---|
| Buyers in the test | 35,120 | 34,980 | — | The split is even, no SRM |
| Cart → order conversion | 31.0% | 31.7% | +0.7 pp (from +0.0 to +1.4) | At the edge of significance, smaller than the expected effect |
| Share of orders with a code | 8.1% | 6.9% | −1.2 pp | Guardrail broken |
| Cart crash-free | 99.86% | 99.85% | — | No change |
| Average order value | 1,240 UAH | 1,236 UAH | — | No change |

**What it means:**

- the collapsed field helps buyers without a code a little, but the effect is smaller than expected;
- at the same time some buyers with a code did not find where to enter it, and the guardrail is broken;
- by the decision rule we do not ship B in its current form.

**The decision, together with marketing:** during promotions the field stays expanded (A), and between promotions the link is shown (B).
This can be done without a release through remote config, because both variants are already in the build.
The next hypothesis: the "I have a promo code" link is more noticeable if the cart has promotion products; it is checked by a separate test.

A test without a "win" is a result too: the team did not ship a change that would have reduced orders with a code, and got its next hypothesis.

## Common mistakes

| Mistake | Better |
|---|---|
| The hypothesis "let's try and see" | "If …, then the metric will change, because …" |
| The test was stopped as soon as B won | Duration and sample size in advance |
| A 3-day test | Whole weeks, so weekdays and weekends are equal |
| The variant is tied to the device | Tied to `user_id` and stored on the server |
| No guardrails | At least one metric that must not get worse |
| A "no difference" result is not written down anywhere | A test card with the result and the decision, in a shared place |

## Check before the launch

- [ ] The hypothesis, the main metric, the guardrails and the decision rule are written down
- [ ] The sample size and the duration are calculated, the duration is whole weeks
- [ ] Both variants are in the build and switched on from the server
- [ ] The exposure event is in the tracking plan and verified by QA
- [ ] The variant is tied to `user_id`
- [ ] The test dashboard checks that the split is even
