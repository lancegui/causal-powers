"""Exercise full local Codex event sequences through the declared plugin entry point."""

import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = json.loads((ROOT / ".codex-plugin/plugin.json").read_text())
HOOKS = json.loads((ROOT / PLUGIN["hooks"]).read_text())["hooks"]
REF = {"agent_id": "agent1", "agent_type": "causal-powers-referee"}


def fire(kind, **fields):
    event = dict(session_id="session", turn_id="turn", cwd=str(project),
                 hook_event_name=kind, transcript_path=None, **fields)
    group, = HOOKS[kind]
    if "matcher" in group:
        assert re.search(group["matcher"], event["tool_name"])
    handler, = group["hooks"]
    run = subprocess.run(handler["command"], shell=True, input=json.dumps(event), cwd=project,
                         capture_output=True, check=True, env=env, text=True, timeout=10)
    assert not run.stderr, run.stderr
    output = json.loads(run.stdout) if run.stdout else {}
    if "hookSpecificOutput" in output:
        output = output["hookSpecificOutput"]
        assert output["hookEventName"] == kind
    return output


def tool(command, name="Bash"):
    return fire("PreToolUse", tool_name=name, tool_input={"command": command})


def rule(name):
    return (ROOT / "hooks/text" / (name + ".md")).read_text().strip()


# Every rule the adapter speaks lives in hooks/text/, under the caps of scripts/test-budgets.sh.
tree = ast.parse((ROOT / "hooks/codex.py").read_text())
prose = [node.value for node in ast.walk(tree) if isinstance(node, ast.Constant) and isinstance(node.value, str)
         and len(node.value.split()) >= 6 and node.value != ast.get_docstring(tree)]
assert not prose, prose
review = rule("codex-review").replace("{brief}", str(ROOT / "agents/referee.md"))
print("PASS  Codex rule texts live in hooks/text")
assert "diagnose" not in json.dumps(PLUGIN) and "Seven explicit commands" in PLUGIN["interface"]["longDescription"]
print("PASS  the Codex manifest advertises the seven commands that work in Codex")


