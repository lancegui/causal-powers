---
name: roadmap
description: Agree a short numbered plan for a task and its open choices before anything runs.
disable-model-invocation: true
---

# Roadmap

Task: $ARGUMENTS

In Codex, plan the task described in the prompt accompanying the invocation.

Write the roadmap below for this task, show it, and wait. Run nothing that builds a number, table, figure or dataset until the user agrees. Looking at the data to write the roadmap is fine: counts, keys, coverage by year.

1. **Read the record.** `docs/LESSONS.md`, `docs/analysis/index.yaml` and the decision files it names. A choice the user settled there comes in with its scope and is not asked again. An entry without `user_words`, or a note left as provisional, is still open.
2. **What lands.** The deliverable and the decision it informs. Then the quantity, exactly: numerator, denominator, unit of observation, window, population. For a figure or map: what one mark stands for and what its color or size encodes.
3. **Methods preview.** Unit and coverage; construction and order of aggregation; the comparison. Say what the aggregation weights: total shipments over total patients weights pharmacies by patients, the mean of pharmacy ratios weights them equally.
4. **Steps.** Each source with its grain. Each join with its key, which side is unique, and where unmatched rows go. Each collapse. Exclusions become flag columns named for their reason, and each output filters on its own flags at the point of use; a row leaves the panel only when it is wrong for every use.
5. **Open choices, one grid.** Columns: choice, options, what each does to who counts or to the headline, recommendation. Unless a project record settles them, the grid always carries the comparison group, any dropped rows, weights, the event date, controls that could respond to treatment, and missing row versus zero for a source new to the project. The author's standards are stated in the methods preview, not put on the grid.
6. **Prior.** For an estimate: expected sign, rough size in interpretable units, the mechanism, and the result that would surprise.
7. **Independent pieces.** If the task has a shortlist of about three robustness checks, recovery runs or scenarios, name them with one line each on the threat they probe, and ask whether to run them here or as parallel subagents. A `decisions.yaml` approval that says how the shortlist runs has already answered that.

After agreement, write the roadmap, the decisions and the approval (an entry with the user's words) to `docs/analysis/` using the [analysis-state-management](../analysis-state-management/SKILL.md) layout and work through it without asking again. Stop again only when a step turns into a change of sample, specification or design.
