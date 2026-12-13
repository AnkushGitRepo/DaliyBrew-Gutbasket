# 0004 — Light git flow, and no agent attribution

Status: accepted (2026-12-13)

## Context

The agent kit defaults to an issue-first GitHub flow (issue, branch, PR, squash merge) and asks agents to add a `Co-authored-by` trailer.
This is a solo, 5-day take-home with no collaborators. The maintainer also asked for no credit to agents in this project.

## Decision

- Work directly on `main`. Commit only when the maintainer asks. Conventional Commits with a short body.
- No AI attribution anywhere in the project: no `Co-authored-by`, no "Generated with" lines, no agent credit in commits or docs.
  The `AI_NOTES.md` and `ai-logs/` deliverables are the brief's own requirement and are separate from this rule.
- `.github` issue/PR templates and the new-issue skill were not generated.

## Consequences

- Fewer moving parts; history is a simple linear log.
- If the repo is later shared with collaborators, supersede this with a branch/PR flow.
