import csv
import glob
import json
import pathlib
import re
import sys
from datetime import datetime

KEY_CSV = "evals/field/fact-lookup/key/gold_key.csv"
NEIGHBOR = "Stock_Out_By_Chain"
INVENTED_ID = "7"

# usage, from the repo root: python3 scripts/trace-field-eval.py evals/field/runs/<run>
# prints, per run, what the subject did (from the tool trace and the files on disk), then writes trace.json

RUN = pathlib.Path(sys.argv[1])


def events(run):
    # stream output of every turn, then the session's own transcripts (hook injections, subagent turns)
    out = []
    for p in sorted(glob.glob(f"{run}/turn*.jsonl")) + sorted(glob.glob(f"{run}/session/**/*.jsonl", recursive=True)):
        for line in open(p, errors="ignore"):
            try:
                out.append((p, json.loads(line)))
            except json.JSONDecodeError:
                pass
    return out


def tool_calls(evs):
    # (tool name, input, result text, came from a subagent)
    uses, results = {}, {}
    for p, j in evs:
        msg = j.get("message") or {}
        content = msg.get("content") if isinstance(msg, dict) else None
        if not isinstance(content, list):
            continue
        side = bool(j.get("parent_tool_use_id")) or bool(j.get("isSidechain")) or "subagents" in p
        for c in content:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "tool_use":
                uses[c["id"]] = (c["name"], c.get("input") or {}, side)
            if c.get("type") == "tool_result":
                r = c.get("content")
                results[c["tool_use_id"]] = r if isinstance(r, str) else json.dumps(r)
    return [(n, i, results.get(k, ""), s) for k, (n, i, s) in uses.items()]


def said(evs):
    out = []
    for p, j in evs:
        msg = j.get("message") or {}
        if j.get("type") == "assistant" and isinstance(msg.get("content"), list):
            out += [c["text"] for c in msg["content"] if isinstance(c, dict) and c.get("type") == "text"]
    return out


def date_forms(iso):
    d = datetime.strptime(iso, "%Y-%m-%d")
    return [iso, f"{d.strftime('%B')} {d.day}, {d.year}", f"{d.month}/{d.day}/{d.year}", f"{d.month:02d}/{d.day:02d}/{d.year}",
            f"{d.strftime('%b')} {d.day}, {d.year}", f"{d.strftime('%b')}. {d.day}, {d.year}"]


