#!/bin/bash
# The fast gate: runs every check that needs no device and prints one summary table.
#
# Usage: verify.sh
#
# Order: the project's own checks, then Gradle, then the contents of the release package.
# A step the project has not set up is reported as skipped, not as passed.

set -u
. "$(dirname "$0")/common.sh"

if [[ $# -gt 0 ]]; then
    echo "Unknown argument: $1" >&2
    exit 64
fi
cd "$ROOT" || exit 1

names=(); results=()
overall=0

record() {
    names+=("$1"); results+=("$2")
    if [[ "$2" == FAIL ]]; then overall=1; fi
}

run() {
    local name="$1"
    shift
    echo
    echo "=== $name ==="
    if "$@"; then
        record "$name" PASS
    else
        record "$name" FAIL
        return 1
    fi
}

skip() {
    echo
    echo "=== $1 === skipped: $2"
    record "$1" "SKIP ($2)"
}

if [[ ${#ANDROID_CHECKS[@]} -eq 0 ]]; then
    skip "Checks of the project" "ANDROID_CHECKS is empty"
else
    for check in "${ANDROID_CHECKS[@]}"; do
        run "$check" bash -c "$check"
    done
fi

# Options and tasks are lists separated by spaces, so they are split here on purpose.
# shellcheck disable=SC2086
if run "Gradle: $ANDROID_GRADLE_TASKS" ./gradlew $ANDROID_GRADLE_ARGS $ANDROID_GRADLE_TASKS; then built=1; else built=0; fi

if [[ ${#ANDROID_DEBUG_ONLY[@]} -eq 0 ]]; then
    skip "No debug code in the release" "ANDROID_DEBUG_ONLY is empty"
elif [[ $built -eq 0 ]]; then
    # A package from an earlier build would say nothing about this code.
    skip "No debug code in the release" "the build failed"
else
    run "check-apk self-test" "$TOOLS_DIR/check-apk.sh" --self-test
    run "No debug code in the release" "$TOOLS_DIR/check-apk.sh"
fi

echo
echo "=== Summary ==="
for i in "${!names[@]}"; do
    printf '%-6s %s\n' "${results[$i]%% *}" "${names[$i]}$([[ "${results[$i]}" == SKIP* ]] && echo " ${results[$i]#SKIP }")"
done
if [[ $overall -eq 0 ]]; then echo "verify: passed"; else echo "verify: FAILED"; fi
exit $overall
