#!/usr/bin/env python3
"""Runs the scripts of tools/android in a throwaway project with a made-up Gradle, adb and Maestro.

CI has no Android SDK here, so this proves the decisions of the scripts rather than a real build:
a failed step fails the gate, an unset step is skipped, the right device is chosen, and a wrong download is refused.

Usage: python3 ci/check_android_tools.py
"""

import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "tools/android"
GRADLE = """#!/bin/bash
echo "gradle $* serial=${ANDROID_SERIAL:-}" >> calls
if [[ -f tests ]]; then
    mkdir -p app/build/outputs/androidTest-results/connected
    echo "<testsuites tests=\\"$(cat tests)\\" failures=\\"0\\">" > app/build/outputs/androidTest-results/connected/TEST-a.xml
fi
[[ ! -f gradle-fails ]]
"""
ADB = """#!/bin/bash
if [[ "$1" == devices ]]; then echo "List of devices attached"; cat "$FAKE/devices"; exit 0; fi
echo "adb $* serial=${ANDROID_SERIAL:-}" >> "$FAKE/calls"
"""
MAESTRO = """#!/bin/bash
echo "maestro $*" >> calls
[[ ! -f maestro-fails ]]
"""


def script(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755)


def package(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("classes.dex", text)


def main():
    failed = []
    with tempfile.TemporaryDirectory() as temp:
        # A space in the path is ordinary on a developer's computer.
        root, fake = Path(temp).resolve() / "my shop", Path(temp).resolve() / "bin"
        root.mkdir()
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        shutil.copytree(TOOLS, root / "scripts/android")
        script(root / "gradlew", GRADLE)
        script(fake / "adb", ADB)
        calls, devices, config = root / "calls", fake / "devices", root / "android-tools.config"
        (fake / "calls").symlink_to(calls)
        environment = {**os.environ, "PATH": f"{fake}{os.pathsep}{os.environ['PATH']}", "FAKE": str(fake)}
        for name in [n for n in environment if n.startswith(("ANDROID_", "MAESTRO_"))]:
            del environment[name]

        def run(name, *args, **extra):
            calls.write_text("")
            result = subprocess.run(["/bin/bash", str(root / "scripts/android" / name), *args], cwd=root, capture_output=True, text=True,
                                    env={**environment, **extra})
            return result.returncode, result.stdout + result.stderr, calls.read_text()

        def expect(name, condition):
            if not condition:
                failed.append(name)

        code, text, log = run("verify.sh")
        expect("the gate works without a config", code == 0 and "gradle --console=plain lint test assembleDebug" in log)
        expect("steps that are not set up are skipped", text.count("SKIP") == 2)

        config.write_text('ANDROID_CHECKS=("test -f gradlew" "test \'a b\' = \'a b\'")\nANDROID_GRADLE_ARGS="--offline"\nANDROID_DEBUG_ONLY=("debug.key")\n')
        package(root / "app/build/outputs/apk/debug/app-debug.apk", "debug.key")
        package(root / "app/build/outputs/apk/release/app-release.apk", "clean")
        code, text, log = run("verify.sh")
        expect("a full gate passes", code == 0 and "SKIP" not in text and "gradle --offline lint" in log)

        log = run("verify.sh", ANDROID_GRADLE_ARGS="--info -Pname=a", ANDROID_CHECKS="false")
        expect("a value for one run wins over the config", log[0] == 0 and "gradle --info -Pname=a lint" in log[2])

        (root / "gradle-fails").touch()
        code, text, _ = run("verify.sh")
        expect("a failed build fails the gate", code == 1 and "FAIL   Gradle" in text)
        expect("an old package is not checked after a failed build", "the build failed" in text)
        (root / "gradle-fails").unlink()

        package(root / "app/build/outputs/apk/release/app-release.apk", "debug.key")
        expect("debug code in the release fails the gate", run("verify.sh")[0] == 1)

        config.write_text('ANDROID_CHECKS=("false" "true")\n')
        code, text, log = run("verify.sh")
        expect("a failed check fails the gate and hides nothing after it", code == 1 and "PASS   true" in text and "gradle" in log)
        config.write_text("ANDROID_CHECKS=(\n")
        expect("a broken config is not a pass", run("verify.sh")[0] != 0)
        config.unlink()

        tests = root / "tests"
        tests.write_text("3")
        devices.write_text("")
        code, text, log = run("device-tests.sh")
        expect("no device stops the tests", code == 1 and "No device" in text and "gradle" not in log)
        devices.write_text("emulator-5554\toffline\nemulator-5556\tdevice\n")
        code, _, log = run("device-tests.sh")
        expect("the only ready device is chosen", code == 0 and "connectedDebugAndroidTest serial=emulator-5556" in log)
        tests.write_text("0")
        code, text, _ = run("device-tests.sh")
        expect("a green build without tests is not a pass", code == 1 and "no test ran" in text)
        tests.unlink()
        expect("an old report is not a pass", run("device-tests.sh")[0] == 1)
        tests.write_text("3")
        devices.write_text("phone\tdevice\n")
        code, text, log = run("device-tests.sh")
        expect("a phone is never chosen by itself", code == 1 and "not an emulator" in text and "gradle" not in log)
        devices.write_text("emulator-5554\tdevice\nphone\tdevice\n")
        code, text, log = run("device-tests.sh")
        expect("several devices stop the tests", code == 1 and "choose one" in text and "gradle" not in log)
        expect("a device can be named", "serial=phone" in run("device-tests.sh", ANDROID_SERIAL="phone")[2])
        expect("an absent device is refused", run("device-tests.sh", ANDROID_SERIAL="other")[0] == 1)

        devices.write_text("emulator-5554\tdevice\n")
        (root / "gradle-fails").touch()
        code, _, _ = run("device-tests.sh")
        expect("a failed test leaves evidence", code == 1 and (root / "build/emulator-artifacts/device-tests-failure.png").exists())

        source = fake / "maestro"
        script(source, MAESTRO)
        archive = fake / "maestro.zip"
        with zipfile.ZipFile(archive, "w") as content:
            content.write(source, "maestro/bin/maestro")
        source.unlink()
        (root / "maestro/flows").mkdir(parents=True)
        (root / "values.json").write_text('{"a": "b c"}\n')
        settings = f'ANDROID_MAESTRO_VERSION=1.0\nANDROID_MAESTRO_URL="{archive.as_uri()}"\nANDROID_MAESTRO_FILES=("VALUES=values.json")\n'
        config.write_text(settings)
        expect("Maestro without a checksum is refused", "ANDROID_MAESTRO_SHA256" in run("maestro.sh")[1])
        config.write_text(settings + f"ANDROID_MAESTRO_SHA256={'0' * 64}\n")
        code, text, _ = run("maestro.sh")
        expect("a wrong checksum is refused", code == 1 and "does not match" in text and not (root / "build/maestro/cli-1.0").exists())

        config.write_text(settings + f"ANDROID_MAESTRO_SHA256={hashlib.sha256(archive.read_bytes()).hexdigest()}\n")
        code, text, log = run("maestro.sh")
        expect("the flows run on the chosen device", code == 0 and "maestro --device emulator-5554 test" in log and log.rstrip().endswith("maestro/flows"))
        expect("the package is installed first", "install -r -t app/build/outputs/apk/debug/app-debug.apk serial=emulator-5554" in log)
        expect("files reach the flows as Base64", "-e VALUES=eyJhIjogImIgYyJ9Cg==" in log)
        (root / "maestro-fails").touch()
        code, _, _ = run("maestro.sh")
        expect("a failed flow leaves evidence", code == 1 and (root / "build/emulator-artifacts/maestro-logcat.txt").exists())
        package(root / "app/build/outputs/apk/debug/second.apk", "debug.key")
        expect("several packages stop the run", "choose one" in run("maestro.sh")[1])

    for name in failed:
        print(f"FAIL {name}")
    if not failed:
        print("tools/android: the gate, the choice of a device, the evidence and the pinned Maestro work")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
