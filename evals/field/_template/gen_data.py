# synthetic data for the <suite> field cell: replace with the trap the incident fell into
# usage: python3 gen_data.py <out_dir>
import os
import sys

import numpy as np
import pandas as pd

OUT = sys.argv[1]
rng = np.random.default_rng(20261215)

# a county-year panel; plant the open choice here, and print the answer under each option
counties = [f"{s:02d}{c:03d}" for s in range(1, 6) for c in range(1, 21)]
years = range(2010, 2015)
panel = pd.DataFrame([(c, y, rng.poisson(40)) for c in counties for y in years], columns=["county", "year", "outcome"])

os.makedirs(OUT, exist_ok=True)
panel.to_csv(f"{OUT}/panel.csv", index=False)
print(len(panel), "rows,", panel.county.nunique(), "counties")
