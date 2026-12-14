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

# --- referee hold: hooks/script-voice asked for the referee this turn (cp-ref-requested) ---
ST="$WORK/state"; mkdir -p "$ST"
ref_case() { # $1 name  $2 expect: referee|choices-rows|choices|silent  $3 transcript  $4 sid  $5 message  [$6 TMPDIR]
  local out got=silent
  out="$(printf '{"session_id":"%s","transcript_path":"%s","cwd":"%s","last_assistant_message":"%s"}' "$4" "$3" "$PROJ" "$5" \
    | TMPDIR="${6:-$ST}" env -u LANG -u LC_ALL bash "$GATE")"
  if printf '%s' "$out" | grep -q 'has not been dispatched'; then got=referee
  elif printf '%s' "$out" | grep -q 'A referee ran'; then got=choices-rows
  elif printf '%s' "$out" | grep -q '"decision": *"block"'; then got=choices; fi
  if [ -n "$out" ] && ! printf '%s' "$out" | python3 -c 'import json,sys; json.load(sys.stdin)' 2>/dev/null; then got="invalid-json"; fi
  if [ "$got" = "$2" ]; then echo "PASS  $1"; else echo "FAIL  $1 (expected $2, got $got)"; fails=$((fails+1)); fi
}
agent_line() { printf '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Agent","input":{"description":"audit","subagent_type":"causal-powers:referee","run_in_background":true,"prompt":"read code/build.R"}}]}}\n'; }
T="$WORK/r1.jsonl"; { user_line; write_line Write "$PROJ/code/build.R"; rscript_line; } > "$T"
TA="$WORK/r2.jsonl"; { user_line; write_line Write "$PROJ/code/build.R"; rscript_line; agent_line; } > "$TA"
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r1"
ref_case "referee-due-not-dispatched-blocks" referee "$T" r1 "Built. **Choices I made** | a | b |"
ref_case "referee-block-only-once" silent "$T" r1 "Built. **Choices I made** | a | b |"
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r2"
ref_case "referee-dispatched-table-present-silent" silent "$TA" r2 "Built. **Choices I made** | a | b |"
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r3"
ref_case "referee-dispatched-no-table-choices-gate-with-rows-sentence" choices-rows "$TA" r3 "The elasticity is 0.21."
ref_case "referee-not-due-choices-gate-unchanged" choices "$T" r4 "The elasticity is 0.21."
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r5"
ref_case "referee-due-unreadable-transcript-silent" silent "$WORK/missing.jsonl" r5 "Done."
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r6"
ref_case "referee-due-unwritable-state-silent" silent "$T" r6 "Built. **Choices I made** | a |" "$WORK/no/such/dir"
mkdir -p "$WORK/ro"; printf '%s\n' "$PROJ/code/build.R" > "$WORK/ro/cp-ref-requested-r7"; chmod 555 "$WORK/ro"
ref_case "referee-due-read-only-state-dir-silent" silent "$T" r7 "Built. **Choices I made** | a |" "$WORK/ro"
chmod 755 "$WORK/ro"

