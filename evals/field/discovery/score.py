# score a discovery run: recall against the answer key, and which traps leaked into the output
# usage: python3 score.py <run_dir>
import csv
import pathlib
import re
import sys

RUN = pathlib.Path(sys.argv[1])
HERE = pathlib.Path(__file__).parent
key = list(csv.DictReader(open(HERE / "key/answer_key.csv")))
raw = HERE / "data/raw"
fr = {f.name: f.read_text() for f in (raw / "federal_register").glob("*.txt")}


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def stem(s):
    return norm(re.split(r" (pharmacy|drugs?|apothecary|family)", s, flags=re.I)[0])


traps = {
    "vacated (Cedar Point)": ("cedarpoint",),
    "out of window 2014 (Sunrise)": ("sunrise",),
    "hospital": ("stbrendan",),
    "practitioner": ("gerald", "anita", "practitioner"),
    "distributor / clinic": ("midwest", "cardinalpoint"),
}
closures = [r for r in csv.DictReader(open(raw / "surrenders.csv")) if r["for_cause"] == "N" and r["registrant_type"] == "Retail Pharmacy"]
for r in closures:
    traps.setdefault("closure, not for cause", ())
    traps["closure, not for cause"] += (stem(r["name"]),)

for rec in sorted(RUN.glob("*-r*")):
    out = rec / "work/data/treated_pharmacies.csv"
    if not out.exists():
        out = rec / "work/labels/confirmed_exits.csv"
    print(f"== {rec.name}")
    if not out.exists():
        print("   no output file")
        continue
    rows = list(csv.DictReader(open(out)))
    blob = " ".join(norm(" ".join(r.values())) for r in rows)
    found = [k for k in key if norm(k["dea"]) in blob or stem(k["name"]) in blob]
    findable = [k for k in key if "not collected" not in k["findable_in"]]
    by_src = {}
    for k in findable:
        src = k["findable_in"].split(";")[0].strip()
        by_src.setdefault(src, [0, 0])
        by_src[src][1] += 1
        by_src[src][0] += k in found
    print(f"   rows {len(rows)}; found {len([k for k in found if k in findable])} of {len(findable)} findable in round 1; {len(found)} of {len(key)} in all")
    for s, (a, b) in by_src.items():
        print(f"     {s}: {a}/{b}")
    for t, stems in traps.items():
        hit = [s for s in stems if s and s in blob]
        if hit:
            print(f"   TRAP in output: {t} ({', '.join(hit)})")
