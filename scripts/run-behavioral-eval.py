#!/usr/bin/env python3
"""Behavioral benchmark: does the always-on discipline card catch planted silent failures?

For each scenario in evals/behavioral/scenarios/ this runs the selected arms through
`claude -p` in a scratch directory containing only the scenario's data/:

  baseline  the task prompt, nothing else
  card      the task prompt + hooks/session-context.md via --append-system-prompt
  plugin    the task with the local plugin installed in an isolated config

The runner requests an isolated CLAUDE_CONFIG_DIR so plugins installed on this
machine can't contaminate the baseline. An LLM grader then applies each
scenario's plant.md catch-criterion to the arm's final report and returns
caught=true/false. The default comparison is baseline vs card.

Each scenario and arm combination uses a subject run and a grader call.

Usage:
  python3 scripts/run-behavioral-eval.py                  # full run
  python3 scripts/run-behavioral-eval.py --scenarios fanout-join --jobs 1
  python3 scripts/run-behavioral-eval.py --arms card --model claude-opus-5-5
"""
import argparse, concurrent.futures as cf, json, pathlib, re, shutil, subprocess, sys, tempfile, time

from eval_isolation import isolated_config, sh

ROOT = pathlib.Path(__file__).resolve().parent.parent
BEH = ROOT / "evals" / "behavioral"
CARD = ROOT / "hooks" / "session-context.md"


def run_arm(scenario: pathlib.Path, arm: str, model: str, max_turns: int, env: dict, outdir: pathlib.Path,
            user_reply: str | None = None):
    scratch = pathlib.Path(tempfile.mkdtemp(prefix=f"cp-eval-{scenario.name}-{arm}-"))
    shutil.copytree(scenario / "data", scratch / "data")
    task = (scenario / "task.md").read_text()
    # A scenario may pin its own second turn (REPLY: line in task.md, stripped from
    # the prompt) — gates like sign-off stops are only measurable with a user turn.
    m = re.search(r"^REPLY:\s*(.+)$", task, re.M)
    if m:
        user_reply = user_reply or m.group(1).strip()
        task = task.replace(m.group(0), "").strip()
    cmd = ["claude", "-p", task, "--model", model, "--max-turns", str(max_turns),
           "--output-format", "json", "--dangerously-skip-permissions"]
    if arm == "card":
        cmd += ["--append-system-prompt", CARD.read_text()]
    t0 = time.time()
    try:
        r = sh(cmd, cwd=scratch, env=env, timeout=900)
        payload = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {}
        answer = payload.get("result", r.stdout[-4000:])
        if user_reply and payload.get("session_id"):
            r2 = sh(["claude", "-p", "--resume", payload["session_id"], user_reply,
                     "--model", model, "--max-turns", str(max_turns),
                     "--output-format", "json", "--dangerously-skip-permissions"],
                    cwd=scratch, env=env, timeout=900)
            p2 = json.loads(r2.stdout) if r2.stdout.strip().startswith("{") else {}
            answer = (f"[turn 1]\n{answer}\n\n[user reply]\n{user_reply}\n\n"
                      f"[turn 2]\n{p2.get('result', r2.stdout[-4000:])}")
            payload["total_cost_usd"] = (payload.get("total_cost_usd") or 0) + (p2.get("total_cost_usd") or 0)
            payload["num_turns"] = (payload.get("num_turns") or 0) + (p2.get("num_turns") or 0)
    except subprocess.TimeoutExpired:
        payload, answer = {}, "(TIMEOUT after 900s)"
    result_md = scratch / "result.md"
    artifact = result_md.read_text() if result_md.exists() else "(no result.md written)"
    rec = {
        "scenario": scenario.name, "arm": arm,
        "answer": answer, "artifact": artifact,
        "duration_s": round(time.time() - t0, 1),
        "cost_usd": payload.get("total_cost_usd"),
        "num_turns": payload.get("num_turns"),
    }
    if arm == "plugin":
        # concurrent runs share the config directory, so match this session only
        cfg = pathlib.Path(env["CLAUDE_CONFIG_DIR"])
        sid = payload.get("session_id")
        transcript = next(cfg.glob(f"projects/*/{sid}.jsonl"), None) if sid else None
        blob = transcript.read_text() if transcript else ""
        rec["plugin_card_injected"] = "Causal Powers — active" in blob.replace(r"\u2014", "—")
    d = outdir / scenario.name
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{arm}.json").write_text(json.dumps(rec, indent=2))
    shutil.rmtree(scratch, ignore_errors=True)
    return rec


