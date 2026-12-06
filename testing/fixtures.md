# Фікстури: запис, очищення і зберігання (рішення C)

[← До огляду](README.md) · Приклади написано для вигаданого застосунку [Demo Shop](demo-shop.md).

## Запис і очищення фікстур

Фікстури не пишуть руками з нуля.
Їх записують зі staging, прибирають токени й особисті дані, перевіряють на секрети і лише тоді комітять.

```
запис зі staging → очищення → перевірка на секрети → PR у mobile-e2e → коміт
```

### Крок 1. Запис

| Інструмент | Як працює | Що виходить | Коли підходить |
|---|---|---|---|
| **WireMock, режим запису** | WireMock стає проксі між застосунком і staging і зберігає кожну пару «запит — відповідь» | Готові `mappings/` і `__files/` у форматі WireMock | Моки на WireMock (B1); найкоротший шлях |
| **mitmproxy** (`mitmdump` + скрипт) | Проксі на Mac, через який ходить симулятор чи емулятор; скрипт на Python зберігає відповіді потрібних ендпойнтів | JSON-файли в будь-якому форматі | Будь-який варіант моків (B1–B5); запис можна автоматизувати |
| **Proxyman / Charles** | GUI-проксі; сесію експортують у HAR | HAR-файл, який скрипт перетворює на фікстури | Разово зняти кілька відповідей руками |
| **Prism** (B2) | Нічого не записує: відповіді беруться з прикладів у OpenAPI | — | Є якісна специфікація з прикладами |

**WireMock.**
Застосунок у конфігурації E2E ходить на `http://localhost:8080`, а WireMock пересилає запити на staging і запам'ятовує відповіді.

```bash
java -jar wiremock-standalone.jar --port 8080 \
  --proxy-all https://staging.example.com \
  --record-mappings --root-dir mocks
```

Після цього QA чи розробник проходить сценарій у застосунку, і в `mocks/` з'являються файли.
Новіші версії мають ще запис через admin API (`/__admin/recordings/start` і `/stop`) та команду `wiremock record` у WireMock CLI; актуальні прапорці варто звірити з документацією.
У налаштуваннях запису вкажіть, які заголовки зберігати (`captureHeaders`), щоб `Authorization` і `Cookie` взагалі не потрапляли у файли.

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

### Крок 2. Очищення

| Що прибрати | Де трапляється | На що замінити |
|---|---|---|
| Токени доступу й оновлення, cookies | Заголовки `Authorization`, `Set-Cookie`, відповіді входу | `test-access-token`, `test-refresh-token` |
| Телефони, email, імена | Профіль, замовлення | `380000000000`, `user@example.com`, «Тест Користувач» |
| Адреси, координати, платіжні дані | Доставка, оплата | Вигадані значення |
| Внутрішні хости | Посилання на зображення і файли | `http://localhost:8080/...` |
| Дати й ID, що змінюються | `created_at`, `order_id` | Стабільні значення, щоб тести не залежали від часу |

Очищення робить один скрипт, який можна запускати повторно після кожного запису:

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

Список ключів у `REPLACE_KEYS` доповнюють під свій API.

### Крок 3. Перевірка перед комітом

У репозиторії `mobile-e2e` хук перевіряє, що фікстури вже очищені і що в коміті немає секретів:

```yaml
# lefthook.yml у mobile-e2e
pre-commit:
  commands:
    sanitized:
      run: python3 scripts/sanitize.py mocks/__files && git diff --exit-code mocks/__files
    secrets:
      run: gitleaks git --pre-commit --staged --redact
```

- Якщо `sanitize.py` щось змінив, коміт зупиняється: значить, файли не очистили.
- [gitleaks](https://github.com/gitleaks/gitleaks) шукає токени, ключі й JWT; ту саму перевірку запускають і в CI цього репозиторію.
- Фікстури йдуть через PR, і рев'юер дивиться на diff JSON так само уважно, як на код.
- Якщо справжній токен усе ж потрапив у коміт, мало видалити його з історії: тестову сесію треба завершити, а пароль тестового акаунта змінити.

### Правила

- Записують лише з тестових акаунтів на staging, ніколи з продакшену чи особистих акаунтів.
- Фікстура мінімальна: у списку лишають 2–5 елементів, потрібних тесту.
- Назва файлу каже, що всередині: `products_toys_100_500.json`, `products_empty.json`, `products_500.json`.
- У `README.md` репозиторію або поруч із файлом пишуть, з якого середовища й коли записано.
- Коли бекенд змінює відповідь, фікстуру перезаписують тим самим скриптом, а не правлять руками.

### Що обрати

Для [рекомендованої комбінації](README.md#рекомендація-станом-на-кінець-2026) достатньо WireMock у режимі запису, `sanitize.py` і gitleaks у хуку.
mitmproxy потрібен, коли моки не на WireMock або коли треба записати трафік з реального девайса.

---

## Де зберігати фікстури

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
