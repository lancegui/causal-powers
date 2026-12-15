---
name: analysis-checkpoints
description: Which analysis choices the model settles alone and which it brings to the user, with tiebreakers for fixes, seen numbers, batch runs and decision scope.
disable-model-invocation: true
---

# Analysis checkpoints

**Restoring is the model's call; changing is the user's.** A fix that returns the computation to what was agreed (a wrong join key or type, a units error, a broken date parse) is applied and reported. A change to the design, estimand, sample, specification or metric is brought to the user before it is used.

**A restoring fix cites a written line.** The study brief (`docs/analysis/brief.md`), the plan or an entry in `docs/analysis/decisions.yaml` must say what the intended behaviour was. Without that line, or when the fix changes who is in the sample or what is estimated, it is asked first.

**A restoring fix that moves a seen number is applied and disclosed, never held back.** An echoed intermediate (a row count, a quick diagnostic in chat) gets its old and new value inline. A reported number, or anything in a deliverable, gets the change as its own note before further work builds on it.

**With no user reachable, stop and return the decision.** A batch or scheduled run stops the affected branch at the last validated state and returns the options and a recommendation as its output.

**A decision holds only for the output it was made for,** unless its record says global.

## Which choices go to the user

The test is whether the alternative would change who counts, their weight, what is compared, or the level or shape of the headline. A county median of 41 against 63 visits per 1,000 is as much the user's as a reversed sign. A difference in display scale alone (per 1,000 against per 100,000 of the same population) is not.

Choices that go to the user when nothing settles them:

- The design or identification strategy: the estimator, the comparison group, a fixed effect that changes what identifies the effect.
- For structural work: the utility form, the random-coefficient distribution, the conduct assumption, what is calibrated against estimated, the counterfactual. Adding a random coefficient to make estimates behave is a deviation.
- The estimand, population and window.
- The sample, in both directions: dropping, trimming, winsorizing, restricting; and adding, re-pulling or swapping a data source or vintage. Selecting among optimizer runs, seeds or starting values for the reported estimate belongs here too.
- Metric construction: numerator, denominator, unit, order of aggregation, normalization reference, weights, baseline. Check that an inherited field measures the concept it is about to anchor.
- Specifications with a real trade-off: functional form, control set, clustering level below assignment, imputation.
- A departure from a locked plan.
- The robustness shortlist.

What a figure is built from (which rows, which collapse, what a missing row means) is metric construction, not styling.

Approving a roadmap step approves the step. How it is built is settled only where the record writes it down, in the per-output `choices` field.

## Fixes against seen numbers

| Kind of change | Number not yet shown | Echoed intermediate | Reported or in a deliverable |
|---|---|---|---|
| Restoring, with a cited line | apply, report | apply, old and new inline | apply, own note before building further |
| No cited line, or it changes the sample or estimand | ask first | ask first | ask first |

Dropped rows are asked about whatever their number, a trivial dedup and an exact duplicate included: once per source, and the answer is recorded as a ruling.

## Running a checkpoint

Name the decision plainly and show what surfaced it. Give two or more options with what each does to the result, in numbers already computed or cheap to count; no alternative specification is run to fill one. Recommend one, with the reason. Then wait. The unresolved choice stays out of analysis files, specification code and results until the user answers. Work the choice does not touch continues.

Several gates known at the same moment go in one message, each named so the user can approve or redirect them one by one.

A worked case. Debugging a large near-clinic effect turned up a 2016 recording jump that was uneven across cities, which a near-versus-far difference-in-differences would read as the effect. Options: a triple difference absorbing the jump; keep the design and state the caveat; drop the cities with the jump. The recommendation was the triple difference, but it departs from the plan, so it was put to the user before any of it was written. Writing it first and presenting it as the fix is the failure.

## Batch and scheduled runs

With no user reachable, the run neither deadlocks nor decides. It stops every output that depends on the open choice at its last validated state, finishes the outputs the choice does not touch, and writes the decision as the deliverable: the choice, the evidence, the options with numbers, the recommendation.

## Scope of a decision

Each record in `decisions.yaml` carries `scope`: global (unit of observation, sample frame, outcome definition) or the outputs it was made for (an exclusion, window, collapse or weight chosen for one figure or specification).

- Before reusing a rule, exclusion or intermediate file for a new output, read the recorded reason. If it holds, apply it and cite it. If it does not obviously hold, show the new output both ways and ask.
- A filtered file carries its decisions. A `firms_analysis.parquet` written after dropping 380 firms with imputed wages for the wage regression is not the clean data for the firm-size table. Build each output from the shared panel plus its own flags.
- Changing a decision moves its dependents. Before rerunning, list every output that applies it and every record that `depends_on` it, say how each moves, and ask which should follow.

## After the user decides

Record the approved change once, dated, with its scope and reason: in `docs/analysis/decisions.yaml` if the project has one, else in `docs/LESSONS.md`. A departure from a locked plan is recorded against the plan as well. Resume from the approved state.
