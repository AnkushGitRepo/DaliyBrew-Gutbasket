---
name: daily-brew-gotchas
description: Daily Brew environment and tooling traps that already cost time. Use when debugging local builds, API calls, evals or banner/date behaviour that looks unrelated to the code.
---

# Daily Brew gotchas

The full, growing list is **HANDOFF.md > "Gotchas that already cost us time"**. Read it first; this skill holds the short list.

## Stale model knowledge

Gemini model IDs, SDK calls and prices change. Read the docs linked in `AGENTS.md` before writing API code. Prices and IDs live only in
`config/models.json`. If a doc disagrees with `AGENTS.md`, stop and tell the maintainer.

## Baseline reads everything in `kb/`

`baseline.py` globs `kb/*`. Any extra file or subfolder there changes the baseline's input tokens and corrupts the comparison.

## Static rendering freezes the offer banner

In Next.js, a banner date check evaluated at build or static render time is frozen at that moment. Evaluate it on the client or per
request, and pass "now" in as an argument so it can be tested.

## Stray duplicate files (`name 2.ext`)

IDE/file-sync tools can create copies. They are gitignored but break builds locally. List before deleting:
`find . -name '* [2-9].*' -not -path '*/node_modules/*'`.

## Safety (always)

No deploy, no reading `.env*` values, no tuning against `eval/questions.txt`.
