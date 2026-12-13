# Daily Brew — agent handoff

> **Purpose.** Everything a new coding agent needs to pick this project up cold: where it stands, how to run it, and the traps already hit.
> Rules live in [`AGENTS.md`](../AGENTS.md); this file is the *state*. Rewrite "Where we are" at the end of every session.

> **Where the project stands:** 2026-12-13 — agent workflow set up. No application code yet.

## If you remember only a few things

1. `AGENTS.md` is the rulebook. Short plan first, then wait. Work on `main`; commit only when asked. No AI attribution anywhere.
2. Part B (Brew Buddy) is mandatory; Part A (product page) is the chosen second part; Part C is not being built (ADR 0002).
3. Never tune against `eval/questions.txt`; never invent numbers; model IDs and prices only in `config/models.json`.
4. Never deploy or touch secrets without the maintainer's go-ahead. `GEMINI_API_KEY` lives in `.env` only.

## Where we are (2026-12-13)

- Shipped: agent workflow files, ADRs 0001-0004, `.env.example`, `Makefile`. The brief and the two earlier plans are in the repo
  (`docs/archive/critiques/`).
- In progress: nothing. Next step is Phase 1 in `docs/ROADMAP.md` (read the Gemini docs, then eval files before any router code).
- Blocked / waiting on: maintainer to confirm which AI Studio tool generates video; GitHub login not recorded (TODO(maintainer)).

## Environment and how to run

```bash
python3.11 -m venv .venv && source .venv/bin/activate   # 3.11+ required
pip install -r requirements.txt
cp .env.example .env                                  # add GEMINI_API_KEY
make agents-check
```

- Part B and `site/` commands become real as code lands; they are listed in `AGENTS.md` → Commands.
- Required env vars (names only): `GEMINI_API_KEY`.

## Deploying (maintainer's go-ahead required)

No deploys exist. Do not link a Vercel project or deploy without an explicit go-ahead.

## Gotchas that already cost us time

Append-only. What happened, the symptom, the fix.

1. **Kit confusion:** "bootstrap" here means the local `agent-bootstrap/` kit, not the Vercel bootstrap skill. Do not run `vercel link`,
   provision a database or create `AUTH_SECRET` for this project.
2. **Banner dates in Next.js:** a date check run at build or static render time is frozen. Evaluate on the client or per request and pass "now" in.
3. **Python version:** `google-genai>=3.2` needs Python 3.11+; the default `python3` is 3.9.6 and pip cannot find a matching version there (error: "No matching distribution found"). Use `/opt/homebrew/bin/python3.11`.
4. **`kb/` is read whole by `baseline.py`:** nothing but entry files may live there.

## Using different coding agents on this repo

See [`agent-setup.md`](./agent-setup.md).

### Kickoff prompt for a new agent session

> You are taking over the Daily Brew repo. Read `AGENTS.md` and `docs/HANDOFF.md` fully, then run `git log --oneline -10` and `git status`.
> Reply with: (1) the current state of `main`, (2) what you'd do first, (3) the workflow you will follow, (4) what you will never do
> without asking me. Don't change anything yet.

A correct answer names: short plan then wait, commit only when asked, no AI attribution, no deploy/secrets/new dependency without asking,
and never tuning on `eval/questions.txt`.
