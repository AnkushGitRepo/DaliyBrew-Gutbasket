#!/usr/bin/env bash
# Stack-agnostic consistency check for the agent setup. Exit 0 = healthy. Run it in CI and before every PR.
#   1. canonical skills exist; every mirror matches them byte for byte
#   2. every skill has frontmatter: name == folder name, and a description
#   3. no secret-like strings in agent files
#   4. .claude/settings.json is valid JSON, denies reading .env files, never allows them
#   5. AGENTS.md stays under Codex's 32 KiB default limit
#   6. Antigravity rule file is a pointer, not a second rulebook
#   7. no unreplaced {{PLACEHOLDER}} left from the bootstrap
set -uo pipefail
cd "$(dirname "$0")/.."

CANON=".claude/skills"
MIRRORS=(.cursor/skills .agent/skills .agents/skills)
AGENT_PATHS=(.claude/settings.json .claude/skills .cursor .agent .agents .vscode CURSOR.md GEMINI.md CLAUDE.md AGENTS.md ai-logs results config kb eval)
fail=0
bad() { echo "FAIL: $*" >&2; fail=1; }

# 1. mirrors
[ -d "$CANON" ] || { bad "missing $CANON"; exit 1; }
for m in "${MIRRORS[@]}"; do
  [ -d "$m" ] || continue   # an agent you chose not to support
  if ! diff -rq "$CANON" "$m" >/dev/null 2>&1; then
    bad "$m differs from $CANON (run: bash scripts/sync-agent-skills.sh)"
  fi
done

# 2. frontmatter
for dir in "$CANON"/*/; do
  name=$(basename "$dir"); file="$dir/SKILL.md"
  [ -f "$file" ] || { bad "$name has no SKILL.md"; continue; }
  front=$(awk 'NR==1 && $0!="---"{exit} NR>1 && $0=="---"{exit} NR>1{print}' "$file")
  grep -qx "name: $name" <<<"$front" || bad "$name: frontmatter 'name:' must equal the folder name"
  # one-line description (20+ chars) or a YAML block scalar
  grep -Eq '^description: (.{20,}|[>|][+-]?)$' <<<"$front" || bad "$name: missing or too-short 'description:'"
done

# 3. secrets
patterns='AIza[0-9A-Za-z_-]{30,}|sk-[A-Za-z0-9_-]{20,}|sk_(live|test)_[A-Za-z0-9]{10,}|gh[ps]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY|(mongodb(\+srv)?|postgres(ql)?|mysql|redis)://[^[:space:]"<]+:[^[:space:]"<@]+@|eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.|whsec_[A-Za-z0-9]{10,}|xox[baprs]-[A-Za-z0-9-]{10,}'
existing=(); for p in "${AGENT_PATHS[@]}"; do [ -e "$p" ] && existing+=("$p"); done
if [ ${#existing[@]} -gt 0 ] && hits=$(grep -rEIl "$patterns" "${existing[@]}" 2>/dev/null) && [ -n "$hits" ]; then
  bad "secret-like strings in: $(echo "$hits" | tr '\n' ' ')"
fi

# 4. settings
if [ -f .claude/settings.json ]; then
  if command -v python3 >/dev/null 2>&1; then
    python3 - <<'PY' || fail=1
import json, re, sys
try:
    s = json.load(open('.claude/settings.json'))
except Exception as e:
    print(f"FAIL: .claude/settings.json is not valid JSON: {e}", file=sys.stderr); sys.exit(1)
p = s.get('permissions', {})
deny, allow = p.get('deny', []), p.get('allow', [])
ok = True
if not any(re.match(r'Read\(\./\.env', d) for d in deny):
    print("FAIL: settings.json must deny Read(./.env*)", file=sys.stderr); ok = False
if any('.env' in a for a in allow):
    print("FAIL: settings.json must not allow anything touching .env", file=sys.stderr); ok = False
sys.exit(0 if ok else 1)
PY
  else
    echo "WARN: python3 not found, skipped settings.json validation" >&2
  fi
fi

# 5. AGENTS.md size
if [ -f AGENTS.md ]; then
  size=$(wc -c < AGENTS.md | tr -d ' ')
  [ "$size" -lt 32768 ] || bad "AGENTS.md is $size bytes (limit 32768; move detail into docs/)"
else
  bad "AGENTS.md is missing"
fi

# 6. Antigravity pointer
for rule in .agent/rules/*.md; do
  [ -f "$rule" ] || continue
  grep -q 'AGENTS.md' "$rule" || bad "$rule must point to AGENTS.md"
  [ "$(wc -l < "$rule")" -lt 20 ] || bad "$rule is longer than a pointer (<20 lines); rules belong in AGENTS.md"
done

# 7. leftover placeholders
if left=$(grep -rEIl '\{\{[A-Z_]+\}\}' AGENTS.md CLAUDE.md GEMINI.md CURSOR.md docs .claude .cursor .agent .agents .github 2>/dev/null) && [ -n "$left" ]; then
  bad "unreplaced {{PLACEHOLDER}} in: $(echo "$left" | tr '\n' ' ')"
fi

[ "$fail" -eq 0 ] && echo "agent setup OK"
exit "$fail"
