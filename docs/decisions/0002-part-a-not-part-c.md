# 0002 — Build Part A as the second part, not Part C

Status: accepted (2026-12-13)

## Context

The brief requires Part B, then either Part A (product page + offer banner) or Part C (support-team order tool). The two earlier plans
(`docs/archive/critiques/`) both planned Part C. The maintainer wants a bold, animated D2C landing-page design, which fits Part A.

## Decision

- Build Part B and Part A. Do **not** build Part C; its rules from the earlier plans (orders/tickets data, SQLite search, WISMO UI,
  RTO reply wording) were dropped from `AGENTS.md`.
- Part A is a Next.js site in `site/` fed by product JSON and an offer-banner config (see `AGENTS.md`).

## Consequences

- The 1-lakh-orders README question from Part C does not apply; the Part A release-safety bonus does.
- If the maintainer later wants Part C, supersede this ADR; the old rules are preserved in `docs/archive/critiques/Critique2.md`.
