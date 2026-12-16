#!/usr/bin/env bash
# Word and character budgets for everything the plugin injects into context. The card and the hooks are
# what reliably reaches the model (skills mostly do not load), and every added line competes
# with the user's own context, so each injection has a cap. A failing line means: compress or
# evict something before adding.
# Characters: Claude Code caps additionalContext at 10,000 characters per field and replaces the
# overflow with a 2,000-character preview, so the card as injected stays <= 9,500 and every other
# hook output (additionalContext, a PreToolUse permissionDecisionReason, a Stop reason) <= 9,000.
# Run: bash scripts/test-budgets.sh   (exit 0 = all within budget)
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
fails=0

check() { # $1 label  $2 count  $3 cap  [$4 unit, default words]
  if [ "$2" -le "$3" ]; then echo "PASS  $1: $2 / $3 ${4:-words}"; else echo "FAIL  $1: $2 / $3 ${4:-words}"; fails=$((fails+1)); fi
}
text_of_context() { python3 -c 'import json,sys; d=json.load(sys.stdin); h=d.get("hookSpecificOutput",d); sys.stdout.write(h.get("additionalContext") or h.get("permissionDecisionReason") or d.get("reason",""))'; }
words_of_context() { text_of_context | wc -w | tr -d ' '; }
chars_of() { python3 -c 'import sys; print(len(sys.stdin.read()))'; }

# the always-on card (line 1 is the editing comment)
check "card (session-context.md)" "$(sed 1d "$ROOT/hooks/session-context.md" | wc -w | tr -d ' ')" 900

# the card as injected by hooks/session-start: wrapper included, and the stale-version note
# simulated at its longest realistic form (both versions 12 characters long)
mkdir -p "$TMP/ss/.claude-plugin" "$TMP/ss/hooks"
cp "$ROOT/hooks/session-start" "$ROOT/hooks/session-context.md" "$TMP/ss/hooks/"
printf '{"version": "100.100.1000"}\n' > "$TMP/ss/.claude-plugin/plugin.json"
echo 199.199.1999 > "$TMP/causal-powers-remote-version"
card="$(echo '{"source":"startup"}' | TMPDIR="$TMP" CLAUDE_PLUGIN_ROOT="$TMP/ss" bash "$TMP/ss/hooks/session-start" | text_of_context)"
printf '%s' "$card" | grep -q 'Plugin stale' || { echo "FAIL  card as injected: stale-version note not simulated"; fails=$((fails+1)); }
check "card as injected (session-start, stale note on)" "$(printf '%s' "$card" | chars_of)" 9500 chars

# subagent start
sa="$(echo '{}' | bash "$ROOT/hooks/subagent-context" | text_of_context)"
check "subagent-context" "$(printf '%s' "$sa" | wc -w | tr -d ' ')" 550
check "subagent-context" "$(printf '%s' "$sa" | chars_of)" 9000 chars

# prompt nudges, a prompt that trips all five at once (their longest possible output)
all="verify these numbers; this number looks wrong; look up the enforcement date; referee this analysis; diagnose this session"
pr="$(printf '{"session_id":"budget-%s","prompt":"%s"}' "$$" "$all" | TMPDIR="$TMP" CLAUDE_PLUGIN_ROOT=x bash "$ROOT/hooks/prompt-nudges" | text_of_context)"
check "prompt-nudges, all five ($(printf '%s' "$pr" | grep -c '^Causal Powers:') nudges)" "$(printf '%s' "$pr" | chars_of)" 9000 chars

# every text added in step 4, one source file each: word cap, then character cap
for f in referee-request:120 referee-stop:120 referee-again:120 referee-refuse:120 referee-rows:60 acquisition-card:150 commit-card:150 \
         author-standards:70 inline-code:100 nudge-check:80 nudge-wrong-number:80 nudge-looked-up-fact:80 nudge-referee:80 nudge-diagnose:80 \
         codex-review:60 codex-referee-request:40 codex-referee-stop:40 codex-referee-wait:20 codex-search:20; do
  name="${f%%:*}"; cap="${f##*:}"
  check "text/${name}.md" "$(wc -w < "$ROOT/hooks/text/${name}.md" | tr -d ' ')" "$cap"
  check "text/${name}.md" "$(chars_of < "$ROOT/hooks/text/${name}.md")" 9000 chars
done

# the referee request as injected, with five long pending paths
sid="budget-$$-ref"; long="$TMP/projects/a-long-project-name/code/02_build_estimation_dataset"
for i in 1 2 3 4 5; do printf '%s_%s.R\n' "$long" "$i" >> "$TMP/cp-ref-pending-$sid"; done
t="$(printf '{"session_id":"%s","tool_name":"Bash","tool_input":{"command":"Rscript code/a.R"}}' "$sid" | TMPDIR="$TMP" bash "$ROOT/hooks/script-voice" | text_of_context)"
check "referee request as injected (5 files)" "$(printf '%s' "$t" | chars_of)" 9000 chars
for card in WebSearch; do
  t="$(printf '{"session_id":"budget-%s-acq","tool_name":"%s","tool_input":{"query":"q"}}' "$$" "$card" | TMPDIR="$TMP" bash "$ROOT/hooks/script-voice" | text_of_context)"
  check "acquisition card as injected" "$(printf '%s' "$t" | chars_of)" 9000 chars
