#!/bin/bash
# Builds the app for a simulator, signed like an Xcode run, and sorts the warnings.
#
# Usage: build.sh [--clean]
#
# Signing matters: an unsigned (ad-hoc) simulator build has no application-identifier entitlement, so it cannot read Keychain items that an Xcode build saved, and the app looks signed out.
# So never pass CODE_SIGNING_ALLOWED=NO or CODE_SIGN_IDENTITY=- to a build you are going to launch.
#
# Exit status: 0 when the build succeeds with no warnings in our code, 1 otherwise.

set -u
set -o pipefail
. "$(dirname "$0")/common.sh"
. "$TOOLS_DIR/simulator.sh"

clean=""
while [[ $# -gt 0 ]]; do
    case "$1" in
        --clean) clean="clean"; shift ;;
        *) echo "Unknown argument: $1" >&2; exit 64 ;;
    esac
done

require_scheme "$IOS_SCHEME" || exit 1
container=()
while IFS= read -r arg; do container+=("$arg"); done < <(xcode_container_args) || exit 1
[[ ${#container[@]} -eq 2 ]] || exit 1
udid="$(resolve_simulator)" || exit 1

log_dir="$(new_log_dir build)"
log="$log_dir/build.log"

echo "+ xcodebuild -scheme $IOS_SCHEME -configuration $IOS_CONFIGURATION on $(describe_device "$udid") $clean build"
xcodebuild \
    "${container[@]}" \
    -scheme "$IOS_SCHEME" \
    -configuration "$IOS_CONFIGURATION" \
    -destination "platform=iOS Simulator,id=$udid" \
    -derivedDataPath "$IOS_DERIVED_DATA" \
    $clean build > "$log" 2>&1
status=$?

"$TOOLS_DIR/classify-warnings.sh" "$log"
warnings=$?

if [[ $status -ne 0 ]]; then
    echo
    echo "BUILD FAILED. Errors:"
    grep -E 'error:' "$log" | sort -u | head -40
else
    app="$(find "$IOS_DERIVED_DATA/Build/Products/$IOS_CONFIGURATION-iphonesimulator" -maxdepth 1 -name '*.app' 2>/dev/null | head -1)"
    [[ -n "$app" ]] && echo "App: $app"
fi
echo "Log: $log"

[[ $status -eq 0 && $warnings -eq 0 ]]
