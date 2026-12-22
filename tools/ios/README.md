# Scripts for an iOS project: build, tests, rules, layer boundaries

**English** · [Українська](README.uk.md)

> **These are generic tools, not part of a particular project.**
> The project, scheme and folder names in the examples are invented; everything that depends on the project is set in the config.

Seven scripts that a person, CI and an AI agent run the same way.
Each does one thing predictably: a fixed simulator, a log on disk, a clear exit code.
Together they give a mechanical Definition of Done: one command after which it is clear whether the change can go to review.

Why checks should be programs and not only rules in text is explained in the [section on AI-assisted development](../../docs/ai/README.md#checks-that-check-themselves).

## In short

- One config per project; the scripts are not edited.
- The simulator is always chosen by UDID, not by name.
- Warnings are split into "ours" and "foreign"; ours must be zero.
- The rules check only added lines, so they can be introduced into an old project without a mass fix.
- Layer boundaries are described in a rules file, not in the script's code.
- Every check has a `--self-test`: a guard that does not catch a deliberate violation guarantees nothing.
- A step the project has no tool for is marked as skipped, not as passed.
- Written for bash 3.2, which macOS ships: nothing needs to be installed.

## What is in the folder

| File | What it does |
|---|---|
| [config.example.sh](config.example.sh) | An example config: project or workspace, scheme, simulator, DerivedData, "foreign" warnings |
| [common.sh](common.sh) | Shared code: repository root, loading the config, defaults |
| [simulator.sh](simulator.sh) | Finds a simulator and returns its UDID; a running iPhone first |
| [build.sh](build.sh) | A signed build for the simulator, the log to a file, the path to the `.app` |
| [classify-warnings.sh](classify-warnings.sh) | Splits the log's warnings into ours and foreign; fails if ours are above zero |
| [test.sh](test.sh) | Tests on one simulator without parallel clones, a short summary, the log path |
| [check-diff.sh](check-diff.sh) | Rules on added lines; `--base <ref>` for the whole branch; `--self-test` |
| [check-diff.rules](check-diff.rules) | Example rules: secrets, `print`, placeholder data, `try!`, `as!`, deprecated APIs |
| [check-layers.sh](check-layers.sh) | Layer boundary guard: forbidden imports and lines per folder; `--self-test` |
| [layers.rules](layers.rules) | Example boundaries for Domain, Data, Features, DesignSystem |
| [verify.sh](verify.sh) | Everything in order, with a summary table |

## How to add it

The short way is [connecting the project](../../docs/process/connect-a-project.md) with the `ios` module: it does steps 1–3 and brings updates later.
By hand:

1. Copy the folder into the repository, for example into `scripts/ios/`.
2. Copy `config.example.sh` to the root as `ios-tools.config` and set the project and the scheme.
3. Copy `check-diff.rules` and `layers.rules` to the root and adapt them to your project: folders, modules, rules.
4. Make sure the checks work:

```bash
scripts/ios/check-diff.sh --self-test
scripts/ios/check-layers.sh --self-test
scripts/ios/verify.sh
```

Any config variable can be overridden for one run: `IOS_SIMULATOR="iPhone Air" scripts/ios/test.sh`.
Another environment is built the same way: `IOS_SCHEME=Prod IOS_CONFIGURATION=Release scripts/ios/build.sh`.

## The scripts one by one

### simulator.sh: a UDID instead of a name

`-destination 'name=iPhone 17'` leaves the choice of the iOS version to `xcodebuild` itself.
It takes the newest installed iOS, and if the needed iPhone exists only on an older one, the build fails with "no device found" although the device is there.
So the scripts always pass `id=<UDID>`.

If `IOS_SIMULATOR` is not set, an already running iPhone is taken: no second simulator starts, and the person sees the tests on the one that is open.
The output shows both the device and the iOS version: `iPhone 17 on iOS 27.2`.

### build.sh: a signed build

A simulator build without signing (`CODE_SIGNING_ALLOWED=NO`) works, but the app has no `application-identifier`.
Then it cannot read from the Keychain what the version built in Xcode stored there, and it looks as if the user has signed out.
This is easy to mistake for a sign-in bug, so the script builds with signing, like Xcode.

DerivedData lives outside the repository: otherwise Git clients and indexers walk through thousands of dependency files.

### classify-warnings.sh: zero warnings of our own

The "zero warnings" rule does not work if some warnings come from code the team cannot change: macro expansions, generated files, dependencies.
The script splits warnings by the `IOS_FOREIGN_WARNINGS` pattern and fails only if there are warnings of our own.
Foreign ones are counted and shown as a number, so their growth is visible too.

### test.sh: predictable runs

- **No parallel testing.** Parallel runs clone the simulator, and a clone crashing looks like a failed test.
- **The full log goes to a file.** The path is printed at the end, so the reason for a failure can be read again without running the tests again.
  This matters especially for an agent: a rerun costs minutes.
- **A short summary** from the Swift Testing and XCTest lines, and on failure a list of the failed tests.
- Extra arguments go to `xcodebuild`: `test.sh -only-testing:MyAppTests/CartTests`.
- **Everything in the scheme's test action runs, UI tests included.** On a real project 139 unit tests passed in a quarter of a second, and 12 UI tests in 4.5 minutes.
  For a quick check before review, set a separate scheme with only unit tests in `IOS_TEST_SCHEME` or pass `-skip-testing:MyAppUITests`; leave the UI tests to CI.

### check-diff.sh: rules on added lines

A "no `print`" rule cannot be introduced into a project that already has two hundred of them: the check would fail until someone fixes them all.
`check-diff.sh` reads only the lines the change adds, so a new rule works from day one, and the old code is fixed gradually.

The rule format:

```
level :: regex :: message :: example [:: path regex to skip]
error :: (^|[^A-Za-z_.])(print|debugPrint|NSLog)\( :: use the logger instead of print or NSLog :: print("token:", token) :: Tests/
```

- `example` is required: `--self-test` checks that every rule catches its example, that the exception marker works and that a clean line passes.
- A line that has to break a rule is marked with `// check-diff:allow — reason`: the exception is visible in review instead of being hidden in configuration.
- Secrets and signing files (`.p12`, `.mobileprovision`, `.jks`, `.env`) are always checked, regardless of the rules file.
- Without arguments, the script reads uncommitted changes together with new files, and with `--base origin/main` the whole branch.

### check-layers.sh: boundaries the compiler does not see

While the app is one target, nothing stops a screen from importing the data layer or creating a repository directly.
The compiler lets it through, and half a year later the layers have stuck together.

```
import  :: MyApp/Domain   :: UIKit|SwiftUI|Combine :: Domain must not depend on a UI framework :: import SwiftUI
pattern :: MyApp/Features :: [A-Za-z]+(Repository|APIClient)\( :: a feature must not create a repository; inject a use case :: let repository = CartRepository()
```

- `import` forbids importing modules in a folder, including `@testable import` and `import struct X.Y`.
- `pattern` forbids lines by a regular expression.
- A rule that points to a folder that does not exist is an error: after a folder rename the guard would otherwise silently stop guarding anything.
- The exception marker is `// layers:allow — reason`.

When the modules move into separate Swift packages, most `import` rules become unnecessary: the compiler will check them.
The `pattern` rules stay, because the compiler does not know that a view model must not create a repository.

### verify.sh: one command before review

```
=== Summary ===
Layer guard self-test                PASS
Layer boundaries                     PASS
check-diff self-test                 PASS
Rules on added lines                 PASS
SwiftLint                            SKIP (no .swiftlint.yml)
Build, zero warnings in our code     PASS
Tests                                PASS
verify: passed
```

The order is deliberate: first the guards prove they work, then the cheap checks, then the build and the tests.
If a guard itself is broken, its "passed" means nothing, and it is better to learn that before minutes of building.

A skipped step is marked `SKIP` with a reason.
"Passed" and "not checked" are different things, and the summary has to tell them apart.

## With an agent and in CI

The same scripts work in three places:

| Where | How |
|---|---|
| A person | `scripts/ios/verify.sh` before handing the change over to review |
| An AI agent | The scripts in `allow`, bare `xcodebuild` in `ask`, `check-diff.sh` in a `Stop` hook, `verify.sh` in a `/verify` command — see the [recipes](../../docs/ai/recipes.md) |
| CI | The same `verify.sh` on a macOS runner; `--base origin/main` for the whole PR branch |

An example GitHub Actions step:

```yaml
- name: Verify
  run: scripts/ios/verify.sh --base origin/${{ github.base_ref }}
  env:
    IOS_SIMULATOR: "iPhone 17"
```

`--base` in CI needs the branch history: set `fetch-depth: 0` in `actions/checkout`.

## A new project

[spec-to-project](https://github.com/dsprogramming/spec-to-project) creates a building Xcode project from a Markdown specification: targets, tests, a scheme, documentation.
These scripts can be put into such a project right after generation, and the checks work from the first commit.

## Live examples

| Project | What to look at there |
|---|---|
| [RouteReady](https://github.com/dsprogramming/swiftui-uikit-server-driven-onboarding-claude-code) | A guard with 11 invariants and `--self-test`, `verify.sh` as a release gate, choosing the simulator by UDID |
| [RestaurantReservation](https://github.com/dsprogramming/claude-code-swiftui-ddd-restaurant-reservation) | The layer boundary guard as a hook and as a build phase |
| [Pagination & Async Images](https://github.com/dsprogramming/swiftui-pagination-async-images) | A full check with warning classification for Codex CLI |

## Common mistakes

| Mistake | Better |
|---|---|
| `-destination 'name=iPhone 17'` | A UDID through `simulator.sh` |
| A build without signing for running on the simulator | Signing, as in Xcode; without signing only for CI, where the app is not launched |
| "Zero warnings" together with macro warnings | Split into ours and foreign |
| A new rule on all the code of an old project | A rule on added lines |
| Layer boundaries written only in a document | A rules file and a guard with `--self-test` |
| A skipped check shown as "passed" in the summary | A separate `SKIP` status with a reason |
| Tests are rerun to see the error again | The path to the full log at the end of the output |
