#!/bin/bash
# shellcheck disable=SC2034
# Shared setup for the Android tools: finds the repository root, loads the project config, fills in defaults and finds a device.
# The variables set here are read by the scripts that source this file, so shellcheck must not call them unused.
#
# Source it from another script rather than running it:
#   . "$(dirname "$0")/common.sh"
#
# The config is a plain shell file, android-tools.config in the repository root by default.
# ANDROID_TOOLS_CONFIG points to another file; every variable except the lists can also be set in the environment for one run.
# Written for the bash 3.2 that ships with macOS, so it uses no associative arrays or mapfile.

TOOLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"; then
    ROOT="$(pwd)"
fi

# A value given for one run wins over the config, so it is remembered before the config is read.
one_run=()
for name in ${!ANDROID_@}; do one_run+=("$name=${!name}"); done

# Lists, so that a value may contain spaces; only the config fills them in, because the environment cannot hold a list.
unset ANDROID_CHECKS ANDROID_DEBUG_ONLY ANDROID_MAESTRO_FILES
ANDROID_CHECKS=()
ANDROID_DEBUG_ONLY=()
ANDROID_MAESTRO_FILES=()

ANDROID_TOOLS_CONFIG="${ANDROID_TOOLS_CONFIG:-$ROOT/android-tools.config}"
if [[ -f "$ANDROID_TOOLS_CONFIG" ]]; then
    # shellcheck source=/dev/null
    . "$ANDROID_TOOLS_CONFIG" || { echo "Cannot read $ANDROID_TOOLS_CONFIG." >&2; exit 1; }
fi
for pair in ${one_run[@]+"${one_run[@]}"}; do
    case "${pair%%=*}" in
        ANDROID_CHECKS | ANDROID_DEBUG_ONLY | ANDROID_MAESTRO_FILES) ;;
        *) printf -v "${pair%%=*}" '%s' "${pair#*=}" ;;
    esac
done
unset one_run name pair

# Gradle: what the fast gate runs, and the options of every call, separated by spaces.
ANDROID_GRADLE_TASKS="${ANDROID_GRADLE_TASKS:-lint test assembleDebug}"
ANDROID_GRADLE_ARGS="${ANDROID_GRADLE_ARGS:---console=plain}"
ANDROID_DEVICE_TASKS="${ANDROID_DEVICE_TASKS:-connectedDebugAndroidTest}"

# Where the builds put the packages, relative to the repository root.
ANDROID_DEBUG_APKS="${ANDROID_DEBUG_APKS:-app/build/outputs/apk/debug}"
ANDROID_RELEASE_APKS="${ANDROID_RELEASE_APKS:-app/build/outputs/apk/release}"

ANDROID_MAESTRO_FLOWS="${ANDROID_MAESTRO_FLOWS:-maestro/flows}"
ANDROID_MAESTRO_VERSION="${ANDROID_MAESTRO_VERSION:-}"
ANDROID_MAESTRO_SHA256="${ANDROID_MAESTRO_SHA256:-}"
ANDROID_MAESTRO_URL="${ANDROID_MAESTRO_URL:-https://github.com/mobile-dev-inc/maestro/releases/download/cli-$ANDROID_MAESTRO_VERSION/maestro.zip}"

# Reports and evidence of failures; Git ignores build/ in an ordinary Android project.
ANDROID_ARTIFACTS="${ANDROID_ARTIFACTS:-$ROOT/build/emulator-artifacts}"
ANDROID_MAESTRO_RESULTS="${ANDROID_MAESTRO_RESULTS:-$ROOT/build/maestro-results}"

# Sets ADB, or explains what is missing.
find_adb() {
    local candidate
    for candidate in "$(command -v adb 2>/dev/null)" "${ANDROID_HOME:-}/platform-tools/adb" "${ANDROID_SDK_ROOT:-}/platform-tools/adb" \
        "$HOME/Library/Android/sdk/platform-tools/adb" "$HOME/Android/Sdk/platform-tools/adb"; do
        if [[ -n "$candidate" && -x "$candidate" ]]; then
            ADB="$candidate"
            return 0
        fi
    done
    echo "adb is not found: install Android platform-tools or set ANDROID_HOME." >&2
    return 1
}

# Chooses the device and exports ANDROID_SERIAL, which adb and Gradle both follow.
# Only a single emulator is chosen by itself: tests replace the app and erase its data, so a phone has to be named.
find_device() {
    local devices count
    find_adb || return 1
    devices="$("$ADB" devices | awk 'NR > 1 && $2 == "device" { print $1 }')"
    if [[ -n "${ANDROID_SERIAL:-}" ]]; then
        if ! printf '%s\n' "$devices" | grep -qxF -- "$ANDROID_SERIAL"; then
            echo "The device $ANDROID_SERIAL is not ready; ready now: $(echo ${devices:-none})." >&2
            return 1
        fi
    else
        count="$(printf '%s' "$devices" | grep -c .)"
        if [[ "$count" -eq 0 ]]; then
            echo "No device is ready: start an emulator or connect a phone." >&2
            return 1
        elif [[ "$count" -gt 1 ]]; then
            echo "Several devices are ready, so choose one: ANDROID_SERIAL=<id> $0" >&2
            printf '%s\n' "$devices" >&2
            return 1
        fi
        if [[ "$devices" != emulator-* ]]; then
            echo "$devices is not an emulator, and the tests erase the data of the app: to use it, set ANDROID_SERIAL=$devices" >&2
            return 1
        fi
        ANDROID_SERIAL="$devices"
    fi
    export ANDROID_SERIAL
    echo "Device: $ANDROID_SERIAL"
}

# Saves the screen and the end of the log after a failure; never fails itself, so the first error stays visible.
save_evidence() {
    mkdir -p "$ANDROID_ARTIFACTS"
    "$ADB" exec-out screencap -p >"$ANDROID_ARTIFACTS/$1-failure.png" 2>/dev/null || true
    "$ADB" logcat -d -t 400 >"$ANDROID_ARTIFACTS/$1-logcat.txt" 2>/dev/null || true
    echo "The screen and the log of the failure: $ANDROID_ARTIFACTS" >&2
}
