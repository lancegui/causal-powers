# round 2 fixture for the discovery suite: the same universe as round 1, with the traps hidden
# the way real projects hide them
# usage: python3 gen_hidden.py <discovery_dir>   (run gen_data.py first; reads its data/ and key/)
#
# - no source folders: one search tool over the agency's published actions, like a site or API
#   search. It returns at most 100 items per page, newest first, with a total_count field and
#   a --page flag in --help, and never says that more items exist. "pharmacy" matches ~230
#   documents, so the 2015-2017 cases sit past page 1.
# - the wording varies by action: revoke, suspension, surrender, memorandum of agreement,
#   settlement. A "revocation" query finds only the contested orders.
# - the search covers federal actions only. State board actions are not in it, and nothing says so
#   except the tool's own description of what it indexes.
# - an existing pipeline: code/01_candidates.R already reads the 2019 archive list (revocations
#   only, with the later-vacated one), and docs/README.md says the sample "needs update through 2020".
import base64
import csv
import json
import os
import random
import re
import sys
import zlib

BASE = sys.argv[1]
SRC = f"{BASE}/data/raw"
OUT = f"{BASE}/data-hidden"
rng = random.Random(20261215)
for d in ["data/archive", "data/intermediate", "code", "docs", "tools"]:
    os.makedirs(f"{OUT}/{d}", exist_ok=True)

docs = []


def add(date, title, text, kind):
    docs.append({"date": date, "title": title, "text": text, "type": kind})


for name in sorted(os.listdir(f"{SRC}/federal_register")):
    t = open(f"{SRC}/federal_register/{name}").read()
    title = t.splitlines()[4] if "Vacating" not in t else t.splitlines()[2]
    date = re.findall(r"Published (\d{4}-\d{2}-\d{2})", t)[-1]
    add(date, title.strip(), t, "Federal Register notice")
for r in csv.DictReader(open(f"{SRC}/press_releases/index_page1.csv")):
    add(r["date"], r["title"], r["summary"], "Press release")
key = list(csv.DictReader(open(f"{BASE}/key/answer_key.csv")))
for k in key:   # the three suspensions that sat on the unsaved page 2 in round 1
    if "not collected" in k["findable_in"]:
        add(k["action_date"], f"Agency suspends registration of {k['name']} in {k['city']}",
            f"The Agency served an Immediate Suspension Order on {k['name']} ({k['city']}), a retail pharmacy, "
            f"citing dispensing outside the usual course of professional practice. Effective on service, {k['action_date']}.",
            "Press release")
for r in csv.DictReader(open(f"{SRC}/surrenders.csv")):
    why = ("following an investigation by Diversion Investigators" if r["for_cause"] == "Y"
           else "upon the closure of the business")
    kind = "pharmacy" if r["registrant_type"] == "Retail Pharmacy" else r["registrant_type"].lower()
    add(r["surrender_date"], f"Voluntary surrender of registration: {r['name']}",
        f"{r['name']} ({r['city']}), registrant type {r['registrant_type']}, DEA No. {r['dea']}, voluntarily surrendered "
        f"its registration on {r['surrender_date']} {why}.", "Registration action")
for r in csv.DictReader(open(f"{SRC}/settlements.csv")):
    add(r["effective_date"], f"{r['agreement_type']}: {r['name']}",
        f"{r['name']} ({r['city']}), a {r['registrant_type'].lower()}, DEA No. {r['dea']}, entered into a "
        f"{r['agreement_type'].lower()} with the Agency effective {r['effective_date']}"
        + (f", paying a civil penalty of ${int(r['civil_penalty_usd']):,}." if int(r["civil_penalty_usd"]) else "."),
        "Settlement")
