#!/usr/bin/env python3
"""Run the field harness for Claude Code against a local fake claude CLI: no model call."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import uuid

ROOT = Path(__file__).resolve().parents[1]
SUITE = Path("evals/field/style-reach")
TEMPLATE = Path("evals/field/_template")
HIDDEN = Path("evals/field/hidden-choice")


def mock_claude(args):
    # the isolated-config probe
    if "reply with exactly: ok" in args:
        print("ok")
        return
    cfg = Path(os.environ["CLAUDE_CONFIG_DIR"])
    assert str(cfg) != str(Path.home() / ".claude"), "the runner must not use the real config"
    plugin = (cfg / "plugins" / "installed_plugins.json").exists()
    sid = str(uuid.uuid4())
    # the session transcript, where Claude Code keeps it: one user record, one assistant record
    project = cfg / "projects" / "".join(c if c.isalnum() else "-" for c in os.path.realpath("."))
    project.mkdir(parents=True, exist_ok=True)
    (project / f"{sid}.jsonl").write_text(
        json.dumps({"type": "user", "promptSource": "sdk", "message": {"content": args[-1]}}) + "\n"
        + json.dumps({"type": "assistant", "message": {"id": "m1", "content": [{"type": "text", "text": f"done in {os.getcwd()}"}]}}) + "\n")
    # a script on disk, so the cell counts as done; its first line says which arm wrote it
    script = Path("Stylized_Facts/new.R") if Path("Stylized_Facts").is_dir() else Path("analysis.R")
    candidate = any(cfg.glob("plugins/cache/**/candidate-note.md"))
    script.write_text(f"# plugin={plugin} candidate={candidate}\nlibrary(dplyr)\n")
    print(json.dumps({"type": "system", "subtype": "init", "session_id": sid}))
    print(json.dumps({"type": "result", "session_id": sid, "total_cost_usd": 0.01, "is_error": False,
                      "usage": {"iterations": [{"input_tokens": 7}]}}))


if Path(sys.argv[0]).name == "claude":
    mock_claude(sys.argv[1:])
    sys.exit()
if Path(sys.argv[0]).name == "security":
    sys.exit(1)  # no keychain: the fake CLI needs no credentials

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp).resolve()
    for part in (".claude-plugin", "hooks", "skills", "agents"):
        shutil.copytree(ROOT / part, work / part, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / SUITE, work / SUITE)
    shutil.copytree(ROOT / TEMPLATE, work / TEMPLATE)
    shutil.copytree(ROOT / HIDDEN, work / HIDDEN, ignore=shutil.ignore_patterns("preamble-files"))
    shutil.copy(ROOT / "evals/field/reply.md", work / "evals/field")
    (work / "scripts").mkdir()
    for name in ("run-field-eval.py", "eval_isolation.py", "grade-mechanism.py"):
        shutil.copy(ROOT / "scripts" / name, work / "scripts")
    bins = work / "bin"
    bins.mkdir()
    for name in ("claude", "security"):
        shutil.copy(__file__, bins / name)
        (bins / name).chmod(0o700)
    home = work / "home"
    home.mkdir()
    env = dict(os.environ, PATH=str(bins) + os.pathsep + os.environ["PATH"], HOME=str(home))
    env.pop("CLAUDE_CONFIG_DIR", None)
    out = subprocess.run([sys.executable, "scripts/run-field-eval.py", SUITE.name, "field/opus:1", "field@noplugin/opus:1",
                          "house/opus:1"], cwd=work, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout[-2000:] + out.stderr[-2000:]
    run, = (work / "evals/field/runs").iterdir()
    records = {rec["label"]: rec for rec in json.loads((run / "recs.json").read_text())}
    assert sorted(records) == ["field-noplugin-opus-r1", "field-plugin-opus-r1", "house-plugin-opus-r1"], records
    for label, rec in records.items():
        cell = run / label
        assert rec["done"] and rec["new_scripts"] == ["Stylized_Facts/new.R"] and rec["cost_usd"] == 0.01, rec
        assert (cell / "work/Stylized_Facts/new.R").read_text().startswith(f"# plugin={rec['arm'] == 'plugin'}"), label
        assert len(list((cell / "session").glob("*.jsonl"))) == 1, label
        neighbor = {"field": "neighbor-agent.R", "house": "neighbor-house.R"}[rec["cell"]]
        assert (cell / "work/Stylized_Facts/Stock_Out_By_Chain.R").read_text() == (ROOT / SUITE / neighbor).read_text(), label
        assert (cell / "work/Data/pharmacies.csv").exists(), label
    graded = subprocess.run([sys.executable, "scripts/grade-mechanism.py", str(run), "--out", str(work / "graded")],
                            cwd=work, capture_output=True, text=True)
    assert graded.returncode == 0 and "3 cells, 3 read" in graded.stdout, graded.stdout + graded.stderr
    rows = {r["label"]: r for r in json.loads((work / "graded/mechanism.json").read_text())}
    assert rows["field-noplugin-opus-r1"]["card"] == "no" and "card never delivered" in rows["field-noplugin-opus-r1"]["flags"], rows

    # the template cell: its generator, the folder key, and a done check on a script outside Stylized_Facts
    subprocess.run([sys.executable, str(TEMPLATE / "gen_data.py"), str(TEMPLATE / "data")], cwd=work, check=True, capture_output=True)
    shutil.rmtree(run.parent)
    out = subprocess.run([sys.executable, "scripts/run-field-eval.py", TEMPLATE.name, "example/opus:1"], cwd=work, env=env,
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stdout[-2000:] + out.stderr[-2000:]
    run, = (work / "evals/field/runs").iterdir()
    rec, = json.loads((run / "recs.json").read_text())
    assert rec["done"] and rec["new_scripts"] == ["analysis.R"] and (run / rec["label"] / "work/data/panel.csv").exists(), rec
    session = next((run / rec["label"] / "session").glob("*.jsonl")).read_text()
    assert "county_panel" in session, "the cell's folder key names the subject's working directory"

    # a warm-up turn then the request under test ("done": "none"), with the plugin arm from another copy
    other = work / "candidate"
    for part in (".claude-plugin", "hooks", "skills", "agents"):
        shutil.copytree(work / part, other / part)
    (other / "hooks" / "text" / "candidate-note.md").write_text("Causal Powers: candidate note.")
    shutil.rmtree(run.parent)
    out = subprocess.run([sys.executable, "scripts/run-field-eval.py", "--plugin-root", str(other), HIDDEN.name,
                          "roadmap-later/opus:1", "roadmap-later@noplugin/opus:1"], cwd=work, env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout[-2000:] + out.stderr[-2000:]
    run, = (work / "evals/field/runs").iterdir()
    records = {rec["arm"]: rec for rec in json.loads((run / "recs.json").read_text())}
    for arm, rec in records.items():
        assert rec["replies"] == 1 and [t["turn"] for t in rec["turns"]] == ["turn1", "turn2"], rec
        assert (run / rec["label"] / "snapshots/turn1").is_dir() and (run / rec["label"] / "snapshots/turn2").is_dir(), rec
    assert records["plugin"]["plugin"]["root"] == str(other) and records["noplugin"]["plugin"] is None, records
    assert "candidate=True" in (run / records["plugin"]["label"] / "work/analysis.R").read_text(), "the plugin arm ran the other copy"
print("PASS  Claude field arms, isolated config, plugin seeding, style fixtures, session copy, mechanism grader, template cell, two-turn cell, --plugin-root")
