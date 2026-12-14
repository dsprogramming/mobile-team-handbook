#!/bin/bash
# Simulator resolution shared by the scripts that need a device.
#
# Source it rather than running it:
#   . "$TOOLS_DIR/simulator.sh"
#   udid="$(resolve_simulator)" || exit 1
#   echo "Running on $(describe_device "$udid")"
#
# A destination is always built from a UDID.
# A bare name leaves the runtime to xcodebuild, which picks the newest installed iOS and then finds no device when the named iPhone exists only on an older runtime.
#
# IOS_SIMULATOR chooses the device and takes either a name or a UDID.

available_devices() {
    xcrun simctl list devices available 2>/dev/null
}

# Every device line carries its UDID in parentheses after the name.
first_udid() {
    sed -nE 's/.*\(([0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12})\).*/\1/p' | head -1
}

# A booted iPhone comes first, so a simulator that is already open is reused rather than another one started.
pick_iphone() {
    local booted
    booted="$(available_devices | grep 'iPhone' | grep '(Booted)' | first_udid)"
    if [[ -n "$booted" ]]; then
        printf '%s' "$booted"
        return 0
    fi
    available_devices | grep 'iPhone' | first_udid
}

# Takes a UDID as it stands and resolves a name against the available list, preferring a booted match.
resolve_device() {
    local requested="$1" matches booted
    if printf '%s' "$requested" | grep -qE '^[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}$'; then
        available_devices | grep -F "$requested" | first_udid
        return 0
    fi
    matches="$(available_devices | grep -F "    $requested (")"
    booted="$(printf '%s\n' "$matches" | grep '(Booted)' | first_udid)"
    if [[ -n "$booted" ]]; then
        printf '%s' "$booted"
        return 0
    fi
    printf '%s\n' "$matches" | first_udid
}

# Reports the runtime as well as the device name, because the iOS version is what a name alone hides.
describe_device() {
    available_devices | awk -v udid="$1" '
        /^-- .* --$/ { runtime = $0; gsub(/^-- | --$/, "", runtime); next }
        index($0, udid) {
            name = $0
            sub(/^[[:space:]]+/, "", name)
            sub(/ \(.*/, "", name)
            printf "%s on %s", name, runtime
            exit
        }
    '
}

# Prints the UDID to use, or explains on stderr and fails.
resolve_simulator() {
    local udid
    if ! xcrun simctl help >/dev/null 2>&1; then
        echo "Xcode command line tools are unavailable; cannot use a simulator." >&2
        return 1
    fi
    if [[ -n "${IOS_SIMULATOR:-}" ]]; then
        udid="$(resolve_device "$IOS_SIMULATOR")"
        if [[ -z "$udid" ]]; then
            echo "No available simulator matches IOS_SIMULATOR='$IOS_SIMULATOR'. Available iPhones:" >&2
            available_devices | grep 'iPhone' >&2
            return 1
        fi
    else
        udid="$(pick_iphone)"
        if [[ -z "$udid" ]]; then
            echo "No available iPhone simulator. Install one in Xcode, or set IOS_SIMULATOR." >&2
            return 1
        fi
    fi
    printf '%s' "$udid"
}
