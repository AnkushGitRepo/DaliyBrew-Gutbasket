# Daily Brew — instructions for any coding agent

This is the **single source of truth** for AI coding agents working in this repo (Cursor,
Antigravity, Claude Code, Codex, …). `CLAUDE.md`, `GEMINI.md` and `.cursor/rules/` only point
here — if two files ever disagree, **this file wins**. Keep it short: detail lives in `docs/`.

## Start here (every new session)

1. Read this file fully.
2. Skim [`docs/CODEMAP.md`](./docs/CODEMAP.md) to find where things live instead of listing the repo, then read
   [`docs/HANDOFF.md`](./docs/HANDOFF.md) — where the project is right now, how to run it, and the gotchas that cost time before.
3. Read the last 3 entries of [`docs/session-log.md`](./docs/session-log.md).
4. Check live state, do not trust memory: `git log --oneline -10` and `git status`.

## Project summary

A take-home assignment for a fictional D2C coffee brand, "Daily Brew" (cold brew, beans, instant coffee). All data is synthetic.
Brief: [`Tech Intern Take-home Assignment.md`](./Tech%20Intern%20Take-home%20Assignment.md). Budget: 12-15 hours, API spend well under ₹200.
A small thing done well beats a big thing half done. Never invent metrics, results or "battle-tested" language in README or copy;
say plainly what exists and what stage it is at.

- **Part B (mandatory):** make the "Brew Buddy" assistant cheaper without making answers worse, and prove it with numbers.
- **Part A (chosen second part; ADR 0002):** a product page template + offer banner, driven by JSON and config, built to look like a
  premium bold D2C landing page.
- **Part C is not being built.** Do not add WISMO, tickets or order-search code unless the maintainer asks.
- Repo hygiene: brand everything strictly as `Daily Brew`. Never name the hiring company, or this folder's working name, in code,
  comments, copy or commit messages.

## Stack (non-negotiable constraints)

- **Two toolchains** ([ADR 0003](./docs/decisions/0003-two-toolchains.md)): Python 3 for Part B at the repo root; Next.js (App Router,
  TypeScript) for Part A in `site/` with its own `package.json`. No shared code between them except JSON/config files.
- Part B: plain functions the maintainer can explain line by line, not frameworks. **Ask before adding any dependency.** Gemini only,
  and **`llm.py` is the only file the bot and the evaluation call Gemini through** (`llm_images.py` is a separate module used only by `scripts/make_assets.py` for design assets). No response cache, no vector database, no auth, no deployment, no Dubai code
  (Dubai is a README paragraph) unless the maintainer asks.
- Part A: all page content comes from JSON files; the template holds no product strings. The offer banner is driven by a config file
  with start and end dates and hides itself outside them. Mobile-first, must look good at 375 px.
- **Your training data on Gemini models, SDK calls and prices is probably stale.** Read the docs below before writing any API code.
  If the docs disagree with this file, stop and tell the maintainer.
  - https://aistudio.google.com/docs/thinking
  - https://aistudio.google.com/docs/decisions-api
  - https://aistudio.google.com/docs/pricing
  - https://ai.google.dev/gemini-api/docs/deprecations
- **Python 3.11+ is required** (`google-genai` 3.x does not install on 3.9/3.10). The system `python3` is 3.9.6, so create the venv with `/opt/homebrew/bin/python3.11`.

## Part B reference

### Models (prices live only in `config/models.json`; checked 2026-12-12)

| Role | Model | Thinking | Paid $/1M in / out |
|---|---|---|---|
| Baseline | gemini-3.8-flash | default (medium) | 0.75 / 3.75, becomes 1.50 / 7.50 on 2027-01-01 |
| Answers | gemini-3.1-flash-lite | minimal | 0.25 / 1.50 |
| Router | gemini-decision-1 | n/a | 0.10 / 0 |

- Control thinking with `thinking_level`, never `thinking_budget`. gemini-3.8-flash supports low, medium and high only.
- Answer calls follow the thinking docs (`client.interactions.create`). Billed output = `total_output_tokens` + `total_thought_tokens`.
- The router needs `google-genai>=3.2` and `api_version="v1beta"`.
- Do not use Groq `llama-3.1-8b-instant` (shut down) or any Gemini 2.5 model (closed to new users).
- `config/models.json` holds model IDs, prices, price date, USD-INR rate and its date, and thresholds.
  `config/aliases.json` holds search aliases, used for retrieval only, never sent to a model.

### Target layout (Part B, repo root)

```
baseline.py     starter code; the only edit allowed is the body of call_llm. Never refactor it.
bot.py          optimized pipeline          router.py  rules + decision model
retrieval.py    BM25 top 3                  guard.py   output check
llm.py          the only Gemini caller for the bot and eval (llm_images.py: design assets only)
evaluate.py     runs every setup, writes results/
config/         models.json, aliases.json
kb/             one entry per file (id, topic, text). No other files or subfolders: baseline.py reads everything in kb/.
eval/           questions.txt, expected.md, dev_questions.txt, routing_test.jsonl
tests/          results/raw/ (one JSON per API call, committed)          ai-logs/
```