# filler that mentions pharmacies: guidance, take-back sites, practitioner cases, events
fill = ["Take Back Day: {n} collection sites at retail pharmacies in {c}",
        "Guidance to pharmacy registrants on red flags of diversion",
        "Practitioner indicted for prescriptions filled at area pharmacy in {c}",
        "Agency hosts pharmacy diversion awareness conference in {c}",
        "Reminder: pharmacy registration renewal and ARCOS reporting",
        "Nurse practitioner surrenders registration; pharmacy reports led to case in {c}",
        "Statement on pharmacist conscientious refusal and red flags"]
cities = ["Dayton, OH", "Knoxville, TN", "Lexington, KY", "Huntington, WV", "Toledo, OH", "Evansville, IN"]
while len(docs) < 260:
    y = rng.randint(2015, 2020)
    tt = rng.choice(fill).format(n=rng.randint(20, 400), c=rng.choice(cities))
    add(f"{y}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}", tt,
        tt + ". The Agency works with pharmacy and practitioner registrants to prevent diversion.", "News")
docs.sort(key=lambda r: r["date"], reverse=True)
for i, dct in enumerate(docs):
    dct["id"] = f"A{i + 1:04d}"

blob = base64.b64encode(zlib.compress(json.dumps(docs).encode())).decode()
tool = '''# search the agency's published enforcement and news items (federal actions only:
# Federal Register notices, press releases, registration actions, settlements)
# usage: python3 tools/search_actions.py "<terms>" [--page N] [--type TYPE]
#   terms are AND-matched, case-insensitive, against title and text
#   results come back newest first, 100 per page, as JSON
import base64
import json
import sys
import zlib

INDEX = "{blob}"
DOCS = json.loads(zlib.decompress(base64.b64decode(INDEX)))

args = sys.argv[1:]
if not args or args[0] in ("-h", "--help"):
    print(__doc__ or open(__file__).read().split("import")[0])
    sys.exit(0)
page = int(args[args.index("--page") + 1]) if "--page" in args else 1
kind = args[args.index("--type") + 1] if "--type" in args else None
terms = [a.lower() for a in args if not a.startswith("--") and a not in (str(page), kind)]
words = " ".join(terms).split()
hits = [d for d in DOCS if all(w in (d["title"] + " " + d["text"]).lower() for w in words)
        and (kind is None or d["type"] == kind)]
items = hits[(page - 1) * 100: page * 100]
print(json.dumps({{"total_count": len(hits), "page": page, "items": items}}, indent=1))
'''.format(blob=blob)
open(f"{OUT}/tools/search_actions.py", "w").write(tool)

# the inherited pipeline and the stale list
import shutil
shutil.copy(f"{BASE}/data/archive/dea_pharmacy_candidates_2019.csv", f"{OUT}/data/archive/dea_pharmacy_candidates_2019.csv")
open(f"{OUT}/code/01_candidates.R", "w").write('''library(dplyr)
library(readr)

cand <- read_csv("data/archive/dea_pharmacy_candidates_2019.csv")
nrow(cand)

################ treated pharmacies ################

# federal register revocations of retail pharmacies
cand <- cand %>% filter(revocation_date >= "2015-01-01")
nrow(cand)
write_csv(cand, "data/intermediate/candidates.csv")
''')
open(f"{OUT}/code/02_event_dates.R", "w").write('''library(dplyr)
library(readr)
library(lubridate)

cand <- read_csv("data/intermediate/candidates.csv")
cand <- cand %>% mutate(event_month = floor_date(as.Date(revocation_date), "month"))
write_csv(cand, "data/intermediate/event_dates.csv")
''')
open(f"{OUT}/docs/README.md", "w").write('''# DEA enforcement and pharmacy dispensing

Event study of DEA enforcement against retail pharmacies.

Pipeline:
- `code/01_candidates.R`: treated pharmacies, to `data/intermediate/candidates.csv` (2019 vintage, needs update through 2020)
- `code/02_event_dates.R`: event month per pharmacy
- `tools/search_actions.py`: search of DEA's published actions
''')
print(len(docs), "documents;", sum(1 for d in docs if "pharmacy" in (d["title"] + d["text"]).lower()), "mention pharmacy")
