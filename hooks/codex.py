"""Translate local Codex events to the shared Causal Powers hooks."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
REFEREE = "causal-powers-referee"
DISABLED = os.environ.get("CAUSAL_POWERS_DISABLED_HOOKS", "").split(",")
state = Path(tempfile.gettempdir()) / ("causal-powers-codex-" + str(os.getuid()))
secure = False


def log(line):
    # One line per failure in the private state directory, where a maintainer can find it.
    if secure:
        try:
            with open(state / "codex-errors.log", "a") as errors:
                errors.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S')} {line}\n")
        except OSError:
            pass


def fail_open(error_type, error, trace):
    # A Codex user sees silence, never a traceback or a failed hook.
    here = [frame.lineno for frame in traceback.extract_tb(trace) if frame.filename == __file__]
    log(f"codex.py:{here[-1] if here else '?'} {error_type.__name__}: {error}")
    os._exit(0)


sys.excepthook = fail_open
state.mkdir(mode=0o700, exist_ok=True)
if state.is_symlink() or state.stat().st_uid != os.getuid() or state.stat().st_mode & 0o077:
    sys.exit(0)
secure = True

event = json.load(sys.stdin)
kind = event.get("hook_event_name")
tool = event.get("tool_name")
sid = event.get("session_id")
if not sid:
    sys.exit(0)

# Keep the same id across child agents and compaction. Never put raw ids in paths.
sid = event["session_id"] = hashlib.sha256(sid.encode()).hexdigest()
if event.get("agent_id"):
    event["agent_id"] = hashlib.sha256(event["agent_id"].encode()).hexdigest()
# The shared hooks read tool_input.command as one string. Should Codex send an argv list
# (["bash", "-lc", "Rscript a.R"], ["apply_patch", patch]), pass on the script it runs.
argv = event.get("tool_input", {}).get("command") if isinstance(event.get("tool_input"), dict) else None
if isinstance(argv, list) and argv and all(isinstance(part, str) for part in argv):
    shell = len(argv) == 3 and Path(argv[0]).name in {"bash", "sh", "zsh"} and argv[1] in {"-c", "-lc"}
    event["tool_input"]["command"] = argv[-1] if shell or argv[0] == "apply_patch" else " ".join(argv)
env = dict(os.environ, CP_CLIENT="codex", CLAUDE_PLUGIN_ROOT=str(ROOT), TMPDIR=str(state))
requested = state / f"cp-ref-requested-{sid}"
finished = state / f"cp-codex-reviewed-{sid}"
started = state / f"cp-codex-reading-{sid}"
ran = state / f"cp-turn-code-{sid}"


def invoke(name):
    interpreter = sys.executable if name.endswith(".py") else "bash"
    cwd = event.get("cwd")
    proc = subprocess.run(
        [interpreter, str(HERE / name)], input=json.dumps(event, ensure_ascii=False),
        text=True, capture_output=True, env=env,
        cwd=cwd if isinstance(cwd, str) and os.path.isdir(cwd) else None,
    )
    if proc.stderr.strip():
        log(f"{name} {kind}: {proc.stderr.strip().splitlines()[-1]}")
    try:
        output = json.loads(proc.stdout) if proc.stdout.strip() else {}
    except ValueError:
        log(f"{name} {kind}: output is not JSON")
        return {}
    return output if isinstance(output, dict) else {}


def context(name):
    output = invoke(name)
    return output.get("hookSpecificOutput", output).get("additionalContext", "")


def text(name):
    # A missing rule file means stay silent, as in the shared hooks.
    try:
        return (HERE / "text" / (name + ".md")).read_text().strip()
    except OSError:
        return ""


def review(name, files=""):
    # Codex has no Agent tool to name: the installed role, else a worker reading the brief.
    note = text(name).replace("{review}", text("codex-review"))
    return note.replace("{brief}", f"{ROOT}/agents/referee.md").replace("{files}", files)


output = {}
parts = []
if kind == "SessionStart":
    card = context("session-start")
    if card:
        parts.append(card)
        # Hosted search has no PreToolUse event. Strip the retry instruction.
        if "script-voice" not in DISABLED:
            search, notice = text("codex-search"), text("acquisition-card").split(" This notice appears once")[0]
            if search and notice:
                parts.append(search + "\n" + notice)
    parts.append(context("plan-resume"))

elif kind == "UserPromptSubmit":
    note = context("prompt-nudges")
    if "causal-powers:referee" in note:
        note = note.replace("causal-powers:referee", REFEREE) + "\n" + review("codex-review")
    parts.append(note)

elif kind == "SubagentStart":
    if event.get("agent_type") == REFEREE and requested.exists() and event.get("agent_id"):
        started.write_text(event["agent_id"])
    parts.append(context("subagent-context"))

elif kind == "SubagentStop":
    if (event.get("agent_type") == REFEREE and started.exists()
            and started.read_text() == event.get("agent_id") and event.get("last_assistant_message")):
        finished.touch()
        started.unlink(missing_ok=True)

elif kind == "PreToolUse" and "script-voice" not in DISABLED:
    if tool == "apply_patch":
        output = invoke("codex-patch.py")
    elif tool == "Bash":
        output = invoke("script-voice")
        note = output.get("hookSpecificOutput", {}).get("additionalContext", "")
        if "causal-powers:referee" in note:
            # A second run with new choices needs its own review, even in the same turn.
            parts.append(review("codex-referee-request", ", ".join(requested.read_text().splitlines())))
    elif tool == "spawn_agent" and event.get("tool_input", {}).get("agent_type") == REFEREE:
        parts.append(text("codex-referee-wait"))

elif kind == "Stop" and "stop-gate" not in DISABLED and not event.get("stop_hook_active"):
    # No dependency on Claude's JSONL transcript or background_tasks fields.
    # Each gate holds once per typed prompt, under the markers hooks/prompt-nudges clears.
    reply = (event.get("last_assistant_message") or "").strip().lower()
    # A reply that ends in a question is asking, as in hooks/stop-gate: it skips the Choices
    # gate, never the referee hold. A review done without delegation carries the label it was
    # told to use, at the start of a line.
    asking = reply.endswith("?")
    inline = re.search(r"^[\W_]*inline review", reply, re.M)
    held = state / f"cp-ref-blocked-{sid}"
    gated = state / f"cp-stop-choices-turn-{sid}"
    reasons = []
    if requested.exists() and not finished.exists() and not inline and not held.exists():
        reasons.append(review("codex-referee-stop", ", ".join(requested.read_text().splitlines())))
        held.touch()
    if ran.exists() and "choices i made" not in reply and not asking and not gated.exists():
        reasons.append(text("choices-gate"))
        gated.touch()
        if requested.exists() and finished.exists():
            reasons.append(text("referee-rows"))
    if any(reasons):
        output = {"decision": "block", "reason": "\n".join(filter(None, reasons))}

if any(parts):
    output = {"hookSpecificOutput": {"hookEventName": kind,
                                     "additionalContext": "\n\n".join(filter(None, parts))}}
if output or kind in {"Stop", "SubagentStop"}:
    print(json.dumps(output))
