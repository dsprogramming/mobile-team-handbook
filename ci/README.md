# Checks of the handbook

**English** · [Українська](README.uk.md)

The handbook checks itself the same way it advises teams to: the rules are written not only as text but also as programs, and the checks prove that they work.
One script runs every check, the same way locally and in CI.

```bash
ci/run-all.sh
```

All it needs is `bash`, `git` and `python3` 3.11+; `shellcheck` is used when installed.
Nothing talks to GitHub or needs a token.

## What is checked

| Check | What it catches |
|---|---|
| Link checker self-test | A link checker that lets broken links through |
| Links and anchors | A link to a file that does not exist or to a heading that does not exist, following GitHub's anchor rules |
| English and Ukrainian document pairs, with a self-test | A document without its pair, a missing language switcher, a section, an example or a table row present in only one language, and a link to a document in the other language |
| One sentence per line, with a self-test | A second sentence on the same line; `ci/check_sentences.py --fix` splits such lines itself |
| Shell syntax and `shellcheck` | Mistakes in the scripts in `tools/` and `ci/` |
| Python syntax | Scripts that do not compile |
| `tools/ios` self-tests | A rule in `check-diff.rules` or `layers.rules` that does not catch its own example |
| `tools/ios` settings | A value given for one run that loses to the config |
| `tools/board/set_status.py` self-test | A card moved to a wrong status, or a partial change after a wrong number |
| `tools/android` in a throwaway project with a made-up Gradle, adb and Maestro | A failed or unset step that looks like a success, a test run on the wrong device, a green run without tests, a Maestro download with a wrong checksum |
| `tools/git/chain.py` self-test | Broken PR chain logic, a merge plan that hides a missing approval or leaves the next PR on an old branch, a merge that goes on without a yes or with a red tip, or that stops because of a typing mistake |
| `tools/handbook.py` self-test | Connecting a project from one downloaded file, or updating it from a release, that loses its changes, takes a damaged or older file, writes outside its folder or leaves a script that does not start |
| `tools/ci/runs.py` self-test | A failed, cancelled or missing run that looks like a success, an old run that hides a newer one, a wait that never ends, CI started without a yes |
| `tools/ci/junit_failures.py` self-test | A failed test or an unreadable report that looks like a success |
| `tools/vendor/vendor.py` self-test | A copy changed by hand that looks right, a moved tag taken quietly, an update that loses a file of the project or writes outside it |
| Board scripts start | A script that fails before doing any work, for example on an import |
| Recipes from `docs/ai/recipes.md` | A file from the recipes that reads well but does not work |

## Recipes that actually work

[ci/check_recipes.py](check_recipes.py) extracts from the [recipes](../docs/ai/recipes.md) every file preceded by its path and assembles them into a temporary project.
Then each file is checked by its type:

- JSON and TOML must parse;
- shell scripts pass `bash -n` and `shellcheck`;
- Python compiles, and the recipe's own tests for the `guard_bash.py` hook pass;
- commands, agents and skills have a closed frontmatter with a `description`;
- the `Stop` hook blocks twice and hands the problem to a person on the third time, as the text promises.

This way an example in the documentation cannot quietly go stale: a change that breaks a recipe breaks CI too.

## One sentence per line

Every sentence in Markdown starts on a new line, and a long sentence is never broken in the middle.
This way a diff shows exactly the sentence that changed, and a translation lines up with the original line by line.

A list item continues on the next line, indented under its text, so it stays one item:

```markdown
1. One task, one result.
   If it needs two PRs, it is two tasks.
```

[check_sentences.py](check_sentences.py) leaves alone code, tables, headings and quotes, as well as dots in inline code, in link text, in versions such as `2.3.0` and after abbreviations such as "e.g.".

## Two languages

Every English document `foo.md` has a Ukrainian pair `foo.uk.md` in the same folder.
[check_translations.py](check_translations.py) checks that both versions have the same sequence of headings, the same number of code blocks and table rows, and that links lead to documents in the same language.
Templates and script input files are written in English only on purpose: they are copied into other repositories or read by scripts.
The translation rules and the glossary are in [TERMINOLOGY.md](../docs/TERMINOLOGY.md).

## Deliberate exceptions

The link to `screens/promo-field.png` in `tools/board/example-bugs.md` points to a missing file on purpose: the example shows what the script does with a local screenshot path.
Such exceptions are listed in `EXPECTED_MISSING` in [check_links.py](check_links.py) together with the reason, not hidden.

## CI

[.github/workflows/checks.yml](../.github/workflows/checks.yml) runs `ci/run-all.sh` on every push to `main` and on every PR.
An Ubuntu runner is enough: nothing here builds iOS, so macOS minutes, which cost several times more, are not needed.

[.github/workflows/site.yml](../.github/workflows/site.yml) publishes the folder `site/` to GitHub Pages when a change in it reaches `main`.
Only that folder is published, not the documents.