with tempfile.TemporaryDirectory() as temp:
    project = Path(temp).resolve()
    env = dict(os.environ, TMPDIR=temp, PLUGIN_ROOT=str(ROOT), CAUSAL_POWERS_DISABLED_HOOKS="")
    records = project / "docs/analysis"
    records.mkdir(parents=True)
    (records / "index.yaml").write_text("active_phase: test\nnext_action: update Figure 3\n")
    for source in ["startup", "resume", "fork", "compact"]:
        context = fire("SessionStart", source=source)["additionalContext"]
        assert "update Figure 3" in context and "$causal-powers:roadmap" in context
        assert "Claude Code" not in context and "before you search" in context
        assert rule("codex-search") + "\n" + rule("acquisition-card")[:60] in context
        assert "make the same call again" not in context
        assert len(context) <= 9500, len(context)
    assert "looked up" in fire("UserPromptSubmit", prompt="Find the enforcement date")["additionalContext"]
    assert review in fire("UserPromptSubmit", prompt="review my code")["additionalContext"]
    assert not fire("UserPromptSubmit", prompt="Update Figure 3")
    print("PASS  session, compaction, state, search guidance and prompt nudges")

    for cmd in ("curl -L https://example.org/data", "git commit -m update"):
        assert tool(cmd)["permissionDecision"] == "deny"
        assert not tool(cmd)
    assert not tool("wget https://example.org/data")
    fire("SessionStart", source="compact")
    assert tool("wget https://example.org/data")["permissionDecision"] == "deny"
    assert tool("git commit -m again")["permissionDecision"] == "deny"
    assert "PreCompact" not in HOOKS and "PostCompact" not in HOOKS
    assert tool("Rscript -e 'df <- read.csv(\"foo.csv\")'")["permissionDecision"] == "deny"
    assert not fire("Stop", last_assistant_message="Done")
    print("PASS  download, commit, inline analysis and card resets")

    patch = "*** Begin Patch\n*** Add File: build.R\n+df <- left_join(df, z, by = 'id')\n*** End Patch"
    assert tool(patch, "apply_patch")["permissionDecision"] == "deny"
    assert not tool(patch, "apply_patch")
    notice = tool("Rscript build.R")["additionalContext"]
    assert "build.R" in notice and "causal-powers-referee" in notice
    assert "Inline review" in notice and "causal-powers:referee" not in notice
    assert review in notice and rule("codex-referee-request").split(" {files}")[0] in notice
    spawn = fire("PreToolUse", tool_name="spawn_agent", tool_input={"agent_type": REF["agent_type"]})
    assert spawn["additionalContext"] == rule("codex-referee-wait")
    reply = "Done.\nChoices I made\n| Sample | All | Subset | not run |"
    held = fire("Stop", last_assistant_message="Which units should count?  ")["reason"]
    assert "build.R" in held and review in held and "If already delegated" in held
    assert "Choices I made" not in held
    assert not fire("Stop", last_assistant_message=reply, stop_hook_active=True)
    assert "delegated task" in fire("SubagentStart", **REF)["additionalContext"]
    assert not fire("Stop", last_assistant_message=reply)
    fire("SubagentStop", last_assistant_message="No findings", **REF)
    assert not fire("Stop", last_assistant_message=reply)
    assert "Choices I made" in fire("Stop", last_assistant_message="Done")["reason"]
    print("PASS  first write, join, review completion, Choices gate with no transcript")

    edit = "*** Begin Patch\n*** Update File: sample.R\n@@\n+df <- filter(df, y > 0)\n*** End Patch"
    tool(edit, "apply_patch")
    second = tool("Rscript sample.R")["additionalContext"]
    assert "sample.R" in second and "build.R" in second
    assert not fire("Stop", last_assistant_message=reply)
    fire("UserPromptSubmit", prompt="Thanks")
    assert not fire("Stop", last_assistant_message="You're welcome.")
    print("PASS  later edits reopen review within the typed prompt")

    # Each gate holds at most once per typed prompt, under the markers Claude Code's gate uses.
    fire("UserPromptSubmit", prompt="Run the build")
    tool("Rscript code/a.R")
    stops = [fire("Stop", last_assistant_message="Done.") for _ in range(3)]
    assert "Choices I made" in stops[0]["reason"] and stops[1:] == [{}, {}], stops
    fire("UserPromptSubmit", prompt="Now drop the duplicates")
    tool("*** Begin Patch\n*** Add File: dedup.R\n+df <- distinct(df, id, .keep_all = TRUE)\n*** End Patch", "apply_patch")
    tool("Rscript dedup.R")
    stops = [fire("Stop", last_assistant_message=reply) for _ in range(3)]
    assert "dedup.R" in stops[0]["reason"] and stops[1:] == [{}, {}], stops
    fire("UserPromptSubmit", prompt="Take logs")
    tool("*** Begin Patch\n*** Add File: logs.R\n+df <- mutate(df, ly = log(y))\n*** End Patch", "apply_patch")
    tool("Rscript logs.R")
    assert "logs.R" in fire("Stop", last_assistant_message="I did not do an inline review. Done.")["reason"]
    fire("UserPromptSubmit", prompt="Take logs again")
    tool("*** Begin Patch\n*** Add File: logs2.R\n+df <- mutate(df, lz = log1p(z))\n*** End Patch", "apply_patch")
    tool("Rscript logs2.R")
    assert not fire("Stop", last_assistant_message=reply + "\n\n**Inline review**\n| row |")
    print("PASS  each gate holds once per typed prompt; inline review label")

    # Asking: the last non-space character is "?", and it exempts the Choices gate only.
    fire("UserPromptSubmit", prompt="Plot it")
    tool("Rscript code/a.R")
    # the requests left unanswered above came back with this run: let the referee read them first
    fire("SubagentStart", **REF)
    fire("SubagentStop", last_assistant_message="No findings", **REF)
    assert "Choices I made" in fire("Stop", last_assistant_message="Should I weight? I ran it unweighted.")["reason"]
    fire("UserPromptSubmit", prompt="Plot it again")
    tool("Rscript code/a.R")
    assert not fire("Stop", last_assistant_message="Weighted or not?\n")
    print("PASS  a reply asks only when it ends in a question")

    env["CAUSAL_POWERS_DISABLED_HOOKS"] = "session-start,plan-resume,script-voice,stop-gate,subagent-context"
    assert not fire("SessionStart", source="startup")
    assert not fire("SubagentStart", **REF)
    assert not tool("Rscript -e 'read.csv(\"data.csv\")'")
    assert not fire("Stop", last_assistant_message="Done.")
    print("PASS  kill switches")

    # Fail open: exit 0 with no stderr on any input, a line in the state directory's log instead.
    env["CAUSAL_POWERS_DISABLED_HOOKS"] = ""
    broken = project / "broken"
    shutil.copytree(ROOT / "hooks", broken / "hooks")
    (broken / "hooks/text/choices-gate.md").unlink()
    (broken / "hooks/subagent-context").write_text("echo not json\n")
    errors = Path(temp) / f"causal-powers-codex-{os.getuid()}" / "codex-errors.log"

    def raw(payload, hooks=ROOT / "hooks"):
        run = subprocess.run(["python3", str(hooks / "codex.py")], input=payload, capture_output=True,
                             env=env, text=True, timeout=10)
        assert run.returncode == 0 and not run.stderr, (payload, run.returncode, run.stderr)
        return json.loads(run.stdout) if run.stdout.strip() else {}

    base = {"session_id": "cx1", "cwd": str(project)}
    errors.with_name("cp-ref-requested-" + hashlib.sha256(b"cx1").hexdigest()).write_text("a.R\n")
    start = raw(json.dumps(dict(base, hook_event_name="SubagentStart", agent_type=REF["agent_type"])))
    assert "delegated task" in start["hookSpecificOutput"]["additionalContext"]
    assert not raw(json.dumps({"session_id": "cx1", "agent_type": "x"}))
    assert not raw("not json") and not raw("[1, 2]") and not raw("")
    gone = dict(base, cwd=str(project / "no-such-directory"), hook_event_name="SessionStart", source="startup")
    assert "Causal Powers" in raw(json.dumps(gone))["hookSpecificOutput"]["additionalContext"]
    assert not raw(json.dumps(dict(base, hook_event_name="SubagentStart", agent_id="a", agent_type="worker")), broken / "hooks")
    ran_code = dict(base, session_id="cx2", hook_event_name="PreToolUse", tool_name="Bash",
                    tool_input={"command": "Rscript code/a.R"})
    raw(json.dumps(ran_code), broken / "hooks")
    assert not raw(json.dumps(dict(base, session_id="cx2", hook_event_name="Stop",
                                   last_assistant_message="Done.")), broken / "hooks")
    logged = errors.read_text()
    assert "JSONDecodeError" in logged and "subagent-context SubagentStart: output is not JSON" in logged
    print("PASS  fail open on bad input, missing text, bad hook output and a missing cwd")

    # A command given as an argv list reaches the shared hooks as the script it runs.
    argv = dict(base, session_id="cx3", hook_event_name="PreToolUse", tool_name="Bash")
    out = raw(json.dumps(dict(argv, tool_input={"command": ["bash", "-lc", "curl -L https://example.org/x"]})))
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    out = raw(json.dumps(dict(argv, tool_input={"command": ["Rscript", "-e", "df <- read.csv('a.csv')"]})))
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    patch = ["apply_patch", "*** Begin Patch\n*** Add File: new.py\n+import pandas\n*** End Patch"]
    out = raw(json.dumps(dict(argv, tool_name="apply_patch", tool_input={"command": patch})))
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    print("PASS  argv-list commands")

    # The diagnose command reads Claude Code transcripts only, so Codex hears no diagnose nudge.
    assert not raw(json.dumps(dict(base, hook_event_name="UserPromptSubmit", prompt="diagnose this session")))
    print("PASS  no diagnose nudge in Codex")
