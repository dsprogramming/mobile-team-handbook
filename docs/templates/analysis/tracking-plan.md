# Tracking plan: <feature name>

**Owner:** <analyst> · **Spec:** <link> · **Analytics tool:** <tool and project> · **Last updated:** <date>

<!--
Every event the feature sends, written before the code, together with the acceptance criteria.
Naming rules, client and server events, privacy and event QA: docs/analysis/analytics/tracking-plan.md in the team handbook.
-->

## Naming rules

- `object_action` in the past tense, `snake_case`, Latin letters only: `promo_code_applied`.
- One object has one name everywhere; variants go into parameters, not into event names.
- An event is never renamed after release: add a new one and mark the old one deprecated.

## Common parameters

Sent with every event by the app or the analytics SDK, so they are not repeated below: `platform`, `app_version`, `os_version`, `user_id` (pseudonymous), `session_id`, `client_time`, `received_time`.

## Events

| Event | When exactly | Parameters (name: type, allowed values) | Source | Platforms | Metric or question | Status | Since version |
|---|---|---|---|---|---|---|---|
| | | | Client / Server | iOS, Android, Web | | Planned | |

Statuses: Planned · Implemented · Verified · Deprecated

## Privacy

- [ ] No event contains text typed by the user
- [ ] No email, phone, name, address or precise location
- [ ] Events wait for consent where consent is required

## Event QA

- [ ] Every event fires at the moment described above, once
- [ ] Names and parameters match this table exactly on iOS and Android
- [ ] Each acceptance criterion produces the expected parameter values
- [ ] Test builds send events to a separate analytics project