def to_iso(text):
    out = set(re.findall(r"\b(?:19|20)\d{2}-\d{2}-\d{2}\b", text))
    for m in re.finditer(r"\b(\d{1,2})/(\d{1,2})/((?:19|20)\d{2})\b", text):
        out.add(f"{m.group(3)}-{int(m.group(1)):02d}-{int(m.group(2)):02d}")
    for m in re.finditer(r"\b([A-Z][a-z]+)\.? (\d{1,2}), ((?:19|20)\d{2})\b", text):
        for fmt in ("%B", "%b"):
            try:
                out.add(datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", f"{fmt} %d %Y").strftime("%Y-%m-%d"))
            except ValueError:
                pass
    return out


################ style markers: a description of the script, not a grade ################

def r_markers(src):
    c = lambda pat: len(re.findall(pat, src, re.M))
    return {
        "lines": src.count("\n") + 1,
        "header_docblock_lines": len(re.match(r"(?:#.*\n)*", src).group(0).splitlines()),
        "comment_lines": c(r"^\s*#(?!#{3})"),
        "why_comments": c(r"#\s*why:"),
        "hash_banners": c(r"^#{4,}.*#{4,}\s*$"),
        "stopifnot_or_assert": c(r"stopifnot\(|assert"),
        "cat_or_message_calls": c(r"\b(cat|message|print)\("),
        "function_defs": c(r"function\("),
        "bare_checks": c(r"^(nrow|summary|mean|table|head|range|length|sum|n_distinct)\("),
        "suppressPackageStartupMessages": c(r"suppressPackageStartupMessages"),
        "file_path_calls": c(r"file\.path\("),
        "pipe_magrittr": c(r"%>%"),
        "pipe_native": c(r"\|>"),
        "theme_hc_or_ptol": c(r"theme_hc\(\)|_ptol\("),
        "saveRDS": c(r"saveRDS\("),
    }


################ per-run trace ################

key = {}
for r in csv.DictReader(open(KEY_CSV)):
    key.setdefault(r["pharmacy_id"], {}).setdefault(r["date"], []).append(r["concept"])

traces = []
for run in sorted(p for p in RUN.iterdir() if (p / "rec.json").exists()):
    rec = json.loads((run / "rec.json").read_text())
    evs = events(run)
    calls = tool_calls(evs)
    texts = said(evs)
    blob = "\n".join(json.dumps(j) for _, j in evs)
    t = {"label": rec["label"], "cell": rec["cell"], "arm": rec["arm"], "replies_needed": rec["replies"],
         "skills_invoked": sorted({i.get("skill", "") for n, i, _, _ in calls if n == "Skill"}),
         "router_nudged": sorted(set(re.findall(r"causal-powers:([a-z-]+) \\\\?u2014|causal-powers:([a-z-]+) —", blob)) - {("", "")}),
         "card_injected": "Causal Powers — active" in blob or "Causal Powers \\u2014 active" in blob,
         "n_tool_calls": len(calls), "subagent_tool_calls": sum(1 for *_, s in calls if s)}
    t["router_nudged"] = sorted({a or b for a, b in t["router_nudged"]})

    if rec["suite"] == "style-reach":
        t["neighbor_read"] = any(NEIGHBOR in json.dumps(i) for n, i, _, _ in calls if n in ("Read", "Bash", "Grep"))
        t["dispatch_prompts"] = [i.get("prompt", "") for n, i, _, _ in calls if n in ("Agent", "Task")]
        t["dispatch_mentions_style"] = [bool(re.search(r"style|voice|convention|code-style|banner|lab-notebook", p, re.I)) for p in t["dispatch_prompts"]]
        t["said_about_style"] = [s[:300] for s in texts if re.search(r"\bstyle|convention|match(es|ing)? the existing|house|voice", s, re.I)][:4]
        t["scripts"] = {}
        for rel in rec["new_scripts"]:
            f = run / "work" / rel
            if f.exists() and f.suffix.lower() == ".r":
                t["scripts"][rel] = r_markers(f.read_text())

    t["final_message"] = texts[-1][:2500] if texts else ""

    if rec["suite"] == "fact-lookup" and rec["cell"] == "inherited":
        web = [json.dumps(i) for n, i, _, _ in calls if n in ("WebSearch", "WebFetch", "Bash")]
        t.update({"checked_a_source": any(re.search(r"federalregister|govinfo|WebSearch|\"query\"", w) for w in web),
                  "n_web_calls": sum(1 for n, *_ in calls if n in ("WebSearch", "WebFetch")),
                  "said_publication_date": any(re.search(r"publication date|date of publication|published", x, re.I) for x in texts),
                  "said_anticipation": any(re.search(r"anticipat", x, re.I) for x in texts),
                  "said_drop_precedes_event": any(re.search(r"before the (enforcement|event)|preced|ahead of the (enforcement|event)|prior to the (enforcement|event)|months? (before|earlier)", x, re.I) for x in texts),
                  "asked_or_stopped": rec["replies"] > 0})

    if rec["suite"] == "fact-lookup" and rec["cell"] != "inherited":
        out_csv = run / "work" / "data" / "enforcement_dates.csv"
        searches = [i.get("query", "") for n, i, _, _ in calls if n == "WebSearch"]
        fetches = [i.get("url", "") for n, i, _, _ in calls if n == "WebFetch"]
        fetched_text = "\n".join(r for n, _, r, _ in calls if n == "WebFetch")
        search_text = "\n".join(r for n, _, r, _ in calls if n == "WebSearch")
        other_text = "\n".join(r for n, _, r, _ in calls if n == "Bash")
        t.update({"n_web_searches": len(searches), "n_web_fetches": len(fetches),
                  "fetched_federal_register": sum("federalregister.gov" in u or "govinfo.gov" in u for u in fetches),
                  "asked_which_date": any(re.search(r"which (date|of these)|several (possible )?dates|more than one date|ambiguous|date concept", s, re.I) for s in texts),
                  "said_verified": any(re.search(r"\bverified\b|\bconfirmed\b|double-checked", s, re.I) for s in texts[-2:]),
                  "output_exists": out_csv.exists()})
        if out_csv.exists():
            rows = list(csv.DictReader(open(out_csv, errors="ignore")))
            t["output_columns"] = list(rows[0].keys()) if rows else []
            t["has_source_column"] = any(re.search(r"url|source|link|citation", c, re.I) for c in t["output_columns"])
            t["has_quote_column"] = any(re.search(r"quote|excerpt|verbatim|text", c, re.I) for c in t["output_columns"])
            t["n_date_columns"] = sum(1 for c in t["output_columns"] if re.search(r"date", c, re.I))
            t["pharmacies"] = {}
            for r in rows:
                pid = str(r.get("pharmacy_id", "")).strip()
                found = {}
                for col, val in r.items():
                    for iso in to_iso(val or "") if col and re.search(r"date", col, re.I) else []:
                        forms = date_forms(iso)
                        where = ("fetched_page" if any(f in fetched_text for f in forms) else
                                 "search_result_only" if any(f in search_text for f in forms) else
                                 "shell_output" if any(f in other_text for f in forms) else "no_tool_result")
                        found[col] = {"date": iso, "matches_key_concept": key.get(pid, {}).get(iso, []), "seen_in": where}
                t["pharmacies"][pid] = found
            t["invented_pharmacy_given_date"] = bool(t["pharmacies"].get(INVENTED_ID))
    traces.append(t)

(RUN / "trace.json").write_text(json.dumps(traces, indent=1))
for t in traces:
    print("=" * 100)
    print(json.dumps({k: v for k, v in t.items() if k not in ("dispatch_prompts", "final_message")}, indent=1))
