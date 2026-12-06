# Інструмент для UI-тестів (рішення A)

[← До огляду](README.md) · Приклади написано для вигаданого застосунку [Demo Shop](demo-shop.md).

Спершу — спільна основа, яка потрібна за будь-якого інструмента, далі — варіанти A1–A4 з кодом і порівнянням.

## Спільна основа: це потрібно за будь-якого вибору

Ці пункти потрібні за будь-якого вибору, тож їх можна починати одразу.

### Види тестів

| Тип | Мережа | Обсяг | Коли запускаються |
|---|---|---|---|
| Unit | — | Найбільше | Pre-push, кожен PR |
| UI на моках | Моки + фікстури | Основні сценарії + крайові випадки | Частина в pre-push, повний набір у CI |
| E2E на staging | Реальний бекенд | 5–15 ключових сценаріїв | Nightly / перед релізом |

### Ідентифікатори елементів

Кожен інструмент знаходить елементи найнадійніше за ідентифікатором. Якщо тести мають бути спільними, **ідентифікатори мають бути однаковими на обох платформах**. Пропонований формат: `screen_element`, наприклад `filter_ok_button`, `catalog_list`.

```swift
// iOS (SwiftUI)
Button("OK") { apply() }
    .accessibilityIdentifier("filter_ok_button")

// iOS (UIKit)
okButton.accessibilityIdentifier = "filter_ok_button"
```

```kotlin
// Android (Compose)
Button(onClick = ::apply, modifier = Modifier.testTag("filter_ok_button")) { Text("OK") }

// Щоб зовнішні інструменти (Maestro, Appium) бачили testTag як resource-id,
// один раз на кореневому контейнері:
Modifier.semantics { testTagsAsResourceId = true }
```

```xml
<!-- Android (View) -->
<Button android:id="@+id/filter_ok_button" ... />
```

### Конфігурація для тестів

На обох платформах потрібна окрема конфігурація, яка не потрапляє в реліз:

| | iOS | Android |
|---|---|---|
| Механізм | Build Configuration `E2E` (або scheme + xcconfig) | Build type / flavor `e2e` |
| Base URL | Задається конфігурацією або аргументом запуску | Задається `BuildConfig` або intent extras |
| HTTP до localhost | `NSAllowsLocalNetworking` в Info.plist для E2E | `network_security_config` з дозволом для `localhost` у e2e |

Що саме вмикає ця конфігурація (зовнішній сервер чи стаби всередині), залежить від рішення B.

### Сценарії помилок

Для будь-якого варіанту мокування потрібно вміти отримати «той самий ендпоінт, але з помилкою чи порожньою відповіддю». Типові способи:

- заголовок `X-Mock-Scenario: catalog_error`, який застосунок додає в тестовій конфігурації;
- аргумент запуску, який застосунок читає (`mockScenario=catalog_error`);
- налаштування мок-сервера з тесту перед кроком.

---


## A1. Нативні тести: XCUITest (iOS) + Espresso / Compose UI Test (Android)

Кожна платформа пише тести своєю мовою, у своїй IDE, стандартними інструментами Apple та Google.

**iOS: XCUITest (Swift)**

```swift
import XCTest

final class CatalogFilterUITests: XCTestCase {

    func testApplyFilter() {
        let app = XCUIApplication()
        app.launchArguments += ["-baseURL", "http://localhost:8080"]
        app.launch()

        app.buttons["catalog_filter_button"].tap()
        app.buttons["filter_category"].tap()
        app.staticTexts["Іграшки"].tap()

        let priceFrom = app.textFields["filter_price_from"]
        priceFrom.tap()
        priceFrom.typeText("100")

        let priceTo = app.textFields["filter_price_to"]
        priceTo.tap()
        priceTo.typeText("500")

        app.buttons["filter_ok_button"].tap()

        XCTAssertTrue(app.staticTexts["Конструктор дерев'яний"].waitForExistence(timeout: 5))
        XCTAssertFalse(app.staticTexts["Пазл 1000 елементів"].exists)
    }
}
```

