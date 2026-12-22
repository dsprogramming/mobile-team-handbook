# Готові конфігурації та скрипти

[English](recipes.md) · **Українська**

[← До статті](README.uk.md)

Тут зібрано повні приклади, на які посилається стаття: їх можна скопіювати в проєкт і змінити назви під себе.
Усі приклади написано для вигаданого застосунку «Demo Shop» (`com.example.demoshop`), а спільний репозиторій тестів і фікстур називається `mobile-e2e`.

## Зміст

- [Maestro](#maestro)
- [Appium](#appium)
- [Playwright (веб)](#playwright-веб)
- [WireMock](#wiremock)
- [Стаби всередині застосунку](#стаби-всередині-застосунку)
- [Мок-сервер усередині тест-раннера](#мок-сервер-усередині-тест-раннера)
- [Запис фікстур](#запис-фікстур)
- [Очищення фікстур](#очищення-фікстур)
- [Перевірка фікстур перед комітом](#перевірка-фікстур-перед-комітом)
- [Зберігання фікстур](#зберігання-фікстур)
- [Git-хуки](#git-хуки)
- [Скрипт запуску](#скрипт-запуску)
- [Гібрид: нативні тести + Maestro з одним звітом](#гібрид-нативні-тести--maestro-з-одним-звітом)
- [GitHub Actions](#github-actions)
- [Аудит доступності](#аудит-доступності)

---

## Maestro

**Встановлення на Mac:**

```bash
brew install openjdk@17
curl -Ls "https://get.maestro.mobile.dev" | bash
```

**Сценарій помилки і повтору.**
Застосунок у тестовій конфігурації читає аргумент `mockScenario` і передає його мок-серверу заголовком `X-Mock-Scenario`.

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
- assertVisible: "Щось пішло не так"
- tapOn: { id: "retry_button" }
- assertVisible: { id: "catalog_list" }
```

**Спільний підфлоу входу**, який підключають через `runFlow`:

```yaml
# flows/subflows/login.yaml
appId: com.example.demoshop
---
- tapOn: { id: "login_phone" }
- inputText: ${PHONE || "380000000000"}
- tapOn: { id: "login_submit" }
- assertVisible: { id: "home_screen" }
```

**Платформні відмінності** виносять в окремі підфлоу з умовою:

```yaml
- runFlow:
    when:
      platform: iOS
    file: ../subflows/ios_allow_notifications.yaml
```

**Корисні команди:**

```bash
maestro test flows/                          # усі флоу
maestro test flows/ --include-tags smoke     # лише smoke
maestro test flows/ --shard-split 2          # паралельно на двох девайсах
maestro test flows/ --format junit --output report.xml
maestro studio                               # інтерактивний пошук елементів
```

---

## Appium

**Встановлення на Mac:**

```bash
npm install -g appium
appium driver install xcuitest
appium driver install uiautomator2
appium driver doctor xcuitest
```

**Фрагмент `wdio.conf.ts` для обох платформ:**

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

Тести запускаються командою `npx wdio`, а для пошуку локаторів зручний Appium Inspector.

---

## Playwright (веб)

**Встановлення:**

```bash
npm init playwright@latest        # @playwright/test, конфіг і приклад тесту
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
    testIdAttribute: 'data-testid',   // значення за замовчуванням, вписане для наочності
    trace: 'on-first-retry',
  },
  // Запускає веб-білд E2E-конфігурації перед тестами
  webServer: { command: 'npm run start:e2e', url: 'http://localhost:3000', reuseExistingServer: !process.env.CI },
  projects: [
    { name: 'chromium', use: { ...devices['Desktop Chrome'] } },
    { name: 'mobile-safari', use: { ...devices['iPhone 15'] } },
  ],
});
```

JUnit-звіт потрапляє в ту саму теку `out/`, що й XCUITest і Maestro, тож веб приєднується до [одного звіту](#гібрид-нативні-тести--maestro-з-одним-звітом).

**Сценарій з помилкою.**
Мок підміняють прямо в тесті, без заголовка `X-Mock-Scenario`.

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

**Запуск:**

```bash
npx playwright test                       # усі тести в усіх проєктах
npx playwright test --grep @smoke         # лише smoke
npx playwright test --project=chromium    # один браузер
npx playwright test --ui                  # інтерактивний режим з кроками й DOM
npx playwright codegen localhost:3000     # записує кроки з кліків
npx playwright show-trace trace.zip       # трейс впалого тесту
```

---

## WireMock

**Запуск:**

```bash
# Один .jar, потрібна Java 17
java -jar tools/wiremock-standalone.jar --port 8080 --root-dir mocks

# Або в Docker
docker run --rm -p 8080:8080 -v "$PWD/mocks:/home/wiremock" wiremock/wiremock
```

**Правило для сценарію помилки.**
Вищий пріоритет (менше число) перемагає звичайне правило для того самого ендпойнта.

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

**Налаштування з тесту через admin API:**

```bash
curl -X POST localhost:8080/__admin/mappings -d @mocks/dynamic/cart_has_items.json
curl -X POST localhost:8080/__admin/reset      # повернути початковий стан
curl -s localhost:8080/__admin/health          # перевірити, що сервер піднявся
```

**Доступ з Android-емулятора:**

```bash
adb reverse tcp:8080 tcp:8080    # тоді в застосунку працює http://localhost:8080
# або адреса хоста з емулятора: http://10.0.2.2:8080
```

---

## Стаби всередині застосунку

Обидві платформи читають той самий маніфест правил, щоб зіставлення запитів не розійшлося:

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
/// Віддає фікстури з бандла замість мережі; підключається лише в конфігурації E2E.
final class FixtureURLProtocol: URLProtocol {

    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }

    override func startLoading() {
        // FixtureRouter читає routes.json і повертає файл та статус для запиту.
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
/** Віддає фікстури з assets замість мережі; додається в OkHttpClient лише у варіанті e2e. */
class FixtureInterceptor(private val assets: AssetManager) : Interceptor {
    override fun intercept(chain: Interceptor.Chain): Response {
        val request = chain.request()
        val fixture = FixtureRouter.match(request)          // читає той самий routes.json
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

## Мок-сервер усередині тест-раннера

Працює лише з нативними тестами, бо сервер живе в процесі тесту.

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

**Android, інструментальний тест + OkHttp MockWebServer:**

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

## Запис фікстур

**WireMock у режимі запису.**
Застосунок у конфігурації E2E ходить на `http://localhost:8080`, а WireMock пересилає запити на staging і запам'ятовує відповіді.

```bash
java -jar wiremock-standalone.jar --port 8080 \
  --proxy-all https://staging.example.com \
  --record-mappings --root-dir mocks
```

Після цього проходять сценарій у застосунку, і в `mocks/` з'являються файли.
Новіші версії мають ще запис через admin API (`/__admin/recordings/start` і `/stop`) та команду `wiremock record` у WireMock CLI; актуальні прапорці варто звірити з документацією.
У налаштуваннях запису вказують, які заголовки зберігати (`captureHeaders`), щоб `Authorization` і `Cookie` не потрапили у файли.

**mitmproxy.**

```python
# scripts/record.py — запуск: mitmdump -s scripts/record.py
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

Щоб проксі бачив HTTPS, симулятор чи емулятор має довіряти сертифікату mitmproxy:

- iOS Simulator використовує системний проксі Mac, а сертифікат додають командою `xcrun simctl keychain booted add-root-cert ~/.mitmproxy/mitmproxy-ca-cert.pem`;
- Android-емулятор запускають з `-http-proxy http://127.0.0.1:8080`, а E2E-білд довіряє користувацьким сертифікатам через `network_security_config`.

---

## Очищення фікстур

Скрипт замінює значення за назвою ключа і знаходить JWT у будь-якому рядку.
Його можна запускати повторно після кожного запису, а список ключів доповнюють під свій API.

```python
# scripts/sanitize.py — запуск: python3 scripts/sanitize.py mocks/__files
import json
import pathlib
import re
import sys

REPLACE_KEYS = {
    "access_token": "test-access-token",
    "refresh_token": "test-refresh-token",
    "phone": "380000000000",
    "email": "user@example.com",
    "first_name": "Тест",
    "last_name": "Користувач",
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

## Перевірка фікстур перед комітом

```yaml
# lefthook.yml у mobile-e2e
pre-commit:
  commands:
    sanitized:
      run: python3 scripts/sanitize.py mocks/__files && git diff --exit-code mocks/__files
    secrets:
      run: gitleaks git --pre-commit --staged --redact
```

Якщо `sanitize.py` щось змінив, коміт зупиняється, бо файли не очистили.
[gitleaks](https://github.com/gitleaks/gitleaks) шукає токени, ключі й JWT; ту саму перевірку додають і в CI репозиторію.

---

## Зберігання фікстур

**Git submodule:**

```bash
git submodule add git@github.com:<org>/mobile-e2e.git e2e
git submodule update --remote e2e     # підтягнути нову версію
```

**Git subtree:**

```bash
git subtree add  --prefix e2e git@github.com:<org>/mobile-e2e.git main --squash
git subtree pull --prefix e2e git@github.com:<org>/mobile-e2e.git main --squash
```

**Клон за lock-файлом** (`e2e.lock` містить SHA коміту):

```bash
E2E_SHA=$(cat e2e.lock)
git clone git@github.com:<org>/mobile-e2e.git .e2e 2>/dev/null || git -C .e2e fetch
git -C .e2e checkout "$E2E_SHA"
```

---

## Git-хуки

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

**`core.hooksPath`**, без сторонніх інструментів:

```bash
mkdir .githooks
cp e2e/scripts/pre-push.sh .githooks/pre-push && chmod +x .githooks/pre-push
git config core.hooksPath .githooks       # кожен виконує один раз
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

## Скрипт запуску

Один скрипт для pre-push і CI, показано варіант Maestro + WireMock.
Для нативних тестів крок 4 замінюють на `xcodebuild test` або `./gradlew connectedE2eAndroidTest`, для Appium — на `npx wdio`.
Для iOS-частини можна також узяти fastlane `scan` як обгортку над `xcodebuild`.

```bash
#!/usr/bin/env bash
# e2e/scripts/run-e2e.sh ios|android [--smoke]
set -euo pipefail

PLATFORM="$1"
E2E_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TAGS=""; [[ "${2:-}" == "--smoke" ]] && TAGS="--include-tags smoke"

# 1–2. Unit-тести, E2E-білд і встановлення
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

# 3. Моки
java -jar "$E2E_DIR/tools/wiremock-standalone.jar" \
  --port 8080 --root-dir "$E2E_DIR/mocks" > wiremock.log 2>&1 &
WIREMOCK_PID=$!
trap 'kill $WIREMOCK_PID' EXIT
until curl -s localhost:8080/__admin/health > /dev/null; do sleep 0.5; done

# 4. Тести, паралельно на двох девайсах
maestro test "$E2E_DIR/flows" $TAGS --shard-split 2 \
  --format junit --output e2e-report.xml
```

---

## Гібрид: нативні тести + Maestro з одним звітом

Білд один: `xcodebuild build-for-testing` збирає застосунок і тест-бандл, XCUITest бере обидва, а Maestro встановлює той самий `.app`.
На Android так само: один `assembleE2e` і для інструментальних тестів, і для Maestro.

**Як параметр `--smoke` перекладається для кожного раннера:**

| Раннер | Механізм вибору тестів | `--smoke` перетворюється на |
|---|---|---|
| XCUITest | Xcode test plan (`Smoke.xctestplan`, `Full.xctestplan`) | `-testPlan Smoke` |
| Compose UI Test / Espresso | Анотація `@Smoke` на тестах | `-Pandroid.testInstrumentationRunnerArguments.annotation=…Smoke` |
| Maestro | Теги у флоу (`tags: [smoke]`) | `--include-tags smoke` |

**Фрагмент скрипту для iOS:**

```bash
OUT=out; mkdir -p "$OUT"
PLAN=$([ "$SMOKE" = 1 ] && echo Smoke || echo Full)
TAGS=$([ "$SMOKE" = 1 ] && echo "--include-tags smoke" || echo "")
DEST="platform=iOS Simulator,name=iPhone 16"
status=0

xcodebuild build-for-testing -scheme DemoShop -testPlan "$PLAN" \
  -destination "$DEST" -derivedDataPath build

# Нативні тести; xcbeautify перетворює вивід xcodebuild на JUnit XML.
xcodebuild test-without-building -scheme DemoShop -testPlan "$PLAN" \
  -destination "$DEST" -derivedDataPath build \
  | xcbeautify --report junit --report-path "$OUT" --junit-report-filename ios-xcuitest.xml \
  || status=1

# Maestro на тому самому білді.
xcrun simctl install booted build/Build/Products/E2E-iphonesimulator/DemoShop.app
maestro test flows $TAGS --format junit --output "$OUT/ios-maestro.xml" || status=1

exit $status
```

Якщо впав перший набір, скрипт усе одно запускає другий і повертає помилку наприкінці, тож у звіті видно всі падіння одразу.
Щоб запускати набори паралельно на двох симуляторах, кожному потрібен свій WireMock на своєму порту, інакше сценарій помилки одного набору зламає тест іншого.

**Звідки береться JUnit XML:**

| Раннер | Як отримати | Файл |
|---|---|---|
| XCUITest | `xcbeautify --report junit` або `trainer` з fastlane (з `.xcresult`) | `ios-xcuitest.xml` |
| Maestro | `--format junit --output …` | `ios-maestro.xml`, `android-maestro.xml` |
| Compose UI Test / Espresso | Gradle кладе XML у `build/outputs/androidTest-results/` | копіюється в `android-native.xml` |

**Один звіт у PR**, наприклад через `mikepenz/action-junit-report` або `dorny/test-reporter`:

```yaml
- name: E2E report
  if: always()
  uses: mikepenz/action-junit-report@v6
  with:
    report_paths: 'out/*.xml'
```

Allure Report читає JUnit XML з усіх раннерів обох платформ і будує одну HTML-сторінку з історією запусків, а скріншоти падінь додаються як вкладення.
Команди й підтримувані формати залежать від версії Allure, тож їх варто звірити з документацією.

---

## GitHub Actions

Workflow запускає той самий `run-e2e.sh`: iOS на macOS-раннері, Android на Linux-раннері з емулятором і KVM.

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

Щоб на PR ішов лише smoke, а повний набір — щоночі, додають другий workflow з `on: schedule` і передають `--smoke` лише в PR-версії.

Як завантажити звіти невдалого запуску й вивести тести, що впали, описано в [запусках CI](../process/ci-runs.uk.md#6-як-завантажити-й-прочитати-звіти-тестів).

---

## Аудит доступності

Стаття пояснює, [чому аудит належить до UI-тестів](README.uk.md#10-аудит-доступності).
Це готові фрагменти для трьох платформ.

**iOS, XCUITest (iOS 17 і новіші).**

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

Додайте залежність `espresso-accessibility` і ввімкніть перевірки раз на тестовий клас:

```kotlin
// Android, Espresso
import androidx.test.espresso.accessibility.AccessibilityChecks

@Before
fun enableAccessibilityChecks() {
    AccessibilityChecks.enable().setRunChecksFromRootView(true)
}
```

У Compose UI Test є власний `enableAccessibilityChecks()`; застосунок, що поєднує Compose і Views, вмикає обидва.

**Web, Playwright.**

Встановіть `npm install --save-dev @axe-core/playwright`, потім скануйте з тегами WCAG 2.1 AA:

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

Аудит бачить не все: обрізаний текст, порядок читання у VoiceOver або TalkBack і зміст підписів лишаються ручною перевіркою.