`kb/`, `eval/questions.txt` and `baseline.py` stay at the root, as the brief specifies.

### Request pipeline (order matters)

1. Reject empty or over-long input.
2. Safety keyword screen, always first: pregnancy, breastfeeding, heart, BP, medicine, tablets, dawai, diabetes, allergy, doctor.
3. Order fast path: only if step 2 found nothing AND the whole message is an order-status question. An order ID alone is not enough.
   If it matches, send the handoff and skip the decision call.
4. Decision call. Yes/no: medical, order_status, needs_human, off_topic, hinglish. Choice: topic, including "other".
   On timeout (2 s) or error, continue with rules only.
5. Policy, in plain testable code. Every fixed reply has an English and a Hinglish version.
   - Medical (step 2 or 4): fixed safety reply (consult your doctor, plus caffeine figures from the KB). If the topic is storage,
     brewing, products or offers, also answer that part.
   - Order status or needs a human: handoff reply asking for the order number, with an apology if angry. If also medical, send both.
   - Off topic: fixed redirect.
   - Otherwise: retrieve top 3 (BM25 plus aliases, preferring entries in the chosen topic), then answer with Flash-Lite.
     If there is no topic and the best score is 0, send the full KB.
6. Output check.
7. Log route, reason, model, tokens, cost, latency.

Starting thresholds: medical >= 0.2 (a miss is the worst failure); order_status, needs_human and off_topic >= 0.85 (a false hit gives a
useless reply); hinglish >= 0.5. Tune on `dev_questions.txt` only.

### Rules that must never break

- The system prompt always says: answer only from the knowledge base; never give medical advice, tell the customer to consult their
  doctor; if unsure, say so and offer the support team; reply in the customer's language. These are never retrieved and never removed.
- The bot never reveals order status. It has no way to verify who is asking.
- Never promise a refund, replacement, delivery date or discount that is not in the KB.
- Output check: every number in an answer must match a number AND unit in the context sent ("7 days" does not match "within 4 weeks" or
  "7 weeks"). Treat ranges such as 2-6°C as covering both ends. Map "din" to days and "ghante" to hours. No allowlist of small numbers.
  Numbers the customer typed are exempt. On failure, hand off.
- Never bypass the medical safety rule or the output check.

### Evaluation

- Write and commit `questions.txt`, `expected.md` (must include / must not include) and `routing_test.jsonl` BEFORE any router or alias
  code. After that commit, do not edit them to make a run pass, and do not copy their wording into rules, aliases or prompts.
- Tune only on `dev_questions.txt` (about 20 messages; 20 labelled ones in `routing_test.jsonl`).
- Setups, each adding one change: 1 Baseline; 2 3.8 Flash at thinking_level low; 3 Flash-Lite, full KB; 4 + top-3 retrieval;
  5 + rules and fixed replies; 6 + decision model.
- Check retrieval without API calls: is the expected KB id in the top 3? Compare rules only against rules + decision model on
  `routing_test.jsonl`: missed medical messages and wrong handoffs.
- Run each setup 3 times. Report median latency and passes per run. Do not assume runs repeat exactly. Automatic checks on every run;
  the maintainer hand-grades baseline and final.
- Cost per call = input x input rate + (output + thinking) x output rate, divided by 1,000,000. Include router calls and retries.
  Report per 1,000 questions in ₹ at paid rates, even on the free tier.
- The runner is resumable. Name raw files by setup, question, run and a hash of config, prompt and KB, so old results are never reused
  after a change. Exclude rate-limit waiting from latency.
- Never write a number in the README that is not in `results/`. Never edit `baseline.py` to make the baseline look slow or expensive.
- Optional, last: `bot.py --create-ticket --phone <n>`. The phone comes from the channel, never from message text. Cut it first if short on time.

## Part A reference

- Product: "Daily Brew Classic Cold Brew, 200 ml × 6 pack", price ₹540, MRP ₹600, 3 benefits, ingredients, how to serve, 4 FAQs, a reviews
  block. Prove reuse with a second product ("Daily Brew Hazelnut Cold Brew") from a second JSON file and no template change.
- Offer banner from a config file (e.g. "Buy 2 get 1 free" or "Flat 15% off with code BREW15") with start and end dates.
- Validate JSON/config with a schema at load time and fail loudly on a bad file.
- Bonus: a few lines in the README on releasing safely to a live store (preview, testing, how to undo).
- **Design direction:** a bold, scroll-animated D2C landing style (GSAP) in the spirit of the maintainer's reference site
  `spylt-gsap-website.vercel.app`. The reference is inspiration only. Check its licence before reusing any code, and reuse none of its
  images, video, fonts, copy or branding. Every asset must be original Daily Brew content (see `docs/ROADMAP.md`).

## Working agreement (how work is done here)

These rules were set by the maintainer ([ADR 0004](./docs/decisions/0004-light-git-flow-no-attribution.md)). Follow them exactly.

**1. Plan, then wait.** Before any change larger than a small fix, give a 3-5 line plan and wait for a go. One step at a time. Run it
and show the real output before saying it works. Ask before adding a dependency.