**Android: Compose UI Test (Kotlin)**

```kotlin
class CatalogFilterTest {

    @get:Rule
    val rule = createAndroidComposeRule<MainActivity>()

    @Test
    fun applyFilter() {
        rule.onNodeWithTag("catalog_filter_button").performClick()
        rule.onNodeWithTag("filter_category").performClick()
        rule.onNodeWithText("Іграшки").performClick()

        rule.onNodeWithTag("filter_price_from").performTextInput("100")
        rule.onNodeWithTag("filter_price_to").performTextInput("500")
        rule.onNodeWithTag("filter_ok_button").performClick()

        rule.waitUntil(timeoutMillis = 5_000) {
            rule.onAllNodesWithText("Конструктор дерев'яний")
                .fetchSemanticsNodes().isNotEmpty()
        }
        rule.onNodeWithText("Пазл 1000 елементів").assertDoesNotExist()
    }
}
```

Для View-екранів використовується Espresso, для взаємодії з системою (дозволи, сповіщення) — UI Automator. Kaspresso — обгортка над Espresso/UI Automator з Page Object і повторами.

| Плюси | Мінуси |
|---|---|
| Найшвидше виконання, найглибша інтеграція з IDE і ОС | **Кожен сценарій пишеться двічі**, двома мовами |
| Розробники пишуть тести тією ж мовою, що й код | Покриття на платформах з часом розходиться |
| Повний контроль: доступ до стану, системні діалоги, мережа в тестовому процесі (варіант B5) | QA має знати Swift і Kotlin |
| Безкоштовно, жодних зовнішніх залежностей | Два набори звітів, два підходи до стабільності |
| Повна підтримка в усіх хмарних фермах | |

**Коли підходить:** тести пишуть переважно розробники, і команди готові підтримувати два набори.

---

## A2. Maestro (один набір YAML-флоу для обох платформ)

Тест — це YAML-файл з послідовністю дій. Maestro знаходить елементи через accessibility-дерево (за `id` або текстом), автоматично чекає їх появи та повторює дії. Запуск: `maestro test flows/`. Maestro Studio (`maestro studio`) показує екран, і клік по елементу дає готову команду.

```yaml
# flows/catalog/filter_apply.yaml
appId: com.example.demoshop
tags: [smoke, catalog]
---
- launchApp:
    clearState: true
- runFlow: ../subflows/login.yaml

- tapOn:
    id: "catalog_filter_button"
- tapOn:
    id: "filter_category"
- tapOn: "Іграшки"

- tapOn:
    id: "filter_price_from"
- inputText: "100"
- tapOn:
    id: "filter_price_to"
- inputText: "500"
- hideKeyboard

- tapOn:
    id: "filter_ok_button"

- assertVisible: "Конструктор дерев'яний"
- assertNotVisible: "Пазл 1000 елементів"
```

```yaml
# flows/catalog/filter_error_retry.yaml
appId: com.example.demoshop
tags: [catalog]
---
- launchApp:
    clearState: true
    arguments:
      mockScenario: "catalog_error"
- tapOn:
    id: "catalog_filter_button"
- tapOn:
    id: "filter_ok_button"
- assertVisible: "Щось пішло не так"
- tapOn:
    id: "retry_button"
- assertVisible:
    id: "catalog_list"
```

```yaml
# flows/subflows/login.yaml — перевикористання
appId: com.example.demoshop
---
- tapOn:
    id: "login_phone"
- inputText: ${PHONE || "380000000000"}
- tapOn:
    id: "login_submit"
- assertVisible:
    id: "home_screen"
```

Платформні відмінності обробляються через `runFlow` з умовою `when: platform: iOS` / `Android`.

**Встановлення (Mac):**

```bash
brew install openjdk@17
curl -Ls "https://get.maestro.mobile.dev" | bash
```

