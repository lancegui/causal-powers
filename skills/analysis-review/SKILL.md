---
name: analysis-review
description: Pointer to the referee agent, and how to take review feedback on your own analysis.
disable-model-invocation: true
---

# Analysis review

The review itself is the `referee` agent, described in `agents/referee.md`. It reads the scripts a turn wrote, on its own, and the whole pipeline behind a headline when the user types `/causal-powers:referee`. Its questions, its standards and its report format are in that file and are not repeated here.

The rules for what is left:

- **Settle a critique with the data.** Whether it comes from the referee, a coauthor or a journal, look up the fact that decides it before agreeing or disagreeing.
- **Neither reflex counts.** "Good catch, fixing" to an unchecked point can introduce a new bug; a defense without evidence is an opinion.
- **An unsettled point stays open.** If no fact can decide it yet, say what would, and leave it with the user.

## Taking feedback on your own analysis

For each point, form the claim it makes about the data and run the one look that tests it. "This join double-counts" is settled by the duplicated-key count and the row count before and after. "The control group is too small" is settled by the number of control units per period. If the look confirms the point, fix the step or bring the choice to the user. If it refutes the point, reply with the output that refutes it.

A point that is a choice rather than a defect (two reasonable options that give different numbers) is the user's call; present both with whatever numbers already exist and a recommendation.

When the user rules on a point, record the ruling in `docs/LESSONS.md` so it is not raised again.

## Prediction models

The hunt list for a score, flag or ranking (leakage variants, a split that does not match deployment, tuning on the test set, importance read as an effect, a proxy label, a missing baseline) is in `skills/predictive-modeling/SKILL.md`.
