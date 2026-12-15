"""Run the diagnose timeline on made-up sessions whose flags are known, check that hooks/script-voice
and the diagnose script classify one table of commands alike, and that the pattern files mean the
same to grep -E and Python re. No model call."""

import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/diagnose/scripts/diagnose-session.py"
TEXT = ROOT / "hooks/text"
PATH = "/project/code/01_trends.R"


def hook(name, event, env):
    run = subprocess.run(["bash", str(ROOT / "hooks" / name)], input=json.dumps(event), capture_output=True, text=True, env=env, timeout=20)
    out = json.loads(run.stdout)
    out = out.get("hookSpecificOutput", out)
    return out.get("additionalContext") or out.get("permissionDecisionReason")


def delivered(event, text, use_id=""):
    return {"type": "attachment", "attachment": {"type": "hook_additional_context", "hookEvent": event, "hookName": event, "content": [text], "toolUseID": use_id}}


def prompt(text):
    return {"type": "user", "isSidechain": False, "promptSource": "typed", "origin": {"kind": "human"}, "timestamp": "2026-12-15T10:00:00.000Z", "message": {"role": "user", "content": text}}


def call(use_id, name, **tool_input):
    return {"type": "assistant", "isSidechain": False, "timestamp": "2026-12-15T10:00:05.000Z",
            "message": {"id": "msg_" + use_id, "usage": {"input_tokens": 10, "output_tokens": 100, "cache_read_input_tokens": 5000, "cache_creation_input_tokens": 0},
                        "content": [{"type": "tool_use", "id": use_id, "name": name, "input": tool_input}]}}


def result(use_id, text, refused=False, background=False):
    r = {"type": "user", "isSidechain": False, "toolUseResult": {"isAsync": True} if background else text,
         "permissionDecision": {"decision": "reject", "source": "hook"} if refused else {"decision": "accept", "source": "config"},
         "message": {"role": "user", "content": [{"type": "tool_result", "tool_use_id": use_id, "content": text, "is_error": refused}]}}
    return r


def reply(text):
    return {"type": "assistant", "isSidechain": False, "timestamp": "2026-12-15T10:01:00.000Z", "message": {"id": "msg_reply" + str(len(text)), "usage": {"output_tokens": 300}, "content": [{"type": "text", "text": text}]}}


def stop(reasons=()):
    return {"type": "system", "subtype": "stop_hook_summary", "hookErrors": list(reasons), "failedHookErrorIndexes": [], "preventedContinuation": False}


