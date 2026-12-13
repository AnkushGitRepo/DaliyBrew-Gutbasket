# Daily Brew — Roadmap

Mark phases ✅ shipped, 🔄 in progress, ⏳ planned. Move finished detail to `docs/archive/<phase>.md`.

## Phase 0 — Agent workflow and project context ✅

- [x] `AGENTS.md`, entry points, `docs/` state files, shared skills, check script (ADR 0001, 0004)

## Phase 1: Part B evaluation set and baseline ✅

KB (18 entries), 15 held-out questions, expected answers, dev set, routing test, retrieval labels and automatic checks, all committed before router code. Baseline runs through `baseline.py`.

## Phase 2: Part B optimisations and measurement ✅

Retrieval, rules and fixed replies, decision model, output checks, seven-setup runner, 315 runs, README table. Full detail in `README.md` and `results/`.

## Phase 3: Part A product page ✅

`site/` Next.js app, two products from JSON, offer banner from config, checked at 375 px. Assets generated with Nano Banana 3 (`scripts/make_assets.py`): Classic and Hazelnut bottle cut-outs (transparent PNG) and an editable layered SVG poster in `site/design-source/`. No video was generated.

## Phase 4: Deliverables 🔄

- [x] `README.md`, `AI_NOTES.md`
- [x] Blind grading done by a separate agent (`docs/grading-rubric.md`); [ ] maintainer to review its rationales in `results/handgrade_sheet.md` and change any grade, then `python evaluate.py grades && python evaluate.py report`
- [ ] Maintainer: confirm or replace the drafted "decision against the AI" in `AI_NOTES.md`
- [x] Session exported to `ai-logs/001_session.txt` (scanned: no key-like strings, banned word replaced)
- [ ] Maintainer: 5-minute video (demo, results table, one AI mistake)

## Follow-ups (not blocking anything)

- Done in iteration 2: topic-boost fix. Next: stemming, a Hinglish language check, the small model's "not sure" on finely ground cold brew, a bigger question set, a dated exchange rate.
- Optional: `bot.py --create-ticket --phone <n>`; a short hero video; Lighthouse pass.
