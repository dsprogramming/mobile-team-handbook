#!/bin/bash
# Checks the lines a change adds against the project rules in IOS_DIFF_RULES.
#
# Usage:
#   check-diff.sh               uncommitted changes (staged, unstaged and new files) against HEAD
#   check-diff.sh --base <ref>  everything the branch adds on top of <ref>, plus uncommitted changes
#   check-diff.sh --self-test   proves that every rule fires on its own example and a clean line passes
#
# Only added lines are read, so a rule can be introduced into an old codebase without fixing every existing violation first.
# A line that must break a rule carries `check-diff:allow` with a reason, which keeps the exception visible in review.
#
# Rules file, one rule per line, fields separated by " :: ":
#   level :: extended regex :: message :: example line [:: path regex to skip]
# level is error or warn; the example is a line the rule must catch, used by --self-test.
#
# Exit status 1 means at least one error; warnings alone exit 0.

set -u
. "$(dirname "$0")/common.sh"

ALLOW_MARKER="check-diff:allow"
SEP=" :: "

# Reads the rules file into parallel arrays (bash 3.2 has no associative arrays).
load_rules() {
    rule_level=(); rule_regex=(); rule_message=(); rule_example=(); rule_skip=()
    local line rest
    [[ -f "$IOS_DIFF_RULES" ]] || { echo "No rules file at $IOS_DIFF_RULES (see check-diff.rules in the handbook)." >&2; return 1; }
    while IFS= read -r line || [[ -n "$line" ]]; do
        [[ -z "${line// }" || "$line" == \#* ]] && continue
        if [[ "$line" != *"$SEP"*"$SEP"*"$SEP"* ]]; then
            echo "Malformed rule (needs level :: regex :: message :: example): $line" >&2
            return 1
        fi
        rule_level+=("${line%%"$SEP"*}");   rest="${line#*"$SEP"}"
        rule_regex+=("${rest%%"$SEP"*}");   rest="${rest#*"$SEP"}"
        rule_message+=("${rest%%"$SEP"*}"); rest="${rest#*"$SEP"}"
        if [[ "$rest" == *"$SEP"* ]]; then
            rule_example+=("${rest%%"$SEP"*}")
            rule_skip+=("${rest#*"$SEP"}")
        else
            rule_example+=("$rest")
            rule_skip+=("")
        fi
    done < "$IOS_DIFF_RULES"
}

# Writes the added lines to two files with the same line numbers: locations ("path:line") and texts.
collect_added_lines() {
    local base="$1" locations="$2" texts="$3" file
    : > "$locations"; : > "$texts"
    set -f
    # shellcheck disable=SC2086
    git diff --unified=0 --no-color "$base" -- $IOS_DIFF_PATHS | awk -v loc="$locations" -v txt="$texts" '
        /^\+\+\+ b\// { file = substr($0, 7); next }
        /^\+\+\+ /    { file = ""; next }
        /^@@/         { split($3, a, ","); line = substr(a[1], 2) + 0; next }
        /^\+/ && file != "" { print file ":" line >> loc; print substr($0, 2) >> txt; line++; next }
    '
    # shellcheck disable=SC2086
    git ls-files --others --exclude-standard -- $IOS_DIFF_PATHS | while IFS= read -r file; do
        awk -v f="$file" -v loc="$locations" -v txt="$texts" '{ print f ":" NR >> loc; print $0 >> txt }' "$file"
    done
    set +f
}

run_checks() {
    local base="$1" work locations texts i hits errors=0 warnings=0
    load_rules || return 2
    work="$(mktemp -d "${TMPDIR:-/tmp}/check-diff.XXXXXX")"
    locations="$work/locations"; texts="$work/texts"
    collect_added_lines "$base" "$locations" "$texts"

    for i in "${!rule_regex[@]}"; do
        # grep -n gives the line number in the texts file, which is the same line in the locations file.
        hits="$(grep -nE -- "${rule_regex[$i]}" "$texts" | grep -v -- "$ALLOW_MARKER" |
            awk -F: -v loc="$locations" -v skip="${rule_skip[$i]}" '
                BEGIN { while ((getline l < loc) > 0) where[++n] = l }
                { w = where[$1]; if (skip != "" && w ~ skip) next; text = $0; sub(/^[0-9]+:/, "", text); print w ": " text }
            ')"
        [[ -z "$hits" ]] && continue
        while IFS= read -r hit; do
            if [[ "${rule_level[$i]}" == error ]]; then
                echo "ERROR   $hit — ${rule_message[$i]}"; errors=$((errors + 1))
            else
                echo "WARNING $hit — ${rule_message[$i]}"; warnings=$((warnings + 1))
            fi
        done <<< "$hits"
    done

    # Whitespace errors in the change.
    if ! git diff --check "$base" >/dev/null 2>&1; then
        git diff --check "$base" | grep -v '^+' | head -20 | while IFS= read -r line; do echo "WARNING $line"; done
        warnings=$((warnings + 1))
    fi

    # Files that must never be committed, whatever the rules file says.
    while IFS= read -r file; do
        case "$file" in
            *.p8|*.p12|*.mobileprovision|*.cer|*.pem|*.key|*.jks|.env|.env.*|*/.env)
                echo "ERROR   $file — signing material or secrets must not be committed"; errors=$((errors + 1)) ;;
        esac
    done < <({ git diff --name-only --cached; git diff --name-only "$base"; git ls-files --others --exclude-standard; } | sort -u)

    rm -rf "$work"
    echo "check-diff: $errors error(s), $warnings warning(s) against $base"
    [[ $errors -eq 0 ]]
}

self_test() {
    local rules tmp i output failed=0
    load_rules || return 2
    rules="$(cd "$(dirname "$IOS_DIFF_RULES")" && pwd)/$(basename "$IOS_DIFF_RULES")"
    tmp="$(mktemp -d "${TMPDIR:-/tmp}/check-diff-self-test.XXXXXX")"
    trap 'rm -rf "$tmp"' RETURN

    (cd "$tmp" && git init -q && git -c user.name=self-test -c user.email=self-test@localhost commit -q --allow-empty -m init)

    # 1. Every rule catches its own example.
    mkdir -p "$tmp/Sources"
    for i in "${!rule_example[@]}"; do
        printf '%s\n' "${rule_example[$i]}" > "$tmp/Sources/Example$i.swift"
    done
    output="$(cd "$tmp" && IOS_TOOLS_CONFIG=/dev/null IOS_DIFF_RULES="$rules" IOS_DIFF_PATHS="$IOS_DIFF_PATHS" "$TOOLS_DIR/check-diff.sh" 2>&1)"
    for i in "${!rule_message[@]}"; do
        if ! grep -qF -- "Example$i.swift:1: " <<< "$output" || ! grep -qF -- "${rule_message[$i]}" <<< "$output"; then
            echo "FAIL rule $((i + 1)) does not catch its example: ${rule_example[$i]}"
            failed=1
        fi
    done

    # 2. The allow marker silences a finding.
    rm -f "$tmp"/Sources/*.swift
    for i in "${!rule_example[@]}"; do
        printf '%s // %s self-test\n' "${rule_example[$i]}" "$ALLOW_MARKER" > "$tmp/Sources/Allowed$i.swift"
    done
    output="$(cd "$tmp" && IOS_TOOLS_CONFIG=/dev/null IOS_DIFF_RULES="$rules" IOS_DIFF_PATHS="$IOS_DIFF_PATHS" "$TOOLS_DIR/check-diff.sh" 2>&1)"
    if grep -qE '^(ERROR|WARNING) ' <<< "$output"; then
        echo "FAIL the $ALLOW_MARKER marker does not silence a finding:"
        grep -E '^(ERROR|WARNING) ' <<< "$output" | head -5
        failed=1
    fi

    # 3. A clean line passes.
    rm -f "$tmp"/Sources/*.swift
    printf 'let answer = 42\n' > "$tmp/Sources/Clean.swift"
    output="$(cd "$tmp" && IOS_TOOLS_CONFIG=/dev/null IOS_DIFF_RULES="$rules" IOS_DIFF_PATHS="$IOS_DIFF_PATHS" "$TOOLS_DIR/check-diff.sh" 2>&1)"
    if grep -qE '^(ERROR|WARNING) ' <<< "$output"; then
        echo "FAIL a clean line is reported:"
        grep -E '^(ERROR|WARNING) ' <<< "$output" | head -5
        failed=1
    fi

    if [[ $failed -eq 0 ]]; then
        echo "check-diff self-test: all ${#rule_regex[@]} rules catch their examples, the allow marker works, a clean line passes"
    fi
    return $failed
}

case "${1:-}" in
    --self-test) self_test ;;
    --base) run_checks "${2:?--base needs a ref}" ;;
    "") run_checks HEAD ;;
    *) echo "Usage: check-diff.sh [--base <ref> | --self-test]" >&2; exit 64 ;;
esac
