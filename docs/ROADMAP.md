# Daily Brew — Roadmap

Mark phases ✅ shipped, 🔄 in progress, ⏳ planned. Move finished detail to `docs/archive/<phase>.md`.

## Phase 0 — Agent workflow and project context ✅

- [x] `AGENTS.md`, entry points, `docs/` state files, shared skills, check script (ADR 0001, 0004)

## Phase 1 — Part B: evaluation set and baseline ⏳

**Goal:** a trustworthy yardstick before any optimisation.

- [ ] Read the Gemini docs listed in `AGENTS.md`; confirm models and prices; write `config/models.json`
- [ ] `kb/` with the 5 starter entries + 10-15 of our own
- [ ] `eval/questions.txt` (15), `eval/expected.md`, `eval/routing_test.jsonl`, `eval/dev_questions.txt`, committed before any router/alias code
- [ ] `baseline.py` with `call_llm` filled in; first baseline run

**Done means:** baseline results exist in `results/raw/` and the eval files are committed.

## Phase 2 — Part B: optimisations and measurement ⏳

- [ ] Retrieval (BM25 top 3), rules and fixed replies, decision model, output check
- [ ] `evaluate.py`: 6 setups × 3 runs, retrieval hit check, routing test
- [ ] Results table in README with the cost formula; every number traceable to `results/`

## Phase 3 — Part A: product page ⏳

- [ ] Design pass (reference direction in AGENTS.md; original assets only)
- [ ] `site/` Next.js app; template reads product JSON; two products; offer banner config with start/end dates; 375 px check
- [ ] Release-safety paragraph in README

### Assets to create (original, for the maintainer to generate in AI Studio)

TODO(maintainer): confirm which AI Studio tool produces video. Do not assume the image model does.

- Hero product shot: 200 ml cold brew bottle, 6-pack (Classic) and Hazelnut variant
- Ingredient/flavour cut-outs, lifestyle shots (3-4), optional short looping hero video
- A Daily Brew logo mark and colour palette

## Phase 4 — Deliverables ⏳

- [ ] `README.md` (run in <5 min, results, cost formula, why these optimisations, Dubai paragraph, next steps), `AI_NOTES.md`, `ai-logs/`, 5-minute video

## Follow-ups (not blocking anything)

- Optional: `bot.py --create-ticket --phone <n>`. Cut order if short on time: ticket creation, Dubai paragraph, decision model. Never cut evaluation, README or video.
