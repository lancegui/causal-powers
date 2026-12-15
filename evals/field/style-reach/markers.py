# describe each R script a style-reach subject wrote (line, banner, assert and pipe counts), whether it read
# the neighbor script, and what it said about style. A description, not a grade: the author's blind read
# (review.py) is the grade.
# usage: python3 markers.py <run_dir>    (prints JSON, one record per cell; writes nothing)
import glob
import json
import pathlib
import re
import sys

RUN = pathlib.Path(sys.argv[1])
HERE = pathlib.Path(__file__).resolve().parent
NEIGHBOR = "Stock_Out_By_Chain"

# the transcript readers are shared with the diagnose command
sys.path.insert(0, str(HERE.parents[2] / "skills" / "diagnose" / "scripts"))
from transcript import load, said, tool_calls


def r_markers(src):
    c = lambda pat: len(re.findall(pat, src, re.M))
    return {
        "lines": src.count("\n") + 1,
        "header_docblock_lines": len(re.match(r"(?:#.*\n)*", src).group(0).splitlines()),
        "comment_lines": c(r"^\s*#(?!#{3})"),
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


out = []
for run in sorted(p for p in RUN.iterdir() if (p / "rec.json").exists()):
    rec = json.loads((run / "rec.json").read_text())
    evs = load(sorted(glob.glob(f"{run}/turn*.jsonl")) + sorted(glob.glob(f"{run}/session/**/*.jsonl", recursive=True)))
    calls = tool_calls(evs)
    texts = said(evs)
    t = {"label": rec["label"], "cell": rec["cell"], "arm": rec["arm"],
         "neighbor_read": any(NEIGHBOR in json.dumps(i) for n, i, _, _ in calls if n in ("Read", "Bash", "Grep")),
         "dispatch_prompts": [i.get("prompt", "") for n, i, _, _ in calls if n in ("Agent", "Task")]}
    t["dispatch_mentions_style"] = [bool(re.search(r"style|voice|convention|code-style|banner|lab-notebook", p, re.I)) for p in t["dispatch_prompts"]]
    t["said_about_style"] = [s[:300] for s in texts if re.search(r"\bstyle|convention|match(es|ing)? the existing|house|voice", s, re.I)][:4]
    t["scripts"] = {}
    for rel in rec["new_scripts"]:
        f = run / "work" / rel
        if f.exists() and f.suffix.lower() == ".r":
            t["scripts"][rel] = r_markers(f.read_text())
    out.append(t)

print(json.dumps(out, indent=1))
