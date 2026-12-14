#!/bin/bash
# Splits the warnings in an xcodebuild log into our own code and code we cannot fix.
#
# Usage: classify-warnings.sh <xcodebuild.log>
#
# Our own code must have zero warnings.
# Warnings from macro expansions, generated sources and package checkouts match IOS_FOREIGN_WARNINGS and are only counted.
# Exit status 1 means at least one warning in our own code.

set -u
. "$(dirname "$0")/common.sh"

log="${1:?usage: classify-warnings.sh <xcodebuild.log>}"
[[ -f "$log" ]] || { echo "No log at $log" >&2; exit 2; }

all="$(grep -E ': warning: |^warning: ' "$log" | sort -u)"
foreign="$(printf '%s\n' "$all" | grep -E -- "$IOS_FOREIGN_WARNINGS" | grep -v '^$')"
own="$(printf '%s\n' "$all" | grep -vE -- "$IOS_FOREIGN_WARNINGS" | grep -v '^$')"

own_count="$(printf '%s' "$own" | grep -c . || true)"
foreign_count="$(printf '%s' "$foreign" | grep -c . || true)"

echo "Warnings in our code: $own_count"
if [[ "$own_count" -gt 0 ]]; then
    printf '%s\n' "$own" | sed "s|$ROOT/||" | head -60
fi
echo "Warnings in code we cannot fix (macros, generated, packages): $foreign_count"

[[ "$own_count" -eq 0 ]]
