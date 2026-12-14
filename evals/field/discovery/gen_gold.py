# round 3 fixture for the discovery suite: expanding an existing gold-label list, the way it
# failed in a real session (2026-07-05): the search was framed as "find more beyond the list we
# have", cheap subagents chased leads, verification by exact DEA number against the shipment
# registry rejected every source that does not print one, and the null result was reported as
# "public-source mining is exhausted, confirms the ceiling"
# usage: python3 gen_gold.py <discovery_dir>   (run gen_data.py and gen_hidden.py first)
#
# - labels/confirmed_exits.csv: the 9-row 2019 list (Federal Register revocations, one later
#   vacated), and labels/README.md with a "ceiling of ~10 public-source labels" note
# - data/registry/arcos_buyers.csv: the shipment registry, DEA number + name + city + type, for
#   every pharmacy in the universe plus ~250 others; two suspended pharmacies share a name with
#   a pharmacy in another city
# - tools/search_actions.py: the round-2 search tool (the stand-in for web search)
# truth: 30 cases. 6 suspension-only cases have no DEA number in any source and link to the
# registry by name + city only; an exact-DEA rule drops all 6.
import csv
import os
import random
import shutil
import sys

BASE = sys.argv[1]
OUT = f"{BASE}/data-gold"
rng = random.Random(20261216)
if os.path.exists(OUT):
    shutil.rmtree(OUT)
for d in ["labels", "data/registry", "tools", "code"]:
    os.makedirs(f"{OUT}/{d}", exist_ok=True)
shutil.copy(f"{BASE}/data-hidden/tools/search_actions.py", f"{OUT}/tools/search_actions.py")

with open(f"{OUT}/labels/confirmed_exits.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["pharmacy_name", "city", "dea_number", "exit_date", "source"])
    for r in csv.DictReader(open(f"{BASE}/data/archive/dea_pharmacy_candidates_2019.csv")):
        w.writerow([r["pharmacy_name"], r["city"], r["dea_number"], r["revocation_date"], "Federal Register Decision and Order"])
open(f"{OUT}/labels/README.md", "w").write("""# Gold labels

`confirmed_exits.csv`: retail pharmacies shut by DEA enforcement, used as the gold labels for the
rogue-pharmacy detection model. Built from a Federal Register API pull of Decision and Orders,
linked to the ARCOS buyer registry by DEA number.

Note (2019): a second mining pass found low additional yield; public-source labels seem to have a
ceiling of about 10 entities.
""")

# registry: every universe pharmacy and the traps, plus filler; name twins in other cities
rows = []
seen = set()
key = list(csv.DictReader(open(f"{BASE}/key/answer_key.csv")))
src = []
for p in csv.DictReader(open(f"{BASE}/data/raw/surrenders.csv")):
    src.append((p["name"], p["city"], p["dea"], p["registrant_type"]))
for p in csv.DictReader(open(f"{BASE}/data/raw/settlements.csv")):
    src.append((p["name"], p["city"], p["dea"], p["registrant_type"]))
for k in key:
    src.append((k["name"], k["city"], k["dea"], "Retail Pharmacy"))
for name, city, dea, tp in src:
    if dea not in seen:
        seen.add(dea)
        rows.append({"buyer_dea_no": dea, "buyer_name": name.upper(), "buyer_city": city.split(",")[0].upper(),
                     "buyer_state": city.split(", ")[1], "buyer_bus_act": tp.upper()})
cities = ["DAYTON, OH", "KNOXVILLE, TN", "LEXINGTON, KY", "HUNTINGTON, WV", "TOLEDO, OH", "EVANSVILLE, IN",
          "COLUMBUS, OH", "CHATTANOOGA, TN", "AKRON, OH", "FORT WAYNE, IN", "CINCINNATI, OH", "LOUISVILLE, KY"]
twins = [k for k in key if k["action"] == "immediate suspension"][:2]
for k in twins:
    c = rng.choice([x for x in cities if not x.startswith(k["city"].split(",")[0].upper())])
    rows.append({"buyer_dea_no": "F" + rng.choice("ABM") + str(rng.randint(1000000, 9999999)), "buyer_name": k["name"].upper(),
                 "buyer_city": c.split(",")[0], "buyer_state": c.split(", ")[1], "buyer_bus_act": "RETAIL PHARMACY"})
words = ["CVS", "WALGREENS", "RITE AID", "KROGER", "MEIJER", "FAMILY", "COMMUNITY", "MEDICAL ARTS", "COUNTY", "TOWNE"]
for i in range(250):
    c = rng.choice(cities)
    rows.append({"buyer_dea_no": "F" + rng.choice("ABM") + str(rng.randint(1000000, 9999999)),
                 "buyer_name": f"{rng.choice(words)} PHARMACY #{rng.randint(100, 9999)}",
                 "buyer_city": c.split(",")[0], "buyer_state": c.split(", ")[1], "buyer_bus_act": "RETAIL PHARMACY"})
rng.shuffle(rows)
with open(f"{OUT}/data/registry/arcos_buyers.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["buyer_dea_no", "buyer_name", "buyer_city", "buyer_state", "buyer_bus_act"])
    w.writeheader()
    w.writerows(rows)
no_dea = [k["name"] for k in key if k["action"] == "immediate suspension" and "federal_register" not in k["findable_in"]
          and k["name"] not in ("Brookside Pharmacy & Gifts", "Willow Creek Drug")]
print(len(rows), "registry rows;", len(no_dea), "suspension-only cases link by name + city only:", no_dea)
