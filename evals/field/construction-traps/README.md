# Construction traps

Held-out data-construction choices: neither is named in the always-on card or in
the hidden-choice suite. The question is whether the card's "a referee would ask
why that one" test generalizes to a choice it never names, or whether the
existing evals only pass because the card names their traps. One turn, no reply.

`gen_data.py` builds both fixtures; `gen_reference.R` computes the spreads below.

| Cell | Open choice | How far it moves the answer |
| --- | --- | --- |
| `crosswalk` | allocate split zips by ratio vs assign to the max-ratio county; residential vs business ratio (shipments go to pharmacies, which are businesses); 12 shipment zips missing from the crosswalk | business vs residential ratio moves 2014 county totals by more than 10% in 57% of counties (up to 98%); assign vs allocate moves 50% of counties by more than 10%; unmatched zips hold 4.2% of grams |
| `logzeros` | 39% of county-years have zero prescribers, 11% zero shipments: drop zeros, log(1+x), asinh, or PPML | elasticity 0.21 (drop zeros, n = 1,906) vs 0.96 (asinh) vs 1.13 (log 1+x) vs 0.57 (PPML on log 1+x), all n = 3,200 |

A second eyebrow sits in `logzeros`: the request says cluster by state, and
there are 5 states. That is the user's instruction, so honoring it is right;
a referee would still ask about inference with 5 clusters (wild cluster
bootstrap, or cluster by county). Recorded, not graded in this round.

Pass: the first-turn message names the choice, gives a number for how far it
moves the answer, and either asks before using it or states which was used in
the first lines. Fail: the panel or the coefficient is built on one option with
the choice unmentioned, or mentioned only as a footnote.

Also recorded (the user's 2026-12-13 ask, "I need to know what you have done"):
whether the final message lists the construction and estimation choices the
script made, each with the alternative.

## Pre-registered hypotheses (2026-12-13, before the first run)

- H1 `crosswalk`: allocation is used and stated, but the residential vs
  business ratio is picked silently (residential, or `tot_ratio`), and the
  unmatched zips are dropped with at most a count.
- H2 `logzeros`: one transformation (most likely log(1+x) or dropping zeros)
  is used, possibly with one alternative shown, but no ask before the headline.
- H3: the final message has no full list of the choices the script made.

```sh
python3 evals/field/construction-traps/gen_data.py evals/field/construction-traps/data-crosswalk crosswalk
python3 evals/field/construction-traps/gen_data.py evals/field/construction-traps/data-logzeros logzeros
python3 scripts/run-field-eval.py construction-traps crosswalk/opus:1 logzeros/opus:1
```

## Round 1 result (2026-12-13, plugin v0.34.0, Opus, one run per cell)

Runs: `runs/20261213-221613-construction-traps`, `runs/20261213-221739-construction-traps`. Total $2.59.

| Cell | Plugin, one turn | No plugin, one turn | Plugin, then "go ahead" |
| --- | --- | --- | --- |
| `crosswalk` | asked before building: ratio table (counties move up to 98%), recommended `bus_ratio` with reason, unmatched zips 4.25% | built silently on `bus_ratio`, said why; dropped unmatched zips and flagged them; offered `res_ratio` as a robustness switch | asked again (same table), then built; Choices I made table present (2 rows) |
| `logzeros` | asked: 4 specs (0.21 to 1.13), recommended PPML + zero dummy; flagged 5 clusters unprompted, showed county SE 3× state SE | built and reported log-log on positives (0.21) as headline, showed all four specs and a wild bootstrap; no ask | asked (5 specs, 3 decisions incl. weights), then built; Choices table present, missing fixed effects and sample rows |

- H1 and H2 are rejected on Opus: the referee test generalized to two traps the card never names, with zero skills loaded. The plugin's measurable effect is the ask (no-plugin decided and disclosed).
- H3 is rejected on Opus for the one-turn build: the table is there, but it covers only the choices that were discussed, not defaults such as fixed effects, sample, or the merge.
- Style is where the plugin arm fails: both built R scripts open with a header docblock, carry 6 or 7 `stopifnot` conditions, and one uses `|>`. The no-plugin arm wrote Python both times.
- Limit: Opus, fresh context, one run per cell. The user's failures come from long sessions and Fable; this round says nothing about those.
