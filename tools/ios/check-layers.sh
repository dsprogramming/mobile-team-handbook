#!/bin/bash
# Guards the boundaries between layers that the compiler does not enforce.
#
# Usage:
#   check-layers.sh              check the repository against IOS_LAYERS_RULES
#   check-layers.sh --self-test  build a broken tree and prove that every rule fires, then a clean tree that passes
#
# While the app lives in one target, nothing stops a view from importing the data layer: this script is the protection.
# After a move to separate Swift packages most import rules become redundant, because the compiler takes them over.
# A line that must break a rule carries `layers:allow` with a reason, so the exception stays visible in review.
#
# Rules file, one rule per line, fields separated by " :: ":
#   import  :: directory :: module regex :: message :: example line
#   pattern :: directory :: line regex   :: message :: example line
# "import" forbids importing the matching modules in Swift files under the directory.
# "pattern" forbids lines matching the regex, e.g. a view model that creates a repository.
# The example is a line the rule must catch, used by --self-test.
#
# Exit status 1 means at least one violation, or a rule that points to a missing directory.

set -u
. "$(dirname "$0")/common.sh"

ALLOW_MARKER="layers:allow"
SEP=" :: "

load_rules() {
    rule_kind=(); rule_dir=(); rule_regex=(); rule_message=(); rule_example=()
    local line rest
    [[ -f "$IOS_LAYERS_RULES" ]] || { echo "No rules file at $IOS_LAYERS_RULES (see layers.rules in the handbook)." >&2; return 1; }
    while IFS= read -r line || [[ -n "$line" ]]; do
        [[ -z "${line// }" || "$line" == \#* ]] && continue
        if [[ "$line" != *"$SEP"*"$SEP"*"$SEP"*"$SEP"* ]]; then
            echo "Malformed rule (needs kind :: directory :: regex :: message :: example): $line" >&2
            return 1
        fi
        rule_kind+=("${line%%"$SEP"*}");    rest="${line#*"$SEP"}"
        rule_dir+=("${rest%%"$SEP"*}");     rest="${rest#*"$SEP"}"
        rule_regex+=("${rest%%"$SEP"*}");   rest="${rest#*"$SEP"}"
        rule_message+=("${rest%%"$SEP"*}")
        rule_example+=("${rest#*"$SEP"}")
    done < "$IOS_LAYERS_RULES"
}

# The full line regex for a rule: import rules match `import X`, `@testable import X` and `import struct X.Y`.
line_regex() {
    if [[ "$1" == import ]]; then
        printf '%s' "^[[:space:]]*(@testable[[:space:]]+)?import[[:space:]]+((typealias|struct|class|enum|protocol|let|var|func)[[:space:]]+)?($2)([.[:space:]]|\$)"
    else
        printf '%s' "$2"
    fi
}

check_tree() {
    local root="$1" i dir pattern hit findings=0
    load_rules || return 2
    for i in "${!rule_dir[@]}"; do
        dir="$root/${rule_dir[$i]}"
        if [[ ! -d "$dir" ]]; then
            echo "${rule_dir[$i]}: error: [layers] the rule points to a missing directory; a guard on nothing protects nothing"
            findings=$((findings + 1))
            continue
        fi
        pattern="$(line_regex "${rule_kind[$i]}" "${rule_regex[$i]}")"
        while IFS= read -r hit; do
            [[ -z "$hit" ]] && continue
            echo "${hit%%:*}:$(cut -d: -f2 <<< "$hit"): error: [layers] ${rule_message[$i]}"
            findings=$((findings + 1))
        done < <(grep -rnE --include='*.swift' -- "$pattern" "$dir" 2>/dev/null | grep -v -- "$ALLOW_MARKER" | sed "s|^$root/||")
    done
    echo "check-layers: $findings finding(s) in ${#rule_dir[@]} rule(s)"
    [[ $findings -eq 0 ]]
}

self_test() {
    local tmp i output failed=0
    load_rules || return 2
    tmp="$(mktemp -d "${TMPDIR:-/tmp}/check-layers-self-test.XXXXXX")"
    trap 'rm -rf "$tmp"' RETURN

    # 1. Every rule catches its own example.
    for i in "${!rule_dir[@]}"; do
        mkdir -p "$tmp/${rule_dir[$i]}"
        printf '%s\n' "${rule_example[$i]}" > "$tmp/${rule_dir[$i]}/Example$i.swift"
    done
    output="$(check_tree "$tmp")"
    for i in "${!rule_dir[@]}"; do
        if ! grep -F -- "Example$i.swift:1: " <<< "$output" | grep -qF -- "${rule_message[$i]}"; then
            echo "FAIL rule $((i + 1)) does not catch its example: ${rule_example[$i]}"
            failed=1
        fi
    done

    # 2. The allow marker silences a finding.
    for i in "${!rule_dir[@]}"; do
        printf '%s // %s self-test\n' "${rule_example[$i]}" "$ALLOW_MARKER" > "$tmp/${rule_dir[$i]}/Example$i.swift"
    done
    if ! output="$(check_tree "$tmp")"; then
        echo "FAIL the $ALLOW_MARKER marker does not silence a finding:"
        grep ': error: ' <<< "$output" | head -5
        failed=1
    fi

    # 3. A clean tree passes.
    for i in "${!rule_dir[@]}"; do
        printf 'import Foundation\n\nstruct Clean%s {}\n' "$i" > "$tmp/${rule_dir[$i]}/Example$i.swift"
    done
    if ! output="$(check_tree "$tmp")"; then
        echo "FAIL a clean tree is reported:"
        grep ': error: ' <<< "$output" | head -5
        failed=1
    fi

    if [[ $failed -eq 0 ]]; then
        echo "check-layers self-test: all ${#rule_dir[@]} rules catch their examples, the allow marker works, a clean tree passes"
    fi
    return $failed
}

case "${1:-}" in
    --self-test) self_test ;;
    "") check_tree "$ROOT" ;;
    *) echo "Usage: check-layers.sh [--self-test]" >&2; exit 64 ;;
esac
