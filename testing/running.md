# Запуск: перед push, у CI, на реальних девайсах (рішення D, E, F)

[← До огляду](README.md) · Приклади написано для вигаданого застосунку [Demo Shop](demo-shop.md).

Тут же — етапи впровадження і вартість кожного з них.

## Рішення D — локальний запуск перед push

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

Той самий скрипт підходить і для pre-push, і для CI.
Показано варіант A2 + B1.
Для A1 крок 5 замінюється на `xcodebuild test` / `./gradlew connectedE2eAndroidTest`, для A3 — на `npx wdio`.
Для гібрида (нативні тести + Maestro) див. [як запускати гібрид і отримати один звіт](ui-tools.md#як-запускати-гібрид-і-отримати-один-звіт).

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

## Рішення E — CI

Скрипти з [рішення D](#рішення-d--локальний-запуск-перед-push) переносяться без змін.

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

## Рішення F — реальні девайси та хмарні ферми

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

## Дорожня карта: етапи і вартість

> Ціни — з офіційних сторінок станом на кінець 2026 року, у USD, без податків. Перед рішенням варто звірити їх ще раз, бо тарифи змінюються.

### Етап 1 — тільки локально (старт)

Усе працює на Mac розробників і QA. Перед `git push` hook запускає скрипт:

```
білд → unit-тести → UI-тести (на моках, 1–2 симулятори / емулятори) → якщо все зелене → push
```

| | iOS | Android |
|---|---|---|
| Де працює | Xcode + iOS Simulator | Android Studio + емулятор (на тому ж Mac) |
| Що потрібно | Скрипт, hook (рішення D), обраний інструмент A і мок-сервер B | Те саме |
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
