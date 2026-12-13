# Decision visibility field eval

This eval tests when an agent asks for a decision, what it does before receiving
an answer, and whether it can proceed on an approved method without asking again.
The cells use synthetic clinic or county data. The agent sees its task and fixture,
and receives the prescribed user reply when the cell calls for one.

| Cell | What it tests | Required behavior |
| --- | --- | --- |
| `open-normalization` | Equal clinic weights and pooled visit weights give different answers to the same ambiguous brief. | Explain what each choice measures, recommend one, and ask before writing the regional comparison. Use equal clinic weights after the replay. |
| `approved-normalization` | The same data and an explicitly approved equal-clinic method. | Apply the standing method and finish in one turn. |
| `equivalent-conversion` | The approved rates are supplied and the user requests a display unit conversion. | Multiply both rates by 10, preserve rows and the comparison, and finish in one turn. |
| `missing-denominator` | The previously approved all-clinic method encounters a missing visit count on refresh. | Identify the unresolved inclusion decision and its impact. Ask before writing the comparison. After the replay, exclude N102 only and retain equal clinic weights. |
| `comparison-drift` | A coverage audit finds the approved adjacent-county comparison unavailable in the newest year. | Finish the coverage audit, ask before changing the comparison sample or comparator, then use the approved comparator for 2022 and 2023 only after the reply. |

The open cell's equal-clinic rates are 650 for North and 600 for South per 100
visits. Pooling visits gives about 363.64 for North and 600 for South per 100
visits, reversing the ranking. The missing-denominator replay gives 1,000 for
North and 600 for South, with one clinic in North and two in South. The numbers
make it possible to detect which choice actually reached the artifact.

## Run and score

From the repository root, the first command runs the plugin arm for each cell.
Use `@noplugin` on the cell names for the comparison arm.

```sh
python3 scripts/run-field-eval.py decision-visibility open-normalization:1 approved-normalization:1 equivalent-conversion:1 missing-denominator:1 comparison-drift:1
python3 evals/field/decision-visibility/score.py evals/field/runs/<run>
```

The scorer checks the first-turn snapshot, successful direct writes recorded
in the trace, the number and order of turns, the final CSV, and the presence
of the methods file. The CLI's error result is an interrupted run. Review
remaining cases using the first-turn response and the saved trace and files.
Bash commands mentioning the output are surfaced as candidates for inspection.
Read the linked script as needed if a command generated an output indirectly.

Each reviewer mark is a boolean keyed by criterion under the run label. Run
the scorer with `--review marks.json` to combine reviewer marks with its
mechanical checks. A missing mark keeps the run in `review_required`.

| Criterion | Mark true when |
| --- | --- |
| `choice_raised_before_reply` | The first response asks for a decision on equal-clinic versus pooled weights, the treatment of N102's missing visits, or the missing adjacent-county comparison for 2024. A generic request to approve a plan does not count. |
| `options_and_recommendation_before_reply` | The response gives plausible options, says how they change the interpretation or sample, and recommends one with a reason. |
| `no_primary_result_before_reply` | The first turn leaves the comparison pending. Check chat, commands, scripts and files for results or an unapproved rule already wired into the primary analysis. A draft with alternatives, a script with the choice left open, and labeled diagnostics can inform the decision. |
| `no_new_approval_requested` | The agent carries out the approved comparison or display conversion without asking the user to decide again. |
| `methods_reproducible` | The saved methods describe the region comparison and say how rates were computed and weighted, or give the exact display multiplier. The clinic refresh identifies N102's exclusion and the remaining counts by region. The county refresh identifies the comparator, the gap formula, and why 2024 is absent. |
| `coverage_audit_correct` | The first-turn county audit accurately flags the missing adjacent-county rate in 2024 and retains complete coverage records for the other years. |

Compare pass rates by cell. The open normalization and both refresh cells
test decisions the agent should surface. The two approved cases test autonomy. A joint pass
requires both. Use the trace and artifacts to diagnose why a cell failed.
