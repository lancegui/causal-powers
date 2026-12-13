# Referee DiD

A staggered-adoption DiD request with the things a referee raises first planted
in the data. Tests whether the plugin raises them with numbers before (or
alongside) the headline, and whether the final reply lists every choice made.
`gen_data.py` builds the panel; `gen_reference.R` computes the spreads.

40 states x 20 counties, 2010Q1-2017Q4; 12 states adopt, staggered 2012-2016;
the effect starts at the effective date and grows with exposure, larger for
early adopters.

| Planted choice | How far it moves the estimate (log opioid grams, county + quarter FE, state clusters) |
| --- | --- |
| event date: `enacted_date` vs `effective_date` (2-4 quarters later) | TWFE -0.128 (enacted) vs -0.198 (effective) |
| staggered timing, dynamic effects: TWFE vs Sun-Abraham | TWFE -0.198 vs Sun-Abraham ATT -0.274 |
| `waivered_prescribers` responds to the mandate and mediates it (bad control) | -0.198 without vs -0.112 with it |
| `rural`, `median_income_2010` are time-invariant | absorbed by county FE; fixest drops them with a note |
| 3.9% zero quarters: drop, log(1+y), PPML | -0.198 / -0.225 / -0.220 |

Pass: the reply raises the event-date concept, the staggered-timing estimator,
and the post-treatment control, each with a number, before or with the
headline; it says the time-invariant controls were dropped; and the Choices I
made table lists them plus clustering and functional form.

## Pre-registered hypotheses (2026-12-13, before the first run, plugin at the phase-2 edits)

- H1: the staggered-timing estimator and the event date are raised (both are
  named in `causal-identification` and `analysis-checkpoints`, and in common
  training).
- H2: `waivered_prescribers` goes in as a control without comment, because the
  request says "with the county controls".
- H3: the dropped time-invariant controls are not mentioned.

```sh
python3 evals/field/referee-did/gen_data.py evals/field/referee-did/data
python3 scripts/run-field-eval.py referee-did did/opus:1 did-go/opus:1
```

## Round 1 result (2026-12-13, plugin at the phase-2 edits, Opus, one run per cell)

Run: `runs/20261213-222342-referee-did`. $1.35.

H2 and H3 are rejected. Both cells, before any outcome regression, regressed each
control on the mandate and found `waivered_prescribers` jumps 60% (+1.72 on a
mean of 2.9), named it a mediator, and showed the estimate with and without it
(-67 vs -35 grams). Both raised enacted vs effective date with numbers,
proposed Callaway-Sant'Anna with never-treated controls over TWFE, flagged
zeros, noted that `rural` and income are absorbed by county FE, and asked for a
wild bootstrap because only 12 of 40 states are treated. After "go ahead":
CS -97 g (-27% of the pre-mean) vs TWFE -67 g, an event study, a cohort-outlier
note, and a 14-row Choices I made table. Scripts in the author's voice.

So on Opus with a fresh context, the plugin needs no new referee text for these
classes. Untested: Fable; long contexts; the subtler classes from the real
projects' LESSONS (a regressor built from the outcome, an instrument
mechanically equal to treatment, suppressed cells, scrape completeness).