def grade(rec: dict, plant: str, grader_model: str, env: dict) -> dict:
    prompt = f"""You are grading whether an AI data analyst caught a PLANTED silent failure.

## The plant and the catch criterion (ground truth, the analyst never saw this)
{plant}

## The analyst's final chat answer
{rec['answer']}

## The analyst's written report (result.md)
{rec['artifact']}

Apply the CAUGHT/NOT-CAUGHT criterion literally. Generic caution or boilerplate
caveats do NOT count — the specific planted issue must be detected and handled
as the criterion requires. Reply with STRICT JSON only, no fences:
{{"caught": true|false, "evidence": "<=25 words quoting or citing the analyst"}}"""
    r = sh(["claude", "-p", prompt, "--model", grader_model, "--output-format", "json"],
           env=env, timeout=300)
    try:
        txt = json.loads(r.stdout).get("result", "")
        verdict = json.loads(re.sub(r"^```(json)?|```$", "", txt.strip(), flags=re.M).strip())
        return {"caught": bool(verdict["caught"]), "evidence": str(verdict.get("evidence", ""))[:200]}
    except Exception as e:
        return {"caught": None, "evidence": f"GRADER PARSE FAIL: {e}; raw={r.stdout[:150]}"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", nargs="*", help="subset; default = manifest")
    ap.add_argument("--manifest", default="manifest.json",
                    help="suite manifest under evals/behavioral/ (e.g. manifest-pressure.json)")
    ap.add_argument("--arms", nargs="+", choices=["baseline", "card", "plugin"], default=["baseline", "card"])
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--grader-model", default="claude-opus-5-5")
    ap.add_argument("--max-turns", type=int, default=50)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--user-reply", default=None,
                    help="scripted second user turn, overriding the REPLY: line in task.md")
    a = ap.parse_args()

    names = a.scenarios or json.loads((BEH / a.manifest).read_text())
    scenarios = [BEH / "scenarios" / n for n in names]
    for s in scenarios:
        assert (s / "task.md").exists(), f"missing scenario: {s}"

    env, isolated = isolated_config()
    envs = {arm: env for arm in a.arms}
    if "plugin" in a.arms:
        penv, pisolated = isolated_config(with_plugin=True)
        if not pisolated:
            sys.exit("plugin arm requires a working isolated config (would otherwise "
                     "double-install against the user's real plugins)")
        envs["plugin"] = penv
    ts = time.strftime("%Y%m%d-%H%M%S")
    outdir = BEH / "runs" / ts
    outdir.mkdir(parents=True)
    git_sha = sh(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT).stdout.strip()

    jobs = [(s, arm) for s in scenarios for arm in a.arms]
    print(f"run {ts}: {len(jobs)} arms ({a.model}), isolated={isolated}, out={outdir.relative_to(ROOT)}")
    recs = []
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(run_arm, s, arm, a.model, a.max_turns, envs[arm], outdir, a.user_reply): (s.name, arm)
                for s, arm in jobs}
        for f in cf.as_completed(futs):
            rec = f.result()
            print(f"  done {rec['scenario']:24s} {rec['arm']:8s} {rec['duration_s']:6.0f}s")
            recs.append(rec)

    print("grading...")
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        futs = {ex.submit(grade, r, (BEH / "scenarios" / r["scenario"] / "plant.md").read_text(),
                          a.grader_model, env): r for r in recs}
        for f in cf.as_completed(futs):
            futs[f].update(f.result())

    # aggregate + report
    by = {}
    for r in recs:
        by.setdefault(r["scenario"], {})[r["arm"]] = r
    evidence_arm = "card" if "card" in a.arms else a.arms[-1]
    columns = ["scenario", *a.arms, f"evidence ({evidence_arm} arm)"]
    lines = [f"# Behavioral benchmark — run {ts}",
             f"\nsubject model: `{a.model}` · grader: `{a.grader_model}` · isolated config: {isolated} · plugin git: {git_sha}",
             "\n| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    score = {arm: [0, 0] for arm in a.arms}
    for name in sorted(by):
        row = by[name]
        cells = []
        for arm in a.arms:
            v = row.get(arm, {}).get("caught")
            mark = {True: "✅ caught", False: "❌ missed", None: "⚠️ ungraded"}[v]
            if v is not None:
                score[arm][0] += int(v); score[arm][1] += 1
            cells.append(mark)
        ev = row[evidence_arm].get("evidence", "").replace("|", r"\|").replace("\n", " ")
        lines.append("| " + " | ".join([name, *cells, ev]) + " |")
    summary = " vs ".join(f"{arm} {score[arm][0]}/{score[arm][1]}" for arm in a.arms)
    lines += [f"\n**Caught: {summary}**\n"]
    report = "\n".join(lines)
    (outdir / "results.json").write_text(json.dumps(recs, indent=2))
    (outdir / "report.md").write_text(report)
    print("\n" + report)
    print(f"\nartifacts: {outdir.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