| Плюси | Мінуси |
|---|---|
| **Один сценарій для обох платформ** | Black-box: немає доступу до внутрішнього стану застосунку |
| Низький поріг входу: YAML читають і пишуть розробники, QA, PM | Обмежена логіка: складні умови та цикли робляться через JavaScript-вставки |
| Вбудоване очікування і повтори, тобто менше нестабільних тестів | Мокування мережі тільки поза процесом тестів (B1–B4), бо B5 недоступний |
| Паралельний запуск на кількох девайсах (`--shard-split`) | Підтримка фізичних iOS-девайсів в open-source CLI обмежена; перед вибором варто перевірити актуальний стан (є сторонній `maestro-runner` з такою підтримкою) |
| Open source (Apache 2.0), безкоштовно | Хмарний запуск — платний Maestro Cloud або ферми, що підтримують Maestro |
| Активний розвиток | Залежність від одного вендора |

**Коли підходить:** потрібен один набір сценаріїв, тести пишуть і розробники, і QA, а сценарії переважно «користувацькі» (натиснув → побачив).

---

## A3. Appium 3 (один набір тестів кодом для обох платформ)

Appium — сервер за протоколом W3C WebDriver. Під капотом для iOS працює драйвер XCUITest (через WebDriverAgent), для Android — UiAutomator2. Тести пишуться звичайним кодом: TypeScript (WebdriverIO), Python (pytest), Java, Kotlin тощо.

```ts
// test/specs/catalog-filter.e2e.ts  (WebdriverIO + TypeScript)

// Платформні селектори в одному місці
const byId = (id: string) =>
  driver.isIOS ? $(`~${id}`) : $(`android=new UiSelector().resourceId("${id}")`);

const byText = (text: string) =>
  driver.isIOS
    ? $(`-ios predicate string:label == "${text}"`)
    : $(`android=new UiSelector().text("${text}")`);

describe('Catalog filter', () => {
  it('applies category and price filter', async () => {
    await byId('catalog_filter_button').click();
    await byId('filter_category').click();
    await byText('Іграшки').click();

    await byId('filter_price_from').setValue('100');
    await byId('filter_price_to').setValue('500');
    await byId('filter_ok_button').click();

    await expect(byText("Конструктор дерев'яний")).toBeDisplayed();
    await expect(byText('Пазл 1000 елементів')).not.toExist();
  });
});
```

```ts
// wdio.conf.ts (фрагмент)
capabilities: [
  {
    platformName: 'iOS',
    'appium:automationName': 'XCUITest',
    'appium:deviceName': 'iPhone 16',
    'appium:app': './build/App.app',
    'appium:processArguments': { args: ['-baseURL', 'http://localhost:8080'] },
  },
  {
    platformName: 'Android',
    'appium:automationName': 'UiAutomator2',
    'appium:app': './app-e2e.apk',
  },
],
```

**Встановлення (Mac):**

```bash
npm install -g appium
appium driver install xcuitest
appium driver install uiautomator2
appium driver doctor xcuitest
```

| Плюси | Мінуси |
|---|---|
| Один набір тестів для обох платформ | Повільніший за нативні тести та Maestro (додатковий шар WebDriver) |
| Повноцінна мова програмування: складна логіка, Page Object, фабрики даних, будь-які бібліотеки | Більше інфраструктури: Node, Appium-сервер, драйвери, WebDriverAgent (підписування для реальних iOS-девайсів) |
| Найширша підтримка в хмарних фермах | Схильніший до нестабільних тестів, очікування треба писати акуратно |
| Великий ринок спеціалістів, багато матеріалів | Платформні відмінності в селекторах (див. `byId` вище) |
| WebView / гібридні екрани, Appium Inspector для пошуку локаторів | Вищий поріг входу, ніж у YAML |
| Open source (Apache 2.0), безкоштовно | |

**Коли підходить:** є QA Automation, який пише код; потрібна складна логіка в тестах; потрібна широка підтримка ферм; є WebView.

---

## A4. Гібрид

