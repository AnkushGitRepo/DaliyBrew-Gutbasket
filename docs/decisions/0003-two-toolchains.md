# 0003 — Two toolchains: Python for Part B, Next.js for Part A

Status: accepted (2026-12-13)

## Context

An earlier plan (`docs/archive/critiques/Critique1.md`) required no Node and no frontend build step. That fit a Part C tool with a plain
HTML page. A GSAP-animated product page is much easier with a component framework and a bundler.

## Decision

- Part B stays plain Python at the repo root (plain functions, `google-genai`, `rank-bm25`, pytest).
- Part A is a Next.js App Router + TypeScript app in `site/` with its own `package.json`. It shares no code with Part B.
- Setup must still run in under 5 minutes: two short command blocks in the README, one per part.

## Consequences

- This supersedes the "no Node build" rule from Critique1.
- Two sets of dependencies; each addition still needs the maintainer's OK.
- `google-genai>=3.2` requires Python 3.11+ (checked 2026-12-13); the venv uses Homebrew Python 3.11.
