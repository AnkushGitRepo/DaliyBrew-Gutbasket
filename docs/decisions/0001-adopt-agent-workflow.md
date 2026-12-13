# 0001 — Adopt a single-rulebook agent workflow

Status: accepted (2026-12-13)

## Context

Several coding agents (Claude Code, Cursor, Codex, Antigravity) may work on this repo, and each starts every session with no memory.
Without a shared structure, rules get duplicated per tool and drift, state lives in chat history, and past decisions get re-argued.

## Decision

- **`AGENTS.md` is the single rulebook.** Entry points (`CLAUDE.md`, `GEMINI.md`, `CURSOR.md`, `.cursor/rules`, `.agent/rules`) hold no rules
  of their own; they point to it. If two files disagree, `AGENTS.md` wins.
- **State lives in `docs/`:** `HANDOFF.md`, `session-log.md` (archived monthly, never summarised), `CODEMAP.md`, `ROADMAP.md`, and
  `decisions/` (ADRs, never pruned).
- **Shared project skills** live in `.claude/skills/` and are mirrored byte-for-byte to the other agents' folders by
  `scripts/sync-agent-skills.sh`; `scripts/check-agent-setup.sh` enforces the mirror, frontmatter, secret-free agent folders and
  pointer-only entry points.
- **Workflow:** see ADR 0004 (light git flow, no attribution), which replaces the kit's default issue-first flow.
- **Sessions end with context maintenance** so the next agent starts from current state.

## Consequences

- A new agent can start cold from three files plus live `git` checks.
- Rule changes happen in exactly one file; skills stay procedures.
- The check script should run before commits, otherwise the mirrors will drift.
