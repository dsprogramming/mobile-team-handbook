#!/bin/bash
# Checks how the scripts of tools/ios read their settings: a value for one run, then the config, then the default.

set -u
COMMON="$(cd "$(dirname "$0")/.." && pwd)/tools/ios/common.sh"
config="$(mktemp "${TMPDIR:-/tmp}/ios-settings.XXXXXX")" || exit 1
trap 'rm -f "$config"' EXIT
printf 'IOS_SCHEME="Dev"\nIOS_SIMULATOR="iPhone 17"\n' >"$config"

expected="Prod|iPhone Air|Debug"
actual="$(IOS_TOOLS_CONFIG="$config" IOS_SCHEME=Prod IOS_SIMULATOR="iPhone Air" /bin/bash -uc '. "$0"; echo "$IOS_SCHEME|$IOS_SIMULATOR|$IOS_CONFIGURATION"' "$COMMON")"
if [[ "$actual" != "$expected" ]]; then
    echo "FAIL a value for one run must win over the config: expected $expected, got $actual"
    exit 1
fi
expected="Dev|iPhone 17|Debug"
actual="$(env -u IOS_SCHEME -u IOS_SIMULATOR -u IOS_CONFIGURATION IOS_TOOLS_CONFIG="$config" /bin/bash -uc '. "$0"; echo "$IOS_SCHEME|$IOS_SIMULATOR|$IOS_CONFIGURATION"' "$COMMON")"
if [[ "$actual" != "$expected" ]]; then
    echo "FAIL the config must win over the defaults: expected $expected, got $actual"
    exit 1
fi
echo "tools/ios settings: one run, the config and the defaults work in this order"
