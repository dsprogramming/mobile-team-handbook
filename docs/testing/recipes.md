# Ready configurations and scripts

**English** · [Українська](recipes.uk.md)

[← Back to the article](README.md)

Here are the full examples the article refers to: they can be copied into a project and renamed to fit.
Every example is written for an invented "Demo Shop" app (`com.example.demoshop`), and the shared repository of tests and fixtures is called `mobile-e2e`.

## Contents

- [Maestro](#maestro)
- [Appium](#appium)
- [Playwright (web)](#playwright-web)
- [WireMock](#wiremock)
- [Stubs inside the app](#stubs-inside-the-app)
- [A mock server inside the test runner](#a-mock-server-inside-the-test-runner)
- [Recording fixtures](#recording-fixtures)
- [Cleaning fixtures](#cleaning-fixtures)
- [Checking fixtures before a commit](#checking-fixtures-before-a-commit)
- [Storing fixtures](#storing-fixtures)
- [Git hooks](#git-hooks)
- [Run script](#run-script)
- [Hybrid: native tests + Maestro with one report](#hybrid-native-tests--maestro-with-one-report)
- [GitHub Actions](#github-actions)
- [Accessibility audit](#accessibility-audit)

---

## Maestro

**Installing on a Mac:**

```bash
brew install openjdk@17
curl -Ls "https://get.maestro.mobile.dev" | bash
```

**An error and retry scenario.**
In the test configuration, the app reads the `mockScenario` argument and passes it to the mock server in the `X-Mock-Scenario` header.

```yaml
# flows/catalog/filter_error_retry.yaml
appId: com.example.demoshop
tags: [catalog]
---
- launchApp:
    clearState: true
    arguments:
      mockScenario: "catalog_error"
- tapOn: { id: "catalog_filter_button" }
- tapOn: { id: "filter_ok_button" }
- assertVisible: "Something went wrong"
- tapOn: { id: "retry_button" }
- assertVisible: { id: "catalog_list" }
```

**A shared sign-in subflow**, included through `runFlow`:

```yaml
# flows/subflows/login.yaml
appId: com.example.demoshop
---
- tapOn: { id: "login_phone" }
- inputText: ${PHONE || "380000000000"}
- tapOn: { id: "login_submit" }
- assertVisible: { id: "home_screen" }
```

**Platform differences** go into separate subflows with a condition:

```yaml
- runFlow:
    when:
      platform: iOS
    file: ../subflows/ios_allow_notifications.yaml
```

**Useful commands:**

```bash
maestro test flows/                          # all flows
maestro test flows/ --include-tags smoke     # smoke only
maestro test flows/ --shard-split 2          # in parallel on two devices
maestro test flows/ --format junit --output report.xml
maestro studio                               # interactive element search
```

---

## Appium

**Installing on a Mac:**

```bash
npm install -g appium
appium driver install xcuitest
appium driver install uiautomator2
appium driver doctor xcuitest
```

**A `wdio.conf.ts` fragment for both platforms:**

```ts
capabilities: [
  {
    platformName: 'iOS',
    'appium:automationName': 'XCUITest',
    'appium:deviceName': 'iPhone 16',
    'appium:app': './build/DemoShop.app',
    'appium:processArguments': { args: ['-baseURL', 'http://localhost:8080'] },
  },
  {
    platformName: 'Android',
    'appium:automationName': 'UiAutomator2',
    'appium:app': './app-e2e.apk',
  },
],
```

The tests are run with `npx wdio`, and Appium Inspector is handy for finding locators.

---

## Playwright (web)

**Installing:**

```bash
npm init playwright@latest        # @playwright/test, the config and an example test
npx playwright install --with-deps chromium webkit
```

**`playwright.config.ts`:**

```ts
import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  retries: process.env.CI ? 2 : 0,
  reporter: [['list'], ['junit', { outputFile: 'out/web-playwright.xml' }]],
  use: {
    baseURL: 'http://localhost:3000',
    testIdAttribute: 'data-testid',   // the default, written out for clarity
    trace: 'on-first-retry',
  },
  // Starts the web build of the E2E configuration before the tests
  webServer: { command: 'npm run start:e2e', url: 'http://localhost:3000', reuseExistingServer: !process.env.CI },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'mobile-safari', use: { ...devices['iPhone 15'] } },
  ],
});
```

The JUnit report goes to the same `out/` folder as XCUITest and Maestro, so the web joins the [one report](#hybrid-native-tests--maestro-with-one-report).

**The error scenario.**
The mock is replaced right in the test, without the `X-Mock-Scenario` header.

```ts
test('shows retry when the catalogue fails to load', async ({ page }) => {
  let calls = 0;
  await page.route('**/api/v1/products*', (route) =>
    ++calls === 1
      ? route.fulfill({ status: 500 })
      : route.fulfill({ path: 'mocks/__files/products_toys_100_500.json' }),
  );

  await page.goto('/catalog');
  await page.getByTestId('retry_button').click();
  await expect(page.getByTestId('catalog_list')).toBeVisible();
});
```

**Running:**

```bash
npx playwright test                       # all tests in every project
npx playwright test --grep @smoke         # smoke only
npx playwright test --project=chromium    # one browser
npx playwright test --ui                  # interactive mode with steps and the DOM
npx playwright codegen localhost:3000     # writes steps from clicks
npx playwright show-trace trace.zip       # the trace of a failed test
```

---

## WireMock

**Running it:**

```bash
# One .jar, needs Java 17
java -jar tools/wiremock-standalone.jar --port 8080 --root-dir mocks

# Or in Docker
docker run --rm -p 8080:8080 -v "$PWD/mocks:/home/wiremock" wiremock/wiremock
```

**A rule for the error scenario.**
A higher priority (a smaller number) wins over the ordinary rule for the same endpoint.

```json
// mocks/mappings/catalog_error.json
{
  "priority": 1,
  "request": {
    "method": "GET",
    "urlPath": "/api/v1/products",
    "headers": { "X-Mock-Scenario": { "equalTo": "catalog_error" } }
  },
  "response": { "status": 500 }
}
```

**Setting it up from a test through the admin API:**

```bash
curl -X POST localhost:8080/__admin/mappings -d @mocks/dynamic/cart_has_items.json
curl -X POST localhost:8080/__admin/reset      # back to the initial state
curl -s localhost:8080/__admin/health          # check that the server is up
```

**Access from the Android emulator:**

```bash
adb reverse tcp:8080 tcp:8080    # then http://localhost:8080 works in the app
# or the host address from the emulator: http://10.0.2.2:8080
```

---

## Stubs inside the app

Both platforms read the same manifest of rules, so request matching does not drift apart:

```json
// fixtures/routes.json
[
  { "method": "GET", "path": "/api/v1/products", "query": { "category": "toys" },
    "file": "products_toys_100_500.json", "status": 200 },
  { "method": "GET", "path": "/api/v1/products", "scenario": "catalog_error",
    "file": "empty.json", "status": 500 }
]
```

**iOS, `URLProtocol`:**

```swift
/// Serves fixtures from the bundle instead of the network; plugged in only in the E2E configuration.
final class FixtureURLProtocol: URLProtocol {

    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }

    override func startLoading() {
        // FixtureRouter reads routes.json and returns the file and the status for the request.
        guard
            let url = request.url,
            let fixture = FixtureRouter.match(request),
            let fileURL = Bundle.main.url(forResource: fixture.file, withExtension: nil),
            let data = try? Data(contentsOf: fileURL),
            let response = HTTPURLResponse(
                url: url,
                statusCode: fixture.status,
                httpVersion: nil,
                headerFields: ["Content-Type": "application/json"]
            )
        else {
            client?.urlProtocol(self, didFailWithError: URLError(.fileDoesNotExist))
            return
        }
        client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
        client?.urlProtocol(self, didLoad: data)
        client?.urlProtocolDidFinishLoading(self)
    }

    override func stopLoading() {}
}

#if E2E
configuration.protocolClasses = [FixtureURLProtocol.self] + (configuration.protocolClasses ?? [])
#endif
```

**Android, OkHttp `Interceptor`:**

```kotlin
/** Serves fixtures from assets instead of the network; added to OkHttpClient only in the e2e variant. */
class FixtureInterceptor(private val assets: AssetManager) : Interceptor {
    override fun intercept(chain: Interceptor.Chain): Response {
        val request = chain.request()
        val fixture = FixtureRouter.match(request)          // reads the same routes.json
        val body = assets.open("fixtures/${fixture.file}").bufferedReader().readText()
        return Response.Builder()
            .request(request)
            .protocol(Protocol.HTTP_1_1)
            .code(fixture.status)
            .message("Mock")
            .body(body.toResponseBody("application/json".toMediaType()))
            .build()
    }
}
```

---

## A mock server inside the test runner

It works only with native tests, because the server lives in the test process.

**iOS, XCUITest + FlyingFox:**

```swift
let server = HTTPServer(port: 8080)

await server.appendRoute("GET /api/v1/products") { _ in
    HTTPResponse(statusCode: .ok, body: try Fixtures.data("products_toys_100_500.json"))
}
Task { try await server.run() }
try await server.waitUntilListening()

app.launchArguments += ["-baseURL", "http://localhost:8080"]
app.launch()
```

**Android, instrumented test + OkHttp MockWebServer:**

```kotlin
val server = MockWebServer().apply {
    dispatcher = object : Dispatcher() {
        override fun dispatch(request: RecordedRequest): MockResponse =
            when (request.requestUrl?.encodedPath) {
                "/api/v1/products" -> MockResponse().setBody(readFixture("products_toys_100_500.json"))
                else -> MockResponse().setResponseCode(404)
            }
    }
    start(8080)
}
```

---

## Recording fixtures

**WireMock in recording mode.**
In the E2E configuration the app goes to `http://localhost:8080`, and WireMock forwards the requests to staging and remembers the responses.

```bash
java -jar wiremock-standalone.jar --port 8080 \
  --proxy-all https://staging.example.com \
  --record-mappings --root-dir mocks
```

After that you go through the scenario in the app, and files appear in `mocks/`.
Newer versions also record through the admin API (`/__admin/recordings/start` and `/stop`) and the `wiremock record` command in the WireMock CLI; check the current flags against the documentation.
The recording settings say which headers to keep (`captureHeaders`), so `Authorization` and `Cookie` do not get into the files.

**mitmproxy.**

```python
# scripts/record.py — run with: mitmdump -s scripts/record.py
import json
import pathlib
from mitmproxy import http

KEEP = ("/api/v1/products",)
OUT = pathlib.Path("mocks/__files/recorded")


def response(flow: http.HTTPFlow) -> None:
    path = flow.request.path.split("?")[0]
    if not path.startswith(KEEP):
        return
    if "json" not in flow.response.headers.get("content-type", ""):
        return
    OUT.mkdir(parents=True, exist_ok=True)
    name = path.strip("/").replace("/", "_") + f"_{flow.response.status_code}.json"
    body = json.dumps(flow.response.json(), ensure_ascii=False, indent=2)
    (OUT / name).write_text(body + "\n")
```

For the proxy to see HTTPS, the simulator or emulator has to trust the mitmproxy certificate:

- the iOS Simulator uses the Mac's system proxy, and the certificate is added with `xcrun simctl keychain booted add-root-cert ~/.mitmproxy/mitmproxy-ca-cert.pem`;
- the Android emulator is started with `-http-proxy http://127.0.0.1:8080`, and the E2E build trusts user certificates through `network_security_config`.

---

## Cleaning fixtures

The script replaces values by key name and finds a JWT in any string.
It can be rerun after every recording, and the list of keys is extended to fit your API.

```python
# scripts/sanitize.py — run with: python3 scripts/sanitize.py mocks/__files
import json
import pathlib
import re
import sys

REPLACE_KEYS = {
    "access_token": "test-access-token",
    "refresh_token": "test-refresh-token",
    "phone": "380000000000",
    "email": "user@example.com",
    "first_name": "Test",
    "last_name": "User",
}
JWT = re.compile(r"eyJ[\w-]+\.[\w-]+\.[\w-]+")


def clean(value, key=None):
    if isinstance(value, dict):
        return {k: clean(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [clean(v) for v in value]
    if key in REPLACE_KEYS:
        return REPLACE_KEYS[key]
    if isinstance(value, str):
        return JWT.sub("test-jwt", value)
    return value


for path in pathlib.Path(sys.argv[1]).rglob("*.json"):
    data = json.loads(path.read_text())
    path.write_text(json.dumps(clean(data), ensure_ascii=False, indent=2) + "\n")
```

---

## Checking fixtures before a commit

```yaml
# lefthook.yml in mobile-e2e
pre-commit:
  commands:
    sanitized:
      run: python3 scripts/sanitize.py mocks/__files && git diff --exit-code mocks/__files
    secrets:
      run: gitleaks git --pre-commit --staged --redact
```

If `sanitize.py` changed anything, the commit stops, because the files were not cleaned.
[gitleaks](https://github.com/gitleaks/gitleaks) looks for tokens, keys and JWTs; the same check is added to the repository's CI too.

---

## Storing fixtures

**Git submodule:**

```bash
git submodule add git@github.com:<org>/mobile-e2e.git e2e
git submodule update --remote e2e     # pull the new version
```

**Git subtree:**

```bash
git subtree add  --prefix e2e git@github.com:<org>/mobile-e2e.git main --squash
git subtree pull --prefix e2e git@github.com:<org>/mobile-e2e.git main --squash
```

**A clone pinned by a lock file** (`e2e.lock` holds the commit SHA):

```bash
E2E_SHA=$(cat e2e.lock)
git clone git@github.com:<org>/mobile-e2e.git .e2e 2>/dev/null || git -C .e2e fetch
git -C .e2e checkout "$E2E_SHA"
```

---

## Git hooks

**Lefthook:**

```bash
brew install lefthook
lefthook install
```

```yaml
# lefthook.yml
pre-push:
  commands:
    tests:
      run: ./e2e/scripts/run-e2e.sh ios --smoke
```

**`core.hooksPath`**, without third-party tools:

```bash
mkdir .githooks
cp e2e/scripts/pre-push.sh .githooks/pre-push && chmod +x .githooks/pre-push
git config core.hooksPath .githooks       # everyone runs this once
```

**pre-commit framework:**

```yaml
# .pre-commit-config.yaml
repos:
  - repo: local
    hooks:
      - id: e2e-smoke
        name: E2E smoke
        entry: ./e2e/scripts/run-e2e.sh ios --smoke
        language: system
        stages: [pre-push]
        pass_filenames: false
```

---

## Run script

One script for pre-push and CI; the Maestro + WireMock variant is shown.
For native tests, step 4 is replaced with `xcodebuild test` or `./gradlew connectedE2eAndroidTest`, for Appium with `npx wdio`.
For the iOS part, fastlane `scan` can also be used as a wrapper around `xcodebuild`.

```bash
#!/usr/bin/env bash
# e2e/scripts/run-e2e.sh ios|android [--smoke]
set -euo pipefail

PLATFORM="$1"
E2E_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TAGS=""; [[ "${2:-}" == "--smoke" ]] && TAGS="--include-tags smoke"

# 1–2. Unit tests, the E2E build and installation
if [[ "$PLATFORM" == "ios" ]]; then
  xcodebuild test -scheme DemoShop -testPlan Unit \
    -destination 'platform=iOS Simulator,name=iPhone 16' -quiet
  xcodebuild build -scheme DemoShop -configuration E2E \
    -destination 'platform=iOS Simulator,name=iPhone 16' \
    -derivedDataPath build -quiet
  for SIM in "iPhone 16" "iPhone SE (3rd generation)"; do
    xcrun simctl boot "$SIM" 2>/dev/null || true
    xcrun simctl install "$SIM" build/Build/Products/E2E-iphonesimulator/DemoShop.app
  done
else
  ./gradlew testDebugUnitTest assembleE2e
  for SERIAL in $(adb devices | awk 'NR>1 && $2=="device" {print $1}'); do
    adb -s "$SERIAL" reverse tcp:8080 tcp:8080
    adb -s "$SERIAL" install -r app/build/outputs/apk/e2e/app-e2e.apk
  done
fi

# 3. Mocks
java -jar "$E2E_DIR/tools/wiremock-standalone.jar" \
  --port 8080 --root-dir "$E2E_DIR/mocks" > wiremock.log 2>&1 &
WIREMOCK_PID=$!
trap 'kill $WIREMOCK_PID' EXIT
until curl -s localhost:8080/__admin/health > /dev/null; do sleep 0.5; done

# 4. Tests, in parallel on two devices
maestro test "$E2E_DIR/flows" $TAGS --shard-split 2 \
  --format junit --output e2e-report.xml
```

---

## Hybrid: native tests + Maestro with one report

There is one build: `xcodebuild build-for-testing` builds the app and the test bundle, XCUITest takes both, and Maestro installs the same `.app`.
Android is the same: one `assembleE2e` for both the instrumented tests and Maestro.

**How the `--smoke` option translates for each runner:**

| Runner | How tests are selected | `--smoke` becomes |
|---|---|---|
| XCUITest | Xcode test plan (`Smoke.xctestplan`, `Full.xctestplan`) | `-testPlan Smoke` |
| Compose UI Test / Espresso | A `@Smoke` annotation on tests | `-Pandroid.testInstrumentationRunnerArguments.annotation=…Smoke` |
| Maestro | Tags in the flows (`tags: [smoke]`) | `--include-tags smoke` |

**A script fragment for iOS:**

```bash
OUT=out; mkdir -p "$OUT"
PLAN=$([ "$SMOKE" = 1 ] && echo Smoke || echo Full)
TAGS=$([ "$SMOKE" = 1 ] && echo "--include-tags smoke" || echo "")
DEST="platform=iOS Simulator,name=iPhone 16"
status=0

xcodebuild build-for-testing -scheme DemoShop -testPlan "$PLAN" \
  -destination "$DEST" -derivedDataPath build

# Native tests; xcbeautify turns the xcodebuild output into JUnit XML.
xcodebuild test-without-building -scheme DemoShop -testPlan "$PLAN" \
  -destination "$DEST" -derivedDataPath build \
  | xcbeautify --report junit --report-path "$OUT" --junit-report-filename ios-xcuitest.xml \
  || status=1

# Maestro on the same build.
xcrun simctl install booted build/Build/Products/E2E-iphonesimulator/DemoShop.app
maestro test flows $TAGS --format junit --output "$OUT/ios-maestro.xml" || status=1

exit $status
```

If the first suite failed, the script still runs the second one and returns an error at the end, so the report shows every failure at once.
To run the suites in parallel on two simulators, each needs its own WireMock on its own port, otherwise one suite's error scenario breaks the other suite's test.

**Where JUnit XML comes from:**

| Runner | How to get it | File |
|---|---|---|
| XCUITest | `xcbeautify --report junit` or `trainer` from fastlane (from `.xcresult`) | `ios-xcuitest.xml` |
| Maestro | `--format junit --output …` | `ios-maestro.xml`, `android-maestro.xml` |
| Compose UI Test / Espresso | Gradle puts the XML into `build/outputs/androidTest-results/` | copied to `android-native.xml` |

**One report in the PR**, for example through `mikepenz/action-junit-report` or `dorny/test-reporter`:

```yaml
- name: E2E report
  if: always()
  uses: mikepenz/action-junit-report@v6
  with:
    report_paths: 'out/*.xml'
```

Allure Report reads JUnit XML from every runner of both platforms and builds one HTML page with the run history, and failure screenshots are added as attachments.
The commands and supported formats depend on the Allure version, so check them against the documentation.

---

## GitHub Actions

The workflow runs the same `run-e2e.sh`: iOS on a macOS runner, Android on a Linux runner with an emulator and KVM.

```yaml
name: e2e
on: [pull_request]

jobs:
  ios:
    runs-on: macos-15
    steps:
      - uses: actions/checkout@v7
        with: { submodules: recursive }
      - uses: actions/setup-java@v6
        with: { distribution: temurin, java-version: '17' }
      - run: |
          curl -Ls "https://get.maestro.mobile.dev" | bash
          echo "$HOME/.maestro/bin" >> "$GITHUB_PATH"
      - run: ./e2e/scripts/run-e2e.sh ios
      - uses: actions/upload-artifact@v7
        if: always()
        with: { name: ios-e2e-report, path: e2e-report.xml }

  android:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with: { submodules: recursive }
      - uses: actions/setup-java@v6
        with: { distribution: temurin, java-version: '17' }
      - name: Enable KVM
        run: |
          echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' \
            | sudo tee /etc/udev/rules.d/99-kvm4all.rules
          sudo udevadm control --reload-rules && sudo udevadm trigger --name-match=kvm
      - run: |
          curl -Ls "https://get.maestro.mobile.dev" | bash
          echo "$HOME/.maestro/bin" >> "$GITHUB_PATH"
      - uses: reactivecircus/android-emulator-runner@v2
        with:
          api-level: 34
          script: ./e2e/scripts/run-e2e.sh android
      - uses: actions/upload-artifact@v7
        if: always()
        with: { name: android-e2e-report, path: e2e-report.xml }
```

To run only smoke on PRs and the full suite nightly, add a second workflow with `on: schedule` and pass `--smoke` only in the PR version.

How to download the reports of a failed run and list the failed tests is described in [CI runs](../process/ci-runs.md#6-downloading-and-reading-test-reports).

---

## Accessibility audit

The article explains [why the audit belongs in the UI tests](README.md#10-accessibility-audit).
These are the ready fragments for the three platforms.

**iOS, XCUITest (iOS 17 and newer).**

```swift
// Run the audit on every screen of the scenario, not only at the start.
func testAccessibilityOnEachScreen() throws {
    let app = XCUIApplication()
    app.launch()

    try app.performAccessibilityAudit()

    app.buttons["catalog_filter_button"].tap()
    try app.performAccessibilityAudit { issue in
        // Known false positive: the decorative promo ribbon is not interactive, so its missing label is expected.
        return issue.element?.identifier == "catalog_promo_ribbon"
    }
}
```

**Android, Espresso.**

Add the `espresso-accessibility` dependency and enable the checks once per test class:

```kotlin
// Android, Espresso
import androidx.test.espresso.accessibility.AccessibilityChecks

@Before
fun enableAccessibilityChecks() {
    AccessibilityChecks.enable().setRunChecksFromRootView(true)
}
```

Compose UI Test has its own `enableAccessibilityChecks()`; an app that mixes Compose and Views enables both.

**Web, Playwright.**

Install `npm install --save-dev @axe-core/playwright`, then scan with the WCAG 2.1 AA tags:

```ts
// tests/catalog/accessibility.spec.ts, Playwright + TypeScript
import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test('catalogue has no WCAG 2.1 AA violations', async ({ page }) => {
  await page.goto('/catalog');

  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'])
    .analyze();

  expect(results.violations).toEqual([]);
});
```

The audit does not see everything: truncated text, reading order in VoiceOver or TalkBack, and the meaning of labels remain a manual check.
