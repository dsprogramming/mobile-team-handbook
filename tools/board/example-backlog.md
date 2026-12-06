# Demo Shop — code review (example)

This is a fictional backlog for the fictional Demo Shop app.
It shows the heading format `import_issues.py` reads, so you can try the script with `--dry-run`.

### Severity legend

🔴 urgent · 🟠 high · 🟡 medium · 🔵 low.
This heading has no ID, so the script ignores it.

## 1. Security

### 🔴 S-1. Checkout screen visible in the app switcher snapshot

**Problem.**
When the app goes to the background, the system snapshot shows the card form with the entered number.

**Solution.**
Cover the window with a blur view when the app leaves the foreground.

### 🟡 S-2. Promo codes are validated only on the client

**Problem.**
The app checks the promo code and computes the discount locally, so an edited request gets any discount.

**Solution.**
Let the server validate the code and return the discount.

## 2. Bugs

### 🟠 B-1. Catalog filter ignores the upper price limit

**Problem.**
Filtering the catalog by price from 100 to 500 still shows items above 500.

**Solution.**
Send `price_to` with the request and cover the filter with a UI test.

### 🔵 B-2. Retry button stays visible after a successful reload

**Problem.**
After a failed load and a successful retry, the error view stays on top of the list.

**Solution.**
Reset the error state when the reload succeeds.

## 3. Process

### 🟠 I-1. Release builds are made on one developer's laptop

**Problem.**
Every TestFlight and Google Play upload depends on one machine and its signing keys.

**Solution.**
Build and upload releases from a CI job with shared signing.
