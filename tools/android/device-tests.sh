#!/bin/bash
# Runs the instrumented tests on a device that is already running.
#
# Usage: [ANDROID_SERIAL=<id>] device-tests.sh
#
# The tests install the app and remove it afterwards together with its data.
# After a failure the screen and the end of the log are in build/emulator-artifacts.

set -u
. "$(dirname "$0")/common.sh"

if [[ $# -gt 0 ]]; then
    echo "Unknown argument: $1" >&2
    exit 64
fi
cd "$ROOT" || exit 1
find_device || exit 1

started="$(mktemp "${TMPDIR:-/tmp}/android-tools-start.XXXXXX")" || exit 1
trap 'rm -f "$started"' EXIT

# ANDROID_GRADLE_ARGS is not used here: with --offline Gradle may lack the runner it downloads for tests on a device.
# shellcheck disable=SC2086
./gradlew --console=plain $ANDROID_DEVICE_TASKS
status=$?

# Gradle can report success although the app was not installed and no test ran; the report then counts zero tests.
if [[ $status -eq 0 ]]; then
    reports=0
    while IFS= read -r report; do
        reports=$((reports + 1))
        if grep -q '<testsuites tests="0"' "$report"; then
            echo "FAIL no test ran, although Gradle succeeded: $report" >&2
            status=1
        fi
    done < <(find . -path '*/build/outputs/androidTest-results/*' -name 'TEST-*.xml' -newer "$started")
    if [[ $reports -eq 0 ]]; then
        echo "FAIL Gradle succeeded without a test report: check ANDROID_DEVICE_TASKS in $ANDROID_TOOLS_CONFIG" >&2
        status=1
    fi
fi
[[ $status -eq 0 ]] || save_evidence device-tests
exit $status
