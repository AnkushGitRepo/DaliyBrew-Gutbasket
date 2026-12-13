#!/usr/bin/env bash
# Mirrors the canonical project skills (.claude/skills) into the other agents' folders:
#   .cursor/skills  (Cursor)   .agent/skills  (Antigravity)   .agents/skills  (Codex; plural, not the same as .agent)
# Each tool only reads its own directory, so the same files live in all four. Edit .claude/skills, then run this script.
# scripts/check-agent-setup.sh fails when the copies differ.
# Remove a destination from DESTS (and from check-agent-setup.sh) if you do not support that agent.
set -euo pipefail
cd "$(dirname "$0")/.."

src=".claude/skills"
DESTS=(.cursor/skills .agent/skills .agents/skills)
[ -d "$src" ] || { echo "missing $src" >&2; exit 1; }

for dest in "${DESTS[@]}"; do
  mkdir -p "$dest"
  # Remove skills that no longer exist in the source, then copy the rest.
  for existing in "$dest"/*/; do
    [ -d "$existing" ] || continue
    [ -d "$src/$(basename "$existing")" ] || rm -r "$existing"
  done
  cp -R "$src"/. "$dest"/
  echo "synced $src -> $dest"
done
