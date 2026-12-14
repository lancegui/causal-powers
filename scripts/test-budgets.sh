#!/usr/bin/env bash
# Word budgets for everything the plugin injects into context. The card and the hooks are
# what reliably reaches the model (skills mostly do not load), and every added line competes
# with the user's own context, so each injection has a cap. A failing line means: compress or
# evict something before adding.
# Run: bash scripts/test-budgets.sh   (exit 0 = all within budget)
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
fails=0

check() { # $1 label  $2 words  $3 cap
  if [ "$2" -le "$3" ]; then echo "PASS  $1: $2 / $3 words"; else echo "FAIL  $1: $2 / $3 words"; fails=$((fails+1)); fi
}
words_of_context() { python3 -c 'import json,sys; d=json.load(sys.stdin); h=d.get("hookSpecificOutput",d); print(len((h.get("additionalContext") or h.get("permissionDecisionReason") or d.get("reason","")).split()))'; }

# the always-on card (line 1 is the editing comment)
check "card (session-context.md)" "$(sed 1d "$ROOT/hooks/session-context.md" | wc -w | tr -d ' ')" 1215

# subagent start
check "subagent-context" "$(echo '{}' | bash "$ROOT/hooks/subagent-context" | words_of_context)" 550

# write-time voice: first-write deny per language, and the long-session reminder
for ext in R jl py; do
  sid="budget-$$-$ext"
  n="$(printf '{"session_id":"%s","tool_name":"Write","tool_input":{"file_path":"%s/new.%s"}}' "$sid" "$TMP" "$ext" \
    | TMPDIR="$TMP" bash "$ROOT/hooks/script-voice" | words_of_context)"
  check "script-voice first write (.$ext)" "$n" 400
done
sid="budget-$$-rem"
for i in 1 2 3 4 5 6 7 8 9; do
  printf '{"session_id":"%s","tool_name":"Write","tool_input":{"file_path":"%s/r%s.R"}}' "$sid" "$TMP" "$i" | TMPDIR="$TMP" bash "$ROOT/hooks/script-voice" >/dev/null
done
n="$(printf '{"session_id":"%s","tool_name":"Write","tool_input":{"file_path":"%s/r10.R"}}' "$sid" "$TMP" | TMPDIR="$TMP" bash "$ROOT/hooks/script-voice" | words_of_context)"
check "script-voice long-session reminder" "$n" 200

# stop-gate choices block
mkdir -p "$TMP/p"
{ printf '{"type":"user","message":{"role":"user","content":"go"}}\n'
  printf '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Write","input":{"file_path":"%s/p/a.R","content":"x"}}]}}\n' "$TMP"; } > "$TMP/t.jsonl"
n="$(printf '{"session_id":"budget-%s","transcript_path":"%s/t.jsonl","cwd":"%s/p","last_assistant_message":"Done."}' "$$" "$TMP" "$TMP" \
  | TMPDIR="$TMP" env -u LANG -u LC_ALL bash "$ROOT/hooks/stop-gate" | words_of_context)"
check "stop-gate choices reason" "$n" 150

# skill-chain: the longest per-skill message
max=0; worst=""
for s in $(ls "$ROOT/skills"); do
  n="$(printf '{"tool_name":"Skill","tool_input":{"skill":"causal-powers:%s"}}' "$s" | bash "$ROOT/hooks/skill-chain" 2>/dev/null \
    | python3 -c 'import json,sys
try:
    d=json.load(sys.stdin); h=d.get("hookSpecificOutput",d); print(len((h.get("additionalContext") or "").split()))
except Exception:
    print(0)')"
  [ "$n" -gt "$max" ] && { max=$n; worst=$s; }
done
check "skill-chain longest message ($worst)" "$max" 300

echo "----"
[ "$fails" -eq 0 ] && echo "ALL WITHIN BUDGET" || echo "$fails OVER BUDGET"
exit "$fails"
