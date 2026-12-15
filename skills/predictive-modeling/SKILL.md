---
name: predictive-modeling
description: The Prediction Spec, deployment-matched splits, the author's leakage checks, baselines, and limits on reading a predictive model as causal.
disable-model-invocation: true
---

# Predictive Modeling

**Spec before fitting.** No model is fit until a Prediction Spec is written and the user has signed it. Changing the label, split, metric, threshold, or method after results are in view goes back to the user.

**The split mirrors deployment.** Predicting the future means a time split. Acting on new entities means a split on the entity key. Both means both. A random split only when deployment really samples i.i.d.

**Leakage checks come before any metric.** The as-of audit of every feature, the permutation null read against the base rate, and suspicion of any near-perfect score.

**A baseline before any model.** Name the trivial rule the model must beat and score it under the same harness. A model that loses to it is reported as losing.

**Importance is not an effect.** Feature importance and SHAP describe what the model uses. No intervention claim comes out of a predictive model; a "which lever to pull" question is a causal question.

**A proxy label is not the truth.** Say what the label is, carry its selection, and scope every metric to the labeled population.

Double ML, causal forests, and ML propensity scores serve a causal estimand and belong with causal identification. Uplift for targeting is both: a causal design and a deployed ranking.

## The Prediction Spec

Write it to `docs/analysis/` once the problem is understood.

1. **Decision, who acts, and cost asymmetry.** What the score triggers, and what a false positive costs relative to a false negative.
2. **Label and regime.** Clean, proxy, none (anomaly), with ranking layered on top when capacity is fixed.
3. **Unit and prediction time.** What one row is and the moment the prediction is made. Every feature must be knowable strictly before it.
4. **Features, each audited.** For each: available as of prediction time, and not a stand-in for the label.
5. **Split matched to deployment.** The heart of the spec.
6. **Metric and baseline.** Precision at capacity when capacity is fixed, calibration when probabilities feed a cost, recall when misses are catastrophic. Plus the baseline: base rate, last period, or the current rule.
7. **Method.** Regularized logistic or a single tree first. Boosting or deep nets only after the simple model is honestly beaten.

## Leakage checks the author runs

Four ways the answer reaches training, each with its defeat:

- **Target.** A feature recorded after the outcome: `case_closed_date` predicting `is_fraud`, `lifetime_value` predicting churn, a status column updated in place. Defeat: the as-of audit. Ask of every feature whether the value existed, unchanged, at prediction time; otherwise rebuild it from a point-in-time snapshot or drop it.
- **Temporal.** Training on rows later than the rows scored, or a rolling feature whose window runs past prediction time. Defeat: train on the past, test on the future, with a gap if features settle late; forward-chaining folds for CV.
- **Group.** One pharmacy's claims on both sides, so the model learns the pharmacy. Defeat: split on the entity key.
- **Preprocessing.** A scaler, imputer, selector, target encoder, or PCA fit before splitting. Defeat: fit every transform inside the training fold, through a `recipe` or `Pipeline`.

**Permutation null.** Shuffle the label within the split structure (within time blocks or groups), refit the whole pipeline, and score out of fold, 20 to 100 times. Read it on a prevalence-aware metric: AUC near 0.5, average precision or precision at k near the base rate. Accuracy is the wrong scale; on imbalanced data a shuffled model posts high accuracy by predicting the majority class. If the null reaches the real score, the harness leaks; bisect it before trusting anything. The null does not catch a column that copies the label, because shuffling breaks that link too. The as-of audit catches that.

**Too good is an alarm.** A near-perfect score on a hard problem means a leak until shown otherwise. Look for the single feature that alone predicts near-perfectly.

**Tuning never touches the test fold.** Use nested CV, and the inner tuning folds carry the same time or group structure as the outer ones. A grouped outer split with a random inner split leaks through the hyperparameters.

Keep one harness script per model; its permutation result goes in the phase golden.

## Baseline and calibration

Score the baseline from spec row 6 through the same harness and report the model's lift over it. For a ranking, the baseline is the queue the user already knows how to build, or a random draw of k.

If probabilities feed a decision, plot the reliability curve on out-of-fold predictions and recalibrate (Platt or isotonic) on a held-out slice, never the test fold. If only the ranking matters, say so and skip it.

## Regimes

- **Clean label.** The risk is trusting the harness because the label is trustworthy. Report the metric at the operating threshold the cost asymmetry sets, not only AUC. If a missed fraud costs fifty wasted audits, the threshold sits low.
- **Proxy label.** "Investigated and found" is not "guilty"; "dispensed over X" is not "diverting". Labels exist only for units someone already suspected. Write "precision 0.7 among investigated pharmacies", never "precision 0.7". Extending past the labeled population needs either a stated representativeness assumption, which is the user's call, or a model of selection into labeling with a shifter that moves labeling but not the outcome. With no shifter, say the extrapolation cannot be made.
- **No label (anomaly).** Anomalous is not rogue; a new high-volume specialty pharmacy is unusual and legitimate. Precision and recall cannot be computed, and the write-up says so. Fit "normal" on a past reference window and flag the present against it. Validate with planted known cases that must surface in the top k, expert review of the top k with the hit rate and sample size, and stability across contamination settings, seeds, and adjacent windows.
- **Ranking for capacity.** The operating point is the capacity k. Report precision and recall at k, or value at k when payoffs differ; show the curve when k is uncertain. Evaluate forward-chained, re-ranking as the queue would be.

Name both the label regime and whether the output is a queue.

## Reading the model

- Importance and SHAP rank what the model leans on. "Prior flag is the top feature" says nothing about prior flags causing diversion.
- The model holds only on the population it was trained and validated on. Name that population; a model built in one state is not carried to another with different norms.
- When the flag points at a real entity for audit, enforcement, or denial, check the base rate (at 0.5% prevalence even a strong model floods the queue), check error by subgroup, and present the output as a score for a person to act on, not a verdict.

## Tools

R first: `tidymodels` with `rsample::group_vfold_cv()` or `sliding_period()`, `glmnet`, `ranger`, `xgboost`, `probably` for calibration, `isotree` for anomalies. There is no built-in permutation test; shuffle the outcome and refit with `fit_resamples()`.
