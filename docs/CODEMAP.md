# Code map

> **Purpose.** Find the right files fast, without listing the whole repo. Directory-level only.
> **Keep it current:** when you add or rename a top-level folder or module, update its row. Verify with `git ls-files <dir>`.

## Top level (planned items are marked)

| Path | What it is |
|------|------------|
| `AGENTS.md` | The rulebook for every coding agent |
| `docs/` | State and decisions: HANDOFF, session log, CODEMAP, ROADMAP, ADRs, archive |
| `docs/archive/critiques/` | The two earlier plans this setup was merged from (history only) |
| `.claude/`, `.cursor/`, `.agent/`, `.agents/` | Agent folders (skills mirrored from `.claude/skills`) |
| `scripts/` | `sync-agent-skills.sh`, `check-agent-setup.sh` |
| `Tech Intern Take-home Assignment.md` / `.pdf` | The brief |
| `Makefile` | `agents-sync`, `agents-check` |
| `.env.example` | Env var names only |
| `baseline.py`, `bot.py`, `router.py`, `retrieval.py`, `guard.py`, `replies.py`, `costing.py`, `evaluate.py` | Part B: starter baseline, seven-setup pipeline, routing policy, BM25 retrieval, output checks, fixed replies, cost maths, runner |
| `llm.py` / `llm_images.py` | The only Gemini callers (bot and eval / design assets only) |
| `kb/`, `eval/`, `config/`, `tests/`, `results/`, `ai-logs/` | KB entries, eval sets and labels, models/aliases config, Python tests, raw runs and summaries, session exports |
| `scripts/make_assets.py` / `scripts/chat.py` / `scripts/spend.py` | Part A image generation / interactive Brew Buddy demo for the video / total API spend into `results/spend.json` |
| `site/` | Part A Next.js app (`data/` JSON, `components/`, `lib/`, `tests/`, `design-source/` layered SVG) |
| `docs/ARCHITECTURE.md`, `docs/diagrams/` | Architecture, flows, cost story, trade-offs, issues log; charts drawn from results by `scripts/make_charts.py` |
| `README.md`, `AI_NOTES.md` | Brief deliverables |

## Feature → files

| Feature | Where |
|---------|-------|
| Part B Brew Buddy | `bot.py` (pipeline), `router.py`, `guard.py`, `evaluate.py`; ADR 0004 for workflow |
| Part A product page + offer banner | `site/` (`lib/offer.ts`, `components/OfferBanner.tsx`, `data/`), ADR 0002, 0003 |