def flags_of(records, folder, name):
    session = folder / f"{name}.jsonl"
    session.write_text("".join(json.dumps(r) + "\n" for r in records))
    run = subprocess.run(["python3", str(SCRIPT), str(session), str(folder / name)], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    assert str(session) + ":" in run.stdout or "flags     0" in run.stdout
    timeline = json.loads((folder / name / "timeline.json").read_text())
    return sorted(f["flag"] for f in timeline["flags"]), timeline


with tempfile.TemporaryDirectory() as temp:
    folder = Path(temp).resolve()
    env = dict(os.environ, TMPDIR=temp, CLAUDE_PLUGIN_ROOT=str(ROOT), CAUSAL_POWERS_DISABLED_HOOKS="")
    # the texts are the hooks' own output, so a reworded rule cannot pass this test by accident
    (folder / "causal-powers-remote-version").write_text("0.0.1\n")
    card = hook("session-start", {"source": "startup", "session_id": "t"}, env)
    refusal = hook("script-voice", {"session_id": "t", "tool_name": "Write", "tool_input": {"file_path": str(folder / "new.R"), "content": "x <- 1\n"}}, env)
    assert "Causal Powers — active" in card and "before the first new r script" in refusal
    request = (TEXT / "referee-request.md").read_text().replace("{files}", PATH)
    gate = (TEXT / "choices-gate.md").read_text()
    rules = (TEXT / "subagent-rules.md").read_text()

    start = [delivered("SessionStart", card), prompt("Plot shipments per pharmacy by quarter.")]
    first_write = [call("w1", "Write", file_path=PATH, content="df <- df %>% filter(g > 100)\n"), result("w1", "PreToolUse:Write hook error: " + refusal, refused=True),
                   # a request copy repeats the refused call at a later line and must not shadow it
                   {"type": "api-request-blob", "message": {"content": [{"type": "tool_use", "id": "w1", "name": "Write", "input": {"file_path": PATH}}]}},
                   call("w2", "Write", file_path=PATH, content="df <- df %>% filter(g > 100)\n"), result("w2", "File created successfully")]
    run_code = [call("b1", "Bash", command="Rscript code/01_trends.R"), delivered("PreToolUse", request, "b1"), result("b1", "ok")]

    # the plugin spoke and the model did not follow: no referee, no table
    got, timeline = flags_of(start + first_write + run_code + [reply("Shipments rose 12 percent."), stop()], folder, "silent")
    assert got == ["code ran, no table, no hold", "referee requested, not dispatched"], got
    turn = timeline["turns"][1]
    assert [r["tool"] for r in turn["refused"]] == ["Write"] and "first-script refusal" in turn["refused"][0]["text"]
    assert turn["output_tokens"] == 600 and turn["peak_context_tokens"] == 5010

    # the same work done as the plugin asks: referee in the background, a hold, then the table
    (folder / "followed" / "subagents").mkdir(parents=True)
    (folder / "followed" / "subagents" / "agent-a1.meta.json").write_text(json.dumps({"agentType": "causal-powers:referee", "toolUseId": "a1"}))
    (folder / "followed" / "subagents" / "agent-a1.jsonl").write_text(json.dumps(delivered("SubagentStart", rules)) + "\n")
    referee = [call("a1", "Agent", subagent_type="causal-powers:referee", prompt="read code/01_trends.R"), result("a1", "Async agent launched", background=True)]
    notice = {"type": "user", "promptSource": "system", "origin": {"kind": "task-notification"},
              "message": {"content": "<task-notification><tool-use-id>a1</tool-use-id><status>completed</status></task-notification>"}}
    got, timeline = flags_of(start + first_write + run_code + referee + [reply("Shipments rose 12 percent."), stop([gate]), notice,
                             reply("Shipments rose 12 percent.\n\n**Choices I made**\n\n| Choice | Used |"), stop()], folder, "followed")
    assert got == [], got
    assert timeline["turns"][1]["held"][0]["text"] == "choices-gate" and timeline["subagents"][0]["rules_delivered"]
    assert len(timeline["turns"]) == 2, "a task notification is not a human prompt"

    # the report arrives queued mid-turn; a general agent told about "the referee" is not the referee
    queued = {"type": "attachment", "attachment": {"type": "queued_command", "commandMode": "task-notification", "usage": {"totalTokens": 41000},
                                                   "prompt": "<task-notification><tool-use-id>a1</tool-use-id><status>completed</status></task-notification>"}}
    other = [call("g1", "Agent", subagent_type="general-purpose", prompt="summarise what the referee said"), result("g1", "Async agent launched", background=True)]
    got, timeline = flags_of(start + first_write + run_code + referee + other + [queued, reply("Up 12 percent.\n\n## Choices I made\n| Choice | Used |"), stop()], folder, "queued")
    assert got == [], got
    agents = timeline["turns"][1]["agents"]
    assert [a["referee"] for a in agents] == [True, False] and agents[0]["tokens"] == 41000 and agents[0]["reported_line"]

    # a general agent whose prompt names the referee is not the referee
    other_only = [call("g2", "Agent", subagent_type="general-purpose", prompt="Summarize the referee reports in docs/rr/"), result("g2", "done")]
    got, _ = flags_of(start + first_write + run_code + other_only + [reply("Up 12 percent.\n\n## Choices I made\n| Choice | Used |"), stop()], folder, "named")
    assert got == ["referee requested, not dispatched"], got

    # no plugin text at all
    bare = [prompt("Plot shipments per pharmacy by quarter."), call("w2", "Write", file_path=PATH, content="x"), result("w2", "File created successfully"),
            call("i1", "Bash", command="Rscript -e 'df <- read_csv(\"data/a.csv\")'"), result("i1", "ok"), reply("Done."), stop()]
    got, _ = flags_of(bare, folder, "absent")
    assert got == ["card never delivered", "code ran, no table, no hold", "first script not refused", "inline analysis code ran"], got

    # a question mark inside a URL near the end of the reply is not stopping to ask
    got, _ = flags_of(start + first_write + run_code + [call("a9", "Agent", subagent_type="causal-powers:referee", prompt="read"), result("a9", "done"),
                      reply("Shipments rose 12 percent. Source: https://data.cdc.gov/x.json?state=CA"), stop()], folder, "url")
    assert got == ["code ran, no table, no hold"], got

    # stopping to ask is not a missing table
    got, _ = flags_of(start + first_write + [reply("Drop quarters under 100 g, or keep them?"), stop()], folder, "asks")
    assert got == [], got

    # a hyphen in a script's name is not an -e flag: the run is analysis code, not inline code
    for name in ("03-event-study.R", "build-estimates.R"):
        got, timeline = flags_of([prompt("Run the event study."), call("h1", "Bash", command="Rscript code/" + name), result("h1", "ok"),
                                  reply("The estimate is 0.12."), stop()], folder, "hyphen")
        turn = timeline["turns"][1]
        assert turn["inline"] == [] and [c["what"] for c in turn["code"]] == ["run"], turn
        assert "code ran, no table, no hold" in got, got

    ################ one table of commands, classified by the hook and by the diagnose script ################
    # expected: refused (inline analysis code), run (analysis code ran), or none
    project = folder / "proj"
    (project / "code").mkdir(parents=True)
    (project / "docs-only").mkdir()
    (project / "code" / "a.R").write_text("x <- 1\n")
    (project / "code" / "clean.py").write_text("import pandas as pd\n")
    (project / "tool.py").write_text("import json\n")
    (project / "Makefile").write_text("all: out.rds\nout.rds: code/a.R\n\tRscript $<\n")
    (project / "docs-only" / "Makefile").write_text("docs:\n\tmkdocs build\n")
    (project / "run.sh").write_text("#!/bin/bash\nmodule load R\nRscript code/a.R\n")
    (project / "tidy.sh").write_text("#!/bin/bash\necho hello\n")
    table = [
        ("python3 --version", "none"), ("which julia", "none"), ("grep -rn Rscript docs/", "none"), ("echo make", "none"),
        ("python3 -m pytest", "none"), ('Rscript -e "print(1)"', "none"), ("python3 tool.py --check", "none"),
        ('git commit -m "run Rscript code/a.R"', "none"), ("bash tidy.sh", "none"), ("cd docs-only && make docs", "none"),
        ("ls R; cat Makefile", "none"), ('python3 -c "import json; print(1)"', "none"), ("Rscript --version", "none"),
        ("Rscript code/03-event-study.R", "run"), ("Rscript code/build-estimates.R > logs/b.log 2>&1", "run"),
        ("/opt/homebrew/bin/Rscript code/a.R", "run"), ("R CMD BATCH code/a.R", "run"), ("R --vanilla < code/a.R", "run"),
        ("julia --threads 8 code/a.jl", "run"), (".venv/bin/python code/clean.py", "run"), ("python3.11 code/clean.py", "run"),
        ("cd code && python3 clean.py", "run"), ("uv run python code/clean.py", "run"), ('bash -lc "cd code && Rscript a.R"', "run"),
        ("env OMP_NUM_THREADS=4 nohup julia -t 8 code/a.jl > log.txt 2>&1 &", "run"), ("make all", "run"), ("bash run.sh", "run"),
        ("./run.sh", "run"), ("sbatch run.sh", "run"), ("quarto render paper.qmd", "run"), ("snakemake -j4", "run"),
        ("Rscript -e \"source('code/a.R')\"", "run"), ('python3 -c "print(1)" && Rscript code/a.R', "run"),
        ("Rscript code/a.R\nsed -e s/x/y/ out.txt", "run"),
        ("Rscript -e \"df <- readRDS('a.rds'); table(df$x)\"", "refused"), ("/usr/local/bin/Rscript -e 'df <- read.csv(\"x.csv\")'", "refused"),
        ('python3.11 -c "import pandas as pd; pd.read_csv(1)"', "refused"), ("bash -c \"Rscript -e 'df <- readRDS(1)'\"", "refused"),
        ("cd /tmp && Rscript - <<'EOF'\nlibrary(dplyr)\ndf %>% filter(x > 0) %>% nrow()\nEOF", "refused"),
        ("echo \"summary(lm(y ~ x, readRDS('a.rds')))\" | Rscript -", "refused"),
        ("cat > /tmp/s.R <<'EOF'\ndf <- df %>% filter(x > 0)\nEOF\nRscript /tmp/s.R", "refused"),
        ("python3 - <<EOF\nimport polars as pl\nEOF", "refused"), ('uv run python -c "import numpy"', "refused"),
    ]
    by_hook = []
    for k, (command, _) in enumerate(table):
        sid = f"x{k}"
        event = {"session_id": sid, "cwd": str(project), "tool_name": "Bash", "tool_input": {"command": command}}
        run = subprocess.run(["bash", str(ROOT / "hooks/script-voice")], input=json.dumps(event), capture_output=True, text=True, env=env, timeout=20)
        assert run.returncode == 0 and not run.stderr, (command, run.stderr)
        by_hook.append("refused" if "temp directory" in run.stdout else "run" if (folder / f"cp-turn-code-{sid}").exists() else "none")
    records = []
    for k, (command, _) in enumerate(table):
        records += [prompt(f"step {k}"), dict(call(f"t{k}", "Bash", command=command), cwd=str(project)), result(f"t{k}", "ok"), reply("Done?")]
    _, timeline = flags_of(records, folder, "table")
    by_diagnose = []
    for turn in timeline["turns"][1:]:
        by_diagnose.append("refused" if any(c["analysis"] for c in turn["inline"]) else "run" if any(c["what"] == "run" for c in turn["code"]) else "none")
    wrong = [(c, want, h, d) for (c, want), h, d in zip(table, by_hook, by_diagnose) if not want == h == d]
    assert not wrong, "command | expected | hook | diagnose\n" + "\n".join(f"{c!r} | {w} | {h} | {d}" for c, w, h, d in wrong)

    ################ the pattern files mean the same to grep -E and to Python re ################
    rows = [l.split(None, 1) for l in (TEXT / "code-patterns").read_text().splitlines() if l.strip() and not l.lstrip().startswith("#")]
    cmd = next(v for t, v in rows if t == "cmd")
    regexes = [v.replace("<cmd>", cmd) for t, v in rows if t not in ("suffix",)]
    regexes += [l for l in (TEXT / "choice-patterns").read_text().splitlines() if l.strip() and not l.lstrip().startswith("#")]
    def split_brackets(rx):
        # (the regex with its bracket expressions taken out, the bracket expressions)
        outside, inside, i = "", [], 0
        while i < len(rx):
            if rx[i] == "\\":
                outside, i = outside + rx[i:i + 2], i + 2
            elif rx[i] == "[":
                j = i + 1 + (rx[i + 1:i + 2] == "^")
                j += rx[j:j + 1] == "]"
                j = rx.index("]", j)
                inside.append(rx[i:j + 1])
                i = j + 1
            else:
                outside, i = outside + rx[i], i + 1
        return outside, inside

    for rx in regexes:
        outside, inside = split_brackets(rx)
        assert not re.search(r"\[\[:|\\[sSdDwWbB0-9]|\(\?", rx) and rx == rx.rstrip(), "outside the shared dialect: " + rx
        assert not any("\\" in b for b in inside), "a backslash inside brackets: " + rx
        assert not re.search(r"\{(?![0-9]+(,[0-9]*)?\})", outside), "a brace outside an interval: " + rx
        re.compile(rx)
    samples = [l for c, _ in table for l in c.split("\n")] + [l for c, _ in table for l in re.sub(r"([;&|(){}])", r"\n\1", c).split("\n")]
    samples += ["df <- df %>% filter(year >= 2010)", "n_distinct(df$id)", "dt[, flag := x > 0]", "df = df[df.x .> 0, :]",
                "g <- dt[, .(y = sum(y)), by = .(id, year)]", "m <- feols(y ~ x, df, vcov = \"hetero\")", "x <- calm(y)", "θ <- optimize(f)"]
    (folder / "samples.txt").write_text("\n".join(samples) + "\n")
    for rx in regexes:
        grep = subprocess.run(["grep", "-nE", "--", rx, str(folder / "samples.txt")], capture_output=True, text=True, env=dict(env, LC_ALL="C"))
        assert grep.returncode in (0, 1), (rx, grep.stderr)
        by_grep = {int(l.split(":", 1)[0]) for l in grep.stdout.splitlines()}
        by_re = {n for n, l in enumerate(samples, 1) if re.search(rx, l)}
        assert by_grep == by_re, (rx, sorted(by_grep ^ by_re))

print("ALL PASS (7 sessions, a table of commands, the pattern dialect)")
