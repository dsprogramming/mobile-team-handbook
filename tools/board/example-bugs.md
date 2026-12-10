# Demo Shop — regression run of build 2.3.0 (41)

A fictional QA file for the fictional Demo Shop Android app: four bugs found in one test run.
It shows everything `create_issues.py` reads, so it can be tried with `--dry-run` on any repository.
Text above the first `---` block, like this note, is not published.

<!-- Shared values for the whole run: every bug below gets them unless it sets its own. -->

---
form: bug
build: 2.3.0 (41)
environment: Dev
device: Pixel 8, Android 15
work type: Bug
status: Backlog
---

<!-- ─────────────── 1. A crash, with a log and a public screenshot link ─────────────── -->

---
title: App crashes after tapping "Place order" with a saved card
severity: Blocker
reproducibility: Always
last working build: 2.2.4 (38)
area: Catalog
---

### Preconditions

Test account qa.buyer+3@demo-shop.test with one saved Visa test card and one item in the cart.

### Steps to reproduce

1. Open the cart.
2. Tap "Checkout".
3. Choose the saved card.
4. Tap "Place order".

### Expected

The order confirmation screen opens and the order appears in "My orders".

### Actual

The app closes.
After a restart the cart still holds the item and no order is created.

### Screenshot or video

![Crash dialog after "Place order"](https://placehold.co/390x844/png?text=Crash+after+Place+order)

### Logs

FATAL EXCEPTION: main
java.lang.IllegalStateException: Payment method is null
    at shop.demo.checkout.PlaceOrderViewModel.submit(PlaceOrderViewModel.kt:87)

<!-- ─────────────── 2. A regression found by comparing two builds ─────────────── -->

---
title: Catalog price filter ignores the upper limit
severity: Major
reproducibility: Always
last working build: 2.2.4 (38)
area: Catalog
related: #12
---

### Preconditions

None: any account, the catalog has items priced from 50 to 2,000.

### Steps to reproduce

1. Open the catalog.
2. Open "Filters" and set the price from 100 to 500.
3. Tap "Show results".

### Expected

Only items priced from 100 to 500 are shown.

### Actual

Items above 500 are shown too; the lower limit works.

<!-- ─────────────── 3. A layout bug with a screenshot that is a local file ─────────────── -->

---
title: Promo code field has no hint on the checkout screen
severity: Minor
reproducibility: Always
area: Catalog
---

### Steps to reproduce

1. Add any item to the cart.
2. Tap "Checkout".

### Expected

The promo code field shows the hint "Promo code", as in the design.

### Actual

The field is empty and has no hint, so it is not clear what to type there.

### Screenshot or video

![Checkout without the hint](screens/promo-field.png)

<!-- ─────────────── 4. A bug seen once, on another device than the rest of the run ─────────────── -->

---
title: Cart is empty after returning to the app from the background
severity: Major
reproducibility: Once
device: Galaxy A54, Android 14
area: Profile
---

### Preconditions

Signed in, three items in the cart, battery saver on.

### Steps to reproduce

1. Open the cart.
2. Switch to another app for about 10 minutes.
3. Return to Demo Shop.

### Expected

The cart still holds the three items.

### Actual

The cart is empty.
Reopening the app brought the items back.
Tried five more times and could not repeat it.
