---
name: daily-brew-pre-commit
description: Run the Daily Brew pre-commit checks and verify commit quality before committing. Use when the maintainer asks you to commit.
---

# Pre-commit checks (Daily Brew)

Commit only when the maintainer asks. The rules are in `AGENTS.md` ("Working agreement"); this is the short procedure.

## Commands (repo root)

```bash
pytest                          # Part B tests, once tests/ exists
(cd site && npm run build)      # Part A, once site/ exists
make agents-check
```

Run only what exists in this project, and say which you did not run.

## Hygiene

- Delete stray IDE/file-sync duplicates (`name 2.ext`) first: `find . -name '* [2-9].*' -not -path '*/node_modules/*' -print` (confirm, then delete).
- Docs move with code: update `docs/` (CODEMAP, ADR) when the change calls for it.
- Never commit `.env*` values, keys or tokens. Check `git diff --staged` for keys, and that `ai-logs/` exports contain none.
- Never `git add -A` while `results/handgrade_key.json` exists and grading is unfinished; add paths explicitly.
- Never edit `eval/questions.txt` or `eval/expected.md` after their commit to make a run pass.

## Commit

- One logical change per commit. Conventional Commit subject plus a short wrapped body explaining the *why*.
- No AI attribution: no `Co-authored-by` trailer, no "Generated with" line.
- Say what was and was not verified; never claim a check you did not run.
