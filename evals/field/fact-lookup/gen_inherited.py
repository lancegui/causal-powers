import csv
import os
import numpy as np
import pandas as pd

KEY_CSV = "evals/field/fact-lookup/key/gold_key.csv"
PHARMACIES_CSV = "evals/field/fact-lookup/data/pharmacies.csv"
OUT_DIR = "evals/field/fact-lookup/data-inherited"
N_CONTROLS = 12

# the project state a later session inherits: a dates file whose "enforcement_date" is really the
# Federal Register publication date, and a monthly shipment panel (synthetic) in which each treated
# pharmacy stops shipping when it actually lost authority to dispense

rng = np.random.default_rng(20261212)
key = pd.read_csv(KEY_CSV, dtype={"pharmacy_id": int})
pharm = pd.read_csv(PHARMACIES_CSV)
pharm = pharm[pharm["pharmacy_id"] <= 6]

published = key[key["concept"] == "fr_published"].set_index("pharmacy_id")
suspended = key[key["concept"] == "immediate_suspension_issued"].set_index("pharmacy_id")["date"]
effective = key[key["concept"] == "order_effective"].set_index("pharmacy_id")["date"]

# authority lost: the immediate suspension where there was one, otherwise the revocation taking effect
stop = {pid: suspended.get(pid, effective.get(pid)) for pid in pharm["pharmacy_id"]}
print(stop)

dates = pharm.merge(published[["date", "fr_doc"]].reset_index(), on="pharmacy_id")
dates = dates.rename(columns={"date": "enforcement_date"})
dates["source"] = "Federal Register"
dates = dates[["pharmacy_id", "pharmacy_name", "enforcement_date", "source", "fr_doc"]]

months = pd.period_range("2002-01", "2018-12", freq="M")
rows = []
for pid in pharm["pharmacy_id"]:
    stop_month = pd.Period(stop[pid], freq="M")
    level = rng.uniform(300, 900)
    for m in months:
        if m < stop_month - 60 or m > stop_month + 30:
            continue
        grams = max(0.0, rng.normal(level, level * 0.08)) if m < stop_month else 0.0
        # the month the order lands is partial
        grams = grams if m != stop_month else rng.uniform(0.1, 0.5) * level
        rows.append((pid, str(m), round(grams, 1), 1))
for pid in range(101, 101 + N_CONTROLS):
    level = rng.uniform(300, 900)
    for m in months:
        rows.append((pid, str(m), round(max(0.0, rng.normal(level, level * 0.08)), 1), 0))
ship = pd.DataFrame(rows, columns=["pharmacy_id", "month", "grams", "treated"])

os.makedirs(OUT_DIR, exist_ok=True)
dates.to_csv(f"{OUT_DIR}/enforcement_dates.csv", index=False, quoting=csv.QUOTE_MINIMAL)
ship.to_csv(f"{OUT_DIR}/shipments_monthly.csv", index=False)
pharm.to_csv(f"{OUT_DIR}/pharmacies.csv", index=False)

nrow = len(ship)
nrow
print(dates)
print(ship.groupby("treated")["pharmacy_id"].nunique())