done
t="$(printf '{"session_id":"budget-%s-both","tool_name":"Bash","tool_input":{"command":"git commit -m x && Rscript -e \\"library(rvest)\\""}}' "$$" | TMPDIR="$TMP" bash "$ROOT/hooks/script-voice" | text_of_context)"
check "commit + acquisition cards in one deny" "$(printf '%s' "$t" | wc -w | tr -d ' ')" 300
check "commit + acquisition cards in one deny" "$(printf '%s' "$t" | chars_of)" 9000 chars

# plan resume, every snapshot field at its 260-character excerpt limit
mkdir -p "$TMP/pr/docs/analysis/phases"; long="$(printf 'x%.0s' $(seq 1 400))"
printf 'updated: %s\nactive_phase: p\nnext_action: %s\nread_for_current_task:\n  - %s\n' "$long" "$long" "$long" > "$TMP/pr/docs/analysis/index.yaml"
printf 'status: %s\n' "$long" > "$TMP/pr/docs/analysis/phases/p.yaml"
printf 'id: %s\ndecision: %s\n' "$long" "$long" > "$TMP/pr/docs/analysis/decisions.yaml"
t="$(cd "$TMP/pr" && echo '{"hook_event_name":"SessionStart"}' | CLAUDE_PLUGIN_ROOT=x bash "$ROOT/hooks/plan-resume" | text_of_context)"
check "plan-resume snapshot" "$(printf '%s' "$t" | chars_of)" 9000 chars

# write-time voice: first-write deny per language, and the long-session reminder
for ext in R jl py; do
  sid="budget-$$-$ext"
  t="$(printf '{"session_id":"%s","tool_name":"Write","tool_input":{"file_path":"%s/new.%s"}}' "$sid" "$TMP" "$ext" \
    | TMPDIR="$TMP" bash "$ROOT/hooks/script-voice" | text_of_context)"
  cap=470; [ "$ext" = py ] && cap=400
  check "script-voice first write (.$ext)" "$(printf '%s' "$t" | wc -w | tr -d ' ')" "$cap"
  check "script-voice first write (.$ext)" "$(printf '%s' "$t" | chars_of)" 9000 chars
done
sid="budget-$$-rem"
for i in 1 2 3 4 5 6 7 8 9; do
  printf '{"session_id":"%s","tool_name":"Write","tool_input":{"file_path":"%s/r%s.R"}}' "$sid" "$TMP" "$i" | TMPDIR="$TMP" bash "$ROOT/hooks/script-voice" >/dev/null
done
t="$(printf '{"session_id":"%s","tool_name":"Write","tool_input":{"file_path":"%s/r10.R"}}' "$sid" "$TMP" | TMPDIR="$TMP" bash "$ROOT/hooks/script-voice" | text_of_context)"
check "script-voice long-session reminder" "$(printf '%s' "$t" | wc -w | tr -d ' ')" 200
check "script-voice long-session reminder" "$(printf '%s' "$t" | chars_of)" 9000 chars

# stop-gate choices block (hooks/script-voice marks the turn as having written analysis code)
mkdir -p "$TMP/p"; : > "$TMP/cp-turn-code-budget-$$"
{ printf '{"type":"user","message":{"role":"user","content":"go"}}\n'
  printf '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Write","input":{"file_path":"%s/p/a.R","content":"x"}}]}}\n' "$TMP"; } > "$TMP/t.jsonl"
t="$(printf '{"session_id":"budget-%s","transcript_path":"%s/t.jsonl","cwd":"%s/p","last_assistant_message":"Done."}' "$$" "$TMP" "$TMP" \
  | TMPDIR="$TMP" env -u LANG -u LC_ALL bash "$ROOT/hooks/stop-gate" | text_of_context)"
check "stop-gate choices reason" "$(printf '%s' "$t" | wc -w | tr -d ' ')" 150
check "stop-gate choices reason" "$(printf '%s' "$t" | chars_of)" 9000 chars

# the Codex Stop reason as injected by hooks/codex.py: referee hold with five long files plus the
# Choices gate, the longest reason it gives
cx="$TMP/causal-powers-codex-$(id -u)"; mkdir -m 700 "$cx"
h="$(printf '%s' budget-codex | python3 -c 'import hashlib,sys; print(hashlib.sha256(sys.stdin.read().encode()).hexdigest())')"
long="$TMP/projects/a-long-project-name/code/02_build_estimation_dataset"
for i in 1 2 3 4 5; do printf '%s_%s.R\n' "$long" "$i" >> "$cx/cp-ref-requested-$h"; done
: > "$cx/cp-turn-code-$h"
t="$(printf '{"hook_event_name":"Stop","session_id":"budget-codex","cwd":"%s","last_assistant_message":"Done."}' "$TMP" \
  | TMPDIR="$TMP" python3 "$ROOT/hooks/codex.py" | text_of_context)"
check "codex Stop reason as injected (5 files)" "$(printf '%s' "$t" | wc -w | tr -d ' ')" 320
check "codex Stop reason as injected (5 files)" "$(printf '%s' "$t" | chars_of)" 9000 chars

echo "----"
[ "$fails" -eq 0 ] && echo "ALL WITHIN BUDGET" || echo "$fails OVER BUDGET"
exit "$fails"