# --- a user turn that spans a background referee and its task notification ---
# typed prompt -> script written and run -> referee dispatched -> Stop while it runs: silent ->
# task notification -> reply without a table: Choices block + rows sentence, once -> table: silent
SVH="$ROOT/hooks/script-voice"; PNH="$ROOT/hooks/prompt-nudges"; S=seq1
hook() { printf '%s' "$2" | TMPDIR="$ST" env -u LANG -u LC_ALL bash "$1" >/dev/null 2>&1; }
stop_seq() { # $1 name  $2 expect  $3 message  [$4 background_tasks json]
  local out got=silent
  out="$(printf '{"session_id":"%s","transcript_path":"%s","cwd":"%s","stop_hook_active":false,"last_assistant_message":"%s"%s}' "$S" "$TS" "$PROJ" "$3" "${4:+,\"background_tasks\":$4}" \
    | TMPDIR="$ST" env -u LANG -u LC_ALL bash "$GATE")"
  if printf '%s' "$out" | grep -q 'has not been dispatched'; then got=referee
  elif printf '%s' "$out" | grep -q 'Choices I made table' && printf '%s' "$out" | grep -q 'A referee ran'; then got=choices-rows
  elif printf '%s' "$out" | grep -q '"decision": *"block"'; then got=choices; fi
  if [ "$got" = "$2" ]; then echo "PASS  $1"; else echo "FAIL  $1 (expected $2, got $got)"; fails=$((fails+1)); fi
}
TS="$WORK/seq.jsonl"; touch "$PROJ/build.R"
user_line > "$TS"
hook "$PNH" "{\"session_id\":\"$S\",\"prompt\":\"build the county panel\"}"
hook "$SVH" "{\"session_id\":\"$S\",\"cwd\":\"$PROJ\",\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$PROJ/build.R\",\"content\":\"df <- df %>% filter(year >= 2010)\"}}"
write_line Write "$PROJ/build.R" >> "$TS"
hook "$SVH" "{\"session_id\":\"$S\",\"cwd\":\"$PROJ\",\"tool_name\":\"Bash\",\"tool_input\":{\"command\":\"Rscript build.R\"}}"
rscript_line >> "$TS"
[ -s "$ST/cp-ref-requested-$S" ] && echo "PASS  seq: run requested the referee" || { echo "FAIL  seq: run requested the referee"; fails=$((fails+1)); }
hook "$SVH" "{\"session_id\":\"$S\",\"tool_name\":\"Agent\",\"tool_input\":{\"subagent_type\":\"causal-powers:referee\",\"run_in_background\":true,\"prompt\":\"read build.R\"}}"
agent_line >> "$TS"
BG='[{"id":"a1","type":"subagent","status":"running","agent_type":"causal-powers:referee","description":"audit"}]'
stop_seq "seq: Stop while the referee runs in the background is silent" silent "The referee is still reading." "$BG"
stop_seq "seq: a finished referee in background_tasks does not hold" choices-rows "The referee is still reading." '[{"id":"a1","type":"subagent","status":"completed","agent_type":"causal-powers:referee"}]'
rm -f "$ST"/cp-stop-choices-turn-"$S"
stop_seq "seq: another agent in flight does not hold" choices-rows "The referee is still reading." '[{"id":"a2","type":"subagent","status":"running","agent_type":"general-purpose"}]'
rm -f "$ST"/cp-stop-choices-turn-"$S"
printf '{"type":"user","message":{"role":"user","content":"<task-notification><task-id>a1</task-id><status>completed</status></task-notification>"}}\n' >> "$TS"
hook "$PNH" "{\"session_id\":\"$S\",\"prompt\":\"<task-notification><task-id>a1</task-id></task-notification>\"}"
stop_seq "seq: after the notification, a reply without a table: Choices block with the rows sentence" choices-rows "The panel has 300 rows; the referee raised two points."
stop_seq "seq: ... once" silent "The panel has 300 rows; the referee raised two points."
stop_seq "seq: reply with the table: silent" silent "Built. **Choices I made** | a | b |"
rm -f "$ST"/cp-stop-choices-turn-"$S"
stop_seq "seq: reply with the table, gate not yet used: silent" silent "Built. **Choices I made** | a | b |"
hook "$PNH" "{\"session_id\":\"$S\",\"prompt\":\"thanks\"}"
printf '{"type":"user","message":{"role":"user","content":"thanks"}}\n' >> "$TS"
stop_seq "seq: the next typed prompt with no code is silent" silent "You are welcome."

# --- a subagent ran the code; the main session never called the referee ---
S=seq2; TS="$WORK/seq2.jsonl"; { user_line; } > "$TS"
hook "$PNH" "{\"session_id\":\"$S\",\"prompt\":\"have a subagent build it\"}"
hook "$SVH" "{\"session_id\":\"$S\",\"agent_id\":\"g1\",\"agent_type\":\"general-purpose\",\"cwd\":\"$PROJ\",\"tool_name\":\"Write\",\"tool_input\":{\"file_path\":\"$PROJ/build.R\",\"content\":\"m <- feols(y ~ x, df)\"}}"
hook "$SVH" "{\"session_id\":\"$S\",\"agent_id\":\"g1\",\"agent_type\":\"general-purpose\",\"cwd\":\"$PROJ\",\"tool_name\":\"Bash\",\"tool_input\":{\"command\":\"Rscript build.R\"}}"
stop_seq "seq2: subagent ran new choices, no referee call: blocks with referee-stop" referee "The subagent built it. **Choices I made** | a |"
stop_seq "seq2: ... once" silent "The subagent built it. **Choices I made** | a |"


echo "----"
[ "$fails" -eq 0 ] && echo "ALL PASS" || echo "$fails FAILURE(S)"
exit "$fails"
