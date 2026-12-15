---
name: result-verification
description: What to do when the user asks to verify a result: reconcile to source, reproduce clean with a fixed seed, tie figures and tables to the prose.
disable-model-invocation: true
---

# Result verification

The rules:

- **Only on request.** Verification runs when the user asks for it, in words or with the check command. It is not proposed as a follow-up and not run as part of finishing.
- **It confirms; it starts nothing.** No new or altered estimate: no new specification, subsample, leave-one-out or placebo. Rerunning the same scripts unchanged is the reproduce pass. A check you think is missing is named to the user, not run.
- **Three passes.** Reconcile the number to an independent count or the source total; reproduce it from a clean session with a fixed seed; confirm every figure, table and sentence states the number this run produced.
- **Show the evidence.** Each pass is reported as the output that settles it, not as "checks out".
- **A failed pass blocks the claim.** It is brought to the user as a decision, not reported in a caveat.

## Report

List the numbers in scope (by default every number in the last report) and the script and line that produce each. Report one table: number, reported, reproduced, ties to source (yes, no, by how much), leading with anything that does not tie. A number that does not tie is bisected with `skills/wrong-number-debugging/SKILL.md` before anything changes.

## Reconcile

Compute the headline a second way that does not share the pipeline's steps: the raw transaction file for a revenue figure, a distinct count of IDs for a user count, totals by year against the source's published totals. Parts must sum to the whole. Use `all.equal` or `isapprox` for floats.

## Reproduce

Start a fresh process: `Rscript scripts/04_estimate.R`, a new `julia` session, a new `python` process. Nothing carried over from the working session. Set the seed and run from the raw or the last committed intermediate inputs. Run twice: the same input and seed must give the same value. A number that moves between clean runs comes from row order, an unseeded draw or a parallel reduction, and the reported figure is one draw from a distribution nobody meant to report.

A structural estimate reproduces at the stored seed and at twice the integration nodes; a parameter that moves with the node count is not yet estimated.

## Tie to the prose

For every number in the text, every table cell and every figure: find the line of output in this run that produced it. Stale numbers from an earlier run, a figure not regenerated after the data changed, a rounded value that contradicts its table, a note that describes a different sample than the code: these survive everything else because no one rereads the copy against the output. Open the PDF of each figure to check it, not the code that drew it.

## Approved robustness

If the user approved a robustness shortlist or a pre-analysis plan locked one, confirm each item ran and report what it showed. A variant that returns exactly the baseline number did not perturb anything (a leave-one-out that re-added the row, a filter that matched every row, a flag that was never read); report it as a no-op. If no shortlist was approved, verification goes ahead without one.

For confirmatory work, confirm the reported number is the pre-committed primary specification read against the plan's decision rule, and that a pre-registered null is reported as a result.

## Reliability is not validity

The three passes show the number is computed correctly from the data. They do not show it measures what its name says: a count of visible traces reported as the behavior, a proxy label taken as truth, one source's coverage named as the whole. When the claim rests on the level of a number, report what the data offers from outside itself, if the run already holds it: a known event the series should respond to, an external estimate of the same quantity. Do not build new comparisons to answer this; name the gap to the user.

## After it passes

Compare the headline numbers with the phase golden, `docs/analysis/golden/<phase-id>.yaml`, and report each one that moved. The golden is rewritten only when the user accepts a moved number. If the pass found a failure the project had not recorded, add one line to `docs/LESSONS.md`: symptom, cause, the check that would have caught it.
