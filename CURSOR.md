@AGENTS.md

# Cursor notes

The rulebook is **`AGENTS.md`**; live project state is **`docs/HANDOFF.md`**. This file is
Cursor-only convenience (like `CLAUDE.md` for Claude Code).

## What Cursor reads automatically

| Item | Purpose |
|------|---------|
| `AGENTS.md` | Workflow, safety, stack constraints |
| `docs/HANDOFF.md` | Where we are, how to run, gotchas |
| `.cursor/rules/daily-brew.mdc` | Always-on summary of `AGENTS.md` |
| `.cursor/skills/*` | Project skills (session start, pre-commit checks, end of session, gotchas), mirrored from `.claude/skills`; see `docs/agent-setup.md` |

## Skills vs Claude Code

Claude Code hooks, permission prompts and personal skills do **not** transfer. Project skills under
`.cursor/skills/` (kept in step with `.claude/skills` by `scripts/sync-agent-skills.sh`) cover the
project's habits; everything else is in `AGENTS.md` and `docs/HANDOFF.md`.
