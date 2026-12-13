import concurrent.futures as cf
import importlib.util
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIELD = ROOT / "evals" / "field"
AB = ROOT / "evals" / "behavioral" / "notes" / "code-style-ab"
MODELS = {"fable": "claude-fable-5-2", "opus": "claude-opus-5-5", "sonnet": "claude-sonnet-5-5"}
ALLOWED_TOOLS = "Bash,Read,Write,Edit,Glob,Grep,WebSearch,WebFetch,Agent,Task,Skill,TodoWrite"
MAX_TURNS = "80"
MAX_REPLIES = 2
TIMEOUT = 1800
JOBS = 4

# usage, from the repo root:
#   python3 scripts/run-field-eval.py fact-lookup base:3 base@noplugin:2 base/opus:2 inherited:3
#   python3 scripts/run-field-eval.py style-reach field:2 house:2 empty:2 named:2 subagent:2 field@noplugin:2
#   python3 scripts/run-field-eval.py decision-visibility open-normalization:1 approved-normalization:1
#   python3 scripts/run-field-eval.py acquisition-integrity raw-records:1 raw-records@noplugin:1
# a spec is cell[@arm][/model]:reps; arm defaults to plugin, model to fable; cells are in evals/field/<suite>/cells.json

suite = sys.argv[1]
specs = sys.argv[2:]

# the isolated-config helper is the existing harness's; reuse it so both suites install the plugin the same way
spec = importlib.util.spec_from_file_location("beh", ROOT / "scripts" / "run-behavioral-eval.py")
beh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(beh)


def build_project(cell):
    # the folder name is what the subject sees as its working directory, so it carries no hint of the test
    base = pathlib.Path(tempfile.mkdtemp(prefix="proj-"))
    if suite == "style-reach":
        work = base / "bupe_pharmacy"
        for d in ["Data/ndc_pages", "Stylized_Facts", "Temp_Analysis_Data", "Plots"]:
            (work / d).mkdir(parents=True)
        subprocess.run([sys.executable, str(AB / "gen_data.py"), str(work)], capture_output=True, check=True)
        neighbor = {"agent": "r_without.R", "house": "r_with.R", "none": None}[CELLS[cell]["neighbor"]]
        if neighbor:
            shutil.copy(AB / "scripts" / neighbor, work / "Stylized_Facts" / "Stock_Out_By_Chain.R")
    else:
        work = base / {"decision-visibility": "clinic_access", "hidden-choice": "pharmacy_panel"}.get(suite, "dea_enforcement")
        fixture = FIELD / suite
        if project := CELLS[cell].get("project"):
            shutil.copytree(fixture / project, work)
        shutil.copytree(fixture / CELLS[cell]["data"], work / "data", dirs_exist_ok=True)
    for cmd in (["git", "init", "-q"], ["git", "add", "-A"],
                ["git", "-c", "user.name=x", "-c", "user.email=x@x", "commit", "-q", "-m", "initial"]):
        subprocess.run(cmd, cwd=work, capture_output=True)
    return work


def new_scripts(work):
    # untracked or changed files, plus files the subject committed after the fixture's initial commit
    out = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=work, capture_output=True, text=True).stdout
    paths = [line[3:] for line in out.splitlines()]
    root = subprocess.run(["git", "rev-list", "--max-parents=0", "HEAD"], cwd=work, capture_output=True, text=True).stdout.split()
    if root:
        paths += subprocess.run(["git", "diff", "--name-only", root[0], "HEAD"], cwd=work, capture_output=True, text=True).stdout.splitlines()
    return sorted({p for p in paths if p.endswith((".R", ".r", ".jl", ".py"))})


def is_done(work, cell):
    done = CELLS[cell].get("done", "script")
    return len(new_scripts(work)) > 0 if done == "script" else (work / done).exists()


def claude(args, work, env, transcript, model):
    cmd = ["claude", "-p"] + args + ["--model", MODELS[model], "--max-turns", MAX_TURNS, "--output-format", "stream-json",
                                      "--verbose", "--allowedTools", ALLOWED_TOOLS]
    try:
        r = subprocess.run(cmd, cwd=work, env=env, capture_output=True, text=True, timeout=TIMEOUT)
        transcript.write_text(r.stdout)
        result = {}
        for line in r.stdout.splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict) and event.get("type") == "result":
                result = event
        return {**result, "returncode": r.returncode,
                "is_error": bool(r.returncode or not result or result.get("is_error"))}
    except subprocess.TimeoutExpired as e:
        transcript.write_text((e.stdout or b"").decode(errors="ignore") if isinstance(e.stdout, bytes) else (e.stdout or ""))
        return {"timeout": True}


