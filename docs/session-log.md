# Session Log

Rolling log of work sessions. Append new entries at the **bottom** (oldest first, newest last) and read the **last 3 entries** to
catch up. This file holds only the newest ~12 entries so it can be read whole. When it passes 15 entries, move the oldest, unedited,
into the monthly archive until 12 remain (see the context maintenance protocol in `AGENTS.md` and
[`archive/session-log/README.md`](./archive/session-log/README.md)).

> **Older entries are not lost.** Every entry older than the ones below is in
> [`docs/archive/session-log/`](./archive/session-log/README.md), one file per month, as it was written. Search it with grep instead of reading it.

## Entry format

```
## YYYY-MM-DD — Short title (#issue, ADR NNNN)

**What changed:** the structural change, in a few sentences. Name PRs/issues.
**Decisions:** key choices and trade-offs (link the ADR).
**Verified:** exactly which commands/checks were run and their result.
**Not verified:** what was NOT run or could not be checked, and why. Never leave this out.
```

## 2026-12-13 — Agent workflow set up

**What changed:** Added `AGENTS.md` (rulebook), thin entry points (`CLAUDE.md`, `GEMINI.md`, `CURSOR.md`, `.cursor/`, `.agent/`), `docs/` state files
(HANDOFF, CODEMAP, ROADMAP, session log, ADRs, archive) and four shared project skills mirrored by `scripts/sync-agent-skills.sh`. Merged the two earlier plans into `AGENTS.md` (the later plan wins on conflicts) and archived them in `docs/archive/critiques/`.
**Decisions:** ADR 0001 one rulebook; 0002 Part A not C; 0003 two toolchains; 0004 light git flow and no agent attribution.
**Verified:** `scripts/check-agent-setup.sh` passes.
**Not verified:** no project code exists yet, so no tests or build were run. GitHub login for the maintainer is not recorded.

## 2026-12-13 — Part B pipeline, benchmark and Part A site

**What changed:** built retrieval, router, output checks, pipeline and evaluate.py; two independent reviews and a round of fixes; ran the 7-setup benchmark (315 runs, about $0.20); LLM judge on run 1; Part A Next.js site with generated assets (Nano Banana 3, transparent PNGs, layered SVG); README and AI_NOTES.
**Decisions:** ADRs 0002-0004; image helpers in `llm_images.py` so asset work cannot change the hashed code; the held-out set was not retuned after the run.
**Verified:** 85 Python tests, 11 site tests, site production build, 375 px browser check of both products, banner shown in window and hidden when expired in a built site, config hash unchanged (`838797108f`) after the image edit.
**Not verified:** hand grading (sheet generated, not graded); decision-model price and exchange rate are approximate; no deploy; the Chrome extension was not connected, so AI Studio's web UI was not used (layers came from the API).

## 2026-12-13 — Iterations 2 and 3, documentation, full blind grading, session close

**What changed:** fixed the topic-boost eviction (keep the two best matches), then the Hinglish replies (facts rebuilt from the KB, language nudge), each against a fresh question set committed first and an ablation of the old behaviour; added `docs/ARCHITECTURE.md` with flow diagrams, cost charts, a decision log and an issues log; raised coverage to 88% and added a README-number traceability test; graded all seven setups blind in one 105-answer pass (replacing the 30-answer first round, kept in `results/round1/`), plus the iteration-2 variants; filled every README table cell with a real value; CI, screenshots, tags `benchmark-v1`, `iteration-2`, `iteration-3`; pushed to the GitHub remote.
**Decisions:** ADRs unchanged; section 8 of `docs/ARCHITECTURE.md` holds the decision log. Held-out and fresh sets are never retuned after being seen.
**Verified:** 111 Python tests and 11 site tests, CI green, config hashes match every stored run (`838797108f`, `b65944aec5`, `318a8f87d1`, `ea68fe12ac` and the two iteration-3 regression hashes), every grading sheet diffed against a regenerated original, total spend about 63 rupees plus the iteration-3 runs (`scripts/spend.py` recomputes it).
**Not verified:** the maintainer has not reviewed any blind grade; the exchange rate is approximate; the video is not recorded; nothing is deployed. The `ai-logs/` export covers this session up to the export command.