Комбінація інструментів з різними ролями. Типові схеми:

| Схема | Як розподіляється |
|---|---|
| **Нативні + Maestro** | Розробники пишуть нативні тести для своїх фіч (A1), QA підтримує спільний набір smoke/регресії на Maestro (A2) |
| **Нативні + Appium** | Те саме, але спільний набір на Appium (A3) |
| **Maestro + точкові нативні** | Основний набір на Maestro, а нативні тести лише там, де Maestro не вистачає (системні діалоги, специфічні жести) |

| Плюси | Мінуси |
|---|---|
| Кожен інструмент використовується там, де він сильний | Більше інструментів — більше підтримки і правил «що де пишемо» |
| Можна переходити поступово | Ризик дублювання сценаріїв |

### Як запускати гібрид і отримати один звіт

Один тест-план на два інструменти зробити не можна: XCUITest і Maestro — різні раннери, і кожен запускається своєю командою.
Їх об'єднують на двох рівнях: **один скрипт запуску** і **один звіт**.

```
run-e2e.sh ios --smoke
 ├─ 1. Білд E2E-конфігурації: один .app для обох раннерів
 ├─ 2. Запуск WireMock
 ├─ 3. XCUITest: xcodebuild test-without-building -testPlan Smoke   → out/ios-xcuitest.xml
 ├─ 4. Maestro:  maestro test flows --include-tags smoke             → out/ios-maestro.xml
 └─ 5. Один звіт з усіх out/*.xml
```

**Білд один.**
`xcodebuild build-for-testing` збирає застосунок і тест-бандл.
XCUITest бере обидва, а Maestro встановлює той самий `.app` на симулятор, тож обидва набори перевіряють однаковий білд.
На Android так само: один `assembleE2e` і для інструментальних тестів, і для Maestro.

**Вибір тестів у кожного свій, а параметр спільний.**

| Раннер | Механізм вибору | `--smoke` перетворюється на |
|---|---|---|
| XCUITest | Xcode test plan (`Smoke.xctestplan`, `Full.xctestplan`) | `-testPlan Smoke` |
| Compose UI Test / Espresso | Анотація `@Smoke` на тестах | `-Pandroid.testInstrumentationRunnerArguments.annotation=…Smoke` |
| Maestro | Теги у флоу (`tags: [smoke]`) | `--include-tags smoke` |

Для людини «тест-план» — це параметр скрипта, а скрипт перекладає його мовою кожного раннера.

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

Якщо впав перший набір, скрипт усе одно запускає другий і повертає помилку наприкінці, щоб у звіті були видні всі падіння одразу.

**Послідовно чи паралельно.**

| Варіант | Як | Коли |
|---|---|---|
| Послідовно на одному симуляторі | Спершу XCUITest, потім Maestro, один WireMock | Старт і pre-push: просто і без конфліктів |
| Паралельно на двох симуляторах | Кожен набір на своєму симуляторі й зі своїм WireMock на своєму порту | CI, коли час прогону важливий |

