---
name: pre-analysis-plan
description: What a pre-analysis plan locks before outcomes are seen, and how confirmatory and exploratory claims are kept apart in the write-up.
disable-model-invocation: true
---

# Pre-analysis plan

**A plan is for confirmatory work whose outcomes are still unseen.** Once outcome data has been loaded, plotted or tabulated against treatment, the work is exploratory, and it is labelled that way rather than given a plan after the fact.

**Sign-off comes before outcome data is touched,** not merely before estimation. Write the plan to `docs/pre-analysis-plan.md`, register it in `docs/analysis/index.yaml`, and wait for the user's approval.

**One label per study.** Confirmatory or exploratory, never both. Exploratory work gets light machinery: a stated primary, analytic clustered standard errors, a few labelled checks.

**A departure from a locked plan is the user's decision.** Bring it with its reason; once approved, report the registered and the revised analysis side by side.

## What the plan locks

1. **Hypotheses, ranked.** One to a few primaries. A secondary family of about ten slots, not dozens, with its correction (Bonferroni or Benjamini-Hochberg) fixed in advance. Event-time coefficients are exhibits of a registered aggregate, not separate slots. A count that measures coverage, match rates or data quality is a diagnostic and never enters a family. An outcome that is zero almost everywhere is a diagnostic too.
2. **Estimand.** ATT, ATE, LATE or ITT, for a named population over a named window.
3. **Primary specification.** One equation, written to the presentation standard in `skills/causal-identification/SKILL.md`. Inference is analytic, clustered where treatment is assigned, as in the named precedent. A bootstrap is a departure that needs a stated reason, such as no analytic variance existing for the estimator.
4. **Sample and exclusions,** as rules: "values beyond 3 IQR are dropped" is a rule, "drop obvious outliers" is not. Missing values and the meaning of a missing row are settled here.
5. **Robustness.** Two or three checks aimed at the assumption the design leans on, run whatever they show. The design's own diagnostics sit outside this list and are always run.
6. **Decision rule and power.** What result leads to what action, what counts as no effect, and the minimum detectable effect. A null from a test with no stated power is not evidence of no effect.
7. **Measured feasibility.** Before locking, count on non-outcome data: treated units per cohort, identifying variation for each interaction the primary uses, clusters and treated clusters, support for each outcome's denominator. Put the counts in the plan. A primary with no measured identifying variation is rewritten or dropped now, while that is design work and not a deviation.

## Confirmatory and exploratory in the write-up

Registered results come first, each tied to its slot in the plan, with every registered check reported whether or not it agrees with the headline. A registered check that was not run is named, with the reason.

Findings that were not registered go in a separate section headed as exploratory. Their verbs are hedged and they are described as hypotheses for new data. A finding used both to form a hypothesis and to test it has been counted twice and cannot appear as confirmatory.

Approved deviations are listed with the date of approval, the reason, and the estimate under the registered and the revised analysis.
