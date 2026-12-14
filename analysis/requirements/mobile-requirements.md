# Mobile requirements: what sets an app apart from a website

**English** · [Українська](mobile-requirements.uk.md)

> **This is general advice, not the document of a particular project.**
> The examples are invented and only show the approach.

Requirements written for a website are almost always incomplete for a mobile app.
An app works without a network, gets sent to the background in the middle of a payment, asks for permissions, goes through store review and lives for months in old versions on buyers' phones.
None of this gets into the requirements unless the analyst asks.

This document is a checklist of questions worth asking about every mobile feature.
The example answers are for the promo code from [User Story and Use Case](user-story-and-use-case.md).

## In short

- In an app, the network is not the norm but one of the states: it can be missing, slow, or disappear in the middle of a request.
- The buyer can send the app to the background at any step, and the system can close it there.
- An app release is not instant: store review, a staged rollout, and old versions that live for months.
- So everything that has to be switched on and off quickly goes through a feature flag or a setting from the server.
- The stores have their own rules, and breaking them means a rejected submission, not a bug.
- Privacy and consent to analytics are a requirement, not a technical detail.

## Network and offline

| Question | Example for the promo code |
|---|---|
| What does the user see without a network? | The field is active; after tapping, "No connection", and the code stays in the field |
| What about a slow network? | A loading indicator, the button is disabled, tapping again does not send a second request |
| What if the network disappears in the middle of a request? | Like a technical error (AC-12): the total does not change, it can be retried |
| Does anything have to be stored locally? | No: the server checks the code, and the discount must not be cached (BR-1) |
| What if the data on the server changed while the app was offline? | A recheck at checkout (BR-7) |

## App lifecycle

| Question | Example for the promo code |
|---|---|
| What happens if the user sends the app to the background in the middle of an action? | After coming back, the code and the discount are in place if the promotion is still on |
| What if the system closed the app in the background? | The cart is restored from the server together with the applied code |
| What if the user comes back a day later? | The cart is checked again; an expired code is removed with an explanation |
| What about a call or a notification in the middle of a payment? | The payment is not duplicated; the checkout state is restored |

## Operating system permissions

| Question | What to decide |
|---|---|
| Which permissions are needed: camera, location, notifications, contacts, tracking? | For each one, why the feature needs it |
| When exactly to ask? | At the moment the user understands why, not on the first screen |
| What if the user refused? | The feature works without the permission or explains how to enable it in the settings |
| What text goes into the system prompt? | An explanation of the benefit; on iOS the app will not pass review without it |

The promo code needs no permissions.
If the code could be scanned from a postcard with the camera, a camera permission would appear, together with the scenario "access denied → enter the code by hand".

## Push notifications

| Question | What to decide |
|---|---|
| Who sends what to whom and when? | Trigger, segment, frequency, quiet hours |
| Where does tapping lead? | A specific screen, not the home page |
| What if the screen requires signing in and the user has signed out? | Sign in, then the same screen |
| What if the notification is out of date? | "The promotion has ended" instead of an empty or broken screen |
| Is there consent to marketing notifications? | Separate from service ones, with a way to unsubscribe |

## Deep links

| Question | What to decide |
|---|---|
| Which links open the app instead of the website? | A list of paths and screens |
| What if the app is not installed? | The website or the store page |
| What if the link leads to an object that does not exist or is unavailable? | A clear message, not an empty screen |
| Which parameters are passed, and can they be trusted? | The server checks every parameter from a link |

A code from a link was [kept out of the first version](feature-spec.md#4-scope) of the promo code precisely because of these questions.

## Versions and updates

| Question | What to decide |
|---|---|
| From which version is the feature available? | The minimum app and OS version |
| What do old versions see? | Nothing, a generic text, or a request to update |
| Does the app have to be force-updated? | Only if the old version does harm: wrong money, security, a broken API contract |
| Can the feature be switched off without a release? | A feature flag or a setting from the server |
| How to roll it out? | Gradually: part of the users, watching crashes and metrics, then everyone |
| How long does a release take? | Store review takes from a few hours to a few days; plan for it |

**A forced update** is the most expensive tool: the user cannot use the app until they update, and some simply delete it.
The promo code does not need one: old versions do not show the field, but they break nothing either, so the [risk in the specification](feature-spec.md#6-dependencies-and-risks) is covered without it.

**A feature flag** is a mandatory requirement for any feature that involves money.
If a discount bug is found after the release, the field can be switched off from the server in minutes, while a new app release takes days.

## Store requirements

| Topic | What to check |
|---|---|
| Digital goods and subscriptions | In the App Store and Google Play they usually have to be sold through the store's in-app purchases, not through your own payment |
| Physical goods and services | Your own payment method is allowed; a promo code for toys is exactly this case |
| Sign-in through third-party services | If there is sign-in with Google or Facebook, iOS usually requires Sign in with Apple too |
| Account deletion | If the app lets you create an account, it must let you delete it too |
| Data collection disclosure | The privacy questionnaires in the App Store and Google Play must match what the app collects |
| A test account for review | The store reviewer must be able to go through the feature, otherwise the release is rejected |

Store rules change, so before a feature with payments, a subscription or an account it is worth rereading the current App Store Review Guidelines and Google Play Developer Policy.

## Privacy and consent

| Question | What to decide |
|---|---|
| Which data does the feature collect and why? | The minimum needed for the purpose |
| Is consent needed before collecting? | For analytics and advertising, often yes; on iOS, tracking across apps needs a separate permission |
| Does personal data get into analytics? | No: no email, no phone, no text typed by the user |
| How long is the data kept? | The period and the way it is deleted |

For the promo code this means: the rejection reason goes into analytics, but not the entered text itself.
The buyer can paste anything into the field, even a phone number.
The details are in the [tracking plan](../analytics/tracking-plan.md#privacy).

## Screens, accessibility and localisation

| Question | What to check |
|---|---|
| The smallest and the largest screen | The rejection text is not cut off on a small phone |
| A larger system font | The total and the button are visible, nothing overlaps |
| VoiceOver and TalkBack | The result of applying is read aloud |
| Dark mode | The discount colour is readable on a dark background |
| Keyboard | For the code, no autocorrection and no automatic capitals |
| Languages | The rejection texts are translated; long translations fit |
| Currency and numbers | The amount format matches the language and the region |

## Performance and stability

| Question | Example for the promo code |
|---|---|
| How long can the action take? | 95% of checks within 2 seconds |
| Which share of crash-free sessions is acceptable? | Crash-free on the cart screen not below 99.8% |
| Does the feature affect battery or data usage? | No: one request per tap |

The stability numbers become guardrails in the [specification's success criterion](feature-spec.md#7-success-criterion).

## Checking the mobile requirements

- [ ] The behaviour without a network, with a slow network and with a drop in the middle of a request is described
- [ ] What happens after going to the background and coming back is described
- [ ] Every permission has a moment to ask and a refusal scenario
- [ ] It is known from which version the feature is available and what old versions see
- [ ] A feature with money can be switched off without a release
- [ ] The store rules for payments, accounts and data collection are checked
- [ ] Personal data does not get into analytics
