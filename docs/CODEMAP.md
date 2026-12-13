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
| planned: `baseline.py`, `bot.py`, `router.py`, `retrieval.py`, `guard.py`, `llm.py`, `evaluate.py` | Part B code (layout in AGENTS.md) |
| planned: `kb/`, `eval/`, `config/`, `tests/`, `results/`, `ai-logs/` | Part B data, evals, config, raw results, session logs |
| planned: `site/` | Part A Next.js product page (own `package.json`) |
| planned: `README.md`, `AI_NOTES.md` | Brief deliverables |

## Feature → files

| Feature | Where |
|---------|-------|
| Part B Brew Buddy | planned, see AGENTS.md "Part B reference" |
| Part A product page + offer banner | planned in `site/`, ADR 0002, 0003 |
