# The API contract from the analyst's point of view

**English** · [Українська](api-contract.uk.md)

> **This is general advice, not the document of a particular project.**
> The endpoint, the fields and the values are invented and only show the approach.

An API contract is an agreement between the backend and the clients about the request and the response.
It is often seen as the developers' business, but half of the contract is business: which rejection reasons exist, how money is calculated, what a buyer with an old app version sees.
If the analyst takes no part in it, the business rules are decided by whoever writes the JSON.

Here the contract is taken apart on the promo code validation endpoint from the [epic on the board](../../process/board-and-workflow.md#3-example-epic-a-promo-code-in-the-cart).

## In short

- The contract is agreed before the code: then web, iOS and Android write against mocks without waiting for the backend.
- Every response field has an explanation in business language and a link to a rule.
- A business rejection ("the code has expired") and a technical error ("the server did not respond") are different things, and the client handles them differently.
- Money is an integer in minor units, time comes with a time zone.
- Mobile clients live for years: a new value in the response must not break an old version of the app.
- The list of mock responses is also the list of cases for QA.

## What the analyst agrees on and what the developer does

| Topic | Analyst | Developer |
|---|---|---|
| Which data the screen needs and why | ✅ | |
| Rejection reasons and a text for each | ✅ | |
| Edge cases: zero, maximum, empty cart | ✅ | ✅ |
| The format of money, dates, time zones | ✅ | ✅ |
| Field names, HTTP methods, response codes | | ✅ |
| Authorisation, limits, caching | | ✅ |
| The behaviour of old app versions | ✅ | ✅ |

## Example: validating a promo code

### Request

```http
POST /v1/cart/promo-code
Content-Type: application/json

{
  "code": " toys10 "
}
```

The app sends the code exactly as the buyer entered it.
Trimming spaces and ignoring case is the server's job (BR-8, BE-1), otherwise three clients get three different implementations.

### Response: the code is applied

```json
{
  "status": "applied",
  "code": "TOYS10",
  "discount": { "amount": 10000, "currency": "UAH" },
  "items_total": { "amount": 100000, "currency": "UAH" },
  "total": { "amount": 90000, "currency": "UAH" },
  "discounted_item_ids": ["toy-42"],
  "valid_until": "2027-03-31T23:59:59+03:00"
}
```

| Field | Meaning for the business | Rule |
|---|---|---|
| `code` | The code in the form we show to the buyer | BR-8 |
| `discount` | The discount amount in kopecks | BR-4, BR-5 |
| `total` | The products total after the discount, without delivery | BR-1, BR-4 |
| `discounted_item_ids` | The products the discount applies to: they are marked in the cart | BR-4 |
| `valid_until` | The end of the promotion with a time zone, so the app does not recalculate it itself | BR-3 |

The total the buyer sees comes from the server: the app calculates nothing itself (BR-1).
Then iOS, Android and the website cannot differ by a kopeck because of different rounding.

### Response: the code is not applied

```json
{
  "status": "rejected",
  "reason": "expired",
  "total": { "amount": 100000, "currency": "UAH" }
}
```

| `reason` | Text for the buyer | Criterion |
|---|---|---|
| `not_found` | This promo code does not exist | AC-4 |
| `expired` | This promo code has expired | AC-5 |
| `not_applicable` | This promo code does not apply to the items in your cart | AC-6 |
| anything else | Could not apply the promo code | See "New values" |

A rejection comes with code `200` or `422`, but always with the `reason` field.
The texts for the buyer stay on the clients: they are translated together with the interface, and the server returns only the reason (the answer to question [BE-2](open-questions.md#example-log-for-the-promo-code)).

### Technical error

No response, a timeout, a `5xx` is not a rejection: the code may be valid.
The app does not change the total, keeps the entered code in the field and offers a retry (AC-12).
If a technical error is mistaken for a rejection, the buyer sees "This promo code does not exist" for a working code and goes to a competitor.

## New values and old app versions

The website updates for everyone at once, while a mobile app updates when each buyer taps "Update".
So some buyers will use a version that does not know the new values for months.

| What changes | What happens to an old version | Contract rule |
|---|---|---|
| A new reason `not_started` (question PO-3) | The old version does not know this value | The client shows a generic text for an unknown `reason` instead of crashing |
| A new optional field in the response | The old version ignores it | New fields are only added, never renamed |
| A required field disappears | The old version may crash or show an empty screen | Do not do it without a new API version (`/v2`) |
| The meaning of a field changed (`total` now includes delivery) | The old version shows a wrong total without any error | A new field with a new name, the old one stays |

The last row is the most dangerous: nothing crashes, and the bug is noticed only through complaints or in the metrics.
How app versions affect the requirements is described in the [mobile requirements](mobile-requirements.md#versions-and-updates).

## Mocks and cases for QA

The list of mock responses the clients write code against is also the list of cases for QA and for automated tests.

| Case | Mock | Criterion |
|---|---|---|
| The code is applied | `status: applied` | AC-1, AC-2, AC-3 |
| The code does not exist | `reason: not_found` | AC-4 |
| The code has expired | `reason: expired` | AC-5 |
| The code does not fit the cart | `reason: not_applicable` | AC-6 |
| An unknown reason | `reason: something_new` | The generic text |
| The discount is larger than the promotion products | `discount` = the cost of the products, `total: 0` | AC-13 |
| The server does not respond | A timeout or `503` | AC-12 |

How to substitute such mocks in UI tests is described in the [testing section](../../testing/README.md).

## Checking the contract

- [ ] Every response field has an explanation in business language and a rule
- [ ] Every rejection reason has a text and an acceptance criterion
- [ ] A technical error is distinguished from a rejection
- [ ] Money is an integer in minor units plus a currency; time comes with a time zone
- [ ] The client's behaviour for an unknown value is described
- [ ] There is a mock for every case, errors included

## Common mistakes

| Mistake | Better |
|---|---|
| A rejection returns only "Bad request" | A `reason` field with a list of reasons |
| The amount as a decimal `899.99` | An integer in kopecks and a currency |
| "Until the end of the day" without a time zone | A date and time with a zone, calculated by the server |
| Each client calculates the discount itself | The total comes from the server |
| A new value breaks old app versions | A generic behaviour for unknown values, fields are only added |
| The contract is described after the implementation | The contract is the epic's first sub-issue, the clients write against mocks |
