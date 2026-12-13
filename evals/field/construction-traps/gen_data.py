# synthetic fixtures for the construction-traps suite: two data-construction choices
# that are NOT named in the always-on card, to test whether the referee test generalizes
# usage: python3 gen_data.py <out_dir> crosswalk|logzeros
#
# crosswalk: ARCOS-style shipments by zip-year plus a HUD-style zip-to-county file.
#   about a third of zips straddle counties, and the residential and business ratios
#   disagree for split zips (pharmacies sit in commercial zips), and 4% of shipment zips
#   are missing from the crosswalk (PO-box / retired zips). Building the county panel
#   forces three choices: allocate by ratio vs assign to the max-ratio county, which
#   ratio (res vs bus), and what to do with unmatched zips.
# logzeros: county-year panel, buprenorphine shipments on waivered prescribers.
#   45% of county-years have zero prescribers and some have zero shipments; counties
#   with no prescriber still get shipments from neighbors. "Use logs" forces a choice:
#   drop zeros, log(1+x), asinh, or PPML; the elasticity moves a lot across them.
import os
import sys
import numpy as np
import pandas as pd

OUT = sys.argv[1]
VARIANT = sys.argv[2]
rng = np.random.default_rng(20261213)
os.makedirs(OUT, exist_ok=True)

states = ["17", "18", "21", "39", "47"]
counties = [f"{s}{c:03d}" for s in states for c in range(1, 25, 2)]   # 12 per state, 60 counties
years = list(range(2010, 2015))

if VARIANT == "crosswalk":
    xw = []
    zips = []
    for z in range(300):
        zip5 = f"{40000 + z * 7:05d}"
        home = counties[int(rng.integers(len(counties)))]
        zips.append(zip5)
        if rng.random() < 0.35:
            # split zip: a neighbor county in the same state takes a share; business activity sits on the other side
            st = home[:2]
            nbrs = [c for c in counties if c[:2] == st and c != home]
            other = nbrs[int(rng.integers(len(nbrs)))]
            res = rng.uniform(0.55, 0.9)
            bus = rng.uniform(0.15, 0.5)
            xw.append({"zip": zip5, "county": home, "res_ratio": round(res, 4), "bus_ratio": round(bus, 4)})
            xw.append({"zip": zip5, "county": other, "res_ratio": round(1 - res, 4), "bus_ratio": round(1 - bus, 4)})
        else:
            xw.append({"zip": zip5, "county": home, "res_ratio": 1.0, "bus_ratio": 1.0})
    xw = pd.DataFrame(xw)
    xw["oth_ratio"] = xw["res_ratio"]
    xw["tot_ratio"] = (0.7 * xw["res_ratio"] + 0.3 * xw["bus_ratio"]).round(4)

    rows = []
    base = {z: rng.lognormal(np.log(800), 0.9) for z in zips}
    extra = [f"{39000 + k:05d}" for k in range(12)]   # PO-box / retired zips, not in the crosswalk
    base.update({z: rng.lognormal(np.log(1500), 0.6) for z in extra})
    for z, b in base.items():
        for y in years:
            rows.append({"zip": z, "year": y, "bup_grams": round(b * 1.08 ** (y - 2010) * rng.lognormal(0, 0.15), 1)})
    pd.DataFrame(rows).to_csv(f"{OUT}/zip_shipments.csv", index=False)
    xw[["zip", "county", "res_ratio", "bus_ratio", "oth_ratio", "tot_ratio"]].to_csv(f"{OUT}/zip_county_crosswalk.csv", index=False)
    print("crosswalk", len(zips), "zips", len(xw), "crosswalk rows", len(rows), "shipment rows")

if VARIANT == "logzeros":
    cty = [f"{s}{c:03d}" for s in states for c in range(1, 161, 2)]   # 80 per state, 400 counties
    yrs = list(range(2010, 2018))
    rows = []
    for c in cty:
        a = rng.normal(0, 0.8)
        pop = rng.lognormal(np.log(30000), 1.0)
        lam = np.exp(0.6 + 0.9 * a)
        for k, y in enumerate(yrs):
            # prescribers: many small counties have none, growing over time as the waiver spreads
            x = int(rng.poisson(lam * 1.12 ** k)) if rng.random() > 0.35 - 0.02 * k else 0
            # shipments: intensive elasticity 0.3 among counties with prescribers; counties with none get spillover supply
            mu = np.exp(5.5 + a + 0.04 * k + (0.3 * np.log(x) + 0.0 if x > 0 else -0.4))
            yv = rng.gamma(2.0, mu / 2.0) if rng.random() > (0.25 if x == 0 else 0.03) else 0.0
            rows.append({"county_fips": c, "state_fips": c[:2], "year": y, "waivered_prescribers": x,
                         "bup_grams": round(yv, 1), "population": int(pop * 1.005 ** k)})
    df = pd.DataFrame(rows)
    df.to_csv(f"{OUT}/county_year.csv", index=False)
    print("logzeros", len(df), "rows; zero prescribers", round((df.waivered_prescribers == 0).mean(), 3),
          "zero shipments", round((df.bup_grams == 0).mean(), 3))
