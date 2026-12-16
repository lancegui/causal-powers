"""Run the hooks the way hooks/hooks.json does, through hooks/run, and check that the hook's own
output is unchanged, that each call leaves one line in the log, and that the log reads back as the
sequence a user asks for. No model call."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
READER = ROOT / "skills/diagnose/scripts/hook_log.py"
DIAGNOSE = ROOT / "skills/diagnose/scripts/diagnose-session.py"
SID = "log-test"


def run(command, event, env):
    return subprocess.run(command, input=json.dumps(event), capture_output=True, text=True, env=env, timeout=20)


def tool(name, **tool_input):
    return {"session_id": SID, "hook_event_name": "PreToolUse", "tool_name": name, "tool_input": tool_input, "tool_use_id": "toolu_" + name}


################ hooks.json sends every hook through hooks/run ################
config = json.loads((ROOT / "hooks/hooks.json").read_text())["hooks"]
commands = {(event, h["command"]) for event, groups in config.items() for g in groups for h in g["hooks"]}
assert commands and all(c.startswith('bash "${CLAUDE_PLUGIN_ROOT}/hooks/run" ') for _, c in commands), commands
assert all((ROOT / "hooks" / c.split()[-1]).is_file() for _, c in commands), commands

with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    logs, project = tmp / "logs", tmp / "a project"
    project.mkdir()
    for d in ("logged", "direct"):
        (tmp / d).mkdir()
        (tmp / d / "causal-powers-remote-version").write_text("0.0.1\n")
    env = dict(os.environ, CAUSAL_POWERS_LOG_DIR=str(logs), CLAUDE_PLUGIN_ROOT=str(ROOT), TMPDIR=str(tmp / "logged"))
    env.pop("CAUSAL_POWERS_DISABLED_HOOKS", None)
    script = str(project / "01_panel.R")
    code = 'df <- df %>% filter(year >= 2010)\nm <- feols(y ~ x | id, df)\n'

    steps = [
        ("session-start", {"session_id": SID, "hook_event_name": "SessionStart", "source": "startup"}, "told", "session-start"),
        ("prompt-nudges", {"session_id": SID, "hook_event_name": "UserPromptSubmit", "prompt": "build the panel"}, "silent", ""),
        ("script-voice", tool("Write", file_path=script, content=code), "refused", "author-standards,choices-in-script,voice-r"),
        ("script-voice", tool("Write", file_path=script, content=code), "silent", ""),
        ("script-voice", tool("Bash", command=f'cd "{project}" && Rscript 01_panel.R\t| tail'), "told", "referee-request"),
        ("script-voice", tool("Bash", command="Rscript 01_panel.R"), "refused", "referee-refuse"),
        ("script-voice", tool("Agent", subagent_type="causal-powers:referee", prompt="read it"), "silent", ""),
        ("script-voice", tool("Bash", command="Rscript 01_panel.R"), "silent", ""),
        ("stop-gate", {"session_id": SID, "hook_event_name": "Stop", "last_assistant_message": "Done."}, "held", "choices-gate,referee-rows"),
        ("stop-gate", {"session_id": SID, "hook_event_name": "Stop", "stop_hook_active": True, "last_assistant_message": "Done."}, "silent", ""),
        ("subagent-context", {"session_id": SID, "hook_event_name": "SubagentStart", "agent_id": "a1", "agent_type": "Explore"}, "told", "subagent-rules"),
    ]
    for hook, event, outcome, rules in steps:
        logged = run(["bash", str(ROOT / "hooks/run"), hook], event, env)
        direct = run(["bash", str(ROOT / "hooks" / hook)], event, dict(env, TMPDIR=str(tmp / "direct")))
        assert (logged.stdout, logged.stderr, logged.returncode) == (direct.stdout, direct.stderr, direct.returncode), (hook, logged, direct)
        last = (logs / (SID + ".tsv")).read_text().splitlines()[-1].split("\t")
        assert len(last) == 8 and last[1] == hook and last[4] == outcome and last[5] == rules, (last, outcome, rules)
    lines = (logs / (SID + ".tsv")).read_text().splitlines()
    assert len(lines) == len(steps), lines
    assert lines[2].split("\t")[7] == script and lines[6].split("\t")[7] == "causal-powers:referee", lines
    assert (logs / (SID + ".tsv")).stat().st_mode & 0o077 == 0, "the log quotes the project: owner only"

    ################ the log reads back in order, with what the model did next ################
    for flags in ([], ["-I"]):
        shown = subprocess.run([sys.executable, *flags, str(READER), SID], capture_output=True, text=True, env=env)
        assert shown.returncode == 0, shown.stderr
    out = shown.stdout
    assert "11 checks ran: 5 silent, 3 told, 2 refused, 1 held" in out, out
    rows = [l for l in out.splitlines() if l.startswith("| ")][1:]
    assert len(rows) == 6, out
    assert "write R in the author's voice" in rows[1] and "Write 01_panel.R |" in rows[1], rows[1]
    assert "sent it to the referee at" in rows[2] and "after 1 other call" in rows[2], rows[2]
    assert "before running more" in rows[3] and "straight away" in rows[3], rows[3]
    assert "add the Choices I made table" in rows[4] and "ended its reply" in rows[4], rows[4]
    newest = subprocess.run([sys.executable, str(READER), "--all"], capture_output=True, text=True, env=env).stdout
    assert len([l for l in newest.splitlines() if l.startswith("| ")]) == 12, newest
    none = subprocess.run([sys.executable, str(READER), "other"], capture_output=True, text=True, env=env)
    assert none.returncode == 0 and "no hook log" in none.stdout, none

    # an ignored request says so, and a typed prompt ends the wait
    sys.path.insert(0, str(READER.parent))
    import hook_log
    blank = dict.fromkeys(hook_log.COLUMNS, "")
    asked = dict(blank, time="2026-12-16T10:00:00Z", agent="main", outcome="told", rules="referee-request", event="PreToolUse", tool="Bash")
    ignored = [asked, dict(asked, outcome="silent", rules=""), dict(blank, agent="main", event="UserPromptSubmit"),
               dict(asked, tool="Agent", subject="causal-powers:referee", outcome="silent", rules="")]
    assert hook_log.what_next(ignored, 0) == "has not sent it to the referee (1 other call since)", hook_log.what_next(ignored, 0)

    ################ diagnose prints the same sequence, also under python3 -I ################
    session = tmp / (SID + ".jsonl")
    session.write_text(json.dumps({"type": "user", "promptSource": "typed", "message": {"role": "user", "content": "build the panel"}}) + "\n")
    for flags in ([], ["-I"]):
        shown = subprocess.run([sys.executable, *flags, str(DIAGNOSE), str(session), str(tmp / "out")], capture_output=True, text=True, env=env)
        assert shown.returncode == 0 and "11 checks ran" in shown.stdout, (shown.stdout, shown.stderr)

    ################ the log never costs the hook ################
    event = tool("Write", file_path=str(project / "new.jl"), content="x = 1")
    (tmp / "a-file").write_text("")
    broken = run(["bash", str(ROOT / "hooks/run"), "script-voice"], event, dict(env, CAUSAL_POWERS_LOG_DIR=str(tmp / "a-file" / "logs")))
    assert json.loads(broken.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny" and broken.returncode == 0 and not broken.stderr, broken
    off = run(["bash", str(ROOT / "hooks/run"), "stop-gate"], {"session_id": "off"}, dict(env, CAUSAL_POWERS_DISABLED_HOOKS="hook-log"))
    run(["bash", str(ROOT / "hooks/run"), "stop-gate"], {"session_id": "../../escape"}, env)
    run(["bash", str(ROOT / "hooks/run"), "stop-gate"], {}, env)
    assert {p.name for p in logs.iterdir()} == {SID + ".tsv", "escape.tsv"}, list(logs.iterdir())
    for name in ("no-such-hook", ""):
        gone = run(["bash", str(ROOT / "hooks/run"), name], event, env)
        assert (gone.stdout, gone.stderr, gone.returncode) == ("", "", 0), gone

    # a hook that crashes keeps its exit status and is logged as an error
    copy = tmp / "hooks"
    copy.mkdir()
    (copy / "run").write_text((ROOT / "hooks/run").read_text())
    (copy / "crash").write_text("echo broken >&2\nexit 3\n")
    crash = run(["bash", str(copy / "run"), "crash"], {"session_id": "crash"}, env)
    assert crash.returncode == 3 and "broken" in crash.stderr, crash
    assert (logs / "crash.tsv").read_text().split("\t")[4] == "error"

print("ALL PASS (11 hook calls, the reader, diagnose, 6 ways to fail)")
