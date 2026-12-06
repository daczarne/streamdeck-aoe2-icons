---
description: Run every linter, fix formatting findings and report the rest
allowed-tools: Bash(markdownlint-cli2 *), Bash(cspell lint *), Bash(git grep *), Bash(git status *), Bash(uv run python -m aoe2_icons.check), Bash(uv run python -m aoe2_icons.check_packs), Bash(uv run ruff check *), Bash(uv run ty check *), Bash(uv run yamllint *)
---

# Lint

Run the linters from CI, from the repository root, in this order: those of the `lint` job, then the `spell-check` job's.

1. `uv run yamllint -c .yamllint.yaml .`
1. `markdownlint-cli2 --config ".markdownlint.yaml" .`
1. `uv run ruff check .`, which lints the Python: its rules, its docstrings and its type hints.
1. `uv run ty check`, which checks the Python's types.
1. `uv run python -m aoe2_icons.check`, which checks the game's images against the record of where each one came from.
1. `uv run python -m aoe2_icons.check_packs`, which checks every pack: its manifest, and that every icon is listed, present and sized, an animated one with its still.
1. `cspell lint --config ".cspell.json" --dot --no-progress .`

Then check the length of Markdown headings, which no linter covers (see `docs/code_style_guides/markdown.md`). `git grep -n -P '^(?=.{81})#{1,6} ' -- '*.md'` lists every heading over 80 characters. Skip matches inside code blocks, where `#` starts a comment, and shorten the rest without changing their meaning. When a shortened heading is linked from a table of contents or another document, update those links too.

Formatting findings are fixed directly, without asking. Everything else is reported, never fixed on its own.

- yamllint, markdownlint, cspell and the heading check only cover formatting and spelling. Fix everything they report.
- Ruff's findings report problems in the code: report them. The Ruff formatter isn't used (see `docs/code_style_guides/python.md`), and `ruff check --fix` changes code, so neither is run. A missing docstring or type hint is reported too, not written on the spot: what it should say is a decision about the code.
- ty reports errors in the code: report them.
- The images check reports images that differ from their record: report them. An image is never edited by hand, and the record never rewritten to match it: both come from `aoe2cm2`, through the import.
- The packs' check reports a pack that Stream Deck would load wrong, or a manifest behind the version: report it. A pack's icons, `icons.json` and `LICENSE.txt` are never edited by hand: they come from the build.

Rules for the fixes:

- Spelling: fix real typos in the source. Add genuine terms (tool names, settings keys, identifiers) to the `.cspell/` dictionary that matches their topic, in alphabetical order. Create a new dictionary only when no existing one fits, and register it in both `dictionaryDefinitions` and `dictionaries` in `.cspell.json`.
- Never silence a rule (`markdownlint-disable`, `cspell:disable`, `noqa`, a per-file ignore, a configuration change) without asking.

Re-run the linters after fixing. Finish with a short summary: what was fixed, and the findings that need a decision.
