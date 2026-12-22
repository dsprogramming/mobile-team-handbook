#!/bin/bash
# Installs the debug package on a running device and runs the Maestro flows with a pinned Maestro.
#
# Usage: [ANDROID_SERIAL=<id>] maestro.sh [flow or folder]
#
# The exact version is downloaded once into build/maestro and is used only when its checksum matches.
# The JUnit report is in build/maestro-results; after a failure the screen and the log are in build/emulator-artifacts.

set -u
. "$(dirname "$0")/common.sh"

if [[ $# -gt 1 || "${1:-}" == -* ]]; then
    echo "Usage: maestro.sh [flow or folder]" >&2
    exit 64
fi
cd "$ROOT" || exit 1
flows="${1:-$ANDROID_MAESTRO_FLOWS}"
if [[ ! -e "$flows" ]]; then
    echo "No flows at $flows: set ANDROID_MAESTRO_FLOWS in $ANDROID_TOOLS_CONFIG." >&2
    exit 1
fi
if [[ -z "$ANDROID_MAESTRO_VERSION" || -z "$ANDROID_MAESTRO_SHA256" ]]; then
    echo "Set ANDROID_MAESTRO_VERSION and ANDROID_MAESTRO_SHA256 in $ANDROID_TOOLS_CONFIG (see config.example.sh)." >&2
    exit 1
fi

# The content of the files goes to the flows as Base64, so quotes and new lines survive.
values=()
if [[ ${#ANDROID_MAESTRO_FILES[@]} -gt 0 ]]; then
    for pair in "${ANDROID_MAESTRO_FILES[@]}"; do
        file="${pair#*=}"
        if [[ "$pair" != *=* || ! -f "$file" ]]; then
            echo "ANDROID_MAESTRO_FILES needs NAME=path to an existing file, got: $pair" >&2
            exit 1
        fi
        values+=(-e "${pair%%=*}=$(base64 <"$file" | tr -d '\r\n')")
    done
fi

apk="${ANDROID_APK:-}"
if [[ -z "$apk" ]]; then
    for file in "$ANDROID_DEBUG_APKS"/*.apk; do
        [[ -f "$file" ]] || continue
        if [[ -n "$apk" ]]; then
            echo "Several packages in $ANDROID_DEBUG_APKS, so choose one: ANDROID_APK=<path> $0" >&2
            exit 1
        fi
        apk="$file"
    done
fi
if [[ ! -f "$apk" ]]; then
    echo "No debug package in $ANDROID_DEBUG_APKS: run verify.sh first." >&2
    exit 1
fi

maestro_dir="$ROOT/build/maestro/cli-$ANDROID_MAESTRO_VERSION"
maestro="$maestro_dir/maestro/bin/maestro"
if [[ ! -x "$maestro" ]]; then
    echo "Downloading Maestro $ANDROID_MAESTRO_VERSION"
    archive="$(mktemp "${TMPDIR:-/tmp}/android-tools-maestro.XXXXXX")" || exit 1
    trap 'rm -f "$archive"' EXIT
    curl -fsSL "$ANDROID_MAESTRO_URL" -o "$archive" || exit 1
    if command -v sha256sum >/dev/null 2>&1; then actual="$(sha256sum "$archive")"; else actual="$(shasum -a 256 "$archive")"; fi
    if [[ "${actual%% *}" != "$ANDROID_MAESTRO_SHA256" ]]; then
        echo "The checksum of Maestro does not match: expected $ANDROID_MAESTRO_SHA256, got ${actual%% *}. Nothing was unpacked." >&2
        exit 1
    fi
    mkdir -p "$maestro_dir"
    unzip -q -o "$archive" -d "$maestro_dir" || exit 1
fi

find_device || exit 1
"$ADB" install -r -t "$apk" >/dev/null || { echo "Cannot install $apk." >&2; exit 1; }

# Maestro looks for adb in PATH, and its own files stay inside build/.
PATH="$(dirname "$ADB"):$PATH"
maestro_home="${MAESTRO_USER_HOME:-$ROOT/build/maestro/home}"
mkdir -p "$ANDROID_MAESTRO_RESULTS" "$maestro_home"
export PATH MAESTRO_CLI_NO_ANALYTICS=1 MAESTRO_CLI_ANALYSIS_NOTIFICATION_DISABLED=true
export JAVA_TOOL_OPTIONS="-Duser.home=$maestro_home${JAVA_TOOL_OPTIONS:+ $JAVA_TOOL_OPTIONS}"

# bash 3.2 calls an empty list unset under set -u, hence the longer form for the values.
"$maestro" --device "$ANDROID_SERIAL" test \
    --platform android \
    --no-ansi \
    --format JUNIT \
    --output "$ANDROID_MAESTRO_RESULTS/maestro-junit.xml" \
    --test-output-dir "$ANDROID_MAESTRO_RESULTS/artifacts" \
    --debug-output "$ANDROID_MAESTRO_RESULTS/debug" \
    ${values[@]+"${values[@]}"} \
    "$flows"
status=$?
[[ $status -eq 0 ]] || save_evidence maestro
exit $status
