# Funnels, cohorts and the dashboard after the release

**English** · [Українська](funnels-and-dashboards.uk.md)

> **This is general advice, not the document of a particular project.**
> The figures, versions and conclusions are invented and only show the approach.

A metric answers the question "how many", a funnel answers "where do people drop off", and a cohort answers "do they come back".
A dashboard gathers all of this on one screen, so that after a release you can tell within minutes whether everything is fine.

The examples are built from the events of the [tracking plan](tracking-plan.md) for the [promo code in the cart](../requirements/feature-spec.md).

## In short

- A funnel is a sequence of steps where each next step is taken by part of those who took the previous one.
- The most valuable thing in a funnel is not the overall conversion but the step where it drops the most.
- Cohorts group people by the moment they started and show how their behaviour changes over time.
- A feature dashboard is built before the release, not after the first complaint.
- Release and promotion dates are marked on the charts, otherwise a jump cannot be explained.
- Every number on the dashboard is sliced by platform and app version.

## The purchase funnel

```
cart_viewed            100%   ██████████████████████████████
checkout_started        46%   ██████████████
order_created           31%   █████████
```

The overall conversion from cart to order is 31%.
But the more useful question is: where is the biggest loss?
Here more than half of the buyers disappear between the cart and checkout, so improving exactly this step gives the most.

## The promo code funnel

```
cart_viewed                      100%
promo_code_submitted               4%
  ├─ promo_code_applied            3%     (75% of attempts)
  ├─ promo_code_rejected           0.8%
  └─ promo_code_failed             0.2%
order_created with has_promo_code  2.5%
```

| What we read | Conclusion |
|---|---|
| 4% of buyers try a code | Information about the promotion reaches a small part of the audience |
| 75% of attempts succeed | Above the 70% target in the [metrics](metrics.md#feature-metrics-the-promo-code-example) |
| 1 in 6 buyers with an applied code did not order | The discount is too small to buy, or the code was looked up "just in case" |
| 2.5% out of 31% orders is about 8% of orders with a code | The main metric is right at the target |
| 5% of attempts end in a technical error | Worth checking whether they are on one version or platform |

### Rejection reasons

| `reason` | Share of rejections | What to do about it |
|---|---|---|
| `not_found` | 58% | Check whether the code in the ad matches the code in the admin panel; look at the share of `input_method=typed` |
| `not_applicable` | 30% | Buyers do not understand which products the promotion applies to: show it in the banner |
| `expired` | 12% | The code lives on in social media after the promotion; fine as long as it does not grow |

The breakdown of reasons is the most useful part of the promo code funnel: every row suggests a concrete action for marketing, design or development.

## How not to get a funnel wrong

| Question | Why it matters |
|---|---|
| Within a session or over a period? | A buyer can put an item in the cart today and buy tomorrow |
| Strict order of steps or any order? | Going back to the cart after checkout should not break the funnel |
| Who is in the denominator: events or people? | One buyer opens the cart five times; count people |
| What is the window for completion? | 30 minutes and 7 days give different numbers; the window is chosen from the behaviour |

## Cohorts

A cohort is a group of people who started in the same period: installed the app, placed a first order, applied a code for the first time.

| First order cohort | Week 1 | Week 2 | Week 4 | Week 8 |
|---|---|---|---|---|
| First order with a promo code | 100% | 18% | 11% | 7% |
| First order without a code | 100% | 24% | 16% | 12% |

Buyers who came for a discount come back less often.
This does not mean the promotion is bad: it brings people who would not have come otherwise.
But it is a question for marketing: do these buyers pay back the discount, and what can make them come back without a code.

Cohorts also show whether a new app version spoiled retention: compare the users who installed version 5.3 with those who installed 5.2.

## Feature dashboard after the release

The promo code dashboard is prepared before the release, so that on the first day you only open it instead of building charts under pressure.

| Block | What is on it | How often to look |
|---|---|---|
| Main metric | Share of orders with a code by day, iOS · Android · web | Daily during the promotion |
| Promo code funnel | Attempts → applied → orders | Daily |
| Rejection reasons | The breakdown of `reason` by day | Daily in the first week |
| Guardrails | Cart → order conversion, cart crash-free | Daily; immediately if there is an alert |
| Technical errors | `promo_code_failed` by `error_type` and version | Daily in the first week |
| Version distribution | Which share of buyers is already on the version with the promo code | The first two weeks |

**Markers on the charts:** the release date of each platform, the start and end of the promotion, newsletters and pushes.
Without them, a jump on Tuesday cannot be told apart from the effect of a newsletter.

**Alerts:** a guardrail that falls below its threshold should send an alert, not wait until someone opens the dashboard.

## Example: how to read the dashboard

The third day of the promotion, morning.

1. **Main metric:** 8.4% on iOS, 8.1% on the web, **4.9% on Android**.
2. **Slice Android by version:** 8.2% on 5.2, 3.1% on 5.3.
   Version 5.3 came out yesterday, and 40% of Android users are already on it.
3. **Rejection reasons on Android 5.3:** the share of `not_applicable` grew from 30% to 71%.
4. **Hypothesis:** the app sends the code before the cart has been updated after adding a product, and the server checks the code against the old cart.
5. **Actions:** QA reproduces the scenario and files a [bug report](../../process/qa-bug-reports.md) with the version number; the Android team switches off the promo code field for 5.3 with a feature flag until the fix is out.

The Android average (4.9%) showed that something was wrong.
Only the slice by version showed what exactly and where.
The feature flag built into the [Definition of Done](../requirements/feature-spec.md#8-definition-of-done) made it possible to stop the damage in minutes, not in days of store review.

## Common mistakes

| Mistake | Better |
|---|---|
| Looking only at the overall conversion | Look for the step with the biggest drop |
| Counting events instead of people | Unique buyers at every step |
| The dashboard is built after the first problem | The dashboard is part of the Definition of Done |
| A chart without release and promotion markers | Markers on every chart of the dashboard |
| The average across all app versions | A slice by version, especially in the first week after a release |
| A conclusion from one day | Compare the same days of the week and wait for the data to accumulate |

## Checking the dashboard

- [ ] There is a main metric, a funnel, rejection reasons and guardrails
- [ ] Every chart is sliced by platform and version
- [ ] Releases, promotions and newsletters are marked
- [ ] Alerts are set up for the guardrails
- [ ] The dashboard was checked on test data before the release
