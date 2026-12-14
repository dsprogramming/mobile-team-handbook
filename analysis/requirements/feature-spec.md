# Feature specification: the promo code example

**English** · [Українська](feature-spec.uk.md)

> **This is general advice, not the document of a particular project.**
> The shop, the promotions, the figures and the texts are invented and only show the approach.

A specification is one document per feature that answers the questions "why, for whom, what is in, what is out, and how will we know it worked".
User stories cut the feature into pieces for the board, while the specification holds them together: without it, a month later nobody remembers why the button behaves exactly this way.

## In short

- The specification is written before the epic appears on the board and lives as long as the feature lives.
- The goal is written as a change in behaviour or in a number, not as "add a field".
- "Out of scope" matters as much as "in scope": that is where arguments end.
- Rules have numbers and live in one place; the other documents refer to them.
- The success criterion (a metric) and the Definition of Done are different things, and both are needed.

| Situation | What to write |
|---|---|
| A small change on one screen | Just a task with acceptance criteria |
| A feature across several screens or platforms | A specification + user stories |
| A feature that touches money, user data or the API contract | A specification, always, with a risks section |

## Structure

| Section | The question it answers | Who checks it |
|---|---|---|
| 1. Goal | Why the business needs it and what will change | PO, customer |
| 2. Terms | What each word we use means | Everyone |
| 3. Users and stories | Who will do what | PO, design |
| 4. Scope | What is in the first version and what is not | PO, team leads |
| 5. Rules | By which rules the feature works | Backend, QA |
| 6. Dependencies and risks | What it depends on and what can go wrong | Team leads |
| 7. Success criterion | By which numbers we judge it after the release | PO, analytics |
| 8. Definition of Done | When the feature can ship | QA, team leads |
| 9. Open questions | What is still unknown | Analyst |
| 10. Change history | What changed and why | Analyst |

Below is a filled-in specification for the promo code.
A blank template is in [templates/analysis/feature-spec.md](../../templates/analysis/feature-spec.md).

---

## Example: a promo code in the cart

**Status:** agreed · **Owner:** the cart team's analyst · **Epic:** [a promo code in the cart](../../process/board-and-workflow.md#3-example-epic-a-promo-code-in-the-cart)

### 1. Goal

Marketing wants to run one promotion on the website, in the iOS app and in the Android app at the same time and see how many orders it brought.
Today discounts exist only on the website and developers switch them on by hand, so a promotion reaches the apps a week later or not at all.

**What will change:** marketing creates a promotion in the admin panel by itself, and a buyer applies its code on any platform with the same result.

### 2. Terms

| Term | Meaning | Not to be confused with |
|---|---|---|
| **Promotion** | A period and a set of products the discount applies to | Not a sale, where the price is lowered for everyone without a code |
| **Promo code** | A string the buyer enters to get the promotion's discount | One promo code belongs to one promotion |
| **Promotion products** | The products the discount applies to | The other products in the cart get no discount |
| **Discount** | The amount by which the cost of the promotion products is reduced | Delivery is not part of the discount |
| **Recheck** | Checking the code at the moment the order is placed | Separate from the check while the code is entered |

The same words in tasks, code, interface texts and analytics save hours of discussion.
If the backend writes `coupon` and the app writes `promo`, the glossary has to show it.

### 3. Users and stories

