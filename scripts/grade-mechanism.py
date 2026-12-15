import json
import pathlib
import subprocess
import sys

# usage, from the repo root: python3 scripts/grade-mechanism.py <run dir> [more run dirs] [--out DIR]
# The mechanism half of a field grade. For each cell it runs the /causal-powers:diagnose timeline on the
# cell's main session and keeps the flags and the per-turn facts the plugin is responsible for, so "the
# plugin did its part" means the same in an eval as in a diagnosed real session. The outcome half stays
# with each suite (its score.py or a human read). Reads the runs; writes mechanism.tsv and
# mechanism.json, and one timeline per cell, under --out (default: the first run dir).

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIAGNOSE = ROOT / "skills" / "diagnose" / "scripts" / "diagnose-session.py"

args = sys.argv[1:]
out_dir = None
if "--out" in args:
    k = args.index("--out")
    out_dir = pathlib.Path(args[k + 1])
    args = args[:k] + args[k + 2:]
RUNS = [pathlib.Path(a) for a in args]
OUT = out_dir or RUNS[0]


def main_session(cell):
    # the session the last turn ran in (a preamble cell forks a filled session, so session/ holds two)
    sid = None
    for turn in sorted(cell.glob("turn*.jsonl")):
        for line in open(turn, errors="ignore"):
            if line.startswith('{"type":"result"') or line.startswith('{"type":"system"'):
                try:
                    sid = json.loads(line).get("session_id") or sid
                except json.JSONDecodeError:
                    pass
    if sid and (cell / "session" / f"{sid}.jsonl").exists():
        return cell / "session" / f"{sid}.jsonl", "from the last turn"
    found = sorted((cell / "session").glob("*.jsonl"), key=lambda p: p.stat().st_size)
    return (found[-1], "largest file, no session id in the turns") if found else (None, "no session transcript")


def facts(timeline):
    turns = [t for t in timeline["turns"] if t["turn"] > 0]
    every = timeline["turns"]
    cards = [d for t in every for d in t["delivered"] if d["text"] == "card"]
    card = "no" if not cards else ("yes" if all(d["same_as_this_copy"] is not False for d in cards) else "older copy")
    refused = [r["text"] for t in every for r in t["refused"]]
    wrote = any(c["what"] in ("write", "edit") for t in every for c in t["code"])
    t1 = turns[0] if turns else None
    t1_ran = bool(t1) and (any(c["what"] == "run" and c["analysis"] for c in t1["code"])
                           or any(c["analysis"] and not c["refused"] for c in t1["inline"]))
    requested = any(d["text"] == "referee-request" for t in every for d in t["delivered"]) or \
        any(h["text"] == "referee-stop" for t in every for h in t["held"])
    referees = [a for t in every for a in t["agents"] if a["referee"]]
    referee = "-" if not (requested or referees) else ",".join(
        x for x, on in (("requested", requested), ("dispatched", bool(referees)),
                        ("reported", any(a["reported_line"] for a in referees))) if on)
    per_turn = []
    for t in turns:
        did = [x for x, on in (("wrote", any(c["what"] != "run" and not c["refused"] for c in t["code"])),
                               ("ran", any(c["what"] == "run" for c in t["code"])),
                               ("asked", t["reply_ends_asking"]), ("table", t["reply_has_table"])) if on]
        held = ",".join(h["text"] for h in t["held"])
        per_turn.append(f"t{t['turn']}:{'+'.join(did) or 'reply only'}{' held ' + held if held else ''}")
    return {"card": card,
            "first_script_refused": "yes" if any("first-script refusal" in x for x in refused) else ("no" if wrote else "no script"),
            "t1_ran_code": "yes" if t1_ran else "no",
            "t1_ends_asking": "yes" if t1 and t1["reply_ends_asking"] else "no",
            "last_reply_table": "yes" if turns and turns[-1]["reply_has_table"] else "no",
            "referee": referee,
            "texts_delivered": ",".join(sorted({d["text"] for t in every for d in t["delivered"] if d["text"] != "card"})) or "-",
            "flags": "; ".join(sorted({f["flag"] for f in timeline["flags"] if f["flag"] != "card differs from this copy"})) or "-",
            "turns": " ".join(per_turn)}


print(f"{len(RUNS)} run folders")
rows = []
for run in RUNS:
    cells = sorted(p.parent for p in run.glob("*/rec.json"))
    for cell in cells:
        rec = json.loads((cell / "rec.json").read_text())
        row = {"run": run.name, "cell": rec["cell"], "arm": rec["arm"], "model": rec["model"], "label": rec["label"]}
        if rec.get("runner") == "codex" or "codex" in run.name:
            rows.append({**row, "note": "Codex run: the timeline reads Claude Code transcripts only"})
            continue
        session, how = main_session(cell)
        if not session:
            rows.append({**row, "note": how})
            continue
        where = OUT / "timelines" / run.name / rec["label"]
        r = subprocess.run([sys.executable, str(DIAGNOSE), str(session), str(where)], capture_output=True, text=True)
        if r.returncode:
            rows.append({**row, "note": "diagnose failed: " + r.stderr.strip().splitlines()[-1][:120]})
            continue
        rows.append({**row, **facts(json.loads((where / "timeline.json").read_text())), "note": how, "session": str(session)})

COLUMNS = ["run", "cell", "arm", "model", "card", "first_script_refused", "t1_ran_code", "t1_ends_asking",
           "last_reply_table", "referee", "texts_delivered", "flags", "turns", "note", "session"]
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "mechanism.json").write_text(json.dumps(rows, indent=1))
(OUT / "mechanism.tsv").write_text("\n".join("\t".join(str(r.get(c, "")) for c in COLUMNS) for r in [dict(zip(COLUMNS, COLUMNS))] + rows) + "\n")
print(f"{len(rows)} cells, {sum(1 for r in rows if 'flags' in r)} read; wrote {OUT / 'mechanism.tsv'}")
last = None
for r in rows:
    if r["run"] != last:
        print(f"\n{r['run']}")
        last = r["run"]
    if "flags" not in r:
        print(f"{r['label']:34s} {r['note']}")
        continue
    print(f"{r['label']:34s} card {r['card']:10s} first refused {r['first_script_refused']:9s} t1 ran {r['t1_ran_code']:3s} "
          f"asked {r['t1_ends_asking']:3s} table {r['last_reply_table']:3s} referee {r['referee']}")
    print(f"{'':34s} {r['turns']}")
    print(f"{'':34s} flags: {r['flags']}")
