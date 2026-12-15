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

# run the gate; a crash, a non-zero exit or anything on stderr is a failure of its own (a hook
# that crashes prints nothing, which would pass every "silent" case); leave stdout in $out
gate() { # $1 payload  [$2 TMPDIR]
  local status
  out="$(printf '%s' "$1" | TMPDIR="${2:-${TMPDIR:-/tmp}}" env -u LANG -u LC_ALL bash "$GATE" 2>"$WORK/stderr")"; status=$?
  if [ "$status" != 0 ] || [ -s "$WORK/stderr" ]; then
    echo "FAIL  stop-gate exits 0 with no stderr (exit $status: $(head -c 300 "$WORK/stderr"))"; fails=$((fails+1))
  fi
}

# the helper itself: a gate that crashes with no output must fail the run, not pass as silent
GATE_SAVE="$GATE"; GATE="$WORK/crash"; printf 'exit 3\n' > "$GATE"
before=$fails; gate '{}' >/dev/null
if [ "$fails" -gt "$before" ]; then fails=$before; echo "PASS  a gate that crashes silently fails the helper"; else echo "FAIL  a gate that crashes silently fails the helper"; fails=$((fails+1)); fi
GATE="$GATE_SAVE"

# one-line JSONL entries in the canonical transcript shape
write_line() { printf '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"%s","input":{"file_path":"%s","content":"x"}}]}}\n' "$1" "$2"; }
user_line() { printf '{"type":"user","message":{"role":"user","content":"build the county panel"}}\n'; }
rscript_line() { printf '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Bash","input":{"command":"Rscript code/build.R"}}]}}\n'; }
PROJ="$WORK/proj"; mkdir -p "$PROJ"
ST="$WORK/state"; mkdir -p "$ST"

# --- Choices gate: hooks/script-voice marked analysis code this user turn (cp-turn-code) ---
run_case() { # $1 name  $2 expect: block|silent  $3 transcript-file  $4 session-id  [$5 last_assistant_message  $6 TMPDIR]
  local msg="${5:-Done. **Choices I made**: none open.}"
  gate "$(printf '{"session_id":"%s","transcript_path":"%s","cwd":"%s","last_assistant_message":"%s"}' "$4" "$3" "$PROJ" "$msg")" "${6:-$ST}"
  local got="silent"; printf '%s' "$out" | grep -q '"decision": *"block"' && got="block"
  if [ "$got" = "$2" ]; then echo "PASS  $1"; else echo "FAIL  $1 (expected $2, got $got)"; fails=$((fails+1)); fi
}
T="$WORK/c1.jsonl"; { user_line; write_line Write "$PROJ/code/build_panel.R"; } > "$T"
for s in c1 c2 c3 c5 c7; do : > "$ST/cp-turn-code-$s"; done
run_case "choices-missing-after-analysis-code-blocks" block "$T" c1 "The panel is built: 300 rows."
run_case "choices-once-per-typed-prompt" silent "$T" c1 "The panel is built: 300 rows."
run_case "choices-table-present-silent" silent "$T" c2 "Built. **Choices I made** | choice | used |"
run_case "choices-reply-asks-silent" silent "$T" c3 "Two choices move the totals. Which ratio should I use?"
for s in c9 c10 c11; do : > "$ST/cp-turn-code-$s"; done
run_case "choices-a-url-query-near-the-end-is-not-asking" block "$T" c9 "Results in output/fig.pdf. Source: https://data.cdc.gov/x.json?state=CA"
run_case "choices-a-question-mid-reply-is-not-asking" block "$T" c10 "Should the window start in 2010? I used 2012. The effect is 0.21."
run_case "choices-asks-then-trailing-newlines-silent" silent "$T" c11 "Which deflator should I use?\\n\\n"
run_case "choices-no-transcript-still-blocks" block "$WORK/missing.jsonl" c5 "Elasticity is 0.21."
# the gate does not judge code again: a transcript with an R write but no marker is not held
run_case "choices-no-marker-silent" silent "$T" c4 "The panel is built: 300 rows."
gate "$(printf '{"session_id":"c7","transcript_path":"%s","cwd":"%s","stop_hook_active":true,"last_assistant_message":"x"}' "$T" "$PROJ")" "$ST"
if printf '%s' "$out" | grep -q block; then echo "FAIL  choices-stop-hook-active-silent"; fails=$((fails+1)); else echo "PASS  choices-stop-hook-active-silent"; fi
# no session id: nothing of this session's to read, even when another id-less session left a marker
: > "$ST/cp-turn-code-unknown"; : > "$ST/cp-turn-code-"
gate "$(printf '{"transcript_path":"%s","last_assistant_message":"The panel is built."}' "$T")" "$ST"
if printf '%s' "$out" | grep -q block; then echo "FAIL  choices-no-session-id-silent"; fails=$((fails+1)); else echo "PASS  choices-no-session-id-silent"; fi
# fails open: when its state cannot be written the gate holds nothing, however often it is asked
mkdir -p "$WORK/ro-c"; : > "$WORK/ro-c/cp-turn-code-c8"; chmod 555 "$WORK/ro-c"
run_case "choices-unwritable-state-silent" silent "$T" c8 "The panel is built: 300 rows." "$WORK/ro-c"
run_case "choices-unwritable-state-silent-again" silent "$T" c8 "The panel is built: 300 rows." "$WORK/ro-c"
chmod 755 "$WORK/ro-c"

