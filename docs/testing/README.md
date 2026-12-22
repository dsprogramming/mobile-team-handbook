# UI and E2E tests for iOS and Android: tools, mocks, CI

**English** · [Українська](README.uk.md)

> **A general overview, not tied to a particular project.**
> Every example is written for an invented "Demo Shop" app, and the state of the tools and the prices are as of the end of 2026.

This article describes how to build automated UI tests for two native apps, iOS and Android.
It covers what to write tests with, how to replace the network, where to get test data and where to keep it, and how to run tests before a push, in CI and on real devices.
For each tool there is a short example of one and the same scenario.
Full configurations and scripts you can copy into a project are collected separately in [recipes.md](recipes.md).

## In short

> ⭐ **The optimal stack for two platforms as of the end of 2026:** Maestro for UI tests, WireMock for network mocks, a shared fixture repository, Lefthook for running before a push, and GitHub Actions for CI.
> One scenario covers both platforms, the entry threshold is low, and running locally costs nothing.
> Why exactly this, and when something else is better, is described in the [conclusion](#12-conclusion-what-to-choose-in-2026).

| What has to be chosen | Options | Section |
|---|---|---|
| What to write UI tests with | XCUITest and Compose UI Test / Espresso · **Maestro** · Appium · hybrid | [3](#3-tools-for-ui-tests) |
| How to replace the network | **WireMock** · Prism · Mockoon · stubs in the app · a server in the test runner · staging | [4](#4-mocking-the-network) |
| Where to get fixtures and where to keep them | Recording through WireMock, mitmproxy, Proxyman · a shared repository | [5](#5-fixtures-recording-cleaning-storing) |
| How to run | A Git hook before a push · CI · real device farms | [6–8](#6-running-before-a-push) |

## Contents

1. [Kinds of UI tests](#1-kinds-of-ui-tests)
2. [What to prepare in the app](#2-what-to-prepare-in-the-app)
3. [Tools for UI tests](#3-tools-for-ui-tests)
4. [Mocking the network](#4-mocking-the-network)
5. [Fixtures: recording, cleaning, storing](#5-fixtures-recording-cleaning-storing)
6. [Running before a push](#6-running-before-a-push)
7. [CI](#7-ci)
8. [Real devices and cloud farms](#8-real-devices-and-cloud-farms)
9. [Cost](#9-cost)
10. [Accessibility audit](#10-accessibility-audit)
11. [Typical stacks](#11-typical-stacks)
12. [Conclusion: what to choose in 2026](#12-conclusion-what-to-choose-in-2026)

---

## 1. Kinds of UI tests

A UI test drives the app the way a user does: taps buttons, types text and checks what appears on the screen.
How fast and stable a test is depends first of all on where the app gets its data.

| Kind | Network | How many | When to run |
|---|---|---|---|
| Unit | None | The most | Before a push and on every PR |
| UI on mocks | A mock server or stubs with fixtures | The main scenarios and edge cases | Smoke before a push, the full suite in CI |
| E2E on staging | The real backend | 5–15 key scenarios | Nightly or before a release |

Most of the article is about the second row: UI tests on a controlled network.
They do not depend on the state of staging, give the same result on every run, and work the same on iOS and Android if both platforms get the same fixtures.

### The example everything is shown on

An invented online shop for children's goods, "Demo Shop" (`com.example.demoshop`), with the API `GET /api/v1/products?category=…&price_from=…&price_to=…`.

| Screen | Identifiers |
|---|---|
| Sign-in | `login_phone`, `login_submit` |
| Home | `home_screen` |
| Catalogue | `catalog_list`, `catalog_filter_button` |
| Filter | `filter_category`, `filter_price_from`, `filter_price_to`, `filter_ok_button` |
| Loading error | `retry_button` |

**Scenario:** catalogue → filter → the "Toys" category → price from 100 to 500 → OK → the list has "Wooden building set" and does not have "1000-piece puzzle".
The server response for this filter is in the fixture `products_toys_100_500.json`, and the test phone number `380000000000` is invented too.

---

## 2. What to prepare in the app

These three things are needed with any tool, so this is usually where you start.

**The same element identifiers.**
Every tool finds elements most reliably by identifier, not by text or position on the screen.
If the tests are to be shared by two platforms, the identifiers have to match; a handy format is `screen_element`.

```swift
// iOS, SwiftUI (in UIKit: okButton.accessibilityIdentifier = "filter_ok_button")
Button("OK") { apply() }
    .accessibilityIdentifier("filter_ok_button")
```

```kotlin
// Android, Compose (in Views: android:id="@+id/filter_ok_button")
Button(onClick = ::apply, modifier = Modifier.testTag("filter_ok_button")) { Text("OK") }

// So that Maestro and Appium see testTag as resource-id, once on the root container:
Modifier.semantics { testTagsAsResourceId = true }
```

**A separate test configuration** that does not get into the release.

| | iOS | Android |
|---|---|---|
| Mechanism | An `E2E` build configuration (scheme + xcconfig) | An `e2e` build type or flavor |
| API address | From the configuration or a launch argument | From `BuildConfig` or intent extras |
| HTTP to localhost | `NSAllowsLocalNetworking` in Info.plist | `network_security_config` allowing `localhost` |

**A way to get an error or an empty response** from the same endpoint.
Most often this is an `X-Mock-Scenario: catalog_error` header the app adds in the test configuration, a `mockScenario=catalog_error` launch argument, or setting up the mock server from the test before the step that needs it.

---

## 3. Tools for UI tests

### 3.1. Native: XCUITest and Compose UI Test / Espresso

Each platform writes tests in its own language, in its own IDE and with Apple's and Google's standard tools.
On Android, Compose screens have Compose UI Test, View screens have Espresso, system dialogs have UI Automator, and Kaspresso adds Page Objects and retries on top of them.

```swift
// iOS, XCUITest
func testApplyFilter() {
    let app = XCUIApplication()
    app.launchArguments += ["-baseURL", "http://localhost:8080"]
    app.launch()

    app.buttons["catalog_filter_button"].tap()
    app.buttons["filter_category"].tap()
    app.staticTexts["Toys"].tap()
    app.textFields["filter_price_from"].tap()
    app.typeText("100")
    app.textFields["filter_price_to"].tap()
    app.typeText("500")
    app.buttons["filter_ok_button"].tap()

    XCTAssertTrue(app.staticTexts["Wooden building set"].waitForExistence(timeout: 5))
    XCTAssertFalse(app.staticTexts["1000-piece puzzle"].exists)
}
```

```kotlin
// Android, Compose UI Test
@Test
fun applyFilter() {
    rule.onNodeWithTag("catalog_filter_button").performClick()
    rule.onNodeWithTag("filter_category").performClick()
    rule.onNodeWithText("Toys").performClick()
    rule.onNodeWithTag("filter_price_from").performTextInput("100")
    rule.onNodeWithTag("filter_price_to").performTextInput("500")
    rule.onNodeWithTag("filter_ok_button").performClick()

    rule.waitUntil(5_000) {
        rule.onAllNodesWithText("Wooden building set").fetchSemanticsNodes().isNotEmpty()
    }
    rule.onNodeWithText("1000-piece puzzle").assertDoesNotExist()
}
```

| Pros | Cons |
|---|---|
| The fastest execution and the deepest integration with the IDE and the OS | **Every scenario is written twice**, in two languages, and the coverage drifts apart over time |
| Full control: app state, system dialogs, the network in the test process | The test author has to know both Swift and Kotlin |
| Free and without external dependencies; supported by every cloud farm | Two sets of reports and two approaches to stability |

**When it fits:** developers write the tests, and a double set of scenarios is an acceptable price for speed and full control.

### 3.2. Maestro

A test is a YAML file with a sequence of steps, the same for iOS and Android.
Maestro finds elements through the accessibility tree by `id` or text, waits for them to appear by itself and retries failed actions.
The `maestro studio` command shows the app's screen, and clicking an element gives a ready step for the flow.

```yaml
# flows/catalog/filter_apply.yaml
appId: com.example.demoshop
tags: [smoke, catalog]
---
- launchApp:
    clearState: true
- runFlow: ../subflows/login.yaml
- tapOn: { id: "catalog_filter_button" }
- tapOn: { id: "filter_category" }
- tapOn: "Toys"
- tapOn: { id: "filter_price_from" }
- inputText: "100"
- tapOn: { id: "filter_price_to" }
- inputText: "500"
- hideKeyboard
- tapOn: { id: "filter_ok_button" }
- assertVisible: "Wooden building set"
- assertNotVisible: "1000-piece puzzle"
```

Installing on a Mac: `brew install openjdk@17`, then `curl -Ls "https://get.maestro.mobile.dev" | bash`; running: `maestro test flows/`.
A flow with an error and a retry, a shared sign-in subflow and platform differences are shown in [recipes.md](recipes.md#maestro).

| Pros | Cons |
|---|---|
| **One scenario for both platforms** | Black box: no access to the app's internal state |
| A low entry threshold: developers, QA and PMs read and write YAML | Complex conditions and loops are written as JavaScript snippets |
| Built-in waits and retries, so there are fewer flaky tests | The network can be mocked only outside the test process |
| Parallel runs on several devices (`--shard-split`) | The official CLI is optimised for simulators; real iPhones are supported by third-party solutions |
| Open source (Apache 2.0) | Running in the cloud is the paid Maestro Cloud or farms that support Maestro |

**When it fits:** you need one set of scenarios, both developers and QA write tests, and the scenarios are mostly user-level: tap, then see.

### 3.3. Appium

Appium is a server speaking the W3C WebDriver protocol, which drives XCUITest on iOS and UiAutomator2 on Android under the hood.
Tests are written as ordinary code: TypeScript (WebdriverIO), Python, Java or Kotlin.

```ts
// WebdriverIO + TypeScript; the platform selectors are gathered in one place
const byId = (id: string) =>
  driver.isIOS ? $(`~${id}`) : $(`android=new UiSelector().resourceId("${id}")`);
const byText = (text: string) =>
  driver.isIOS
    ? $(`-ios predicate string:label == "${text}"`)
    : $(`android=new UiSelector().text("${text}")`);

it('applies category and price filter', async () => {
  await byId('catalog_filter_button').click();
  await byId('filter_category').click();
  await byText('Toys').click();
  await byId('filter_price_from').setValue('100');
  await byId('filter_price_to').setValue('500');
  await byId('filter_ok_button').click();

  await expect(byText('Wooden building set')).toBeDisplayed();
  await expect(byText('1000-piece puzzle')).not.toExist();
});
```

Installation and `wdio.conf.ts` for both platforms are in [recipes.md](recipes.md#appium).

| Pros | Cons |
|---|---|
| One set of tests for both platforms | Slower than native tests and Maestro because of the extra WebDriver layer |
| A full language: Page Objects, data factories, any libraries | More infrastructure: Node, the Appium server, drivers, WebDriverAgent |
| The widest support in cloud farms; WebView and hybrid screens | Waits have to be written carefully, otherwise the tests are flaky |
| A large market of specialists; Appium Inspector for finding locators | A higher entry threshold than YAML |

**When it fits:** the team has a QA Automation engineer who writes code; the tests need complex logic, there is a lot of WebView, or wide farm support is needed.

### 3.4. Hybrid

Tools can be combined if each has its own role.

| Setup | How it is split |
|---|---|
| **Maestro + targeted native** | The main suite on Maestro, native tests only where Maestro is not enough: system dialogs, complex gestures, internal state |
| **Native + Maestro** | Developers write native tests for their features, QA maintains the shared smoke and regression on Maestro |
| **Native + Appium** | The same, but the shared suite is on Appium |

One test plan for two tools is not possible, because they are different runners.
They are joined by one run script and one report:

```
run-e2e.sh ios --smoke
 ├─ E2E configuration build: one .app for both runners
 ├─ WireMock
 ├─ XCUITest: xcodebuild test-without-building -testPlan Smoke   → out/ios-xcuitest.xml
 ├─ Maestro:  maestro test flows --include-tags smoke             → out/ios-maestro.xml
 └─ one report from all out/*.xml (a report in the PR or Allure)
```

The script translates the `--smoke` option into each runner's language: a test plan in Xcode, an annotation on Android, tags in Maestro.
Each runner outputs its result as JUnit XML, and from these files CI builds one table in the PR, and Allure an HTML report with the run history.
The full script and the CI step are in [recipes.md](recipes.md#hybrid-native-tests--maestro-with-one-report).

Technically the run is not hard; the harder part is not letting scenarios get duplicated.
A working rule: if a scenario can be written in Maestro, it is written in Maestro, and a native test needs an explanation of why.

### 3.5. Comparison

| Criterion | Native | Maestro | Appium |
|---|---|---|---|
| Scenarios per feature | 2 | 1 | 1 |
| Language | Swift + Kotlin | YAML (+ JS) | TS / Python / Java / … |
| Who can write them | Platform developers | Developers, QA, PMs | QA Automation, developers |
| Execution speed | The highest | High | Medium |
| Stability without effort | High | High | Depends on the code |
| Control and flexibility | Maximum | Limited | High |
| Access to the app process | Partial (iOS) / full (Android) | None | None |
| Infrastructure | Minimal | Java + CLI | Node + Appium + drivers |
| Cloud farms | All | Some + Maestro Cloud | All |
| Cost | Free | Free (cloud is paid) | Free |

### 3.6. And the web?

The same approach carries over to a website: the same scenarios, the same fixtures, a `data-testid="filter_ok_button"` attribute with the same names.
For the web, people usually take Playwright (built-in request interception with `page.route`) or Cypress (`cy.intercept`); WebdriverIO can be shared with Appium, and Maestro claims web support, though its maturity is worth checking.
Web tests run on Linux runners, so in CI this is the cheapest part.

**Playwright** is Microsoft's open-source framework that drives Chromium, Firefox and WebKit through one API.
Tests are written in TypeScript (also Python, Java or .NET), `getByTestId` finds elements by `data-testid`, and every action and `expect` waits for the element by itself.
The network is replaced right in the test: `page.route` answers the browser's request with the same fixture the mobile tests use, so no separate mock server is needed.

```ts
// tests/catalog/filter-apply.spec.ts, Playwright + TypeScript
import { test, expect } from '@playwright/test';
import path from 'node:path';

const fixtures = path.resolve(__dirname, '../../mocks/__files');

test('applies category and price filter', { tag: '@smoke' }, async ({ page }) => {
  // The same fixture as on iOS and Android
  await page.route('**/api/v1/products*', (route) =>
    route.fulfill({ path: path.join(fixtures, 'products_toys_100_500.json') }),
  );

  await page.goto('/catalog');
  await page.getByTestId('catalog_filter_button').click();
  await page.getByTestId('filter_category').selectOption({ label: 'Toys' });
  await page.getByTestId('filter_price_from').fill('100');
  await page.getByTestId('filter_price_to').fill('500');
  await page.getByTestId('filter_ok_button').click();

  await expect(page.getByText('Wooden building set')).toBeVisible();
  await expect(page.getByText('1000-piece puzzle')).toHaveCount(0);
});
```

`page.route` sees only the requests the browser makes.
If the site renders pages on the server (SSR), the server's own requests to the API go past it, and then the web build is pointed at the same WireMock as the mobile builds.
Installation, `playwright.config.ts`, the error scenario and the run commands are in [recipes.md](recipes.md#playwright-web).

| Pros | Cons |
|---|---|
| One test for three engines: Chromium, Firefox and WebKit (close to Safari) | Only the web: native screens of the apps are not covered |
| Built-in waits, retries, parallel runs and sharding out of the box | WebKit in Playwright is not a real Safari on iOS, so a few checks on a real iPhone are still needed |
| Network mocking in the test itself, without a separate server | `page.route` does not see server-side requests in SSR |
| Trace Viewer, screenshots and video of a failed test; `codegen` writes steps from clicks | A full language means a higher entry threshold than YAML |
| Free (Apache 2.0); runs on cheap Linux runners and in Docker | Mobile emulation is only a viewport and a user agent, not a device |

**When it fits:** the product also has a website, and its main scenarios should be checked by the same fixtures and identifiers as the mobile apps.

**A complete example:** [RouteReady for the web](https://github.com/dsprogramming/typescript-server-driven-onboarding-playwright) ports an iOS app to the browser against the same documented specification.
The configuration fixtures are the iOS files, served through `page.route`; the iOS accessibility identifiers become `data-testid` with the same names; and every documented behavior is traced to the Playwright test that proves it in Chromium, Firefox, WebKit and a phone viewport.

---

## 4. Mocking the network

The network in UI tests is replaced in two ways.
**Outside the app:** a separate mock server, and the test build goes to `localhost` instead of the real API (WireMock, Prism, Mockoon).
**Inside:** the app itself or the test runner intercepts the requests, and there is no separate server.

### 4.1. WireMock

An HTTP server that returns responses described in advance by "request → response" rules.
It is one `.jar` that needs Java 17; there is also a Docker image.

```bash
java -jar wiremock-standalone.jar --port 8080 --root-dir mocks
```

```json
// mocks/mappings/catalog_filtered.json
{
  "request": {
    "method": "GET",
    "urlPath": "/api/v1/products",
    "queryParameters": {
      "category":   { "equalTo": "toys" },
      "price_from": { "equalTo": "100" },
      "price_to":   { "equalTo": "500" }
    }
  },
  "response": {
    "status": 200,
    "headers": { "Content-Type": "application/json" },
    "bodyFileName": "products_toys_100_500.json"
  }
}
```

The iOS simulator sees the Mac's `localhost` directly, while the Android emulator needs `adb reverse tcp:8080 tcp:8080` or the address `10.0.2.2:8080`.
The error scenario rule, the admin API and running in Docker are in [recipes.md](recipes.md#wiremock).

**Strengths:** works with any tool, one set of rules for both platforms, powerful matching (query, headers, body), delays, stateful scenarios and recording responses from the real API.
**Weaknesses:** a separate process, rules are written by hand, and real devices in the cloud do not see `localhost`, so a tunnel or a deployed instance is needed.

### 4.2. Prism

If the backend has an OpenAPI specification, Prism brings up a mock server straight from it: `npx @stoplight/prism-cli mock openapi.yaml --port 8080`.
The responses come from the `examples` in the specification, and the needed example or code is chosen with the header `Prefer: example=toys_100_500` or `Prefer: code=500`.

**Strengths:** the mocks always match the contract, there is almost no manual work, the app's requests are checked against the specification.
**Weaknesses:** it needs a good specification with examples; a filter by query parameters returns an example, not filtered data; there are no stateful scenarios.

### 4.3. Mockoon

A desktop app in which mocks are described with the mouse, plus a CLI for running in scripts and CI: `npx @mockoon/cli start --data ./mocks/mockoon-env.json --port 8080`.

**Strengths:** the lowest entry threshold; rules, delays and response templates in a GUI.
**Weaknesses:** the whole configuration is one big JSON that is hard to read in a PR, and for complex scenarios it is weaker than WireMock.

### 4.4. Stubs inside the app

In the test configuration, the app's network layer intercepts requests itself and returns fixtures from the bundle: on iOS through `URLProtocol`, on Android through an OkHttp `Interceptor`.
So that the matching logic does not drift apart between the platforms, the rules are kept in a shared `routes.json`.
The code for both platforms is in [recipes.md](recipes.md#stubs-inside-the-app).

**Strengths:** no external processes, works on real devices and in any farm without tunnels, parallel runs are isolated automatically.
**Weaknesses:** test code lives in the app (even if only in the E2E configuration), request matching is implemented twice, and the real network stack (TLS, timeouts, proxies) is not tested.

### 4.5. A mock server inside the test runner

The test itself brings up an HTTP server in its own process and sets up the responses it needs: on iOS, for example, FlyingFox, on Android OkHttp MockWebServer.
The runner and the app work on the same device, so `localhost` is reachable even on real devices.
Examples are in [recipes.md](recipes.md#a-mock-server-inside-the-test-runner).

**Strengths:** full control over the responses in every test, you can check which requests the app sent, works in farms.
**Weaknesses:** **native tests only**, because Maestro and Appium run in a separate process; the mock logic is written twice.

### 4.6. A shared remote server or staging

One server on the network that every developer and CI goes to.
It needs no local infrastructure and works with cloud devices without tunnels, and staging also tests the real integration.
On the other hand, parallel runs and different branches get in each other's way, the tests depend on the network, and a specific edge case for one test is hard to get.
So staging is usually kept for a small E2E suite, not for all UI tests.

### 4.7. Running in parallel

If several devices go to one mock server, one test's error scenario can break another.
There are three ways to avoid this: stateless mocks, where the scenario is switched by a header; a separate server instance for each device on its own port; a sequential run with a `reset` before every test.
Stubs in the app and a server in the test runner do not have this problem.

### 4.8. Comparison

| Criterion | WireMock | Prism | Mockoon | Stubs in the app | Server in the runner | Staging |
|---|---|---|---|---|---|---|
| Native tests | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Maestro, Appium | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| One set of fixtures for two platforms | Yes | Yes (from the specification) | Yes | Yes, logic twice | No, logic twice | Yes |
| Test code in the app | No | No | No | Yes | No | No |
| Real devices in the cloud | Tunnel | Tunnel | Tunnel | Yes | Yes | Yes |
| Scenarios for a single test | Yes | Limited | Yes | Yes | Yes | Hard |
| Isolation of parallel runs | Needs discipline | Stateless | Needs discipline | Automatic | Automatic | Poor |
| Matching the API contract | By hand | Automatic | By hand | By hand | By hand | The real API |

---

## 5. Fixtures: recording, cleaning, storing

A fixture is a saved server response that the mock returns instead of the real API.
It is not written by hand from scratch but recorded from staging, cleaned of tokens and personal data, checked for secrets, and only then committed.

```
recording from staging → cleaning → secret check → PR to the fixture repository
```

### 5.1. Recording

| Tool | How it works | When it fits |
|---|---|---|
| **WireMock in recording mode** | Becomes a proxy between the app and staging and saves every request–response pair straight in the WireMock format | Mocks on WireMock; the shortest path |
| **mitmproxy** | A proxy on the Mac that the simulator or emulator goes through; a Python script saves the responses of the needed endpoints as JSON | Any way of mocking; recording can be automated |
| **Proxyman / Charles** | A GUI proxy; the session is exported as HAR, and a script turns it into fixtures | Grabbing a few responses by hand, once |
| **Prism** | Records nothing: the responses come from the examples in OpenAPI | There is a good specification with examples |

When recording through WireMock, it is worth saying right away which headers to keep, so `Authorization` and `Cookie` do not get into the files at all.
The recording commands and the mitmproxy script with the certificate setup are in [recipes.md](recipes.md#recording-fixtures).

### 5.2. Cleaning

| What to remove | Where it appears | What to replace it with |
|---|---|---|
| Access and refresh tokens, cookies | The `Authorization` and `Set-Cookie` headers, sign-in responses | `test-access-token`, `test-refresh-token` |
| Phones, emails, names | Profile, orders | `380000000000`, `user@example.com`, "Test User" |
| Addresses, coordinates, payment data | Delivery, payment | Invented values |
| Internal hosts | Links to images and files | `http://localhost:8080/...` |
| Changing dates and IDs | `created_at`, `order_id` | Stable values, so the tests do not depend on time |

The cleaning is done by one script that replaces values by key name and finds a JWT in any string; it is run after every recording ([sanitize.py](recipes.md#cleaning-fixtures)).

### 5.3. Checking before a commit

A Git hook in the fixture repository runs the cleaning script once more and stops the commit if the script changed anything.
The hook's second step is [gitleaks](https://github.com/gitleaks/gitleaks), which looks for tokens, keys and JWTs; the same check also runs in CI.
Fixtures go through a PR, and the reviewer looks at the JSON diff as carefully as at code.
If a real token did get into a commit, removing it from the history is not enough: the test session has to be ended and the test account's password changed.

**Rules that save time:**

- record only from test accounts on staging, never from production or personal accounts;
- keep the minimum in a fixture: the 2–5 list items the test needs;
- name the file by its content: `products_toys_100_500.json`, `products_empty.json`, `products_500.json`;
- write down from which environment and when the fixture was taken;
- when the backend changes a response, re-record the fixture with the same script instead of editing it by hand.

### 5.4. Storing

So that iOS and Android are tested on the same data, the fixtures (and for Maestro or Appium the tests themselves too) live in a separate repository, for example `mobile-e2e`.

| Way | How | Pros | Cons |
|---|---|---|---|
| **Git submodule** | `git submodule add …/mobile-e2e.git e2e` | An explicit version, the same in both apps | A forgotten `update` and "detached HEAD" |
| **Git subtree** | `git subtree add --prefix e2e … --squash` | Ordinary files, nothing to do after cloning | Sending changes back is harder; the history gets mixed |
| **Versioned packages** | An SPM package and a Gradle artefact with a version | The familiar dependency mechanism | Two registries; unnecessary for a mock server, because the server needs the fixtures, not the app |
| **A clone pinned by a lock file** | `e2e.lock` with the commit SHA, a script clones and checks it out | Transparent, a version change in a PR is a one-line change | A script of your own |
| **A copy in each repository** | Just files | The simplest | The fixtures will inevitably drift apart |

```
mobile-e2e/
├── flows/            ← shared tests (Maestro or Appium)
├── mocks/
│   ├── mappings/     ← WireMock rules or routes.json for stubs
│   └── __files/      ← JSON fixtures
├── tools/            ← wiremock-standalone.jar and the like
├── scripts/          ← setup.sh, run-e2e.sh, record.py, sanitize.py
└── README.md
```

---

## 6. Running before a push

The first stage needs no infrastructure at all: a Git hook runs the tests on the developer's Mac, and if they are red, the push does not happen.

```
build → unit tests → UI tests on mocks (1–2 simulators or emulators) → push
```

| What to run | How long it takes | Risk |
|---|---|---|
| Unit only | Seconds to a minute | UI regressions are caught only by CI |
| Unit + smoke UI (5–10 scenarios) | A few minutes | Usually the best balance |
| Unit + the full UI suite | Tens of minutes | People start pushing with `--no-verify` |

| What runs the hook | Pros | Cons |
|---|---|---|
| **Lefthook** | The config is in the repository, the same for everyone, parallel commands | A third-party tool (`brew install lefthook`) |
| `core.hooksPath` | No dependencies | Everyone has to run a command once; the logic is in bash |
| pre-commit framework | A large ecosystem of ready hooks | Needs Python |
| No hook, just a command | Does not get in the way | Relies on discipline, so the mandatory check is in CI |

All the work is done by one script, `run-e2e.sh ios|android [--smoke]`: it builds the E2E build, installs it on the simulators or emulators, brings up WireMock, runs the tests and stops the server.
The same script works unchanged in CI.
The hook configs and the full script are in [recipes.md](recipes.md#git-hooks).

---

## 7. CI

| Service | iOS | Android | Specifics |
|---|---|---|---|
| **GitHub Actions** | macOS runners | Linux runners with an emulator | A free minutes limit; macOS minutes are 10 times more expensive |
| Bitrise | Yes | Yes | Mobile specialisation, ready steps |
| Codemagic | Yes | Yes | Mobile specialisation |
| Xcode Cloud | Yes | No | Integration with App Store Connect |
| Your own Mac mini | Yes | Yes | The cheapest at large volume, but needs maintenance |

The most common setup is smoke on every PR and the full suite nightly.
Android tests are cheaper on a Linux runner with KVM enabled, and iOS on a macOS runner, in Xcode Cloud within the free hours, or on your own Mac mini.
A working GitHub Actions workflow is in [recipes.md](recipes.md#github-actions).
What to do when a run is red is described in [CI runs](../process/ci-runs.md).

---

## 8. Real devices and cloud farms

Simulators and emulators cover most scenarios, and real devices are usually added later: for a nightly run on 2–4 popular models.

| Farm | Native | Maestro | Appium | Notes |
|---|---|---|---|---|
| BrowserStack App Automate | Yes | Yes | Yes | The BrowserStack Local tunnel to a local mock server |
| Sauce Labs | Yes | To be checked | Yes | The Sauce Connect tunnel |
| AWS Device Farm | Yes | Android only | Yes | Paid by device minutes |
| Firebase Test Lab | Yes (XCTest, Espresso) | No | No | A free daily quota |
| Maestro Cloud | — | Yes | — | Maestro only |

Stubs in the app and a server in the test runner work in farms without extra setup.
An external mock server needs a tunnel or an instance deployed for each run.
Real iOS devices need signed builds.

---

## 9. Cost

> Prices in USD excluding taxes, from the official pages as of the end of 2026; check them before choosing, because plans change.

| Stage | What it gives | Cost |
|---|---|---|
| Locally before a push | Tests without infrastructure | $0: every tool is free |
| CI | An automatic check of every PR, a history of results | $0 within the free limits, otherwise ≈ $20–250 per month |
| Real devices | Checking on real hardware | ≈ $200–500+ per month or paying by the hour |

**CI.**

| Service | Free | Paid |
|---|---|---|
| GitHub Actions | Public repositories; for private ones a monthly limit, with macOS minutes counted 10 times faster | macOS ≈ $0.062/min, Linux ≈ $0.006/min |
| GitHub Actions + your own Mac | The minutes are free | A one-off Mac mini and its maintenance |
| Xcode Cloud | 25 hours a month with the Apple Developer Program membership | 100 h — $49.99, 250 h — $99.99, 1000 h — $399.99 per month |
| Codemagic | 500 macOS minutes a month, for a personal account only | macOS ≈ $0.095/min, Linux ≈ $0.045/min; there is an annual plan without a minutes limit |
| Bitrise | Check the current plan | A subscription with minute packages |

For reference: a 15-minute run, 10 times a day, 22 working days is 3,300 minutes per platform per month.
On GitHub Actions that is ≈ $205 for iOS and ≈ $20 for Android, and about 100 such runs fit into Xcode Cloud's free 25 hours.
Three techniques make CI cheaper: smoke on PRs and the full suite nightly, Android on Linux runners, and your own Mac mini or Xcode Cloud for iOS.

**Real devices.**

| Farm | Free | Paid |
|---|---|---|
| Firebase Test Lab | Daily, 5 runs on physical and 10 on virtual devices | $5 per hour of a physical device, $1 of a virtual one |
| BrowserStack App Automate | A trial period | From ≈ $199 per month for one parallel thread (annual billing) |
| Maestro Cloud | The CLI and Studio are free on your own devices | $250 per device per month |
| Sauce Labs, AWS Device Farm | Trial periods | Per-minute billing or a subscription |

---

## 10. Accessibility audit

Accessibility is checked automatically in the same UI tests, and a manual pass covers what the automation cannot see.
The reference for government services is WCAG 2.1 level AA.

- **iOS:** in XCUITest (iOS 17 and newer) call `try app.performAccessibilityAudit()` on every screen of a scenario.
  A known false positive is ignored in the issue handler with a comment that explains why; an entire audit type is not disabled.
- **Android:** in Espresso enable `AccessibilityChecks.enable()`.
  Compose UI Test has its own `enableAccessibilityChecks()`, and an app that mixes Compose and Views enables both.
- **Web:** in Playwright run `@axe-core/playwright` with the tags `wcag2a`, `wcag2aa`, `wcag21a`, `wcag21aa`.

Ready fragments for all three platforms are in [recipes.md](recipes.md#accessibility-audit).

**What automation does not see.**
Truncated text, the reading order of VoiceOver or TalkBack, and whether a label describes the meaning of a control remain a manual check on a real screen, with the screen reader on and at large text sizes.

---

## 11. Typical stacks

| Stack | Tools | Scenarios per feature | Who writes them | Strong | Weak |
|---|---|---|---|---|---|
| **Native** | XCUITest and Compose UI Test, a server in the runner or stubs, submodule | 2 | Developers | Speed, control, every farm | Everything twice, coverage drifts apart |
| ⭐ **Maestro** | Maestro, WireMock, submodule, Lefthook, GitHub Actions | 1 | Everyone | One scenario, a low threshold, a minimum of code | Black box; cloud devices need a tunnel |
| **Appium** | Appium + WebdriverIO, WireMock or Prism | 1 | QA Automation | Flexibility, the widest farm support | Slower, more infrastructure |
| **Hybrid** | Native for features + Maestro or Appium for regression, stubs in the app | 1–2 | Everyone | Each tool where it is strong | More rules and maintenance |
| **Contract** | Maestro or Appium + Prism from OpenAPI | 1 | Everyone | The mocks match the API automatically | Needs a good specification; less flexible scenarios |

---

## 12. Conclusion: what to choose in 2026

> ⭐ **For two native apps, the optimal stack as of the end of 2026 is Maestro + WireMock + a shared fixture repository + Lefthook + GitHub Actions.**

**Why exactly this:**

- **One scenario per feature for iOS and Android**, so the coverage does not drift apart, and QA tests both apps with one flow.
- **A low entry threshold:** developers, QA and PMs read and write YAML, and Maestro Studio suggests steps when you click on the screen.
- **Stability without effort:** Maestro waits for elements and retries actions by itself, so there are fewer flaky tests than in Appium.
- **A minimum of infrastructure:** Java, the Maestro CLI and one WireMock `.jar`, without Node, an Appium server and WebDriverAgent.
- **One set of mocks for both platforms** without test code in the app, and fixtures are recorded from staging with the same WireMock.
- **The local stage is free,** and CI is added with the same script.

**What to keep in mind:**

- Maestro does not see the app's internal state, and complex logic is written as JavaScript snippets.
- The official Maestro CLI is optimised for simulators; real iPhones are supported by third-party solutions and farms (BrowserStack, TestingBot, `maestro-runner`), so check this before the real device stage.
- Native tests stay for what Maestro cannot do: system dialogs, complex gestures, checking internal state.
  These are targeted tests, not a second full suite ([hybrid](#34-hybrid)).

**When something else is better:**

| Situation | What to choose |
|---|---|
| Only developers write tests, and two suites do not scare anyone | The native stack |
| There is QA Automation, a lot of WebView, and the widest farm support is needed | Appium |
| The backend has a good OpenAPI specification with examples | The contract stack with Prism |

**Where to start.**
Whatever the tool, first put the same identifiers on the key screens, add an E2E configuration on both platforms, create a fixture repository and make a list of 5–10 scenarios for the smoke suite.
If the choice between two tools is not obvious, the most reliable way is to implement the same 3–5 scenarios in each and compare the time to write them, the execution time, the number of flaky failures per 10 runs and the complexity of the setup.
