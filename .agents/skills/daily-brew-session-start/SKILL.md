---
name: daily-brew-session-start
description: Start a Daily Brew coding session: read AGENTS.md and HANDOFF, check git live state, then report before touching code. Use at the beginning of a new chat on this repo.
---

# Daily Brew session start

The rules are in `AGENTS.md` ("Start here"); this is the short procedure. If they differ, `AGENTS.md` wins.

## Steps

1. Read **`AGENTS.md`** fully and **`docs/HANDOFF.md`** (at least "Where we are").
2. Skim **`docs/CODEMAP.md`**, then read the **last three** entries of **`docs/session-log.md`**.
3. Run live checks (do not trust chat memory): `git log --oneline -10` and `git status`.
4. Before working in an unfamiliar area, find it in CODEMAP and grep `docs/decisions/` for the topic.

## Reply template

1. State of `main` and what is built, noting what you did not verify.
2. What you would do first.
3. The workflow you will follow (short plan, wait for a go, one step at a time, commit only when asked).
4. What you will never do without approval (deploy, secrets, new dependency, tuning on held-out eval questions).

Do not change code until asked.