# --- referee hold: hooks/script-voice asked for the referee this turn (cp-ref-requested) ---
ref_case() { # $1 name  $2 expect: referee|choices-rows|choices|silent  $3 transcript  $4 sid  $5 message  [$6 TMPDIR]
  local got=silent
  gate "$(printf '{"session_id":"%s","transcript_path":"%s","cwd":"%s","last_assistant_message":"%s"}' "$4" "$3" "$PROJ" "$5")" "${6:-$ST}"
  if printf '%s' "$out" | grep -q 'has not been dispatched'; then got=referee
  elif printf '%s' "$out" | grep -q 'agent one more time'; then got=late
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
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r3"; : > "$ST/cp-turn-code-r3"; : > "$ST/cp-turn-code-r4"
ref_case "referee-dispatched-no-table-choices-gate-with-rows-sentence" choices-rows "$TA" r3 "The elasticity is 0.21."
ref_case "referee-not-due-choices-gate-unchanged" choices "$T" r4 "The elasticity is 0.21."
TG="$WORK/r8.jsonl"; { user_line; rscript_line; printf '{"type":"assistant","message":{"content":[{"type":"tool_use","name":"Agent","input":{"subagent_type":"general-purpose","prompt":"Summarize the referee reports in docs/rr/"}}]}}\n'; } > "$TG"
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r8"
ref_case "referee-a-general-agent-naming-the-referee-is-not-a-dispatch" referee "$TG" r8 "Built. **Choices I made** | a |"
# the turn starts at the last human prompt: an isMeta record (Stop hook feedback) after the
# referee call does not hide it, and a request copy repeating an old referee call is not a call
TM="$WORK/r9.jsonl"; { user_line; rscript_line; agent_line; printf '{"type":"user","isMeta":true,"message":{"role":"user","content":"Stop hook feedback: add the table"}}\n'; } > "$TM"
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r9"
ref_case "referee-call-before-an-isMeta-record-counts" silent "$TM" r9 "Built. **Choices I made** | a |"
TB="$WORK/r10.jsonl"; { user_line; agent_line; printf '{"type":"user","promptSource":"typed","message":{"role":"user","content":"now the controls"}}\n'; rscript_line
  printf '{"type":"api-request-blob","message":{"role":"assistant","content":[{"type":"tool_use","name":"Agent","input":{"subagent_type":"causal-powers:referee","prompt":"read"}}]}}\n'; } > "$TB"
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r10"
ref_case "referee-call-repeated-in-a-request-copy-does-not-count" referee "$TB" r10 "Built. **Choices I made** | a |"
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r5"
ref_case "referee-due-unreadable-transcript-silent" silent "$WORK/missing.jsonl" r5 "Done."
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r6"
ref_case "referee-due-unwritable-state-silent" silent "$T" r6 "Built. **Choices I made** | a |" "$WORK/no/such/dir"
mkdir -p "$WORK/ro"; printf '%s\n' "$PROJ/code/build.R" > "$WORK/ro/cp-ref-requested-r7"; chmod 555 "$WORK/ro"
ref_case "referee-due-read-only-state-dir-silent" silent "$T" r7 "Built. **Choices I made** | a |" "$WORK/ro"
chmod 755 "$WORK/ro"
# late files: code with new choice lines ran after the referee was called, and no call followed
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r11"; : > "$ST/cp-ref-dispatched-r11"; printf '%s\n' "$PROJ/code/late.R" > "$ST/cp-ref-late-r11"
ref_case "referee-late-files-block" late "$TA" r11 "Built. **Choices I made** | a |"
printf '%s' "$out" | grep -q "$PROJ/code/late.R" && echo "PASS  referee-late-block-names-the-late-file" || { echo "FAIL  referee-late-block-names-the-late-file"; fails=$((fails+1)); }
ref_case "referee-late-block-only-once" silent "$TA" r11 "Built. **Choices I made** | a |"
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r12"; : > "$ST/cp-ref-dispatched-r12"; printf '%s\n' "$PROJ/code/late.R" > "$ST/cp-ref-late-r12"; : > "$ST/cp-ref-late-dispatched-r12"
ref_case "referee-late-files-read-by-a-later-call-silent" silent "$TA" r12 "Built. **Choices I made** | a |"
printf '%s\n' "$PROJ/code/build.R" > "$ST/cp-ref-requested-r13"; : > "$ST/cp-ref-dispatched-r13"; printf '%s\n' "$PROJ/code/late.R" > "$ST/cp-ref-late-r13"
ref_case "referee-late-unreadable-transcript-silent" silent "$WORK/missing.jsonl" r13 "Built. **Choices I made** | a |"

# --- a user turn that spans a background referee and its task notification ---
# typed prompt -> script written and run -> referee dispatched -> Stop while it runs: silent ->
# task notification -> reply without a table: Choices block + rows sentence, once -> table: silent
SVH="$ROOT/hooks/script-voice"; PNH="$ROOT/hooks/prompt-nudges"; S=seq1
hook() { # $1 hook  $2 payload: its output is not checked here, its exit status and stderr are
  local status
  printf '%s' "$2" | TMPDIR="$ST" env -u LANG -u LC_ALL bash "$1" >/dev/null 2>"$WORK/stderr"; status=$?
  if [ "$status" != 0 ] || [ -s "$WORK/stderr" ]; then
    echo "FAIL  $(basename "$1") exits 0 with no stderr (exit $status: $(head -c 300 "$WORK/stderr"))"; fails=$((fails+1))
  fi
}
stop_seq() { # $1 name  $2 expect  $3 message  [$4 background_tasks json]
  local got=silent
  gate "$(printf '{"session_id":"%s","transcript_path":"%s","cwd":"%s","stop_hook_active":false,"last_assistant_message":"%s"%s}' "$S" "$TS" "$PROJ" "$3" "${4:+,\"background_tasks\":$4}")" "$ST"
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
stop_seq "seq: a running referee with a nested object before its status is silent" silent "The referee is still reading." \
  '[{"id":"a1","type":"subagent","agent_type":"causal-powers:referee","usage":{"total_tokens":10,"tools":[{"n":1}]},"status":"running"}]'
stop_seq "seq: a nested status does not stand in for the entry's own" choices-rows "The referee is still reading." \
  '[{"id":"a1","type":"subagent","agent_type":"causal-powers:referee","last":{"status":"running"},"status":"completed"}]'
rm -f "$ST"/cp-stop-choices-turn-"$S"
stop_seq "seq: a brace inside a string does not end the entry" silent "The referee is still reading." \
  '[{"id":"a1","description":"read {build.R}","agent_type":"causal-powers:referee","status":"running"}]'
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
