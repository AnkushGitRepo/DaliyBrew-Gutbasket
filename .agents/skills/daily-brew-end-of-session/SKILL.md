---
name: daily-brew-end-of-session
description: Close a Daily Brew work session or finished feature by updating HANDOFF, the session log, CODEMAP, ADRs and AI_NOTES. Use when work is done or the session is ending.
---

# End of session (Daily Brew)

Follows "Context maintenance protocol" in `AGENTS.md`. If they differ, `AGENTS.md` wins.

1. Update **`docs/HANDOFF.md` > "Where we are"** and add a short entry to **`docs/session-log.md`**: what changed, what was verified, what was **not** verified.
   Add any new trap to HANDOFF's "Gotchas" (what happened, symptom, fix).
2. If a feature is done, collapse its detail in `docs/architecture.md` to 3 to 5 lines plus a link, and move the full build detail to `docs/archive/<feature>.md`.
3. If `docs/session-log.md` has more than 15 entries, move the oldest, **unedited**, to `docs/archive/session-log/YYYY-MM.md` until 12 remain.
4. Never prune `docs/decisions/`; a real decision gets an ADR (copy `0000-template.md`, bump "latest" and "next number" in `AGENTS.md`).
5. Update `docs/CODEMAP.md` and `docs/ROADMAP.md` (tick shipped items).
6. If the maintainer caught a mistake of yours this session, add it to `AI_NOTES.md` (what you produced, how it was caught, the fix, the commit). Real ones only.
7. Remind the maintainer to `/export` this session into `ai-logs/`. Before committing the export: remove any key-like string, replace the project folder's second word (it appears in every file path and is banned from committed text, see AGENTS.md) with `daily-brew`, then run `make agents-check` and the name grep from the pre-commit skill.
8. Report faithfully: tests that failed, steps skipped, and what was never run.

If you change a rule, change it in `AGENTS.md` only.