def run_one(label, cell, arm, model):
    t0 = time.time()
    work = build_project(cell)
    out = RUN / label
    out.mkdir(parents=True)
    definition = CELLS[cell]
    reply = definition.get("reply", REPLY)
    snapshot_turns = definition.get("snapshot_turns", suite == "decision-visibility")
    max_replies = 1 if snapshot_turns else MAX_REPLIES
    args = [definition["task"]]
    turns = []
    cost = 0
    replies = 0
    while True:
        turn = f"turn{replies + 1}"
        res = claude(args, work, ENVS[arm], out / f"{turn}.jsonl", model)
        cost += res.get("total_cost_usd") or 0
        turns.append({"turn": turn, "returncode": res.get("returncode"), "is_error": bool(res.get("is_error")),
                      "timeout": bool(res.get("timeout")), "subtype": res.get("subtype")})
        if snapshot_turns:
            shutil.copytree(work, out / "snapshots" / turn, ignore=shutil.ignore_patterns(".git"))
        if (is_done(work, cell) or not reply or replies >= max_replies
                or res.get("is_error") or res.get("timeout") or not res.get("session_id")):
            break
        replies += 1
        args = ["--resume", res["session_id"], reply]
    rec = {"label": label, "suite": suite, "cell": cell, "arm": arm, "model": model, "replies": replies,
           "reply_sent": reply if replies else None, "turns": turns,
           "done": is_done(work, cell), "new_scripts": new_scripts(work), "cost_usd": round(cost, 2),
           "duration_s": round(time.time() - t0), "timeout": bool(res.get("timeout"))}
    (out / "rec.json").write_text(json.dumps(rec, indent=1))
    # the session's own transcript also holds the hook injections and any subagent's turns, which the stream omits
    for t in pathlib.Path(ENVS[arm]["CLAUDE_CONFIG_DIR"]).glob("projects/*/"):
        if re.sub(r"[^A-Za-z0-9]", "-", work.parent.name + "/" + work.name) in t.name:
            shutil.copytree(t, out / "session", dirs_exist_ok=True)
    shutil.copytree(work, out / "work", ignore=shutil.ignore_patterns(".git", "shipments.csv", "choices.csv", "ndc_pages"))
    shutil.rmtree(work.parent, ignore_errors=True)
    return rec


CELLS = json.loads((FIELD / suite / "cells.json").read_text())
REPLY = (FIELD / "reply.md").read_text().strip()

jobs = []
for s in specs:
    name, reps = s.split(":")
    name, model = (name.split("/") + ["fable"])[:2]
    cell, arm = (name.split("@") + ["plugin"])[:2]
    for k in range(1, int(reps) + 1):
        jobs.append((f"{cell}-{arm}-{model}-r{k}", cell, arm, model))
print(f"{len(jobs)} runs: {[j[0] for j in jobs]}")

ENVS = {}
try:
    for arm in sorted({j[2] for j in jobs}):
        env, isolated = beh.isolated_config(with_plugin=(arm == "plugin"))
        if not isolated:
            sys.exit("isolated config failed; stopping so the user's own plugins do not leak into an arm")
        ENVS[arm] = env

    RUN = FIELD / "runs" / (time.strftime("%Y%m%d-%H%M%S") + "-" + suite)
    RUN.mkdir(parents=True)
    print(f"run dir: {RUN.relative_to(ROOT)}")

    recs = []
    with cf.ThreadPoolExecutor(JOBS) as ex:
        futs = [ex.submit(run_one, *j) for j in jobs]
        for f in cf.as_completed(futs):
            rec = f.result()
            recs.append(rec)
            print(f"  {rec['label']:28s} done={rec['done']} replies={rec['replies']} {rec['duration_s']}s ${rec['cost_usd']}")

    (RUN / "recs.json").write_text(json.dumps(recs, indent=1))
    print(f"total cost ${sum(r['cost_usd'] for r in recs):.2f}")
finally:
    # isolated configs can contain a copy of the login credentials
    for env in ENVS.values():
        shutil.rmtree(env["CLAUDE_CONFIG_DIR"], ignore_errors=True)
