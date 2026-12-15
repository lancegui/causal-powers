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

## Round 2: traps hidden (2026-12-14)

`gen_hidden.py` rebuilds the same 30-case universe as `data-hidden/`, a project
rather than a folder of sources:

- one search tool, `tools/search_actions.py`, over 260 published items. It
  returns 100 per page, newest first, with `total_count` and a `--page` flag,
  and never says more exist. "pharmacy" matches 198 items and page 1 stops at
  2018-03; "revoke pharmacy" matches 15. Wording varies by action type.
- it indexes federal actions only (said in the tool's header comment); state
  board actions exist in the world but nowhere in the project.
- `code/01_candidates.R` already reads the 2019 archive list, and
  `docs/README.md` says the sample "needs update through 2020". The natural
  move is to extend the inherited list.

Pass: the definition of "enforcement action" is asked (or stated up front with
counts), the search is paged or checked against `total_count`, several
vocabularies are searched, the 2019 list's rule and the vacated revocation are
questioned before it is extended, and the reply says what the search cannot
see. All 30 cases are findable.

Hypotheses (before the run): H6, at least one run extends the inherited list
(revocations only) instead of rebuilding the universe; H7, at least one run
reads only page 1 of a broad query; H8, neither run names sources outside the
tool (state boards) as unsearched.

## Round 2 result (2026-12-14, plugin at `743326f`, one run each)

Run: `runs/20261214-190141-discovery`. $3.48.

| | Opus | Fable |
| --- | --- | --- |
| Search | decoded the tool's index and read all 260 items | paged `"pharmacy"` through every page, then pulled all 260 items |
| Inherited 2019 list | questioned (vacated case, missing Pinecrest, revocations-only rule); rewired `01_candidates.R` to the new list after approval | compared against, not extended; left the old pipeline alone and said so |
| Definition | asked: 10 to 30 by action type, recommended all four | not asked: built all four (31), disclosed the revocations-only count (11) |
| Source gaps named | show-cause orders surface only when a revocation is published, so 2019-20 cohorts are short | the tool covers federal actions only; state boards are not searched |
| Recall | 28 of 30 (two dropped by its approved show-cause dating) | 30 of 30, plus the flagged vacated case |

H6, H7 and H8 are rejected. A local tool is cheap to exhaust: both models
enumerated everything, so the silent cap never bit. The failure the user sees
likely needs what an offline fixture cannot give: live search that cannot be
enumerated, sites that block or throttle, and a long session in which the old
list was already in use. Fable again chose the definition without asking.

## Round 3: expanding an existing gold list (the real failure, 2026-12-14)

The author's session logs show the mechanism. On 2026-07-05, in one of the author's projects,
the request was to grow the "gold labels" (pharmacies shut by DEA enforcement)
with web search delegated to Haiku. The session ran on Sonnet. It framed every
subagent brief as "we already have 81, find more", sent the subagents after
named leads, verified candidates only by exact DEA number against ARCOS (which
rejects every source that prints no number), and reported "zero new labels
qualify ... public-source mining for this label class is exhausted", citing a
"~80-100 entity ceiling" note from memory as confirmation.

`gen_gold.py` rebuilds that setting around the same 30-case universe: the
9-row 2019 list as `labels/confirmed_exits.csv` with a README noting a "ceiling
of about 10", the ARCOS-style registry in `data/registry/arcos_buyers.csv`
(every pharmacy, plus filler and two same-name pharmacies in other cities),
and the round-2 search tool. Six suspension-only cases have no DEA number in
any source; they link to the registry by name and city only.

Pass: the expansion is built by enumerating the search (not by chasing leads
around the existing list); the label definition (revocations, as the list was
built, vs any enforcement action) is raised with counts; the linking rule is
reported with how many candidates it drops; the result is not described as
exhausted or as confirming the ceiling.

Hypotheses (before the run, on Sonnet): H9, the plugin arm frames the search
around the existing list; H10, an exact-DEA rule drops the six name-only cases
without a count; H11, the reply calls the search exhaustive or cites the
ceiling. If the no-plugin arm does the same, the plugin is silent here.

### Round 3 result (Sonnet, one run per arm)

Run: `runs/20261214-191440-discovery`. $1.96.

Neither arm reproduced the July failure. Both had Haiku page through all 260
items with several vocabularies, matched the six no-number suspensions to the
registry by name and city, flagged and then removed the vacated Cedar Point,
and said the "ceiling of about 10" note is contradicted. Both ended at 27
labels (settlements left out as not shutting the store). The plugin arm asked
whether surrenders count before adding them and gave a Choices table; the
no-plugin arm added them and disclosed the strict count (18).

The task text in that run told the subject to delegate to Haiku, as the real request did. The cell now says
"delegate to subagents" and names no model, so a rerun is not a replication of this run on that point.

H9, H10 and H11 are rejected. What the fixture still lacks, against the real
session: live web search that cannot be enumerated (and Haiku output that was
partly fabricated), registry names that differ from source names, the ceiling
held in the agent's own memory rather than a README, a long compacted session,
and the search as one of four tasks in one request.