| ID | Who | Wants to | Document |
|---|---|---|---|
| US-1 | Buyer | Apply a promo code and see the discounted price before paying | [User Story and Use Case](user-story-and-use-case.md) |
| US-2 | Buyer | Understand why the code did not work | Same, AC-4…AC-6 |
| US-3 | Buyer | Remove the code or replace it with another one | Same, AC-7…AC-9 |
| US-4 | Marketing | Create a promotion with a code, dates and products without developers | A separate admin panel specification |
| US-5 | Marketing | See how many orders and how much revenue the promotion brought | [Feature dashboard](../analytics/funnels-and-dashboards.md#feature-dashboard-after-the-release) |

### 4. Scope

**In the first version:**

- one promo code per cart;
- a discount as a percentage or a fixed amount on the promotion products;
- the same behaviour on the website, iOS and Android;
- analytics events for applying, rejecting and an order with a code.

**Out of scope for the first version:**

| What | Why it is postponed | When to come back |
|---|---|---|
| Several codes at once | Complicates the discount rules and support | If marketing asks for combined promotions |
| Personal codes | Needs a link to the account and protection against sharing | After the loyalty programme launches |
| A code from a link (deep link) | Separate requirements for deep links and attribution | Second version, a separate story |
| Free delivery by code | A different calculation model | On marketing's request |

### 5. Rules

Rules BR-1…BR-8 are described in [User Story and Use Case](user-story-and-use-case.md#3-business-rules).
The specification does not repeat them, it only refers to them: when a rule lives in two places, sooner or later those places start to contradict each other.

### 6. Dependencies and risks

| What | Consequence | What we do |
|---|---|---|
| The code validation endpoint on the backend | The clients cannot start | The [API contract](api-contract.md) first, the clients write against mocks |
| An admin panel for promotions | Marketing cannot create a promotion by itself | The first promotion is created by hand, the admin panel is a separate epic |
| Old app versions do not know about promo codes | Some buyers will not see the field | An "update the app" banner is not needed: the feature is optional, see [mobile requirements](mobile-requirements.md#versions-and-updates) |
| Guessing codes by brute force | Leaked discounts | A limit of 10 attempts per minute per buyer |
| The discount is calculated wrongly | Direct losses | Calculation only on the server (BR-1), edge cases in the criteria |

### 7. Success criterion

The numbers are agreed before the release.
After the release any number is easy to call a success if nobody said in advance which number would be a failure.

| Type | Metric | Target | Where the number comes from |
|---|---|---|---|
| Main | Share of orders with a promo code during the promotion | At least 8% of orders on each platform | The order created event with the code field |
| Supporting | Share of successful applications among all attempts | At least 70% | The applied and rejected events |
| Guardrail | Conversion from cart to order | Does not drop by more than 1 percentage point | Comparison with the previous 4 weeks |
| Guardrail | Crash-free sessions on the cart screen | Not below 99.8% | The crash report by app version |

A guardrail is a metric that must not get worse.
The promo code field can distract buyers from paying, and without a guardrail this will be noticed only when revenue drops.
How to define such metrics and which events to count them from is described in [metrics](../analytics/metrics.md) and the [tracking plan](../analytics/tracking-plan.md).

### 8. Definition of Done

The feature ships when:

- [ ] every acceptance criterion has passed on the website, iOS and Android;
- [ ] the analytics events have been verified by QA in the test environment;
- [ ] the error texts are agreed and translated into every language of the app;
- [ ] the feature can be switched off without a new app release (feature flag);
- [ ] customer support knows what a rejection looks like and what to tell the buyer.

The teams' general Definition of Done is in the [board process](../../process/board-and-workflow.md#4-definition-of-done-per-team).

### 9. Open questions

| ID | Question | To whom | What it blocks |
|---|---|---|---|
| PO-3 | What does the buyer see if the promotion has not started yet? | Marketing | The rejection text and the AC for this case |
| PO-4 | Can one code be used several times? | Marketing | The rule and the check on the backend |

How to ask these questions and follow them to an answer is described in the [open questions log](open-questions.md).

### 10. Change history

| Date | What changed | Why |
|---|---|---|
| 03.03 | The discount does not apply to delivery | Marketing's answer to question PO-1 |
| 10.03 | A crash-free guardrail is added | A recommendation after the mobile team's review |

---

## Common mistakes

| Mistake | Better |
|---|---|
| The goal is "add a promo code field" | The goal is a change for the business: promotions on every platform without developers |
| No "Out of scope" section | Write down what is postponed, why and when to come back |
| The rules are copied into the specification, the stories and the tasks | One BR number and links to it |
| The success criterion appears after the release | The target and the guardrail are agreed before development |
| The specification is not updated after answers | Every answer changes the document and goes into the change history |

## Check before the epic goes on the board

- [ ] The goal is phrased as a change for the business or the user
- [ ] Every term has one meaning, and the backend, the clients and analytics use it
- [ ] There is an "Out of scope" section with reasons
- [ ] There is a main metric, a target and at least one guardrail
- [ ] Open questions do not change the behaviour of the first version, or they have an owner and a deadline
