---
title: Promo code in the cart
repo: example-org/product
type: Feature
priority: High
start: 2027-02-01
target: 2027-02-28
---

## Request

Marketing wants promo codes on the website and in both apps at the same time.

## User stories

1. As a buyer, I want to apply a promo code in the cart, so that I pay less.

## Acceptance criteria

1. Given a valid code, when the buyer applies it, then the discount appears in the total.
2. Given an expired code, when the buyer applies it, then the cart shows why it was refused.

## Attached tasks

<!-- attached-tasks -->

---
title: "[iOS] Promo code in the cart"
repo: example-org/ios-app
---

The iOS part of the epic; the acceptance criteria are the epic's.

---
title: "[Android] Promo code in the cart"
repo: example-org/android-app
---

The Android part of the epic; the acceptance criteria are the epic's.

---
title: "[Backend] Promo code validation endpoint"
repo: example-org/backend
---

The endpoint checks the code and returns the discount or the reason it was refused.

---
title: "[Web] Promo code in the cart"
repo: example-org/website
---

The website part of the epic; the acceptance criteria are the epic's.

---
title: "[Design] Promo code field and error states"
repo: example-org/design
---

The field, the applied discount and every refusal reason, for the apps and the website.

---
title: "[QA] Final check: promo code"
repo: example-org/product
---

One scenario on every platform: cart, promo code, discount in the total, checkout.
