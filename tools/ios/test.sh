#!/bin/bash
# Runs the tests of IOS_TEST_SCHEME on one fixed simulator and prints a short summary.
#
# Usage: test.sh [--clean] [extra xcodebuild arguments, e.g. -only-testing:MyAppTests/CartTests]
#
# Parallel testing is switched off: parallel runs clone the simulator, and a crashed clone reads as a failing test.
# The full log goes to a file whose path is printed at the end, so a failure can be read again without another run.

set -u
set -o pipefail
. "$(dirname "$0")/common.sh"
. "$TOOLS_DIR/simulator.sh"

clean=""
if [[ "${1:-}" == "--clean" ]]; then
    clean="clean"
    shift
fi

require_scheme "$IOS_TEST_SCHEME" || exit 1
container=()
while IFS= read -r arg; do container+=("$arg"); done < <(xcode_container_args) || exit 1
[[ ${#container[@]} -eq 2 ]] || exit 1
udid="$(resolve_simulator)" || exit 1

log_dir="$(new_log_dir test)"
log="$log_dir/test.log"

echo "+ xcodebuild -scheme $IOS_TEST_SCHEME on $(describe_device "$udid") $clean test $*"
xcodebuild \
    "${container[@]}" \
    -scheme "$IOS_TEST_SCHEME" \
    -configuration "$IOS_CONFIGURATION" \
    -destination "platform=iOS Simulator,id=$udid" \
    -derivedDataPath "$IOS_DERIVED_DATA" \
    -parallel-testing-enabled NO \
    $clean test "$@" > "$log" 2>&1
status=$?

echo
# Swift Testing prints "Test run with N tests … passed/failed"; XCTest prints "Executed N tests"; both end with "** TEST … **".
grep -E 'Test run with [0-9]+ tests?|Executed [0-9]+ tests?|^\*\* TEST (SUCCEEDED|FAILED) \*\*' "$log" | uniq | tail -6

if [[ $status -ne 0 ]]; then
    echo
    echo "TESTS FAILED:"
    grep -E '✘ Test .* (failed|recorded an issue)|error: -\[|: error: |Expectation failed' "$log" | sort -u | head -40
fi

echo
"$TOOLS_DIR/classify-warnings.sh" "$log" || true
echo "Log: $log"
exit $status
