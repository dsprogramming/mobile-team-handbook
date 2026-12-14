# Tracking plan: what the app sends and how to verify it

**English** · [Українська](tracking-plan.uk.md)

> **This is general advice, not the document of a particular project.**
> The events, parameters and figures are invented and only show the approach.

A tracking plan is a table of every analytics event: what the event is called, when it is sent, with which parameters, who owns it and which metric needs it.
Without a plan every developer names events their own way, iOS and Android send different things, and half a year later nobody knows whether `promo_apply` and `PromoCodeApplied` are the same event.

Here the plan is drawn up for the [promo code in the cart](../requirements/feature-spec.md) and the [metrics of this feature](metrics.md#feature-metrics-the-promo-code-example).

## In short

- The tracking plan is written together with the acceptance criteria, not after the release.
- Every event is needed for a specific metric or question; an event "just in case" is noise and cost.
- The names are the same on every platform and follow one rule.
- Facts about money and orders are sent by the server, not by the phone.
- Text typed by the user and personal data do not get into analytics.
- QA verifies the events the same way as the feature: an unverified event gives numbers that cannot be trusted.

## Naming rules

| Rule | Example | Why |
|---|---|---|
| `object_action` in the past tense | `promo_code_applied` | An event is a fact that has already happened |
| `snake_case`, Latin letters only | `checkout_started` | The same in every tool and query |
| One object, one name | Always `promo_code`, never `coupon` or `promo` | Matches the [specification's glossary](../requirements/feature-spec.md#2-terms) |
| Variants go into parameters, not names | `promo_code_rejected` with `reason=expired`, not `promo_code_expired` | One event, one chart, a breakdown by reason |
| A name does not change after the release | Instead of renaming, a new event, and the old one is marked deprecated | Otherwise the data history breaks |

## Common parameters

The app itself or the analytics tool adds these parameters to every event, so they are not repeated in the event table.

| Parameter | Example | Why |
|---|---|---|
| `platform` | `ios`, `android`, `web` | Slice by platform |
| `app_version` | `5.3.0` | Slice by version, finding regressions |
| `os_version` | `18.2` | Problems of a specific OS |
| `user_id` | A pseudonymous identifier | Connect one person's events without knowing who they are |
| `session_id` | A session identifier | Funnels within a session |
| `client_time` | The time on the phone | The order of events in a session |
| `received_time` | The time the server received it | Reports and periods: the phone's clock can be wrong |

## Promo code events

| Event | When | Parameters | From | What for |
|---|---|---|---|---|
| `cart_viewed` | The buyer opened the cart | `items_count`, `has_campaign_items` | Client | Conversion denominator |
| `promo_code_field_opened` | The buyer expanded the code field (only if it is collapsed) | — | Client | [A/B test](ab-testing.md) |
| `promo_code_submitted` | The buyer tapped "Apply" | `input_method`: `typed` or `pasted` | Client | Success rate denominator |
| `promo_code_applied` | The server applied the code | `campaign_id`, `discount_amount`, `currency` | Client, from the server's response | Success rate, AC-1 |
| `promo_code_rejected` | The server rejected it | `reason`: `not_found`, `expired`, `not_applicable`, `unknown` | Client, from the server's response | Rejection reasons, AC-4…AC-6 |
| `promo_code_failed` | A technical error | `error_type`: `no_connection`, `timeout`, `server_error` | Client | Stability, AC-12 |
| `promo_code_removed` | The code was removed | `trigger`: `user` or `cart_changed` | Client | AC-9, AC-10 |
| `checkout_started` | The buyer went to checkout | `has_promo_code` | Client | Funnel |
| `order_created` | The order was created | `has_promo_code`, `campaign_id`, `discount_amount`, `order_total`, `currency` | **Server** | Main metric |

Amounts are integers in kopecks, as in the [API contract](../requirements/api-contract.md).

**Why the server sends `order_created`.**
An event from a phone can get lost: no network, tracking turned off, the app closed before sending.
For the behaviour before the order, losing a few percent of events does not change the conclusions, but for money it does.
The server knows about every order, so the main metric is counted from the server event.

**Why `promo_code_failed` is separate from `promo_code_rejected`.**
A rejection is normal business behaviour, a technical error is a problem.
If they are mixed, a growth in timeouts looks like "buyers enter wrong codes", and nobody fixes the server.

## Privacy

| What | Allowed in analytics? | Why |
|---|---|---|
| The text the buyer typed into the code field | **No** | Anything can be pasted there, even a phone number |
| The `campaign_id` of the applied code | Yes | The promotion identifier from the server, not user input |
| Email, phone, name, address | No | Personal data |
| A pseudonymous `user_id` | Yes, with consent | Without it, retention and funnels cannot be built |
| Exact location | No, unless the feature needs it | The country or city from the settings is enough |

If analytics needs the user's consent, events before the consent are not sent or are sent without an identifier.
On iOS, tracking across other companies' apps and websites requires a separate permission, and some users do not give it.
These rules are part of the [mobile requirements](../requirements/mobile-requirements.md#privacy-and-consent).

## Offline and delays

Without a network, the app queues events and sends them when the network comes back.
So:

- events can arrive hours or even days late;
- yesterday's report can change tomorrow, so daily reports are calculated with a margin of a few days;
- periods are counted by `received_time` or by server time, and the order of events in a session by `client_time`;
- if the user deleted the app, the queue disappears with it.

## Event verification by QA

Events are verified the same way as the feature: against criteria.

| What to check | How |
|---|---|
| The event is sent at the right moment | The analytics tool's debug mode or a proxy (Proxyman, Charles) |
| The name and parameters are exactly as in the plan | Compare with the table; large teams check the schema automatically |
| The parameters have the expected values | Go through every criterion: AC-4 gives `reason=not_found`, AC-12 gives `promo_code_failed` |
| The event is not duplicated | A double tap, coming back to the screen, rotating the screen |
| Personal data does not get in | Type an email into the field and check that it is in no event |
| iOS and Android are the same | One scenario on both platforms, compare the events |
| Test events do not get into production reports | A separate analytics project for test builds |

Then the tracking plan becomes part of the acceptance criteria: the task has the item "the events from the plan are sent and verified".
If an event is not sent, it is a bug of the same severity as a wrong text: the metric by which the feature's fate will be decided will be wrong.

## How to keep the plan

An empty plan with these columns is in [templates/analysis/tracking-plan.md](../../templates/analysis/tracking-plan.md).

| Column | Why |
|---|---|
| Event | The name, by the rules |
| Description | When exactly it is sent, in plain language |
| Parameters | Name, type, allowed values |
| Platforms | iOS, Android, web, server |
| Owner | Who is responsible for changes |
| Metric | What the event is needed for |
| Status | Planned, implemented, verified, deprecated |
| Since version | The first app version that sends it |

The plan lives in one place: a spreadsheet, a file in the repository or the analytics tool's built-in event catalogue.
Every new event goes through it before the code, just like the [API contract](../requirements/api-contract.md).

## Common mistakes

| Mistake | Better |
|---|---|
| `promoApplied` on iOS and `promo_code_apply` on Android | One name by the plan's rules |
| An event on every tap "just in case" | Every event answers a question or counts a metric |
| Typed text in a parameter | A reason or an identifier from the server |
| Orders are counted from a client event | Money and orders come from the server |
| An event was renamed after the release | A new event, and the old one marked deprecated |
| The events were not verified before the release | An item in the acceptance criteria and a QA check |

## Checking the plan

- [ ] Every metric of the feature has events it can be calculated from
- [ ] The names and parameters are the same on every platform
- [ ] A rejection and a technical error are different events
- [ ] Money and orders are counted from server events
- [ ] No event contains typed text or personal data
- [ ] Event verification is part of the acceptance criteria
