# Mobile app metrics: from North Star to guardrail

**English** · [Українська](metrics.uk.md)

> **This is general advice, not the document of a particular project.**
> The shop, the figures and the targets are invented and only show the approach.

A metric is a number by which the team decides what to do next.
If a number cannot change a decision, it is not a metric but an interesting fact.

Here the metrics are taken apart on the same shop and the same feature, the [promo code in the cart](../requirements/feature-spec.md#7-success-criterion).

## In short

- Metrics are built as a tree: one main metric (North Star) and several levels of numbers that influence it.
- Every feature needs three kinds of numbers: a main metric, supporting ones and guardrails.
- A guardrail is a number that must not get worse, even if the main metric grows.
- Mobile metrics are always sliced by platform and app version: the average across all versions hides a problem in one of them.
- The target is written down before the release, together with which number would be a failure.
- Every metric has an exact definition: what is in the numerator, what is in the denominator, over which period.

## The metrics tree

```
North Star: buyers who placed an order during the week
  │
  ├─ Acquisition    new installs, share of those who reached the catalogue
  ├─ Activation     share of new users who placed a first order within 7 days
  ├─ Retention      D1, D7, D30: share of those who came back
  ├─ Conversion     cart → checkout → order
  ├─ Money          average order value, revenue per user
  └─ Quality        crash-free sessions, launch time, store rating
```

The North Star is chosen so that it grows only when the user gets value.
"Number of installs" is a bad North Star: it can be pushed up with advertising without giving the user anything.
"Buyers who placed an order during the week" grows only when people really buy and come back.

A feature rarely moves the North Star directly.
The promo code affects conversion and the average order value, and through them the number of buyers.
So for a feature you pick a metric from a lower level of the tree that it can visibly move.

## Mobile metrics the web does not have

| Metric | What it shows | Typical target |
|---|---|---|
| **Crash-free sessions** | Share of sessions without an app crash | 99.5–99.9% depending on the product |
| **Crash-free users** | Share of people whose app never crashed during the period | Lower than for sessions: one person has many sessions |
| **ANR** (Android) | Share of sessions where the app "froze" and the system offered to close it | Google Play lowers the visibility of an app with a high ANR |
| **Launch time** | From tapping the icon to the first screen | Compare with past versions, not with an abstract norm |
| **Version distribution** | Which share of users is on each version | How many people have not received the fix yet |
| **Rating and reviews** | The store rating for the latest version | A drop after a release is a signal earlier than the metrics |
| **Permissions** | Share of those who allowed notifications, tracking, location | Affects how many people can be reached |

## Feature metrics: the promo code example

| Kind | Metric | Definition | Target |
|---|---|---|---|
| Main | Share of orders with a promo code | Orders with a code / all orders during the promotion days | ≥ 8% on each platform |
| Supporting | Application success rate | `promo_code_applied` / `promo_code_submitted` | ≥ 70% |
| Supporting | Rejection reasons | The distribution of `reason` among `promo_code_rejected` | `not_found` < 15% of rejections |
| Supporting | Average order value with and without a code | Order total / number of orders, separately for the two groups | For information |
| Guardrail | Conversion from cart to order | Buyers with an order / buyers who opened the cart | A drop of no more than 1 percentage point |
| Guardrail | Crash-free on the cart screen | Sessions with the cart without a crash / all sessions with the cart | ≥ 99.8% |
| Guardrail | Promotion margin | Revenue minus discounts minus cost of goods | Calculated by the finance team |

The event names in the table come from the [tracking plan](tracking-plan.md).

**Why the guardrails are exactly these:**

- The promo code field can distract: a buyer without a code goes to look for one on the internet and does not come back.
  Then the share of orders with a code grows while conversion drops.
- A new screen can crash on old phones, and the average crash-free will not show it if only a small share of sessions opens the cart screen.
- A promotion can bring many orders and losses: the discount eats the margin.
  This metric is not a mobile one, but the analyst has to know who calculates it.

## How to define a metric

A metric without an exact definition gives two different numbers for two people.

| Question | Example for "share of orders with a promo code" |
|---|---|
| What is in the numerator? | Orders created with a code, according to the server |
| What is in the denominator? | All orders created in the same period and on the same platform |
| Which period? | The promotion days, Kyiv time |
| What do we exclude? | Test orders, orders cancelled within 10 minutes |
| Data source | The server for orders, client events only for the steps before the order |
| How do we slice it? | Platform, app version, new and returning buyers |

The "Data source" row matters more than it seems.
An event from a phone can get lost: no network, the user turned off tracking, the app was closed before sending.
So facts about money and orders are taken from the server, and client events are used for the behaviour before the order.

## How metrics are sliced

| Slice | Why it matters |
|---|---|
| Platform | iOS and Android have different audiences and different bugs |
| App version | A new version's problem hides in the average while most users are on the old one |
| New and returning | A feature can help some and get in the way of others |
| Country and language | Texts, currency and promotions differ |
| Traffic source | Buyers from an ad with a code behave differently from organic ones |

## Common traps

| Trap | What happens | Better |
|---|---|---|
| Mean instead of median | A few large orders make the "average order value" unrealistic | Look at the median and the distribution |
| Seasonality | A weekend promotion is compared with weekdays | Compare the same days of the week or whole weeks |
| Average of ratios | The average of the platforms' conversions is not the overall conversion | Calculate the ratio of sums |
| Simpson's paradox | Conversion grew on every platform, but the overall one fell because the platform mix changed | Always look at the slices |
| Vanity metric | "10,000 code applications" with no comparison | A share, not an absolute number, and a comparison with the baseline |
| Target after the release | Any number can be called a success | The target and the guardrail before development |

## Checking a feature's metrics

- [ ] There is one main metric, and the feature can visibly move it
- [ ] There is at least one guardrail for conversion and one for quality
- [ ] Every metric has a numerator, a denominator, a period and a source written down
- [ ] It is known which slices are needed: platform, version, new and returning
- [ ] The target and the failure level are agreed before the release
- [ ] The events for every metric are in the [tracking plan](tracking-plan.md)
