# AGENTS.md — Mobile Team Handbook

These are the rules for any coding agent working in this repository.
Claude Code reads them through [CLAUDE.md](CLAUDE.md), which imports this file.

## What this repository is

Mobile Team Handbook is general advice for product engineering teams: requirements, automated tests, AI-assisted development, QA, analytics and process.
The documents are in English and Ukrainian, and the checks in `ci/` prove that the examples and recipes work.
Keep the handbook general: do not add names of companies, closed repositories or people, or code from closed projects.
The open-source RouteReady projects may be named as real examples.

## Where to look

| Question | Document |
|---|---|
| What the handbook covers and its full document table | [README.md](README.md) |
| How the repository checks itself | [ci/README.md](ci/README.md) |
| Writing for AI agents | [docs/ai/README.md](docs/ai/README.md) |
| Style, terms and translation rules | [docs/TERMINOLOGY.md](docs/TERMINOLOGY.md) |

## Language and structure

- Every document `foo.md` has a Ukrainian pair `foo.uk.md` in the same folder.
- Change both languages in the same change; do not leave one version behind.
- Write one sentence per line in Markdown: never put two sentences on one line and never break a sentence in the middle.
- Code, commands, file names, technical terms and examples stay in English in both versions.
- Update a document in the same change that makes its statement false.

## Checks

- Run `ci/run-all.sh` before finishing and fix every failure.
- The checks cover links and anchors, sentence splitting, English and Ukrainian pairs, shell and Python syntax, script self-tests and the recipes in `docs/ai/recipes.md`.
- Keep the code blocks in `docs/ai/recipes.md` and `docs/ai/recipes.uk.md` identical: `ci/check_recipes.py` extracts them and runs them.
- A document written in one language on purpose belongs in `SINGLE_LANGUAGE` in `ci/check_translations.py`.

## Process

- A choice the documents do not cover is a stop: ask with options and a recommendation.
- Do not commit or push: print the command for a person to run.
- Do not change the license without the owner's decision.
