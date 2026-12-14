# User Story and Use Case: the promo code example

**English** · [Українська](user-story-and-use-case.uk.md)

> **This is general advice, not the document of a particular project.**
> The shop, the promo codes, the amounts and the texts are invented and only show the approach.

Here one feature is described from the customer's request to the criteria QA tests it against.
It is the same feature as in the [example epic "A promo code in the cart"](../../process/board-and-workflow.md#3-example-epic-a-promo-code-in-the-cart): that one shows how to split the work between teams, and this one shows how to describe the requirements themselves.
The goal and the scope of the whole feature are gathered in the [specification](feature-spec.md), and this document details one of its stories.

## In short

- **A User Story** explains who needs the feature and why.
- **Acceptance criteria** define when it is done.
- **A Use Case** describes the interaction step by step, together with deviations and errors.
- **Business rules** are written separately and given numbers, so the criteria, the code and the tests can refer to them.

| Situation | What to write |
|---|---|
| A simple change on one screen | User Story + acceptance criteria |
| Several deviations, errors or systems | The same + a Use Case |
| A rule applies in several features | A separate business rule with a number |

## 1. The request and questions for the customer

**Marketing's request:** "We want to launch promo codes on the website and in the apps at the same time."

This is not a requirement yet: the request does not say how the feature should work.
First you ask questions and write down the answers.

| Question | The customer's answer | Where it went |
|---|---|---|
| How many codes can be applied at once? | One | BR-2 |
| Until when is a code valid? | Until the end of the promotion's last day, Kyiv time | BR-3 |
| Does the discount apply to the whole cart? | Only to the promotion products, not to delivery | BR-4 |
| What if the buyer changes the cart? | Recalculate the discount | BR-6 |
| What if the code expires before the order is placed? | Show the new total and ask for confirmation | BR-7 |

**Questions still open:**

| Question | Who answers |
|---|---|
| What does the buyer see if the promotion has not started yet? | Marketing |
| Can one code be used several times? | Marketing |

While open questions affect how the feature behaves, the task stays in Backlog.
How to keep such questions from getting lost in chats is described in the [open questions log](open-questions.md).

## 2. User Story

> **As** a buyer,
> **I want** to apply a promo code in the cart,
> **so that** I see the discounted price before paying.

**Business value:** marketing launches one promotion on every platform and sees how many orders it brought.

**Out of scope for the first version:** several codes at once, personal codes, applying a code automatically from a link.

## 3. Business rules

| ID | Rule |
|---|---|
| **BR-1** | The server checks the code and calculates the discount; the app and the website only show the result. |
| **BR-2** | One promo code applies to a cart. A new valid code replaces the previous one. |
| **BR-3** | A code is valid until the end of the promotion's last day, Kyiv time. |
| **BR-4** | The discount applies only to the promotion products and not to delivery. |
| **BR-5** | The discount cannot exceed the cost of the promotion products in the cart. |
| **BR-6** | After the cart changes, the discount is recalculated. If no promotion products are left, the code is removed. |
| **BR-7** | When the order is placed, the code is checked again. |
| **BR-8** | Letter case and spaces at the start and end of the code do not matter. |

## 4. Acceptance criteria

In the examples, the code `TOYS10` gives 10% off toys, and `TOYS50` gives 50 UAH off toys.
The totals are given without delivery.

| ID | Given | When | Then |
|---|---|---|---|
| **AC-1** | The cart has toys for 1000 UAH | The buyer applies `TOYS10` | The code, a 100 UAH discount and a total of 900 UAH are shown |
| **AC-2** | Toys for 600 UAH and books for 400 UAH | Applies `TOYS10` | Discount 60 UAH, total 940 UAH |
| **AC-3** | The cart has toys for 1000 UAH | Enters ` toys10 ` with spaces and in lower case | The result is the same as in AC-1 |
| **AC-4** | The code `ABC` does not exist | Applies `ABC` | The total does not change, "This promo code does not exist" is shown |
| **AC-5** | The promotion ended yesterday | Applies its code | The total does not change, "This promo code has expired" is shown |
| **AC-6** | The cart has only books | Applies `TOYS10` | The total does not change, "This promo code does not apply to the items in your cart" is shown |
| **AC-7** | Toys for 1000 UAH, `TOYS10` applied | Applies `TOYS50` | Only `TOYS50` applies, total 950 UAH |
| **AC-8** | Toys for 1000 UAH, `TOYS10` applied | Applies a code that does not exist | The rejection reason is shown, `TOYS10` still applies, total 900 UAH |
| **AC-9** | `TOYS10` applied | Removes the code | The discount disappears, the total returns to the original |
| **AC-10** | Toys for 600 UAH and books for 400 UAH, `TOYS10` applied | Removes all the toys | The code is removed, an explanation is shown, total 400 UAH |
| **AC-11** | `TOYS10` applied, but the promotion ended before checkout | Places the order | The new total is shown; the order is created only after confirmation |
| **AC-12** | The server does not respond | Applies a code | The total does not change, the entered code stays in the field, it can be retried |

The criteria are the same for iOS, Android and the web, so QA tests every platform against one list.

## 5. Use Case

**UC-1. Apply a promo code**

| | |
|---|---|
| **Primary actor** | Buyer |
| **System** | The shop: the website or the app together with the server |
| **Precondition** | The cart has at least one product |
| **Trigger** | The buyer enters a promo code in the cart |
| **Success outcome** | The order is created with the total the buyer saw before confirming |
| **Failure guarantee** | The cart is kept; the buyer does not pay a total they have not seen |

**Main flow**

1. The buyer enters a promo code and confirms.
2. The system checks that the code exists, is valid and fits the products in the cart.
3. The system calculates the discount.
4. The system shows the code, the discount and the new total.
5. The buyer places the order.
6. The system checks the code again and creates the order with the total shown.

**Alternative flows**

| Step | Condition | What happens |
|---|---|---|
| **3a** | Another code already applies to the cart | The system replaces it with the new one and goes to step 4 |
| **4a** | The buyer removes the code | The system restores the original total; the buyer can enter another code or place the order without a discount |
| **4b** | The buyer changes the cart, promotion products remain | The system recalculates the discount and returns to step 4 |
| **4c** | The buyer changes the cart, no promotion products remain | The system removes the code, explains why and shows the total without a discount |

**Exceptions**

| Step | Condition | What happens |
|---|---|---|
| **2a** | The code does not exist, has expired or does not fit the cart | The system shows the reason and changes neither the total nor the previous code; back to step 1 |
| **2b** | The server does not respond | The system keeps the entered code and offers to retry; back to step 1 |
| **6a** | The code stopped being valid | The system shows the new total; the order is created only after the buyer confirms |

The flow number points to the step it branches off: 2a and 2b are two different deviations at step 2.

## 6. Non-functional requirements

| Topic | Requirement |
|---|---|
| Speed | 95% of code checks take no longer than 2 seconds |
| Security | No more than 10 attempts per minute from one buyer, so codes cannot be guessed |
| Accessibility | With a larger system font the text is not cut off; VoiceOver or TalkBack reads the result aloud |
| Analytics | An event for every application and every rejection with its reason, without personal data ([tracking plan](../analytics/tracking-plan.md#promo-code-events)) |

The numbers are also agreed with the customer and the team, because "it should be fast" cannot be checked.
What else to check specifically in a mobile app is gathered in the [mobile requirements](mobile-requirements.md).

## 7. What to agree on with the backend

The clients show different texts, so the server has to return the rejection reason, not just "error".
The full request, the response and the edge cases are described in the [API contract](api-contract.md).

| Reason in the response | Text for the buyer | Criterion |
|---|---|---|
| `not_found` | This promo code does not exist | AC-4 |
| `expired` | This promo code has expired | AC-5 |
| `not_applicable` | This promo code does not apply to the items in your cart | AC-6 |

No response is a technical error, not a rejection (AC-12): the code may be valid, so the buyer is offered a retry.

## 8. Traceability

The table shows whether someone checks each rule.
When a rule changes, it is immediately visible which criteria and steps have to be reviewed.

| Rule | Criteria | Flow in UC-1 |
|---|---|---|
| BR-1 | AC-1, AC-12 | Steps 2–3, 2b |
| BR-2 | AC-7, AC-8 | 3a, 2a |
| BR-3 | AC-5 | 2a |
| BR-4 | AC-2, AC-6 | Step 3, 2a |
| BR-5 | **None** | Step 3 |
| BR-6 | AC-10 | 4b, 4c |
| BR-7 | AC-11 | Step 6, 6a |
| BR-8 | AC-3 | Step 2 |

The table found a gap right away: BR-5 has no criterion.
It is added:

| ID | Given | When | Then |
|---|---|---|---|
| **AC-13** | The cart has only a toy for 30 UAH | The buyer applies `TOYS50` | Discount 30 UAH, total 0 UAH |

## 9. Check before Ready

**Is the User Story good (INVEST):**

- [ ] **Independent** — it can be done separately from other stories
- [ ] **Negotiable** — it describes a need, not a ready technical solution
- [ ] **Valuable** — it is clear who benefits and how
- [ ] **Estimable** — the team can estimate the size
- [ ] **Small** — it fits in an iteration; if not, it is split
- [ ] **Testable** — every criterion can be checked

**Are the requirements complete:**

- [ ] There are errors and deviations, not only the happy path
- [ ] Every business rule has at least one criterion
- [ ] What is not in the first version is written down
- [ ] There are no open questions that would change the behaviour

Then the task goes through the general [Definition of Ready](../../process/board-and-workflow.md#4-definition-of-ready-and-definition-of-done), and the criteria are moved into the [Feature template](../../templates/ISSUE_TEMPLATE/feature.yml).

## Common mistakes

| Mistake | Better |
|---|---|
| "As the system, I want to check the code" | The role is a person who gets the benefit |
| "As a buyer, I want a green button" | Describe the need, and leave the look to design |
| "The promo code works correctly" | Concrete data and the expected result |
| Only the happy path is described | For every step ask: "And if not?" |
| One rule is copied into five tasks | One BR number and links to it |
