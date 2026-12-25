#!/bin/bash
# Runs every check of the handbook, the same way locally and in CI, and prints one summary.
#
# Usage: ci/run-all.sh
#
# Needs bash, git and python3 3.11 or newer; shellcheck is used when installed and reported as skipped otherwise.
# Nothing here talks to GitHub or needs a token.

set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1

# Compiling the scripts must not leave __pycache__ folders in the working copy.
export PYTHONDONTWRITEBYTECODE=1

names=(); results=()
overall=0

step() {
    local name="$1"
    shift
    echo
    echo "=== $name ==="
    if "$@"; then
        names+=("$name"); results+=(PASS)
    else
        names+=("$name"); results+=(FAIL); overall=1
    fi
}

skip() {
    echo
    echo "=== $1 === skipped: $2"
    names+=("$1"); results+=("SKIP ($2)")
}

shell_scripts() {
    { find tools ci -name '*.sh' -type f; echo tools/hb; } | sort
}

python_scripts() {
    find tools ci -name '*.py' -type f | sort
}

# The checks of the checkers come first: a link checker that misses broken links proves nothing.
step "Link checker self-test" python3 -I ci/check_links.py --self-test
step "Links and anchors" python3 -I ci/check_links.py
step "Translation check self-test" python3 -I ci/check_translations.py --self-test
step "English and Ukrainian pairs" python3 -I ci/check_translations.py
step "Sentence check self-test" python3 -I ci/check_sentences.py --self-test
step "One sentence per line" python3 -I ci/check_sentences.py

step "Shell syntax" bash -c 'for f in tools/hb $(find tools ci -name "*.sh" -type f); do bash -n "$f" || exit 1; done'
if command -v shellcheck >/dev/null 2>&1; then
    # common.sh and config.example.sh are sourced files, so -x lets shellcheck follow them.
    # shellcheck disable=SC2046
    step "shellcheck" shellcheck -x --severity=warning $(shell_scripts)
else
    skip "shellcheck" "not installed"
fi

# shellcheck disable=SC2046
step "Python syntax" python3 -I -m py_compile $(python_scripts)

step "tools/ios check-diff self-test" env IOS_TOOLS_CONFIG=/dev/null IOS_DIFF_RULES="$ROOT/tools/ios/check-diff.rules" tools/ios/check-diff.sh --self-test
step "tools/ios check-layers self-test" env IOS_TOOLS_CONFIG=/dev/null IOS_LAYERS_RULES="$ROOT/tools/ios/layers.rules" tools/ios/check-layers.sh --self-test
step "tools/ios settings" ci/check_ios_settings.sh
step "tools/android check-apk self-test" env ANDROID_TOOLS_CONFIG=/dev/null tools/android/check-apk.sh --self-test
step "tools/android in a test project" python3 -I ci/check_android_tools.py
step "tools/git chain self-test" python3 -I tools/git/chain.py --self-test
step "tools/handbook self-test" python3 -I tools/handbook.py --self-test
step "tools/ci runs self-test" python3 -I tools/ci/runs.py --self-test
step "tools/ci junit self-test" python3 -I tools/ci/junit_failures.py --self-test
step "tools/vendor self-test" python3 -I tools/vendor/vendor.py --self-test
step "tools/board set_status self-test" python3 -I tools/board/set_status.py --self-test
step "Board scripts start" bash -c 'for f in tools/board/*.py; do python3 -I "$f" --help >/dev/null || { echo "$f --help failed"; exit 1; }; done'

step "Recipes in docs/ai/recipes.md work" python3 -I ci/check_recipes.py

echo
echo "=== Summary ==="
for i in "${!names[@]}"; do
    printf '%-36s %s\n' "${names[$i]}" "${results[$i]}"
done
if [[ $overall -eq 0 ]]; then echo "handbook checks: passed"; else echo "handbook checks: FAILED"; fi
exit $overall
