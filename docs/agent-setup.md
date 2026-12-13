# Agent setup: using any coding agent on this repo

The rules live in one place, [`AGENTS.md`](../AGENTS.md); live state is in [`HANDOFF.md`](./HANDOFF.md). Each agent has a thin entry point
that points there, plus its own folder of project skills. Claude Code, Cursor, Antigravity or Codex (or any agent that reads
`AGENTS.md`) get the same workflow.

| Agent | Entry point | Folder | What is in it |
|-------|-------------|--------|---------------|
| Any other agent | `AGENTS.md` | n/a | The rulebook |
| Codex | `AGENTS.md` (read natively, no extra file) | `.agents/` | `skills/` |
| Claude Code | `CLAUDE.md` (imports `AGENTS.md`) | `.claude/` | `settings.json` (shared permissions), `skills/` |
| Cursor | `CURSOR.md` | `.cursor/` | `rules/daily-brew.mdc` (always-on summary), `skills/` |
| Antigravity | `GEMINI.md` | `.agent/` | `rules/` (a pointer only), `workflows/` (slash commands), `skills/` |

`GEMINI.md` takes precedence over `AGENTS.md` in Antigravity, so none of the Antigravity files may carry rules of their own; they point to
`AGENTS.md`. Change a rule in `AGENTS.md` only.

**Codex** reads `AGENTS.md` itself (keep it under 32 KiB) and looks for repo skills in `.agents/skills`. Note `.agents/` (Codex, plural) is a
different folder from `.agent/` (Antigravity, singular).

## Shared skills

Four skills, the same in all four folders: `daily-brew-session-start`, `daily-brew-pre-commit`, `daily-brew-end-of-session`, `daily-brew-gotchas`.

- The canonical copy is **`.claude/skills/`**. Edit there, then run `make agents-sync` to mirror into `.cursor/skills/`, `.agent/skills/` and
  `.agents/skills/`.
- `make agents-check` fails when the copies differ, a skill has no valid `name` and `description`, or a secret-like string appears in an agent file.
- A skill is a procedure that defers to `AGENTS.md`; do not restate rules in it.

## What must never be committed

- `.claude/settings.local.json` and anything else in `.claude/` besides `settings.json` and `skills/` (ignored by `.gitignore`).
- Any `.env*` value, key, token or connection string, in an agent folder, in `ai-logs/` or anywhere.
- Screenshots and scratch files (they can show personal data).
