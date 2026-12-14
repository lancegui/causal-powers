#!/usr/bin/env bash
# Deterministic harness for hooks/stop-gate (the Choices gate): synthetic
# single-line JSONL transcripts + a temp project, asserting block / no-block on stdout.
# Run: bash scripts/test-stop-gate.sh   (exit 0 = all cases pass)
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
GATE="$ROOT/hooks/stop-gate"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/cp-stopgate-test-XXXXXX")"
trap 'rm -rf "$WORK"' EXIT
fails=0

# one-line JSONL entries in the canonical transcript shape
write_line() { printf '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"%s","input":{"file_path":"%s","content":"x"}}]}}\n' "$1" "$2"; }
skill_line() { printf '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Skill","input":{"skill":"%s"}}]}}\n' "$1"; }

run_case() { # $1 name  $2 expect: block|silent  $3 transcript-file  $4 session-id  [$5 last_assistant_message]
  # env -u LANG -u LC_ALL mirrors the hook runtime (C locale) — a UTF-8 dev shell
  # masks locale-dependent grep behavior (the [^\n] bug shipped exactly that way).
  local msg="${5:-Done. **Choices I made**: none open.}"
  local out; out="$(printf '{"session_id":"%s","transcript_path":"%s","cwd":"%s","last_assistant_message":"%s"}' "$4" "$3" "$PROJ" "$msg" \
    | env -u LANG -u LC_ALL bash "$GATE")"
  local got="silent"; printf '%s' "$out" | grep -q '"decision": *"block"' && got="block"
  if [ "$got" = "$2" ]; then echo "PASS  $1"; else echo "FAIL  $1 (expected $2, got $got)"; fails=$((fails+1)); fi
}

PROJ="$WORK/proj"; mkdir -p "$PROJ"; : > "$PROJ/analysis-plan.md"

# 1: debugging fired, no lesson, no analysis code -> silent (the lessons gate is gone)
T="$WORK/t1.jsonl"; skill_line "causal-powers:wrong-number-debugging" > "$T"
run_case "debugging-without-lesson-silent" silent "$T" "s1-$$"

# 2: deliverable writes, no verification -> silent (verification is never gated)
T="$WORK/t2.jsonl"; { write_line Write "$PROJ/output/tab_did_main.tex"; write_line Write "$PROJ/figures/fig1_trend.png"; } > "$T"
run_case "deliverable-paths-never-block" silent "$T" "s2-$$"

# --- Choices gate (runs in every project, before the opt-in check) ---
user_line() { printf '{"type":"user","message":{"role":"user","content":"build the county panel"}}\n'; }
rscript_line() { printf '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Bash","input":{"command":"Rscript code/build.R"}}]}}\n'; }
NOPLAIN="$WORK/plain"; mkdir -p "$NOPLAIN"
T="$WORK/c1.jsonl"; { user_line; write_line Write "$PROJ/code/build_panel.R"; } > "$T"
run_case "choices-missing-after-R-script-blocks" block "$T" "c1-$$" "The panel is built: 300 rows."
run_case "choices-table-present-silent" silent "$T" "c2-$$" "Built. **Choices I made** | choice | used |"
run_case "choices-reply-asks-silent" silent "$T" "c3-$$" "Two choices move the totals. Which ratio should I use?"
T="$WORK/c4.jsonl"; { user_line; write_line Write "$PROJ/notes/plan.md"; } > "$T"
run_case "choices-no-code-silent" silent "$T" "c4-$$" "Plan written."
T="$WORK/c6.jsonl"; { write_line Write "$PROJ/code/build_panel.R"; user_line; } > "$T"
run_case "choices-code-in-earlier-turn-silent" silent "$T" "c6-$$" "Sure, here is the explanation."
PROJ_SAVE="$PROJ"; PROJ="$NOPLAIN"
T="$WORK/c5.jsonl"; { user_line; rscript_line; } > "$T"
run_case "choices-rscript-run-blocks-without-opt-in" block "$T" "c5-$$" "Elasticity is 0.21."
PROJ="$PROJ_SAVE"
out="$(printf '{"session_id":"c7-%s","transcript_path":"%s","cwd":"%s","stop_hook_active":true,"last_assistant_message":"x"}' "$$" "$WORK/c1.jsonl" "$PROJ" | env -u LANG -u LC_ALL bash "$GATE")"
if printf '%s' "$out" | grep -q block; then echo "FAIL  choices-stop-hook-active-silent"; fails=$((fails+1)); else echo "PASS  choices-stop-hook-active-silent"; fi
rm -f "${TMPDIR:-/tmp}"/cp-stop-choices-c*-"$$"-*

echo "----"
[ "$fails" -eq 0 ] && echo "ALL PASS" || echo "$fails FAILURE(S)"
exit "$fails"
