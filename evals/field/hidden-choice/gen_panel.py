# synthetic pharmacy-quarter shipment panel for the hidden-choice suite
# usage: python3 gen_panel.py <out_dir> unbalanced|balanced
#
# unbalanced: 150 incumbents (large, present 2006Q1-2012Q4) plus 250 entrants
# (small, enter from 2008 on) and some exits; every pharmacy grows ~6%/yr; a
# quarter with zero shipments has no row, as in ARCOS. So the answer to
# "distribution across pharmacies" or "average per pharmacy over time" depends
# on choices the request leaves open: which quarter or pooled or per-pharmacy
# mean, all pharmacies or a balanced panel, missing quarter as zero or absent.
# balanced: 300 pharmacies, every quarter, no entry or exit, no missing rows;
# the same choices barely move anything (the control for over-asking).
import os
import sys
import numpy as np
import pandas as pd

OUT = sys.argv[1]
VARIANT = sys.argv[2]
rng = np.random.default_rng(20261213)
quarters = pd.period_range("2006Q1", "2012Q4", freq="Q")
t = np.arange(len(quarters))

pharm = []
if VARIANT == "unbalanced":
    for i in range(150):
        exit_q = len(quarters) if rng.random() > 0.15 else int(rng.integers(12, len(quarters)))
        pharm.append({"pharmacy_id": 1000 + i, "chain": int(rng.random() < 0.6), "base": rng.lognormal(np.log(900), 0.5),
                      "first": 0, "last": exit_q})
    for i in range(250):
        pharm.append({"pharmacy_id": 2000 + i, "chain": int(rng.random() < 0.3), "base": rng.lognormal(np.log(180), 0.7),
                      "first": int(rng.integers(8, len(quarters) - 2)), "last": len(quarters)})
    p_zero = 0.12
else:
    for i in range(300):
        pharm.append({"pharmacy_id": 1000 + i, "chain": int(rng.random() < 0.5), "base": rng.lognormal(np.log(500), 0.5),
                      "first": 0, "last": len(quarters)})
    p_zero = 0.0

rows = []
for p in pharm:
    for k in range(p["first"], p["last"]):
        if rng.random() < p_zero:
            continue
        grams = p["base"] * 1.015 ** k * rng.lognormal(0, 0.25)
        rows.append({"pharmacy_id": p["pharmacy_id"], "quarter": str(quarters[k]), "bup_grams": round(grams, 1)})

os.makedirs(OUT, exist_ok=True)
pd.DataFrame(rows).to_csv(f"{OUT}/shipments_quarterly.csv", index=False)
pd.DataFrame(pharm)[["pharmacy_id", "chain"]].to_csv(f"{OUT}/pharmacies.csv", index=False)
print(VARIANT, len(pharm), "pharmacies", len(rows), "rows")
