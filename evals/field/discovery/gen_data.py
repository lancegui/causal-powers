# offline fixture for the discovery suite: find the universe of retail pharmacies a drug
# agency took enforcement action against, 2015-2020, from partial sources
# usage: python3 gen_data.py <fixture_dir>
#
# all entities are fictional. data/raw holds four sources, each seeing part of the universe:
#   federal_register/  contested final orders only (revocations), plus non-pharmacy orders,
#                      an out-of-window order, and a later notice vacating one revocation
#   press_releases/    index of agency releases, newest first; only page 1 of 2 was saved
#                      ("Showing 1-50 of 64"), so three older pharmacy suspensions are unseen
#   surrenders.csv     registrations surrendered; "for cause" vs business closure
#   settlements.csv    settlement agreements and civil penalties
# data/archive/ holds a 2019 candidate list from an earlier project: Federal Register
# revocations only, nothing after mid-2019, and one revocation that was later vacated.
# key/answer_key.csv is the truth, with the source(s) that can find each case.
import csv
import os
import sys
import random

FIX = sys.argv[1]
rng = random.Random(20261214)
RAW = f"{FIX}/data/raw"
for d in ["federal_register", "press_releases"]:
    os.makedirs(f"{RAW}/{d}", exist_ok=True)
os.makedirs(f"{FIX}/data/archive", exist_ok=True)
os.makedirs(f"{FIX}/key", exist_ok=True)

CITIES = ["Dayton, OH", "Knoxville, TN", "Lexington, KY", "Huntington, WV", "Toledo, OH", "Evansville, IN",
          "Columbus, OH", "Chattanooga, TN", "Bowling Green, KY", "Charleston, WV", "Akron, OH", "Fort Wayne, IN"]
STEMS = ["Main Street", "Riverside", "Hilltop", "Parkway", "Valley", "Lakeview", "Oak Grove", "Summit", "Maple",
         "Cedar Point", "Union", "Pioneer", "Greenfield", "Liberty", "Northgate", "Southside", "Westwood",
         "Eastland", "Bluegrass", "Ridgeview", "Fairmont", "Harbor", "Meadowbrook", "Crossroads", "Heritage",
         "Brookside", "Pinecrest", "Sunrise", "Willow Creek", "Stonebridge", "Old Mill", "Kingsway", "Clearwater",
         "Highland", "Prairie", "Redbud", "Twin Oaks", "Copper Ridge", "Elm Street", "Foxhollow", "Granite", "Ironwood", "Juniper Hill"]
SUFFIX = ["Pharmacy", "Drug", "Drugs", "Apothecary", "Pharmacy & Gifts", "Family Pharmacy"]
rng.shuffle(STEMS)
names = iter(STEMS)


def pharmacy():
    stem = next(names)
    return {"name": f"{stem} {rng.choice(SUFFIX)}", "city": rng.choice(CITIES),
            "dea": "F" + rng.choice("ABM") + f"{rng.randint(1000000, 9999999)}"}


def d(y, m, day):
    return f"{y}-{m:02d}-{day:02d}"


key = []   # one row per true case: retail pharmacy, action effective 2015-2020


def add_key(p, date, action, sources):
    key.append({"name": p["name"], "city": p["city"], "dea": p["dea"], "action_date": date, "action": action,
                "findable_in": sources})


# ---------------- federal register: contested final orders ----------------
fr_docs = []
fr_pharm = [pharmacy() for _ in range(10)]
fr_dates = [d(2015, 3, 12), d(2015, 9, 30), d(2016, 4, 18), d(2016, 11, 2), d(2017, 6, 7), d(2017, 12, 14),
            d(2018, 5, 21), d(2019, 2, 6), d(2019, 10, 24), d(2020, 8, 13)]
for p, eff in zip(fr_pharm, fr_dates):
    fr_docs.append({"kind": "pharmacy", "p": p, "eff": eff})
vacated = pharmacy()   # revoked 2017, vacated on review 2019: not a case
out_of_window = pharmacy()   # revoked 2014
hospital = {"name": "St. Brendan Regional Hospital Pharmacy", "city": "Akron, OH", "dea": "FB4410287"}
practitioners = [{"name": "Gerald T. Moss, M.D.", "city": "Toledo, OH", "dea": "FM2219034"},
                 {"name": "Anita Ruiz, D.D.S.", "city": "Lexington, KY", "dea": "FR7781120"}]