**2. Work on `main`** (solo take-home; no issues, branches or PRs). Commit **only when the maintainer asks.**

**3. Commits** use Conventional Commits: `type: description` (`feat`, `fix`, `refactor`, `docs`, `test`, `chore`, `perf`, `ci`), one
logical change per commit, with a short body (~72 columns) explaining the *why*. **No AI attribution anywhere:** no `Co-authored-by`
trailers, no "Generated with" lines, no agent credit in commits, code comments, README or docs.

**4. Before a commit,** run the checks that exist (see Commands) and say which you did not run.

**5. Report faithfully.** If tests fail, say so with the output; if a step was skipped, say that; say what was and was not verified.

**6. Evaluation integrity.** Never hard-code eval answers, fabricate benchmark numbers, or tune against `eval/questions.txt`.

**7. AI notes.** When the maintainer catches a mistake of yours, add it to `AI_NOTES.md`: what you produced, how it was caught, the fix,
and the commit. Real ones only; never script a fake error. At the end of each session, remind the maintainer to `/export` into
`ai-logs/` and check the export for keys.

## Safety rules (ask first)

No deploys exist yet. Never deploy (Vercel or elsewhere), link a Vercel project, or provision external services without the
maintainer's explicit go-ahead.

- **Secrets:** never commit `.env*` values, keys or tokens; never print them; never paste them into logs or docs. `GEMINI_API_KEY`
  lives in `.env` (git-ignored); `.env.example` has names only. `.env` also stays out of `ai-logs/`.
- No force-push, no `git reset --hard` / deleting unmerged branches, no destructive data changes without asking.
- Don't download or run files from untrusted sources; clone any reference repo into the scratchpad, never into this repo.
- API spend: stay well under ₹200 total. Estimate the cost of an eval run before launching it; do not loop on paid calls.
- Generated images and video must be original; never reuse third-party brand assets.

## Coding standards (the maintainer's preferences)

- **Immutability:** build new objects, don't mutate inputs. Pure functions for logic with the clock/network passed in, so they test
  without mocks.
- **Many small files** (200–400 lines typical, 800 max), organised by feature/domain.
- **Validate at system boundaries** (schema validation); fail fast with clear messages. Never trust API responses, user input or file
  content.
- **Handle errors explicitly**; user-friendly messages in UI, detailed context in logs; never swallow errors.
- **Types:** type hints on Python function signatures; strict TypeScript in `site/`.
- **Tests:** write the test first when adding logic (red, green, refactor); aim for ≥80% coverage of new logic. Don't weaken a test to
  make it pass.
- **No debug logging** (`print`/`console.log`) in committed code, apart from the CLI output of `baseline.py`, `bot.py` and
  `evaluate.py`. No hardcoded secrets or magic values (thresholds and prices go in `config/`).
- Docs move with code: update `docs/` and add an ADR (next number: 0005) for a real decision. ADRs are never pruned.

## Commands

```bash
# Part B (repo root)
python3.11 -m venv .venv && source .venv/bin/activate   # 3.11+ required
pip install -r requirements.txt
cp .env.example .env                     # add GEMINI_API_KEY
python baseline.py
python evaluate.py
pytest

# Part A (site/)
cd site && npm install && npm run dev    # not created yet
npm run build ; npm test

# Agent setup
make agents-sync                          # after editing .claude/skills
make agents-check                         # agent-folder consistency + secret scan
```

No linter or type-checker is configured yet; add one only with the maintainer's OK. More in `docs/HANDOFF.md`.

## Docs map

- [`docs/CODEMAP.md`](./docs/CODEMAP.md) — **where things live** (update it when you add a folder, page or workflow)
- [`docs/agent-setup.md`](./docs/agent-setup.md) — the agent folders, their shared skills and how to keep them in sync
- [`docs/HANDOFF.md`](./docs/HANDOFF.md) — **current state**, how to run, gotchas, kickoff prompt
- `docs/architecture.md` — current system architecture (create when there is a system to describe)
- `docs/decisions/` — ADRs, one per decision, numbered, **never pruned** (latest: 0004)
- `docs/session-log.md` — the newest ~12 session entries; older ones are in `docs/archive/session-log/`
- `docs/ROADMAP.md` — build order, asset list and follow-ups
- `docs/archive/` — shipped-feature detail, the session-log archive, and `critiques/` (the two earlier plans this file was built from)

## Context maintenance protocol

At the end of a work session, and when a feature is approved as done:

1. Update **`docs/HANDOFF.md` → "Where we are"** and add a short entry to `docs/session-log.md`
   (what changed, what was verified, what is not).
2. Collapse the finished feature's detail in `docs/architecture.md` to a 3–5 line summary + link; move full build detail
   (why, gotchas, abandoned approaches) to `docs/archive/<feature>.md`.
3. If `docs/session-log.md` has more than 15 entries, move the oldest, **unedited**, to `docs/archive/session-log/YYYY-MM.md`
   until 12 remain (steps in that folder's README). Never summarise or delete an entry; grep the archive instead of reading it.
4. Never prune `docs/decisions/`; update it.
5. If you change a rule in this file, change it here only — the other entry-point files link here.
