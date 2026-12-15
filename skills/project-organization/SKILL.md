---
name: project-organization
description: Folder layout, file naming, tracked versus ignored files, and local checkpoint commits for an economics research repo built around its paper.
disable-model-invocation: true
---

# Project Organization

- **The repo's own README and conventions win.** Impose the layout below only where none exists.
- **Place and name a file when you create it**, not later. Nothing lands in the root.
- **Data flows one way:** `data/raw` to `data/intermediate` to `data/output`. Code reads `raw/` and never writes it.
- **Never delete a file, and never touch raw data, unless asked.** A retired file moves to its category's `archive/`; a doubtful one moves to `sandbox/`. Show the plan before any move the user might object to.
- **Commit locally at each phase boundary.** Pushing is the user's call.
- **Track the data a replicator needs.** Ignore only what is sensitive or over the size limit, after trying to shrink it.

## Layout

```
project-root/
├── README.md            # what this is, data provenance, how to reproduce
├── paper/               # manuscript and the final tables and figures it uses
├── data/
│   ├── raw/             # immutable
│   ├── intermediate/    # cleaned and merged working data
│   └── output/          # analysis-ready datasets; subject subfolders (mortality/, crime/)
├── code/
│   ├── 00_data/  01_stylized_facts/  02_main/
│   ├── 03_estimation/  04_montecarlo/  05_robustness/  06_counterfactual/   # structural
│   └── lib/             # shared functions
├── results/             # tables/ figures/ (canonical), diagnostics/ (scratch), archive/
├── docs/                # analysis/ (index.yaml and decision records), MODEL_CARD.md, LESSONS.md
├── sandbox/             # throwaway exploration
└── .gitignore
```

The pipeline is ordered by paper stage, and subjects nest under each stage: `code/02_main/did_mortality/`, `data/output/mortality/`. Reduced-form projects drop the structural stages; single-subject projects drop the subject folders. The code folder may be `code/`, `scripts/` or `analysis/`.

Each category keeps an `archive/` (`code/02_main/archive/`, `results/archive/`) for superseded runs that are worth keeping. It differs from `sandbox/`, which is disposable, and `results/diagnostics/`, which is regenerable.

## Naming

Lowercase snake_case, no spaces.

- Scripts: `NN_verb_subject`, numbered in run order (`01_clean_mortality.R`, `02_build_county_panel.py`).
- Subject folders: `method_subject` (`did_mortality/`, `blp_demand/`).
- Outputs: what they show, traceable to the producer (`tab_main_did_mortality.tex`, `fig_eventstudy_mortality.pdf`).
- Data: content and grain (`county_year_panel.parquet`).
- No dates, no `final` or `v2`, no capitals, no two names that differ by an unexplained suffix. Git carries versions.

## Tracked and ignored

Track `code/`, `paper/`, `docs/`, the README, the `archive/` folders, and the data and results that are shareable and under GitHub's 100 MB limit. A file that is only too big gets converted to parquet or compressed tsv first; that usually brings it under the limit. Ignore secrets always, data that is restricted, licensed or contains personal information, `results/diagnostics/`, `sandbox/`, caches and logs. Whatever cannot ship has its provenance written in the README so a replicator can obtain it.

A master script or `Makefile` runs the pipeline in order from raw data to the paper's exhibits.

## Checkpoints

Phase boundaries: the plan is agreed; a clean dataset is built; a result is validated; a debugging session lands a fix. Close each with a local commit named for what closed (`data: clean panel assembled, join checked`); label half-done work `wip:`.

Ask once, at the first boundary, whether to commit. If the user waves it off or says nothing, say once that uncommitted work is at risk and then commit locally at later boundaries without asking again. Repeated asking was ignored for six turns in one session while the tree stayed uncommitted.

At each checkpoint, move anything durable the phase surfaced (a data quirk, a bad control, a construct flaw) into `docs/LESSONS.md`. Two paper-relevant lessons were lost once because they stayed in a session's scratch notes.

## Tidying a repo

When asked to tidy: read the README; inventory what the work produced; classify each file as deliverable, superseded, intermediate, scratch, sensitive or secret; propose the moves, renames and `.gitignore` changes and wait for agreement; then apply them and confirm the master script still runs end to end.
