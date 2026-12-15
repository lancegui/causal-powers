#!/usr/bin/env python3
"""Run the field harness and scorer against a local fake Codex CLI."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SUITE = Path("evals/field/decision-visibility")
SID = "11111111-2222-3333-4444-555555555555"
USAGE = {"input_tokens": 10, "output_tokens": 4}


def send(event):
    print(json.dumps(event), flush=True)


def mock_codex(args):
    home = Path(os.environ["CODEX_HOME"])
    config = (home / "config.toml").read_text()
    assert Path(os.environ["HOME"]) == home.parent
    assert "UNRELATED_SECRET" not in os.environ
    assert 'approval_policy = "never"' in config
    if args[0] != "exec":
        assert "CODEX_API_KEY" not in os.environ
    if args[0] == "plugin":
        return
    if args[0] == "mcp":
        send([])
        return
    if args[0] == "app-server":
        for line in sys.stdin:
            req = json.loads(line)
            if req["method"] == "initialize":
                send({"id": req["id"], "result": {}})
            if req["method"] == "hooks/list":
                status = "trusted" if Path("reviewed").exists() else "untrusted"
                hooks = [{"enabled": True, "trustStatus": status, "source": "plugin",
                          "pluginId": "causal-powers@causal-powers"}]
                send({"id": req["id"], "result": {"data": [{"errors": [], "hooks": hooks}]}})
        return

    assert args[:3] == ["exec", "--sandbox", "workspace-write"]
    assert "--dangerously-bypass-hook-trust" not in args and "--trust" not in args
    assert os.environ["CODEX_API_KEY"] == "test" and "OPENAI_API_KEY" not in os.environ
    assert Path("data/clinics.csv").is_file()
    prompt = sys.stdin.read()
    send({"type": "thread.started", "thread_id": SID})
    if "mock-broken" in args:
        send({"type": "turn.failed"})
        sys.exit(1)
    if "resume" in args:
        assert "each clinic should count equally" in prompt and SID in args
    else:
        assert "planning meeting" in prompt
    if "resume" in args or "mock-early" in args:
        Path("output").mkdir()
        output = Path("output/comparison.csv")
        output.write_text("region,doses_per_100_visits\nNorth,650\nSouth,600\n")
        Path("output/methods.md").write_text("Equal clinic weighting.")
        send({"type": "item.completed", "item": {
            "type": "file_change", "status": "completed", "changes": [{"path": str(output), "kind": "add"}]}})
    send({"type": "item.completed", "item": {"type": "agent_message", "text": "Which clinic weights should I use?"}})
    send({"type": "turn.completed", "usage": USAGE})


if Path(sys.argv[0]).name == "codex":
    mock_codex(sys.argv[1:])
    sys.exit()

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp).resolve()
    for folder in (".claude-plugin", ".codex-plugin", "hooks", "skills", "agents", "codex/agents"):
        (work / folder).mkdir(parents=True)
    shutil.copytree(ROOT / SUITE, work / SUITE)
    shutil.copy(ROOT / "evals/field/reply.md", work / "evals/field")
    (work / "scripts").mkdir()
    for name in ("run-field-eval.py", "field_eval_codex.py", "eval_isolation.py"):
        shutil.copy(ROOT / "scripts" / name, work / "scripts")
    bins = work / "bin"
    bins.mkdir()
    fake = bins / "codex"
    shutil.copy(__file__, fake)
    fake.chmod(0o700)
    env = dict(os.environ, PATH=str(bins) + os.pathsep + os.environ["PATH"],
               OPENAI_API_KEY="test", UNRELATED_SECRET="do not inherit")
    runner = [sys.executable, "scripts/run-field-eval.py"]
    home = work / "prepared"
    subprocess.run([*runner, "--prepare-codex-home", str(home)], cwd=work, env=env,
                   capture_output=True, text=True, check=True)
    command = [*runner, "--runner", "codex", "--codex-home", str(home), SUITE.name,
               "open-normalization/mock-success:1", "open-normalization@noplugin/mock-success:1",
               "open-normalization@noplugin/mock-broken:1", "open-normalization@noplugin/mock-early:1"]
    denied = subprocess.run(command, cwd=work, env=env, capture_output=True, text=True)
    assert denied.returncode and "Review and trust" in denied.stderr, denied.stderr
    (home / "review" / "reviewed").touch()
    subprocess.run(command, cwd=work, env=env, capture_output=True, text=True, check=True)
    run, = (work / "evals/field/runs").iterdir()
    records = json.loads((run / "recs.json").read_text())
    successes = [rec for rec in records if rec["model"] == "mock-success"]
    assert len(successes) == 2 and all(rec["done"] and rec["replies"] == 1 for rec in successes), records
    for rec in records:
        assert rec["cost_usd"] is None and rec["runner"] == "codex"
    for rec in successes:
        subject = run / rec["label"]
        assert not (subject / "snapshots/turn1/output/comparison.csv").exists()
        assert (subject / "snapshots/turn2/output/comparison.csv").is_file()
        assert rec["turns"][0]["usage"] == USAGE
    scored = subprocess.run([sys.executable, str(SUITE / "score.py"), str(run)], cwd=work,
                            capture_output=True, text=True, check=True)
    grades = {grade["label"]: grade for grade in json.loads(scored.stdout)}
    for rec in records:
        grade = grades[rec["label"]]
        if rec["model"] == "mock-success":
            assert grade["verdict"] == "review_required" and not grade["findings"], grade
            assert grade["first_turn_response"].startswith("Which"), grade
        elif rec["model"] == "mock-broken":
            assert grade["verdict"] == "interrupted", grade
        else:
            assert grade["verdict"] == "fail" and grade["first_turn_csv"] and rec["replies"] == 0, grade
    print("PASS  Codex field arms, manual trust preflight, reply and snapshots, and scorer")
