#!/bin/bash
# shellcheck disable=SC2034
# Shared setup for the iOS tools: finds the repository root, loads the project config and fills in defaults.
# The variables set here are read by the scripts that source this file, so shellcheck must not call them unused.
#
# Source it from another script rather than running it:
#   . "$(dirname "$0")/common.sh"
#
# The config is a plain shell file, ios-tools.config in the repository root by default.
# IOS_TOOLS_CONFIG points to another file; every variable can also be set in the environment for one run.
# Written for the bash 3.2 that ships with macOS, so it uses no associative arrays or mapfile.

TOOLS_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if ! ROOT="$(git rev-parse --show-toplevel 2>/dev/null)"; then
    ROOT="$(pwd)"
fi

# A value given for one run wins over the config, so it is remembered before the config is read.
one_run=()
for name in ${!IOS_@}; do one_run+=("$name=${!name}"); done

IOS_TOOLS_CONFIG="${IOS_TOOLS_CONFIG:-$ROOT/ios-tools.config}"
if [[ -f "$IOS_TOOLS_CONFIG" ]]; then
    # shellcheck source=/dev/null
    . "$IOS_TOOLS_CONFIG"
fi
for pair in ${one_run[@]+"${one_run[@]}"}; do printf -v "${pair%%=*}" '%s' "${pair#*=}"; done
unset one_run name pair

# Exactly one of the two: a workspace when the project uses CocoaPods or several projects, otherwise the project.
IOS_WORKSPACE="${IOS_WORKSPACE:-}"
IOS_PROJECT="${IOS_PROJECT:-}"
IOS_SCHEME="${IOS_SCHEME:-}"
IOS_TEST_SCHEME="${IOS_TEST_SCHEME:-$IOS_SCHEME}"
IOS_CONFIGURATION="${IOS_CONFIGURATION:-Debug}"

# A simulator name ("iPhone 17") or UDID; empty means a booted iPhone, else the first available one.
IOS_SIMULATOR="${IOS_SIMULATOR:-}"

# Build products live outside the repository, so Git clients and indexers do not crawl package checkouts.
IOS_DERIVED_DATA="${IOS_DERIVED_DATA:-$HOME/Library/Developer/Xcode/DerivedData/$(basename "$ROOT")-cli}"

# Warnings whose text matches this extended regex are not ours: macro expansions, generated code, package checkouts.
IOS_FOREIGN_WARNINGS="${IOS_FOREIGN_WARNINGS:-swift-generated-sources/@__swiftmacro_|^macro expansion @|/SourcePackages/checkouts/|/DerivedData/.*/Build/Intermediates}"

# Rules files for check-diff.sh and check-layers.sh.
IOS_DIFF_RULES="${IOS_DIFF_RULES:-$ROOT/check-diff.rules}"
IOS_LAYERS_RULES="${IOS_LAYERS_RULES:-$ROOT/layers.rules}"

# Files whose added lines check-diff.sh reads, as git pathspecs separated by spaces.
IOS_DIFF_PATHS="${IOS_DIFF_PATHS:-*.swift}"

# Prints the -workspace or -project arguments for xcodebuild, one per line, or explains what is missing.
xcode_container_args() {
    if [[ -n "$IOS_WORKSPACE" ]]; then
        printf '%s\n' -workspace "$ROOT/$IOS_WORKSPACE"
    elif [[ -n "$IOS_PROJECT" ]]; then
        printf '%s\n' -project "$ROOT/$IOS_PROJECT"
    else
        echo "Set IOS_PROJECT or IOS_WORKSPACE in $IOS_TOOLS_CONFIG (see config.example.sh)." >&2
        return 1
    fi
}

require_scheme() {
    if [[ -z "$1" ]]; then
        echo "Set IOS_SCHEME in $IOS_TOOLS_CONFIG (see config.example.sh)." >&2
        return 1
    fi
}

# Creates a fresh directory for logs and prints its path.
new_log_dir() {
    mktemp -d "${TMPDIR:-/tmp}/ios-tools-$1.XXXXXX"
}
