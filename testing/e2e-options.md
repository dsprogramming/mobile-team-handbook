# Автоматизоване UI / E2E-тестування для iOS та Android: варіанти для обговорення

> **Це загальна порада, а не документація конкретного проєкту.**
> Усі екрани, ідентифікатори, ендпоінти й дані взято з вигаданого застосунку «Demo Shop» (див. [розділ 1.1](#11-вигаданий-застосунок-для-прикладів)); код із закритих репозиторіїв тут не використано.
> Документ призначений для командного обговорення (iOS, Android, Backend, QA) і не пропонує готового рішення.
> Для кожного питання описано кілька варіантів з прикладами, плюсами й мінусами, щоб кожен міг підготувати свою позицію до дзвінка.

---

## Зміст

1. [Мета і контекст](#1-мета-і-контекст)
2. [Що потрібно вирішити](#2-що-потрібно-вирішити)
3. [Спільна основа (не залежить від вибору)](#3-спільна-основа-не-залежить-від-вибору)
4. [Рішення A — інструмент для UI-тестів](#4-рішення-a--інструмент-для-ui-тестів)
5. [Рішення B — мокування мережі](#5-рішення-b--мокування-мережі)
6. [Рішення C — зберігання та обмін фікстурами](#6-рішення-c--зберігання-та-обмін-фікстурами)
7. [Рішення D — локальний запуск перед push](#7-рішення-d--локальний-запуск-перед-push)
8. [Рішення E — CI](#8-рішення-e--ci)
9. [Рішення F — реальні девайси та хмарні ферми](#9-рішення-f--реальні-девайси-та-хмарні-ферми)
10. [Дорожня карта: етапи і вартість](#10-дорожня-карта-етапи-і-вартість)
11. [Сумісність варіантів між собою](#11-сумісність-варіантів-між-собою)
12. [Готові комбінації](#12-готові-комбінації)
13. [Веб (сайт): як це може виглядати](#13-веб-сайт-як-це-може-виглядати)
14. [Питання для дзвінка](#14-питання-для-дзвінка)
15. [Як перейти від обговорення до рішення](#15-як-перейти-від-обговорення-до-рішення)

---

## 1. Мета і контекст

**Контекст:** два нативні застосунки (iOS та Android), окремі команди iOS, Android і Backend.

**Чого хочемо досягти:**

- Автотести, які проходять реальні сценарії користувача: переходи між екранами, форми, фільтри, обробку помилок.
- Однакове покриття на iOS і Android.
- Мережа в тестах контрольована: одні й ті самі фікстури (JSON-відповіді) для обох платформ, тож тести детерміновані й не залежать від стану staging.
- **Етап 1:** запуск локально на Mac (симулятори / емулятори) перед `git push`. Якщо тести червоні, push не відбувається.
- **Етап 2:** ті самі тести в CI.
- **Етап 3 (опційно):** запуск на реальних девайсах.

**Наскрізний приклад у документі:** екран каталогу → відкрити фільтр → обрати категорію «Іграшки» → ціна від 100 до 500 → натиснути OK → у списку є «Конструктор дерев'яний» і немає «Пазл 1000 елементів».

### 1.1. Вигаданий застосунок для прикладів

Усі приклади в документі написано для вигаданого інтернет-магазину дитячих товарів «Demo Shop» (`com.example.demoshop`).
Його екрани є майже в кожному мобільному застосунку, тому приклади легко перенести на свій проєкт.

| Екран | Що на ньому | Ідентифікатори |
|---|---|---|
| Вхід | Поле телефону, кнопка «Увійти» | `login_phone`, `login_submit` |
| Головна | Вітання, вхід у каталог | `home_screen` |
| Каталог | Список товарів, кнопка фільтра | `catalog_list`, `catalog_filter_button` |
| Фільтр | Категорія, ціна від і до, кнопка OK | `filter_category`, `filter_price_from`, `filter_price_to`, `filter_ok_button` |
| Помилка завантаження | Текст «Щось пішло не так», кнопка повтору | `retry_button` |
| Кошик | Товари в кошику | використовується лише як приклад динамічного мока `cart_has_items` |

**API (вигадане):** `GET /api/v1/products` з параметрами `category`, `price_from`, `price_to`.
Фікстура `products_toys_100_500.json` містить «Конструктор дерев'яний» і не містить «Пазл 1000 елементів».
Тестовий номер телефону `380000000000` теж вигаданий.

---

## 2. Що потрібно вирішити

| # | Питання | Варіанти |
|---|---|---|
| A | Чим пишемо UI-тести | A1 нативно на кожній платформі · A2 Maestro · A3 Appium · A4 гібрид |
| B | Як мокаємо мережу | B1 WireMock · B2 Prism (з OpenAPI) · B3 Mockoon · B4 стаби в застосунку · B5 сервер усередині тест-раннера · B6 спільний віддалений мок-сервер / staging |
| C | Де лежать фікстури і як потрапляють у проєкти | C1 git submodule · C2 git subtree · C3 версіоновані пакети · C4 клон за зафіксованим комітом · C5 копія в кожному репо |
| D | Як запускаємо перед push | D1 Lefthook · D2 `core.hooksPath` · D3 pre-commit framework · D4 без hook-а, тільки команда |
| E | CI | GitHub Actions · Bitrise · Codemagic · Xcode Cloud · власний Mac mini |
| F | Реальні девайси | Не потрібні · BrowserStack · Sauce Labs · AWS Device Farm · Firebase Test Lab · Maestro Cloud |

Рішення залежать одне від одного. Зокрема, вибір A обмежує вибір B (див. [розділ 11](#11-сумісність-варіантів-між-собою)). Вартість кожного етапу — у [розділі 10](#10-дорожня-карта-етапи-і-вартість).

---

## 3. Спільна основа (не залежить від вибору)

Ці пункти потрібні за будь-якого вибору, тож їх можна починати одразу.

### 3.1. Види тестів

| Тип | Мережа | Обсяг | Коли запускаються |
|---|---|---|---|
| Unit | — | Найбільше | Pre-push, кожен PR |
| UI на моках | Моки + фікстури | Основні сценарії + крайові випадки | Частина в pre-push, повний набір у CI |
| E2E на staging | Реальний бекенд | 5–15 ключових сценаріїв | Nightly / перед релізом |

### 3.2. Ідентифікатори елементів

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

### 3.3. Конфігурація для тестів

На обох платформах потрібна окрема конфігурація, яка не потрапляє в реліз:

| | iOS | Android |
|---|---|---|
| Механізм | Build Configuration `E2E` (або scheme + xcconfig) | Build type / flavor `e2e` |
| Base URL | Задається конфігурацією або аргументом запуску | Задається `BuildConfig` або intent extras |
| HTTP до localhost | `NSAllowsLocalNetworking` в Info.plist для E2E | `network_security_config` з дозволом для `localhost` у e2e |

Що саме вмикає ця конфігурація (зовнішній сервер чи стаби всередині), залежить від рішення B.

### 3.4. Сценарії помилок

Для будь-якого варіанту мокування потрібно вміти отримати «той самий ендпоінт, але з помилкою чи порожньою відповіддю». Типові способи:

- заголовок `X-Mock-Scenario: catalog_error`, який застосунок додає в тестовій конфігурації;
- аргумент запуску, який застосунок читає (`mockScenario=catalog_error`);
- налаштування мок-сервера з тесту перед кроком.

---

## 4. Рішення A — інструмент для UI-тестів

### A1. Нативні тести: XCUITest (iOS) + Espresso / Compose UI Test (Android)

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

### A2. Maestro (один набір YAML-флоу для обох платформ)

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

### A3. Appium 3 (один набір тестів кодом для обох платформ)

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

### A4. Гібрид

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

---

### Порівняння варіантів A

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

## 5. Рішення B — мокування мережі

### B1. WireMock: окремий мок-сервер на машині

HTTP-сервер, який віддає заздалегідь описані відповіді за правилами «запит → відповідь». Він працює як окремий процес на тому ж Mac, що й симулятори.

**Запуск (Mac, без Docker):** WireMock — це один `.jar`, потрібна Java 17.

```bash
java -jar tools/wiremock-standalone.jar --port 8080 --root-dir mocks
```

**Або через Docker:**

```bash
docker run --rm -p 8080:8080 -v "$PWD/mocks:/home/wiremock" wiremock/wiremock
```

**Правило: відфільтрований каталог**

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

**Правило: помилка для конкретного сценарію**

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

**Налаштування з тесту (через admin API):**

```bash
curl -X POST localhost:8080/__admin/mappings -d @mocks/dynamic/cart_has_items.json
curl -X POST localhost:8080/__admin/reset   # повернути початковий стан
```

**Доступ з девайсів:** iOS-симулятор бачить `localhost` хоста напряму. Для Android-емулятора потрібен `adb reverse tcp:8080 tcp:8080` (тоді працює `localhost`) або адреса `10.0.2.2:8080`.

| Плюси | Мінуси |
|---|---|
| Працює з будь-яким інструментом A1–A3 | Окремий процес, який треба запускати і зупиняти |
| Одні правила й фікстури для обох платформ, а застосунку вони не потрібні | Правила пишуться вручну |
| Потужний матчинг (query, заголовки, тіло), затримки, сценарії зі станом, запис з реального API | Реальні девайси в хмарі не бачать `localhost`, потрібен тунель або розгорнутий інстанс |
| Логи показують, яке правило «майже» збіглося, що зручно для пошуку помилок | Спільний сервер для паралельних девайсів вимагає дисципліни зі станом (див. нижче) |
| Open source (Apache 2.0) | |

---

### B2. Prism: моки, згенеровані з OpenAPI

Якщо бекенд має OpenAPI-специфікацію, Prism піднімає мок-сервер прямо з неї. Відповіді беруться з `examples` у специфікації.

```bash
npx @stoplight/prism-cli mock openapi.yaml --port 8080
```

Вибір конкретного прикладу або коду відповіді — через заголовок `Prefer`:

```
Prefer: example=toys_100_500
Prefer: code=500
```

| Плюси | Мінуси |
|---|---|
| Моки завжди відповідають контракту, бо специфікація — єдине джерело | Потрібна якісна OpenAPI-специфікація з прикладами |
| Майже без ручної роботи над моками | Менш гнучкий матчинг: фільтр за query-параметрами повертає приклад, а не «правильно відфільтровані» дані |
| Валідує запити застосунку проти контракту | Сценарії зі станом не підтримуються |
| Open source (Apache 2.0) | Потрібен Node.js |

---

### B3. Mockoon: мок-сервер з GUI

Desktop-застосунок для опису моків мишкою і CLI для запуску в скриптах та CI.

```bash
npx @mockoon/cli start --data ./mocks/mockoon-env.json --port 8080
```

| Плюси | Мінуси |
|---|---|
| Найнижчий поріг входу, правила редагуються в GUI | Конфігурація — один великий JSON, у PR зміни читати важче |
| Правила, затримки, шаблони відповідей | Менш потужний за WireMock для складних сценаріїв |
| Open source (MIT) | |

---

### B4. Стаби всередині застосунку

Окремого сервера немає. У тестовій конфігурації мережевий шар застосунку перехоплює запити й віддає фікстури з бандла / assets.

**iOS: `URLProtocol`**

```swift
final class FixtureURLProtocol: URLProtocol {

    override class func canInit(with request: URLRequest) -> Bool { true }
    override class func canonicalRequest(for request: URLRequest) -> URLRequest { request }

    override func startLoading() {
        let fixture = FixtureRouter.match(request)          // спільні правила з routes.json
        let data = try! Data(contentsOf: Bundle.main.url(forResource: fixture.file, withExtension: nil)!)
        let response = HTTPURLResponse(url: request.url!, statusCode: fixture.status,
                                       httpVersion: nil,
                                       headerFields: ["Content-Type": "application/json"])!
        client?.urlProtocol(self, didReceive: response, cacheStoragePolicy: .notAllowed)
        client?.urlProtocol(self, didLoad: data)
        client?.urlProtocolDidFinishLoading(self)
    }

    override func stopLoading() {}
}

// Тільки в конфігурації E2E:
#if E2E
configuration.protocolClasses = [FixtureURLProtocol.self] + (configuration.protocolClasses ?? [])
#endif
```

**Android: OkHttp `Interceptor`**

```kotlin
class FixtureInterceptor(private val assets: AssetManager) : Interceptor {
    override fun intercept(chain: Interceptor.Chain): Response {
        val request = chain.request()
        val fixture = FixtureRouter.match(request)          // спільні правила з routes.json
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
// Додається в OkHttpClient тільки у варіанті e2e.
```

**Спільний маніфест правил**, щоб логіка зіставлення не розійшлася між платформами:

```json
// fixtures/routes.json
[
  { "method": "GET", "path": "/api/v1/products", "query": { "category": "toys" },
    "file": "products_toys_100_500.json", "status": 200 },
  { "method": "GET", "path": "/api/v1/products", "scenario": "catalog_error",
    "file": "empty.json", "status": 500 }
]
```

| Плюси | Мінуси |
|---|---|
| Жодних зовнішніх процесів, запускається скрізь | Тестовий код живе в застосунку (лише в конфігурації E2E, але все одно) |
| **Працює на реальних девайсах і в будь-якій фермі без тунелів** | Логіку зіставлення треба реалізувати і підтримувати двічі (Swift + Kotlin) |
| Ізоляція між паралельними девайсами автоматична | Реальний мережевий стек (TLS, таймаути, проксі) не тестується |
| Працює з будь-яким інструментом A1–A3 | Фікстури потрапляють у бандл тестової збірки |

---

### B5. Мок-сервер усередині тест-раннера (лише для A1)

Тест сам піднімає HTTP-сервер у своєму процесі й налаштовує відповіді під конкретний тест. Раннер і застосунок працюють на одному девайсі, тому `localhost` доступний навіть на реальних девайсах.

**iOS (XCUITest + FlyingFox):**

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

**Android (інструментальний тест + OkHttp MockWebServer):**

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

| Плюси | Мінуси |
|---|---|
| Повний контроль над відповідями в кожному тесті | **Тільки з нативними тестами (A1)** |
| Можна перевіряти, які запити застосунок відправив | Логіка моків пишеться двічі (Swift + Kotlin) |
| Працює на реальних девайсах і в фермах | |
| Ізоляція між тестами автоматична | |

---

### B6. Спільний віддалений мок-сервер або staging

Один сервер у мережі, на який ходять усі розробники та CI.

| Плюси | Мінуси |
|---|---|
| Немає локальної інфраструктури | Спільний стан: паралельні запуски й різні гілки заважають один одному |
| Працює з реальними девайсами в хмарі без тунелів | Моки на сервері розходяться з кодом конкретної гілки |
| Staging перевіряє реальну інтеграцію | Залежність від мережі та доступності сервера, тобто нестабільні тести |
| | Важко отримати конкретний крайовий випадок під окремий тест |

**Коли підходить:** як невеликий набір E2E на staging (розділ 3.1), рідше як основа для всіх UI-тестів.

---

### Стан і паралельний запуск

Цей пункт однаковий для B1–B3: якщо кілька девайсів ходять в один мок-сервер, є такі варіанти.

| Варіант | Опис | Складність |
|---|---|---|
| Моки без стану | Той самий запит завжди дає ту саму відповідь; сценарії перемикаються заголовком | Низька |
| Сервер на кожен девайс | Окремий інстанс на окремому порту (8081, 8082, …), а порт передається в застосунок аргументом запуску | Середня |
| Послідовний запуск | Без паралельності, `reset` перед кожним тестом | Низька, але повільно |

Для B4 і B5 цієї проблеми немає.

### Порівняння варіантів B

| Критерій | B1 WireMock | B2 Prism | B3 Mockoon | B4 У застосунку | B5 У раннері | B6 Віддалений |
|---|---|---|---|---|---|---|
| Сумісність з A | A1–A3 | A1–A3 | A1–A3 | A1–A3 | Лише A1 | A1–A3 |
| Одні фікстури для двох платформ | Так | Так (зі специфікації) | Так | Так (+ дубль логіки) | Ні (дубль логіки) | Так |
| Тестовий код у застосунку | Ні | Ні | Ні | Так | Ні | Ні |
| Реальні девайси в хмарі | Тунель / інстанс | Тунель / інстанс | Тунель / інстанс | Так | Так | Так |
| Сценарії під окремий тест | Так | Обмежено | Так | Так | Так | Важко |
| Ізоляція паралельних запусків | Потрібна дисципліна | Без стану | Потрібна дисципліна | Автоматично | Автоматично | Погана |
| Відповідність контракту API | Вручну / валідація | Автоматично | Вручну | Вручну | Вручну | Реальний API |

---

## 6. Рішення C — зберігання та обмін фікстурами

Окремо від вибору C: хто відповідає за актуальність фікстур? Пропозиція для обговорення: Backend (перевірка проти OpenAPI), а нові сценарії додають QA і розробники.

### C1. Окремий репозиторій + git submodule

```bash
git submodule add git@github.com:<org>/mobile-e2e.git e2e
git submodule update --remote e2e     # підтягнути нову версію
```

| Плюси | Мінуси |
|---|---|
| Явна версія (коміт), однакова в iOS та Android | Сабмодулі незручні: забуті `update`, «detached HEAD» |
| Зміни фікстур переглядаються в одному місці | Оновлювати посилання треба в обох репо |

### C2. Окремий репозиторій + git subtree

```bash
git subtree add  --prefix e2e git@github.com:<org>/mobile-e2e.git main --squash
git subtree pull --prefix e2e git@github.com:<org>/mobile-e2e.git main --squash
```

| Плюси | Мінуси |
|---|---|
| Файли — звичайна частина репо, після клонування нічого додатково робити не треба | Відправляти зміни назад складніше (`subtree push`) |
| Немає проблем сабмодулів | Історія змішується |

### C3. Версіоновані пакети

Фікстури публікуються як SPM-пакет (iOS) і Gradle/Maven-артефакт (Android) з версією, наприклад `1.4.0`.

| Плюси | Мінуси |
|---|---|
| Звичний механізм залежностей, семантичні версії | Потрібен процес публікації на два реєстри |
| Зручно, якщо фікстури потрібні всередині застосунку (B4, B5) | Для B1–B3 зайве, бо там фікстури потрібні серверу, а не застосунку |

### C4. Окремий репозиторій + клон за зафіксованим комітом

У кожному застосунку є файл `e2e.lock` з SHA коміту, а скрипт клонує репозиторій і перемикається на цей коміт.

```bash
E2E_SHA=$(cat e2e.lock)
git clone git@github.com:<org>/mobile-e2e.git .e2e 2>/dev/null || git -C .e2e fetch
git -C .e2e checkout "$E2E_SHA"
```

| Плюси | Мінуси |
|---|---|
| Прозоро, без магії сабмодулів | Власний скрипт, який треба підтримувати |
| Версія видна в PR як зміна одного рядка | |

### C5. Копія в кожному репо

| Плюси | Мінуси |
|---|---|
| Найпростіше | Фікстури неминуче розійдуться між платформами |

### Структура спільного репозиторію (для C1, C2, C4)

```
mobile-e2e/
├── flows/ або tests/        ← спільні тести (якщо A2 / A3)
│   ├── smoke/
│   ├── catalog/
│   └── subflows/
├── mocks/
│   ├── mappings/            ← правила (B1) / routes.json (B4)
│   └── __files/             ← JSON-фікстури
├── tools/                   ← wiremock-standalone.jar тощо
├── scripts/
│   ├── setup.sh             ← залежності на новому Mac
│   └── run-e2e.sh           ← запуск для ios / android
└── README.md
```

---

## 7. Рішення D — локальний запуск перед push

### Що саме запускати перед push

| Обсяг | Тривалість (орієнтовно) | Ризик |
|---|---|---|
| Тільки unit | Секунди — хвилина | UI-регресії ловить лише CI |
| Unit + smoke UI (5–10 сценаріїв) | Кілька хвилин | Баланс |
| Unit + повний UI-набір | Десятки хвилин | Люди почнуть пушити з `--no-verify` |

### Механізми

**D1. Lefthook** (конфіг у репо, швидкий, паралельні команди)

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

**D2. `core.hooksPath`** (без сторонніх інструментів)

```bash
mkdir .githooks
cp e2e/scripts/pre-push.sh .githooks/pre-push && chmod +x .githooks/pre-push
git config core.hooksPath .githooks       # кожен виконує один раз
```

**D3. pre-commit framework** (Python)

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

**D4. Без hook-а, тільки команда** (`make e2e` / `./e2e/scripts/run-e2e.sh`), а обов'язкова перевірка — у CI.

| Варіант | Плюси | Мінуси |
|---|---|---|
| D1 Lefthook | Конфіг у репо, однаковий у всіх, простий синтаксис | Сторонній інструмент (brew) |
| D2 hooksPath | Нуль залежностей | Кожен має виконати команду; логіка в bash |
| D3 pre-commit | Велика екосистема готових hook-ів | Потрібен Python; більше заточений під pre-commit |
| D4 Без hook-а | Не заважає працювати | Залежить від дисципліни |

### Приклад скрипту запуску

Той самий скрипт підходить і для pre-push, і для CI. Показано варіант A2 + B1. Для A1 крок 5 замінюється на `xcodebuild test` / `./gradlew connectedE2eAndroidTest`, для A3 — на `npx wdio`.

```bash
#!/usr/bin/env bash
# e2e/scripts/run-e2e.sh ios|android [--smoke]
set -euo pipefail

PLATFORM="$1"
E2E_DIR="$(cd "$(dirname "$0")/.." && pwd)"
TAGS=""; [[ "${2:-}" == "--smoke" ]] && TAGS="--include-tags smoke"

# 1–2. Unit-тести + E2E-білд + встановлення
if [[ "$PLATFORM" == "ios" ]]; then
  xcodebuild test -scheme App -testPlan Unit \
    -destination 'platform=iOS Simulator,name=iPhone 16' -quiet
  xcodebuild build -scheme App -configuration E2E \
    -destination 'platform=iOS Simulator,name=iPhone 16' \
    -derivedDataPath build -quiet
  for SIM in "iPhone 16" "iPhone SE (3rd generation)"; do
    xcrun simctl boot "$SIM" 2>/dev/null || true
    xcrun simctl install "$SIM" build/Build/Products/E2E-iphonesimulator/App.app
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

# 4. Тести (паралельно на двох девайсах)
maestro test "$E2E_DIR/flows" $TAGS --shard-split 2 \
  --format junit --output e2e-report.xml
```

> Альтернатива для iOS-частини: fastlane `scan` як обгортка над `xcodebuild`.

---

## 8. Рішення E — CI

Скрипти з розділу 7 переносяться без змін.

| Варіант | iOS | Android | Особливості |
|---|---|---|---|
| GitHub Actions | macOS-раннери | Linux-раннери + емулятор | Безкоштовний ліміт хвилин; macOS-хвилини дорожчі |
| Bitrise | Так | Так | Мобільна спеціалізація, готові кроки |
| Codemagic | Так | Так | Мобільна спеціалізація |
| Xcode Cloud | Так | Ні | Інтеграція з App Store Connect, лише Apple |
| Власний Mac mini (self-hosted runner) | Так | Так | Найдешевше при великому обсязі, але треба обслуговувати |

**Приклад: GitHub Actions**

```yaml
name: e2e
on: [pull_request]

jobs:
  ios:
    runs-on: macos-15
    steps:
      - uses: actions/checkout@v4
        with: { submodules: recursive }
      - uses: actions/setup-java@v4
        with: { distribution: temurin, java-version: '17' }
      - run: |
          curl -Ls "https://get.maestro.mobile.dev" | bash
          echo "$HOME/.maestro/bin" >> "$GITHUB_PATH"
      - run: ./e2e/scripts/run-e2e.sh ios
      - uses: actions/upload-artifact@v4
        if: always()
        with: { name: ios-e2e-report, path: e2e-report.xml }

  android:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with: { submodules: recursive }
      - uses: actions/setup-java@v4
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
```

**Питання для обговорення:** повний набір на кожен PR чи smoke на PR і повний у nightly.

---

## 9. Рішення F — реальні девайси та хмарні ферми

| Варіант | Нативні (A1) | Maestro (A2) | Appium (A3) | Нотатки |
|---|---|---|---|---|
| Не використовувати | — | — | — | Симулятори / емулятори в CI |
| BrowserStack App Automate | Так | Так | Так | Тунель BrowserStack Local для доступу до локального мок-сервера |
| Sauce Labs | Так | Перевірити | Так | Тунель Sauce Connect |
| AWS Device Farm | Так | Обмежено | Так | Оплата за хвилини девайса |
| Firebase Test Lab | Так (XCTest, Espresso) | Ні | Ні | Інтеграція з Firebase |
| Maestro Cloud | — | Так | — | Тільки для Maestro |

**Вплив на мокування:**
- **B4, B5** працюють у фермах без додаткових налаштувань.
- **B1–B3** потребують тунелю або мок-сервера, розгорнутого на доступному хості (окремий інстанс на кожен запуск).
- **B6** працює, але з усіма його мінусами.

Усі ферми платні. Для реальних iOS-девайсів потрібні підписані білди.

---

## 10. Дорожня карта: етапи і вартість

> Ціни — з офіційних сторінок станом на кінець 2026 року, у USD, без податків. Перед рішенням варто звірити їх ще раз, бо тарифи змінюються.

### Етап 1 — тільки локально (старт)

Усе працює на Mac розробників і QA. Перед `git push` hook запускає скрипт:

```
білд → unit-тести → UI-тести (на моках, 1–2 симулятори / емулятори) → якщо все зелене → push
```

| | iOS | Android |
|---|---|---|
| Де працює | Xcode + iOS Simulator | Android Studio + емулятор (на тому ж Mac) |
| Що потрібно | Скрипт, hook (розділ 7), обраний інструмент A і мок-сервер B | Те саме |
| **Вартість** | **$0** (усі інструменти безкоштовні) | **$0** |
| Мінуси | Займає час на машині розробника; результат ніде не зберігається; можна обійти через `--no-verify` | Те саме |

### Етап 2 — CI (автоматичний запуск на кожен PR / merge)

Ті самі скрипти, але на серверах. Варіанти:

| Варіант | iOS | Android | Безкоштовно | Платно |
|---|---|---|---|---|
| **GitHub Actions (хмарні раннери)** | macOS-раннер | Linux-раннер + емулятор | Публічні репозиторії — безкоштовно. Приватні — включений щомісячний ліміт хвилин, але macOS-хвилини списуються в 10 разів швидше | macOS ≈ **$0.062/хв**, Linux ≈ **$0.006/хв** |
| **GitHub Actions + власний Mac (self-hosted runner)** | Так | Так | Хвилини безкоштовні | Лише вартість Mac mini (одноразово) + його обслуговування |
| **Xcode Cloud** | Так | **Ні** | **25 compute-годин/місяць** входять у членство Apple Developer Program | 100 год — $49.99/міс, 250 год — $99.99/міс, 1000 год — $399.99/міс |
| **Codemagic** | Так | Так | 500 macOS-хвилин/міс — **лише для особистого акаунта**, для Team безкоштовних хвилин немає | macOS M2 ≈ **$0.095/хв**, Linux ≈ **$0.045/хв**; є річний план з необмеженими хвилинами |
| **Bitrise** | Так | Так | Перевірити актуальний безкоштовний план | Підписка з пакетами білдів / хвилин |

**Орієнтовний розрахунок для GitHub Actions** (один прогін UI-тестів ≈ 15 хв, 10 прогонів на день, 22 робочі дні = 3 300 хв/міс на платформу):

| | Розрахунок | ≈ на місяць |
|---|---|---|
| iOS (macOS-раннер) | 3 300 × $0.062 | **≈ $205** |
| Android (Linux-раннер) | 3 300 × $0.006 | **≈ $20** |
| Xcode Cloud (безкоштовні 25 год) | 25 год = 1 500 хв ≈ 100 прогонів по 15 хв | **$0**, якщо вкладатися в ліміт |

**Як здешевити:**
- на PR запускати лише smoke, повний набір — у nightly;
- Android гнати на Linux (у 10 разів дешевше за macOS);
- iOS — Xcode Cloud у межах безкоштовних 25 годин або власний Mac mini як self-hosted runner;
- варто перевірити програми знижок GitHub та інших сервісів (для open source, стартапів тощо).

### Етап 3 — реальні девайси (опційно)

| Варіант | iOS | Android | Безкоштовно | Платно |
|---|---|---|---|---|
| **Firebase Test Lab** | Лише нативні XCTest | Нативні тести (Espresso / Compose) | Безкоштовний план: щодня 5 запусків на фізичних і 10 на віртуальних девайсах | $5/год за фізичний девайс, $1/год за віртуальний |
| **BrowserStack App Automate** | Так | Так | Пробний період | Від ≈ **$199/міс за 1 паралельний потік** (річна оплата) |
| **Maestro Cloud** | Так | Так | CLI і Studio безкоштовні (на своїх девайсах) | **$250/девайс/міс** |
| **Sauce Labs, AWS Device Farm** | Так | Так | Пробні періоди | Похвилинна оплата або підписка, уточнити |

На цьому етапі **платно майже все**. Розумний підхід — 1 nightly-прогін на 2–4 популярних девайсах, а не кожен PR.

### Підсумок по етапах

| Етап | Що отримуємо | Вартість |
|---|---|---|
| 1. Локально | Тести перед push, без інфраструктури | $0 |
| 2. CI | Автоматична перевірка кожного PR, історія результатів | $0 (Xcode Cloud ліміт / self-hosted / публічний репо) → ≈ $20–250/міс (хмарні раннери) |
| 3. Реальні девайси | Перевірка на справжньому залізі | ≈ $200–500+/міс або оплата за години |

---

## 11. Сумісність варіантів між собою

| | B1 WireMock | B2 Prism | B3 Mockoon | B4 У застосунку | B5 У раннері | B6 Віддалений |
|---|---|---|---|---|---|---|
| **A1 Нативні** | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| **A2 Maestro** | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |
| **A3 Appium** | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ |

| | C1 Submodule | C2 Subtree | C3 Пакети | C4 Lock-файл |
|---|---|---|---|---|
| **B1–B3** (фікстури потрібні серверу) | ✅ | ✅ | ⚠️ зайва складність | ✅ |
| **B4–B5** (фікстури потрібні застосунку / тестам) | ✅ | ✅ | ✅ | ✅ |

---

## 12. Готові комбінації

Кілька повних наборів, щоб на дзвінку було легше порівнювати.

### Комбінація 1 — «Повністю нативно»

**A1 + B5 (або B4) + C1 + D1 + GitHub Actions**

- iOS пише XCUITest, Android — Compose UI Test / Espresso.
- Моки всередині тестового процесу на кожній платформі; JSON-фікстури спільні через сабмодуль.
- Сильні сторони: швидкість, контроль, працює в усіх фермах.
- Слабкі сторони: кожен сценарій пишеться двічі, покриття розходиться.

### Комбінація 2 — «Спільні YAML-сценарії»

**A2 Maestro + B1 WireMock + C1 + D1 + GitHub Actions**

- Один набір флоу і один мок-сервер для обох платформ, усе в репо `mobile-e2e`.
- Сильні сторони: один сценарій на фічу, низький поріг входу, мінімум коду.
- Слабкі сторони: black-box, менше контролю, для реальних девайсів у хмарі потрібен тунель.

### Комбінація 3 — «Спільні тести кодом»

**A3 Appium + WebdriverIO + B1 WireMock (або B2 Prism) + C1 + D1 + GitHub Actions**

- Один набір тестів на TypeScript, Page Object, повна мова програмування.
- Сильні сторони: гнучкість, найширша підтримка ферм, стандарт індустрії.
- Слабкі сторони: повільніше, більше інфраструктури, вищий поріг входу.

### Комбінація 4 — «Гібрид»

**A1 для фіч + A2 (або A3) для спільної регресії + B4 (працює з обома) + C1**

- Розробники пишуть нативні тести, спільний набір покриває ключові сценарії на обох платформах.
- Сильні сторони: кожен інструмент там, де він сильний; моки в застосунку працюють і для нативних, і для спільних тестів.
- Слабкі сторони: більше правил і підтримки.

### Комбінація 5 — «Контракт-орієнтована»

**A2 або A3 + B2 Prism з OpenAPI + C1 (специфікація в спільному репо)**

- Моки генеруються зі специфікації бекенду, тому розходження з API мінімальні.
- Сильні сторони: Backend автоматично «володіє» моками.
- Слабкі сторони: потрібна якісна специфікація з прикладами; менш гнучкі сценарії.

### Порівняння комбінацій

| Критерій | 1 Нативно | 2 Maestro | 3 Appium | 4 Гібрид | 5 Контракт |
|---|---|---|---|---|---|
| Сценаріїв на фічу | 2 | 1 | 1 | 1–2 | 1 |
| Час на старт | Низький | Низький | Середній | Середній | Залежить від OpenAPI |
| Хто пише | Розробники | Усі | QA Automation | Усі | Усі |
| Швидкість виконання | ★★★ | ★★☆ | ★☆☆ | ★★☆ | ★★☆ |
| Гнучкість | ★★★ | ★☆☆ | ★★★ | ★★★ | ★☆☆ |
| Підтримка моків | Двічі | Один раз | Один раз | Двічі (логіка) | Майже автоматично |
| Реальні девайси в хмарі | Просто | Тунель | Тунель | Просто | Тунель |
| Кількість інструментів | Мало | Мало | Більше | Найбільше | Мало |

---

## 13. Веб (сайт): як це може виглядати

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

**CI:** веб-тести працюють на Linux-раннерах, тому це найдешевша частина (див. розділ 10).

---

## 14. Питання для дзвінка

**Люди та процес**
1. Хто пише UI-тести: розробники, QA чи всі?
2. Чи готові ми писати кожен сценарій двічі (iOS + Android)?
3. Хто відповідає за актуальність моків і фікстур?

**Технічні**
4. Чи є в бекенду OpenAPI-специфікація і наскільки вона актуальна (від цього залежить B2)?
5. Чи допустимий тестовий код у застосунку (у конфігурації E2E) — від цього залежить B4?
6. Чи потрібні реальні девайси і хмарні ферми, і коли?
7. Чи є WebView / гібридні екрани (важливо для вибору A)?
8. Чи однакові вже ідентифікатори елементів на обох платформах?

**Процес запуску**
9. Що запускаємо перед push: unit, smoke чи все?
10. Hook обов'язковий чи достатньо CI?
11. Повний набір на кожен PR чи в nightly?

**Ресурси**
12. Бюджет на CI-хвилини (macOS) і ферми?
13. Скільки часу готові вкласти в старт?

---

## 15. Як перейти від обговорення до рішення

1. **Дзвінок:** пройти питання з розділу 14, звузити вибір до 1–2 комбінацій.
2. **Пілот (1–2 тижні):** реалізувати 3–5 однакових сценаріїв (зокрема фільтр каталогу з цього документа) в кожній обраній комбінації на обох платформах.
3. **Порівняти за фактами:** час на написання, час виконання, стабільність (кількість нестабільних падінь на 10 запусків), зручність підтримки, складність налаштування.
4. **Рішення і фіксація:** записати обраний підхід і причини (ADR).
5. **Незалежно від вибору можна почати одразу:**
   - домовленість про ідентифікатори `screen_element` і проставлення їх на ключових екранах;
   - конфігурація E2E на обох платформах;
   - спільний репозиторій `mobile-e2e` для фікстур;
   - перелік 5–10 ключових сценаріїв для smoke-набору.
