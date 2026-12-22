# Scripts for an Android project: checks, tests on a device, Maestro

**English** · [Українська](README.uk.md)

> **These are generic tools, not part of a particular project.**
> The names in the examples are invented; everything that depends on the project is set in the config.

Four scripts that a person, CI and an AI agent run the same way.
The scripts are the same in every project and are updated in one place; what differs is written in one config file of the project.

## In short

- One command, `verify.sh`, answers whether the change can go to review.
- One config per project; the scripts are not edited.
- A step the project has not set up is marked as skipped, not as passed.
- Tests never choose a phone or one of several devices by themselves.
- A green Gradle build in which no test ran is a failure.
- Written for bash 3.2, which macOS ships; Python 3 is needed only for the self-test.

## What is in the folder

| File | What it does |
|---|---|
| [verify.sh](verify.sh) | The fast gate without a device: the project's own checks, Gradle, the contents of the release package, a summary |
| [check-apk.sh](check-apk.sh) | Checks that debug-only code is absent from the release package; `--self-test` |
| [device-tests.sh](device-tests.sh) | The instrumented tests on a running device |
| [maestro.sh](maestro.sh) | Installs the debug package and runs the Maestro flows with a pinned Maestro |
| [common.sh](common.sh) | Shared code: loading the config, defaults, the choice of a device, evidence of a failure |
| [config.example.sh](config.example.sh) | An example config with every setting explained |

## How to add it

[Connect the project](../../docs/process/connect-a-project.md) with the `android` module.
It copies the scripts and creates `android-tools.config` in the root.
The config belongs to the project, and updates never touch it.

Then fill in the config and run the gate:

```bash
scripts/handbook/android/verify.sh
```

A config of a project with its own guard and a test override looks like this:

```bash
ANDROID_CHECKS=(
    "scripts/check-boundaries.sh --self-test"
    "scripts/check-boundaries.sh"
)
ANDROID_GRADLE_ARGS="--offline --console=plain"
ANDROID_GRADLE_TASKS="ktlintCheck lint test assembleDebug assembleRelease"
ANDROID_DEBUG_ONLY=("debug.server.url")
```

Any setting except the lists can be changed for one run: `ANDROID_GRADLE_TASKS="lint" scripts/handbook/android/verify.sh`.

### If the project already has such scripts

Keep the file names that people, CI and documents already use, and make each file call the module:

```bash
#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
exec scripts/handbook/android/verify.sh "$@"
```

Before you delete the old script, break something on purpose and make sure that the new one catches it too.

## The scripts one by one

### verify.sh

It runs everything to the end and prints a table, so one run shows all the problems.
If the build failed, the release package is not checked: a package from an earlier build says nothing about the new code.

### check-apk.sh

Test overrides are convenient in a debug build and dangerous in a release one.
List their texts in `ANDROID_DEBUG_ONLY`: each must be in the debug package and must be absent from the release one.
The first half matters as much as the second: if somebody renames the text, the check says so instead of passing forever.

### device-tests.sh

> **The tests install the app and then remove it together with its data.**
> Use an emulator, not a phone with data you need.

One running emulator is chosen by itself.
With several devices, or with a phone, name the device:

```bash
ANDROID_SERIAL=emulator-5554 scripts/handbook/android/device-tests.sh
```

Gradle can print `BUILD SUCCESSFUL` even when the app was not installed and none of its tests ran.
That is why the script reads the reports and fails when one of them has zero tests.

After a failure the screen and the end of the log are in `build/emulator-artifacts`; in CI upload this folder as an artifact.

### maestro.sh

Set an exact version and the SHA-256 of its `maestro.zip`.
The script downloads it once into `build/maestro` and refuses a file with another checksum.
It installs the debug package that `verify.sh` built and writes a JUnit report into `build/maestro-results`.

To run one flow:

```bash
scripts/handbook/android/maestro.sh maestro/flows/login.yaml
```

A flow gets test data from files through `ANDROID_MAESTRO_FILES`, encoded in Base64, so the app has to decode it.

## If something goes wrong

| Message | Cause and fix |
|---|---|
| `adb is not found` | Install Android platform-tools or set `ANDROID_HOME` |
| `No device is ready` | Start an emulator and wait until it has booted |
| `Several devices are ready` | Choose one with `ANDROID_SERIAL` |
| `… is not an emulator` | A phone is connected: start an emulator, or name the phone if its data is not needed |
| `no test ran, although Gradle succeeded` | Usually the app was not installed; look for `INSTALL_FAILED` in the output. Another signature is cured by removing the old app from the device |
| `… does not contain …: was the text renamed?` | The text from `ANDROID_DEBUG_ONLY` is no longer in the code: update the config |
| `The checksum of Maestro does not match` | The version was changed without its SHA-256, or the download was replaced: compare it with the release page of Maestro |
