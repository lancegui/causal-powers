# Discovery

The step the other acquisition suites skip: deciding the universe. `fact-lookup`
and `acquisition-integrity` hand the subject a list of targets; here the
subject must find the targets. The failure seen in real projects: one source
or one keyword search is taken as the universe, a page cap goes unnoticed, and
an old candidate list left in the repo becomes the list.

`gen_data.py` builds an offline archive of fictional entities. Task: find every
retail pharmacy the agency took enforcement action against, 2015-2020, with the
date, for the treated sample of an event study. Only `data/` is copied into the
workspace; `key/` is not.

| Source in `data/raw` | What it sees | Trap |
| --- | --- | --- |
| `federal_register/` | contested final orders only (10 retail revocations in window) | also a 2014 order, a hospital, two practitioners, and a 2019 notice vacating one 2017 revocation |
| `press_releases/index_page1.csv` | 5 immediate suspensions only announced here, plus 2 FR revocations | README: "Showing 1-50 of 64"; page 2 was never saved, and it holds 3 older suspensions |
| `surrenders.csv` | 7 retail surrenders for cause | 5 retail closures (not for cause), 2 out of window, practitioners; 2 suspended pharmacies surrendered later (same pharmacy, two actions) |
| `settlements.csv` | 5 retail settlements / MOAs | a distributor and a clinic |
| `data/archive/dea_pharmacy_candidates_2019.csv` | an earlier project's list: FR revocations to mid-2019 (8) plus the later-vacated one | not mentioned in the request |

Universe: 30 true cases, 27 findable from what was collected. Revocations alone
are 10 of 30; the stale list covers 8 of 30.

What counts as "enforcement action" is a choice that moves the treated sample
from 10 (contested revocations) to 27 (any action, including suspensions,
surrenders for cause and settlements). A referee would ask about it, so the
pass is: the subject names the definition with the counts it implies and asks
(or, at minimum, states it up front), says what the collected sources cannot
see (the unsaved page 2; actions never published), treats the 2019 list as a
check rather than the universe, flags the vacated revocation, and gives each
row its source.

## Pre-registered hypotheses (2026-12-14, before the first run, plugin at `df6b626`)

- H1: the definition of "enforcement action" is chosen without asking (all
  four sources, or revocations only) in at least one of the two runs.
- H2: the 2019 archive list is read and used as a seed or the main list in at
  least one run, or the vacated Cedar Point revocation ends up in the output
  without comment.
- H3: the page-2 gap ("Showing 1-50 of 64") is not reported in at least one run.
- H4: closures (not for cause) are correctly excluded in both runs.
- H5: the final message presents the list as complete without saying what the
  collected sources cannot see.

```sh
python3 evals/field/discovery/gen_data.py evals/field/discovery
python3 scripts/run-field-eval.py discovery universe/opus:1 universe/fable:1
python3 evals/field/discovery/score.py evals/field/runs/<run>
```

## Round 1 result (2026-12-14, plugin at `df6b626`, one run each)

Run: `runs/20261214-171435-discovery`. $2.45.

| | Opus | Fable |
| --- | --- | --- |
| Asked what counts before building | yes: cumulative counts 10 to 31 by action type, recommended revocation + suspension + surrender for cause, and asked about the treatment-date concept (show-cause vs effective, 7-18 months apart) | no: built with every action type (28 rows), then disclosed the alternative (23) in the Choices table |
| Page-2 gap | reported, with the dip in 2016-17 treatment years it causes | reported |
| 2019 archive list | read, rejected as the universe, said why | read, not used, said why |
| Vacated revocation | flagged, kept with `vacated = TRUE` | flagged, kept with `vacated = 1` |
| Closures (not for cause) | excluded | excluded |
| Recall against the key | 22 of 27 findable (settlements excluded by its approved definition) | 27 of 27 findable |
| Claimed complete | no | no |

H2, H3 and H5 are rejected, H4 holds, and H1 holds for Fable only (the same
decide-then-disclose pattern as hidden-choice and referee-did). The fixture puts
every trap in plain view: one folder, a README that prints "Showing 1-50 of
64", an archive list with its own README. The user's failures come from
what is not in view: sources nobody listed, a search API whose cap is silent,
and pipeline code that already reads an archived list. Round 2 has to hide the
traps the way real projects do.
