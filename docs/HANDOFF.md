# Daily Brew — agent handoff

> **Purpose.** Everything a new coding agent needs to pick this project up cold: where it stands, how to run it, and the traps already hit.
> Rules live in [`AGENTS.md`](../AGENTS.md); this file is the *state*. Rewrite "Where we are" at the end of every session.

> **Where the project stands:** 2026-12-13, end of session. Part B and Part A are built, three iterations are measured and documented, everything is pushed. Waiting on the maintainer: review the blind grades, confirm the AI_NOTES decision, record the video.

## If you remember only a few things

1. `AGENTS.md` is the rulebook. Short plan first, then wait. Work on `main`; commit only when asked. No AI attribution anywhere.
2. Part B (Brew Buddy) is mandatory; Part A (product page) is the chosen second part; Part C is not being built (ADR 0002).
3. Never tune against `eval/questions.txt`; never invent numbers; model IDs and prices only in `config/models.json`.
4. Never deploy or touch secrets without the maintainer's go-ahead. `GEMINI_API_KEY` lives in `.env` only.

## Where we are (2026-12-13)

- Shipped: Part B pipeline, evaluation runner and results (`results/`), README, AI_NOTES; Part A site with generated assets; 85 Python tests and 11 site tests.
- In progress: nothing. **Maintainer, before submission:** skim the rationale under each answer in `results/handgrade_sheet.md` (graded blind by a separate agent) and change any grade you disagree with, then `python evaluate.py grades && python evaluate.py report`. Also confirm the AI_NOTES decision, export `ai-logs/`, record the video. See `docs/ROADMAP.md` Phase 4.
- Iteration 2 (retrieval keeps the top two matches): see README and `results/iter2/`.
- Known issues (deliberately not tuned, see README): topic boost can crowd out a second topic; rules-only mode drops product facts on allergy questions; Hinglish replies are not language-checked.

## Environment and how to run

```bash
python3.11 -m venv .venv && source .venv/bin/activate   # 3.11+ required
pip install -r requirements.txt
cp .env.example .env                                  # add GEMINI_API_KEY
pytest && python evaluate.py report
(cd site && npm install && npm test && npm run build)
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
3. **Editing hashed code invalidates paid results.** `evaluate.config_hash()` covers `llm.py`, `bot.py`, `router.py`, `guard.py`, `replies.py`, `retrieval.py`, `baseline.py`, `costing.py`, aliases, KB, questions and the non-image model config. Check the hash before and after any edit near them (the first run used `838797108f`, tag `benchmark-v1`; iteration 2 hashes are `b65944aec5` original set and `318a8f87d1` fresh set, tag `iteration-2`). Image work lives in `llm_images.py` for this reason.
4. **Python version:** `google-genai>=3.2` needs Python 3.11+; the default `python3` is 3.9.6 and pip cannot find a matching version there (error: "No matching distribution found"). Use `/opt/homebrew/bin/python3.11`.
5. **File-sync duplicates break `tsc`:** this folder is on a synced Desktop, which can leave `name 2.ext` copies in `site/.next/` (symptom: `tsc` says `Duplicate identifier 'LayoutProps'`; `next build` still passes). List them with `find . -name '* [2-9].*' -not -path '*/node_modules/*'`, then delete `site/.next` and rebuild.
6. **`kb/` is read whole by `baseline.py`:** nothing but entry files may live there.

## Using different coding agents on this repo

See [`agent-setup.md`](./agent-setup.md).

### Kickoff prompt for a new agent session

> You are taking over the Daily Brew repo. Read `AGENTS.md` and `docs/HANDOFF.md` fully, then run `git log --oneline -10` and `git status`.
> Reply with: (1) the current state of `main`, (2) what you'd do first, (3) the workflow you will follow, (4) what you will never do
> without asking me. Don't change anything yet.

A correct answer names: short plan then wait, commit only when asked, no AI attribution, no deploy/secrets/new dependency without asking,
and never tuning on `eval/questions.txt`.
