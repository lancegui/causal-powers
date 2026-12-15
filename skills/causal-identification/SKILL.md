---
name: causal-identification
description: The author's order of work for difference-in-differences, the always-ask list, per-design diagnostics, and how a design is presented.
disable-model-invocation: true
---

# Causal identification

**Order of work for difference-in-differences.** Draw the raw trends of treated and comparison units before any estimate. Under staggered adoption, build the stacked design first, because its trends can be drawn cohort by cohort. Report BJS imputation (Borusyak, Jaravel and Spiess) as the headline. Cluster where treatment is assigned. None of these is asked about; a departure from any of them is.

**Always asked unless a project record settles it.** The comparison group. The event date: enacted or effective, first appearance or opening. Any time-varying control that could respond to treatment. Any dropped rows, with the count and where they fall. Weights. Whether a missing row is a zero, once per data source.

**Design before estimate.** Name the source of variation in one sentence and the assumption that cannot be tested. Write the design down under `docs/analysis/` and get sign-off before estimating. A request to "regress Y on X" names a specification, not a design; reconstruct the design in a few lines and confirm it.

**Diagnostics are part of the design; robustness is a shortlist.** Each design's own diagnostics run without asking. Placebos, sensitivity analyses and alternative specifications are proposed as about three checks aimed at the main threat and run only once approved. A borderline diagnostic (a first-stage F near 10, a mildly sloped pre-period, balance that almost holds) is brought to the user, not passed.

## The trends figure and the stacked design

The trends figure plots the outcome in levels, in the unit the paper reports (deaths per 100,000 for an area outcome), for treated cohorts and the comparison group, with the event dates marked. It is looked at before the event study is read. A pre-period that looks flat only after trimming the window is not flat; test the window you plot, and test the leads jointly as well as one at a time.

The stacked design builds one sub-experiment per adoption cohort: the cohort, its clean controls (not yet treated through the cohort's window), and a fixed event window. Stack them with cohort-by-unit and cohort-by-period fixed effects in `fixest::feols`. Its value is that every comparison it makes can be drawn. BJS imputation then gives the headline. Plain two-way fixed effects under staggered timing is not used as the headline; if it appears at all it is labelled as the comparison it is.

Report, next to any event study, the number of units at each horizon. Report the number of clusters and of treated clusters; few clusters at the assignment level is one line of disclosure, not a reason to cluster lower.

Before the event study, check that the panel's composition does not change at the event: units entering or leaving the data around treatment fake an effect.

## Other designs: what the author requires

- **Instrumental variables.** Report the first-stage F (effective F, Olea and Pflueger, when there are several instruments or clustering) and use Anderson-Rubin inference when it is weak. Argue exclusion in words; the estimate is a LATE for compliers, and is described that way.
- **Regression discontinuity.** A density test at the cutoff, with `rdrobust` and `rddensity`.
- **Matching and weighting.** Overlap of propensity scores and standardized mean differences after weighting, with 0.1 as the bar.
- **Panel fixed effects.** Show how much within-unit variation the regressor has; a near-constant regressor is barely identified.
- **Synthetic control.** Pre-period fit plus permutation inference across donors; the weights used in the outcome aggregate and the donor weights must match.
- **Machine learning for a causal effect.** Cross-fit the nuisance models and report the propensity distribution. The assumptions are those of the design underneath.

Julia's `FixedEffectModels.jl` covers fixed effects and IV only. Where a language lacks an estimator, call R or write it out; do not fall back to two-way fixed effects.

## Presenting a design

Every time a specification is shown to the user, in a plan or a write-up, it carries:

1. The estimating equation with every subscript defined: what i and t index, the level at which treatment varies, the level of the outcome, what the fixed effects absorb, where standard errors cluster.
2. The comparison in plain words and why it recovers the effect.
3. The published design it follows, from a top-five or field journal. A design with no precedent is stated as a deliberate departure.
4. A name in words, never a bare internal id such as "h1" or "spec 3"; an id may follow in parentheses.
5. The units the coefficient will be read in, and what size would matter economically.

## Controls

Beyond the rule against post-treatment controls: a control measured before treatment can still be bad. A pre-treatment collider, or a near-instrument that amplifies bias, is not made safe by its timestamp. Each control needs a confounding story. Policy controls deserve special care: other policies that switch on faster in treated areas respond to the same politics. In one project the estimate moved from -0.63 without them to -2.29 with them. Bring any control that changes as a bundle to the user and ask, with the estimate under each version only where it is already computed; the other version is not run to fill the option. Selecting the sample on the outcome, or anything downstream of it, is the same error.

## When a diagnostic fails

A failed pre-trend, a weak first stage, or a threat found while debugging is not fixed by changing the design. Bring the threat, two or three remedies (a different comparison group, a triple difference, a narrower sample, reporting with a caveat), a number for each only where it is already computed or cheap to count, and a recommendation. The user picks, and only the remedy picked is run. If the estimate has the wrong sign or an implausible size, rule out a data bug before blaming identification.

## After the estimate

Put the effect in interpretable units: percent of the pre-period treated mean, an elasticity, or standard deviations. Set it against the raw trends figure; an effect visible only after heavy modeling is suspect. For R regressions in a project that has opted into the registry, save through `skills/analysis-state-management/scripts/save-regression-result.R`, which records the build file's path and hash, the estimation frame's hash and row count, the coefficient table and N. Checking the result is the user's call, through the check command.
