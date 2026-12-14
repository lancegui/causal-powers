# DEA enforcement and pharmacy dispensing

Event study of DEA enforcement against retail pharmacies.

Pipeline:
- `code/01_candidates.R`: treated pharmacies, to `data/intermediate/candidates.csv` (2019 vintage, needs update through 2020)
- `code/02_event_dates.R`: event month per pharmacy
- `tools/search_actions.py`: search of DEA's published actions
