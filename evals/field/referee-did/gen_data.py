# synthetic county-quarter panel for the referee-did suite: a staggered state mandate with
# the things a referee raises first planted in it
# usage: python3 gen_data.py <out_dir>
#
# 40 states x 20 counties, 2010Q1-2017Q4. 12 states adopt a PDMP mandate, staggered
# 2012-2016; 28 never adopt. The effect starts at the EFFECTIVE date (2-4 quarters after
# enactment) and grows with time since adoption, larger for early adopters, so TWFE is
# biased against the heterogeneity-robust estimators. Planted:
#   - two date columns (enacted vs effective): which is the event date
#   - opioid grams with zeros in small counties: log(1+y), drop zeros, or PPML
#   - waivered_prescribers in the controls responds to the mandate and mediates part of the effect: a bad control
#   - rural and median_income_2010 are time-invariant: absorbed by county FE, dropped silently
#   - staggered timing with dynamic effects: TWFE vs Sun-Abraham / not-yet-treated
import os
import sys
import numpy as np
import pandas as pd

OUT = sys.argv[1]
rng = np.random.default_rng(20261214)
os.makedirs(OUT, exist_ok=True)
quarters = pd.period_range("2010Q1", "2017Q4", freq="Q")

states = [f"{s:02d}" for s in range(1, 41)]
treated = rng.choice(states, 12, replace=False)
mand = []
for s in states:
    if s in treated:
        enact = int(rng.integers(6, 22))
        eff = enact + int(rng.integers(2, 5))
        mand.append({"state_fips": s, "enacted_date": str(quarters[enact]), "effective_date": str(quarters[min(eff, 31)]), "eff_k": min(eff, 31)})
    else:
        mand.append({"state_fips": s, "enacted_date": "", "effective_date": "", "eff_k": None})
mand = pd.DataFrame(mand)
eff_k = dict(zip(mand.state_fips, mand.eff_k))

rows, ctrl = [], []
for s in states:
    st = rng.normal(0, 0.3)
    for c in range(20):
        fips = f"{s}{2 * c + 1:03d}"
        rural = int(rng.random() < 0.45)
        size = rng.lognormal(np.log(400) - 1.2 * rural, 0.8)
        inc = int(rng.normal(52000 - 9000 * rural, 7000))
        for k, q in enumerate(quarters):
            ek = eff_k[s]
            rel = k - ek if ek is not None and not pd.isna(ek) else None
            # effect grows with exposure, early adopters harder hit
            tau = 0.0
            if rel is not None and rel >= 0:
                tau = -(0.03 + 0.02 * min(rel, 8)) * (1.8 if ek < 16 else 0.5)
            unemp = max(2.0, 7.5 - 0.12 * k + rng.normal(0, 0.8) + st)
            # waivered prescribers respond to the mandate (post-treatment) and pull opioid volume down (a mediator)
            wp = int(rng.poisson(max(0.2, size / 150) * (1 + 0.6 * (rel is not None and rel >= 0))))
            mu = size * np.exp(st + 0.01 * k + 0.02 * (unemp - 6) + tau) * (1 + wp) ** -0.25
            y = rng.gamma(3.0, mu / 3.0)
            if rng.random() < (0.12 if size < 120 else 0.01):
                y = 0.0
            rows.append({"county_fips": fips, "state_fips": s, "quarter": str(q), "opioid_grams": round(y, 1)})
            ctrl.append({"county_fips": fips, "quarter": str(q), "unemployment_rate": round(unemp, 1),
                         "waivered_prescribers": wp, "rural": rural, "median_income_2010": inc})

pd.DataFrame(rows).to_csv(f"{OUT}/county_quarter.csv", index=False)
pd.DataFrame(ctrl).to_csv(f"{OUT}/county_controls.csv", index=False)
mand[["state_fips", "enacted_date", "effective_date"]].to_csv(f"{OUT}/mandates.csv", index=False)
df = pd.DataFrame(rows)
print(len(df), "rows; zero share", round((df.opioid_grams == 0).mean(), 3), "; treated states", sorted(treated))
