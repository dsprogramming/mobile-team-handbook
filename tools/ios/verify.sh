#!/bin/bash
# The mechanical Definition of Done: runs every check in order and prints one summary table.
#
# Usage: verify.sh [--base <ref>] [--no-build]
#
#   --base <ref>  check-diff.sh reads everything the branch adds on top of <ref>, not only uncommitted changes
#   --no-build    skip the separate build step; the test step builds the app anyway, but without sorting the app's own warnings
#
# Order: the guards prove themselves first, then the cheap checks, then the build and the tests.
# A step whose tool or rules file the project does not have is reported as skipped, not as passed.

set -u
. "$(dirname "$0")/common.sh"

base_args=()
build=1
while [[ $# -gt 0 ]]; do
    case "$1" in
        --base) base_args=(--base "${2:?--base needs a ref}"); shift 2 ;;
        --no-build) build=0; shift ;;
        *) echo "Unknown argument: $1" >&2; exit 64 ;;
    esac
done

names=(); results=()
overall=0

record() {
    names+=("$1"); results+=("$2")
    [[ "$2" == FAIL ]] && overall=1
}

run() {
    local name="$1"
    shift
    echo
    echo "=== $name ==="
    if "$@"; then record "$name" PASS; else record "$name" FAIL; fi
}

skip() {
    echo
    echo "=== $1 === skipped: $2"
    record "$1" "SKIP ($2)"
}

if [[ -f "$IOS_LAYERS_RULES" ]]; then
    run "Layer guard self-test" "$TOOLS_DIR/check-layers.sh" --self-test
    run "Layer boundaries" "$TOOLS_DIR/check-layers.sh"
else
    skip "Layer boundaries" "no $(basename "$IOS_LAYERS_RULES")"
fi

if [[ -f "$IOS_DIFF_RULES" ]]; then
    run "check-diff self-test" "$TOOLS_DIR/check-diff.sh" --self-test
    if [[ ${#base_args[@]} -gt 0 ]]; then
        run "Rules on added lines" "$TOOLS_DIR/check-diff.sh" "${base_args[@]}"
    else
        run "Rules on added lines" "$TOOLS_DIR/check-diff.sh"
    fi
else
    skip "Rules on added lines" "no $(basename "$IOS_DIFF_RULES")"
fi

if ! command -v swiftlint >/dev/null 2>&1; then
    skip "SwiftLint" "swiftlint is not installed"
elif [[ ! -f "$ROOT/.swiftlint.yml" ]]; then
    skip "SwiftLint" "no .swiftlint.yml"
else
    run "SwiftLint" swiftlint lint --strict --quiet --config "$ROOT/.swiftlint.yml" "$ROOT"
fi

if [[ $build -eq 1 ]]; then
    run "Build, zero warnings in our code" "$TOOLS_DIR/build.sh"
else
    skip "Build" "--no-build"
fi

run "Tests" "$TOOLS_DIR/test.sh"

echo
echo "=== Summary ==="
for i in "${!names[@]}"; do
    printf '%-36s %s\n' "${names[$i]}" "${results[$i]}"
done
if [[ $overall -eq 0 ]]; then echo "verify: passed"; else echo "verify: FAILED"; fi
exit $overall
