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
