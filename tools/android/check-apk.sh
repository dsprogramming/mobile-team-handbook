#!/bin/bash
# Checks that debug-only code is absent from the release package.
#
# Usage: check-apk.sh [--self-test]
#
# Every text from ANDROID_DEBUG_ONLY must be in the debug package and must not be in the release one.
# The debug package proves that the search works: a renamed key would otherwise pass the check forever.

set -u
. "$(dirname "$0")/common.sh"

# has_text <apk> <text>: 0 when the code of the package contains the text, 1 when it does not, 2 when the package cannot be read.
has_text() {
    local code status
    code="$(mktemp "${TMPDIR:-/tmp}/android-tools-dex.XXXXXX")" || return 2
    if unzip -p "$1" 'classes*.dex' >"$code" 2>/dev/null && [[ -s "$code" ]]; then
        LC_ALL=C grep -a -q -F -- "$2" "$code"
        status=$?
    else
        status=2
    fi
    rm -f "$code"
    return $status
}

# check_folder <folder> <text> <present|absent>
check_folder() {
    local apk found=0 failed=0
    for apk in "$1"/*.apk; do
        [[ -f "$apk" ]] || continue
        found=1
        has_text "$apk" "$2"
        case "$?/$3" in
            0/present | 1/absent) ;;
            0/absent) echo "FAIL $(basename "$apk") contains the debug-only text $2"; failed=1 ;;
            1/present) echo "FAIL $(basename "$apk") does not contain $2: was the text renamed?"; failed=1 ;;
            *) echo "FAIL $apk cannot be read"; failed=1 ;;
        esac
    done
    if [[ $found -eq 0 ]]; then
        echo "FAIL no package in $1: build it first"
        failed=1
    fi
    return $failed
}

check_all() {
    local text failed=0
    for text in "${ANDROID_DEBUG_ONLY[@]}"; do
        check_folder "$1" "$text" present || failed=1
        check_folder "$2" "$text" absent || failed=1
    done
    return $failed
}

self_test() {
    local temp failed=0
    temp="$(mktemp -d "${TMPDIR:-/tmp}/android-tools-apk.XXXXXX")" || return 1
    package() {
        mkdir -p "$temp/$1"
        python3 -I -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1], "w").writestr(sys.argv[2], sys.argv[3])' "$temp/$1/app.apk" "$2" "$3"
    }
    expect() {
        local name="$1" wanted="$2" actual=0
        shift 2
        check_all "$@" >/dev/null 2>&1 || actual=1
        if [[ "$actual" -ne "$wanted" ]]; then
            echo "FAIL $name"
            failed=1
        fi
    }
    ANDROID_DEBUG_ONLY=("debug.server.url")
    package debug classes2.dex "x debug.server.url y"
    package clean classes.dex "nothing here, only debugXserverXurl"
    package leaked classes.dex "x debug.server.url y"
    package broken readme.txt "no code"
    expect "a clean release passes" 0 "$temp/debug" "$temp/clean"
    expect "debug code in the release is found" 1 "$temp/debug" "$temp/leaked"
    expect "a renamed text is found" 1 "$temp/clean" "$temp/clean"
    expect "a missing package is not a pass" 1 "$temp/debug" "$temp/nothing"
    expect "a package without code is not a pass" 1 "$temp/debug" "$temp/broken"
    rm -rf "$temp"
    [[ $failed -eq 0 ]] && echo "check-apk self-test: leaked, renamed, missing and unreadable packages are found"
    return $failed
}

case "${1:-}" in
    --self-test) self_test; exit $? ;;
    "") ;;
    *) echo "Unknown argument: $1" >&2; exit 64 ;;
esac

if [[ ${#ANDROID_DEBUG_ONLY[@]} -eq 0 ]]; then
    echo "Nothing to look for: set ANDROID_DEBUG_ONLY in $ANDROID_TOOLS_CONFIG." >&2
    exit 1
fi
cd "$ROOT" || exit 1
if check_all "$ANDROID_DEBUG_APKS" "$ANDROID_RELEASE_APKS"; then
    echo "Debug-only code is absent from the release package."
else
    exit 1
fi