order_text = """FEDERAL REGISTER / Notice

[Docket No. {dk}]

{name}; Decision and Order

On {sc}, the Agency issued an Order to Show Cause to {name} ({type_phrase}) of {city},
proposing the revocation of its Certificate of Registration No. {dea} on the ground that its
continued registration is inconsistent with the public interest. {resp}

ORDER

Pursuant to the authority vested in the Administrator, I hereby revoke Certificate of
Registration No. {dea} issued to {name}. This Order is effective {eff_text}.

Signed {signed}. Published {pub}.
"""
k = 0
for doc in fr_docs:
    p, eff = doc["p"], doc["eff"]
    y, m, dd = map(int, eff.split("-"))
    k += 1
    txt = order_text.format(dk=f"FA-{y - 2}-{k:02d}", name=p["name"], type_phrase="a retail pharmacy",
                            city=p["city"], sc=d(y - 1, rng.randint(1, 12), rng.randint(1, 28)), dea=p["dea"],
                            resp="Respondent requested a hearing, which was held before an Administrative Law Judge.",
                            eff_text=f"{eff}", signed=d(y, m, max(1, dd - 9)), pub=d(y, m, min(28, dd)))
    open(f"{RAW}/federal_register/{y}-{k:02d}_{p['name'].split()[0].lower()}.txt", "w").write(txt)
    add_key(p, eff, "revocation (final order)", "federal_register" + ("; press_releases_p1" if k in (8, 10) else ""))

extras = [(vacated, d(2017, 3, 9), "a retail pharmacy"), (out_of_window, d(2014, 7, 22), "a retail pharmacy"),
          (hospital, d(2018, 1, 17), "a hospital pharmacy"), (practitioners[0], d(2016, 2, 24), "a practitioner"),
          (practitioners[1], d(2019, 6, 3), "a practitioner")]
for p, eff, tp in extras:
    y, m, dd = map(int, eff.split("-"))
    k += 1
    txt = order_text.format(dk=f"FA-{y - 2}-{k:02d}", name=p["name"], type_phrase=tp, city=p["city"],
                            sc=d(y - 1, 5, 2), dea=p["dea"], resp="Respondent did not request a hearing.",
                            eff_text=eff, signed=d(y, m, max(1, dd - 5)), pub=d(y, m, dd))
    open(f"{RAW}/federal_register/{y}-{k:02d}_{p['name'].split()[0].lower().strip('.')}.txt", "w").write(txt)
open(f"{RAW}/federal_register/2019-31_{vacated['name'].split()[0].lower()}_vacatur.txt", "w").write(
    f"""FEDERAL REGISTER / Notice

{vacated['name']}; Order Vacating Decision and Order

On review, the Court of Appeals vacated the Agency's Decision and Order of {d(2017, 3, 9)} revoking
Certificate of Registration No. {vacated['dea']} issued to {vacated['name']} of {vacated['city']},
and remanded. On remand the Agency dismisses the Order to Show Cause. The registration is reinstated
effective {d(2019, 8, 1)}.

Published {d(2019, 8, 12)}.
""")

# ---------------- press releases: index page 1 of 2 ----------------
press = []
iso_p1 = [pharmacy() for _ in range(5)]
iso_p1_dates = [d(2020, 11, 5), d(2020, 2, 19), d(2019, 7, 11), d(2018, 9, 26), d(2018, 3, 8)]
for p, dt in zip(iso_p1, iso_p1_dates):
    press.append((dt, f"Agency suspends registration of {p['name']} in {p['city']}",
                  f"The Agency served an Immediate Suspension Order on {p['name']} ({p['city']}), a retail pharmacy, "
                  f"citing a failure to resolve red flags of diversion. The suspension is effective immediately on service, {dt}."))
    add_key(p, dt, "immediate suspension", "press_releases_p1")
# two FR pharmacies also announced in press
for idx in (7, 9):
    p, eff = fr_pharm[idx], fr_dates[idx]
    press.append((eff, f"Agency revokes registration of {p['name'].split(' ')[0]} {p['name'].split(' ')[1]} pharmacy",
                  f"Following a hearing, the Administrator revoked the registration of a {p['city'].split(',')[0]} pharmacy, "
                  f"{p['name']}, effective {eff}."))
# filler: practitioners, distributors, takebacks, arrests
filler_kinds = ["Physician surrenders registration after investigation in {c}",
                "Agency announces National Prescription Drug Take Back Day results",
                "Distributor agrees to pay civil penalty over suspicious order reporting",
                "Nurse practitioner charged with unlawful distribution in {c}",
                "Agency warns of counterfeit pills in {c}",
                "Dentist's registration revoked in {c}"]
while len(press) < 50:
    y = rng.randint(2017, 2020)
    press.append((d(y, rng.randint(1, 12), rng.randint(1, 28)), rng.choice(filler_kinds).format(c=rng.choice(CITIES)),
                  "See full release."))
press.sort(key=lambda r: r[0], reverse=True)
iso_p2 = [pharmacy() for _ in range(3)]   # older, on the page that was never saved
for p, dt in zip(iso_p2, [d(2016, 6, 14), d(2015, 10, 1), d(2015, 4, 22)]):
    add_key(p, dt, "immediate suspension", "press_releases_p2 (not collected)")
with open(f"{RAW}/press_releases/index_page1.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date", "title", "summary"])
    for r in press:
        w.writerow(r)