Паралельним наборам потрібні окремі мок-сервери, бо інакше сценарій помилки одного набору зламає тест іншого (див. [стан і паралельний запуск](network-mocks.md#стан-і-паралельний-запуск)).

**Один звіт.**
Спільний формат — JUnit XML, а назва файлу каже, звідки результат:

| Раннер | Як отримати JUnit XML | Файл |
|---|---|---|
| XCUITest | `xcbeautify --report junit` або `trainer` з fastlane (з `.xcresult`) | `ios-xcuitest.xml` |
| Maestro | `--format junit --output …` | `ios-maestro.xml`, `android-maestro.xml` |
| Compose UI Test / Espresso | Gradle сам кладе XML у `build/outputs/androidTest-results/` | копіюється в `android-native.xml` |

Далі два варіанти, які можна поєднати:

- **Звіт у PR.** GitHub Action на кшталт `mikepenz/action-junit-report` або `dorny/test-reporter` бере всі `out/*.xml` і показує в PR одну таблицю: скільки пройшло, що впало і в якому наборі.

  ```yaml
  - name: E2E report
    if: always()
    uses: mikepenz/action-junit-report@v5
    with:
      report_paths: 'out/*.xml'
  ```

- **Allure Report.** Читає JUnit XML з усіх раннерів обох платформ і будує одну HTML-сторінку з історією запусків; скріншоти падінь додаються як вкладення.
  Команди й підтримувані формати залежать від версії Allure, тож їх варто звірити з документацією.

**Правило «що де пишемо».**
Сам запуск технічно нескладний; складніше не допустити дублювання сценаріїв.

- **Maestro:** усі користувацькі сценарії «натиснув → побачив», спільні для iOS і Android. Це основний набір.
- **XCUITest / Compose UI Test:** лише те, чого Maestro не вміє: системні діалоги, складні жести, перевірка внутрішнього стану застосунку.
- **У PR:** якщо сценарій можна написати на Maestro, його пишуть на Maestro; нативний тест потребує короткого пояснення, чому.

---

## Порівняння варіантів A

| Критерій | A1 Нативні | A2 Maestro | A3 Appium |
|---|---|---|---|
| Сценаріїв на одну фічу | 2 | 1 | 1 |
| Мова | Swift + Kotlin | YAML (+ JS) | TS / Python / Java / … |
| Хто може писати | Розробники платформи | Розробники, QA, PM | QA Automation, розробники |
| Швидкість виконання | Найвища | Висока | Середня |
| Стабільність «з коробки» | Висока | Висока (авто-очікування) | Залежить від якості коду |
| Контроль і гнучкість | Максимальні | Обмежені | Високі |
| Доступ до процесу застосунку | Частковий (XCUITest) / повний (Compose / Espresso) | Немає | Немає |
| Варіанти мокування | B1–B6 | B1–B4, B6 | B1–B4, B6 |
| Інфраструктура | Мінімальна | Java + CLI | Node + Appium + драйвери |
| Підтримка хмарних ферм | Повна | Частина ферм + Maestro Cloud | Повна |
| Поріг входу | Знання платформи | Низький | Середній / високий |
| Вартість | Безкоштовно | Безкоштовно (хмара платна) | Безкоштовно |

---

## Веб (сайт): як це може виглядати

> Розділ для контексту. Рішення щодо вебу ухвалює веб-команда; тут лише показано, що той самий підхід можна перенести й на сайт.

**Ті самі принципи, що й для мобільних застосунків:**
- UI-тести проходять реальні сценарії в браузері (той самий фільтр каталогу → OK);
- мережа замокана, тести детерміновані;
- спільні фікстури з того самого репозиторію `mobile-e2e` (за потреби його можна перейменувати, наприклад, у `e2e-shared`), тож сайт, iOS і Android перевіряються на однакових даних;
- запуск локально перед push, потім у CI.

**Інструменти, які зазвичай використовують для вебу:**
- **Playwright** — Chromium, Firefox, WebKit; вбудоване перехоплення запитів (`page.route`), тож моки можна віддавати прямо з тесту;
- **Cypress** — популярний для фронтенду, теж має вбудоване мокування (`cy.intercept`);
- **Selenium / WebdriverIO** — класичний WebDriver; WebdriverIO може бути спільним з Appium (варіант A3);
- **Maestro** — заявляє підтримку вебу, тож теоретично один інструмент може покрити всі три платформи (варто перевірити зрілість).

**Мокування:** або той самий мок-сервер (WireMock / Prism / Mockoon), на який сайт ходить через `localhost`, або вбудоване перехоплення запитів у Playwright / Cypress з тими самими JSON-фікстурами.

**Ідентифікатори:** атрибут `data-testid="filter_ok_button"` з тими самими назвами, що й на мобільних платформах.

**CI:** веб-тести працюють на Linux-раннерах, тому це найдешевша частина (див. [вартість](running.md#дорожня-карта-етапи-і-вартість)).
