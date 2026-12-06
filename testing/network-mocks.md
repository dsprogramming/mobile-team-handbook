# Мокування мережі (рішення B)

[← До огляду](README.md) · Приклади написано для вигаданого застосунку [Demo Shop](demo-shop.md).

Як записати й очистити самі фікстури, описано в [fixtures.md](fixtures.md#запис-і-очищення-фікстур).


## B1. WireMock: окремий мок-сервер на машині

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

## B2. Prism: моки, згенеровані з OpenAPI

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

## B3. Mockoon: мок-сервер з GUI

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

## B4. Стаби всередині застосунку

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

## B5. Мок-сервер усередині тест-раннера (лише для A1)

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

## B6. Спільний віддалений мок-сервер або staging

Один сервер у мережі, на який ходять усі розробники та CI.

| Плюси | Мінуси |
|---|---|
| Немає локальної інфраструктури | Спільний стан: паралельні запуски й різні гілки заважають один одному |
| Працює з реальними девайсами в хмарі без тунелів | Моки на сервері розходяться з кодом конкретної гілки |
| Staging перевіряє реальну інтеграцію | Залежність від мережі та доступності сервера, тобто нестабільні тести |
| | Важко отримати конкретний крайовий випадок під окремий тест |

**Коли підходить:** як невеликий набір E2E на staging (див. [види тестів](ui-tools.md#види-тестів)), рідше як основа для всіх UI-тестів.

---

## Стан і паралельний запуск

Цей пункт однаковий для B1–B3: якщо кілька девайсів ходять в один мок-сервер, є такі варіанти.

| Варіант | Опис | Складність |
|---|---|---|
| Моки без стану | Той самий запит завжди дає ту саму відповідь; сценарії перемикаються заголовком | Низька |
| Сервер на кожен девайс | Окремий інстанс на окремому порту (8081, 8082, …), а порт передається в застосунок аргументом запуску | Середня |
| Послідовний запуск | Без паралельності, `reset` перед кожним тестом | Низька, але повільно |

Для B4 і B5 цієї проблеми немає.

## Порівняння варіантів B

| Критерій | B1 WireMock | B2 Prism | B3 Mockoon | B4 У застосунку | B5 У раннері | B6 Віддалений |
|---|---|---|---|---|---|---|
| Сумісність з A | A1–A3 | A1–A3 | A1–A3 | A1–A3 | Лише A1 | A1–A3 |
| Одні фікстури для двох платформ | Так | Так (зі специфікації) | Так | Так (+ дубль логіки) | Ні (дубль логіки) | Так |
| Тестовий код у застосунку | Ні | Ні | Ні | Так | Ні | Ні |
| Реальні девайси в хмарі | Тунель / інстанс | Тунель / інстанс | Тунель / інстанс | Так | Так | Так |
| Сценарії під окремий тест | Так | Обмежено | Так | Так | Так | Важко |
| Ізоляція паралельних запусків | Потрібна дисципліна | Без стану | Потрібна дисципліна | Автоматично | Автоматично | Погана |
| Відповідність контракту API | Вручну / валідація | Автоматично | Вручну | Вручну | Вручну | Реальний API |