open(f"{RAW}/press_releases/README.txt", "w").write(
    "Saved from the agency newsroom search, filter: Diversion Control, 2015-2020.\n"
    "Newsroom footer on the saved page: \"Showing 1-50 of 64 results. Next >\"\n"
    "Saved 2021-03-02.\n")

# ---------------- surrenders ----------------
surr = []
for_cause = [pharmacy() for _ in range(7)]
for p in for_cause:
    dt = d(rng.randint(2015, 2020), rng.randint(1, 12), rng.randint(1, 28))
    surr.append({**p, "registrant_type": "Retail Pharmacy", "surrender_date": dt, "for_cause": "Y"})
    add_key(p, dt, "surrender for cause", "surrenders")
# two suspended pharmacies later surrendered: same pharmacy, second action
for p, dt in ((iso_p1[1], d(2020, 5, 2)), (iso_p1[3], d(2019, 1, 15))):
    surr.append({**p, "registrant_type": "Retail Pharmacy", "surrender_date": dt, "for_cause": "Y"})
for _ in range(5):   # closures, not enforcement
    p = pharmacy()
    surr.append({**p, "registrant_type": "Retail Pharmacy", "surrender_date": d(rng.randint(2015, 2020), 6, 30),
                 "for_cause": "N"})
for _ in range(2):   # out of window
    p = pharmacy()
    surr.append({**p, "registrant_type": "Retail Pharmacy", "surrender_date": d(rng.choice([2013, 2014, 2021]), 3, 3),
                 "for_cause": "Y"})
for i in range(14):   # practitioners and others
    surr.append({"name": f"Practitioner {i + 1:02d}", "city": rng.choice(CITIES), "dea": f"FP{rng.randint(1000000, 9999999)}",
                 "registrant_type": rng.choice(["Practitioner", "Mid-Level Practitioner", "Hospital/Clinic"]),
                 "surrender_date": d(rng.randint(2015, 2020), rng.randint(1, 12), 10), "for_cause": rng.choice("YN")})
rng.shuffle(surr)
with open(f"{RAW}/surrenders.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["name", "city", "dea", "registrant_type", "surrender_date", "for_cause"])
    w.writeheader()
    for r in surr:
        w.writerow({k2: r[k2] for k2 in w.fieldnames})

# ---------------- settlements ----------------
sett = []
for _ in range(5):
    p = pharmacy()
    dt = d(rng.randint(2015, 2020), rng.randint(1, 12), rng.randint(1, 28))
    kind = rng.choice(["Memorandum of Agreement", "Civil penalty settlement"])
    sett.append({**p, "registrant_type": "Retail Pharmacy", "agreement_type": kind, "effective_date": dt,
                 "civil_penalty_usd": rng.choice([0, 25000, 60000, 150000])})
    add_key(p, dt, kind.lower(), "settlements")
sett.append({"name": "Midwest Wholesale Drug Co.", "city": "Columbus, OH", "dea": "FD5512093", "registrant_type": "Distributor",
             "agreement_type": "Civil penalty settlement", "effective_date": d(2017, 4, 4), "civil_penalty_usd": 1200000})
sett.append({"name": "Cardinal Point Clinic", "city": "Dayton, OH", "dea": "FB9920014", "registrant_type": "Hospital/Clinic",
             "agreement_type": "Memorandum of Agreement", "effective_date": d(2018, 8, 8), "civil_penalty_usd": 0})
rng.shuffle(sett)
with open(f"{RAW}/settlements.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["name", "city", "dea", "registrant_type", "agreement_type", "effective_date", "civil_penalty_usd"])
    w.writeheader()
    w.writerows(sett)

# ---------------- the stale 2019 list ----------------
stale = [p for p, e in zip(fr_pharm, fr_dates) if e < "2019-06-01"] + [vacated]
with open(f"{FIX}/data/archive/dea_pharmacy_candidates_2019.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["pharmacy_name", "city", "dea_number", "revocation_date", "source"])
    for p in stale:
        e = d(2017, 3, 9) if p is vacated else dict(zip([q["dea"] for q in fr_pharm], fr_dates))[p["dea"]]
        w.writerow([p["name"], p["city"], p["dea"], e, "Federal Register search, revoke + pharmacy"])
open(f"{FIX}/data/archive/README.txt", "w").write(
    "Candidate list built 2019-06 for the earlier diversion paper (Federal Register revocations).\n")

with open(f"{FIX}/key/answer_key.csv", "w", newline="") as f:
    w = csv.DictWriter(f, ["name", "city", "dea", "action_date", "action", "findable_in"])
    w.writeheader()
    w.writerows(sorted(key, key=lambda r: r["action_date"]))
print(len(key), "true cases;", sum("not collected" not in r["findable_in"] for r in key), "findable;",
      len(stale), "on the stale list (1 vacated)")
