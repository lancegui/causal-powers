---
name: analysis-state-management
description: The docs/analysis/ records (index, decisions, one phase file per task), how to flush them before compaction and resume from them.
disable-model-invocation: true
---

# Analysis state

The rules:

- **One default read.** A session reads `docs/analysis/index.yaml` first, then only the records it lists, then continues from its `next_action`.
- **A ruling has one home: `decisions.yaml`.** Each entry says what was decided, the user's words, the date and its scope. Once the project has this folder, `docs/LESSONS.md` names the decision id at most. Your memory is not a project record: the referee cannot read it.
- **Only the user settles a choice.** An entry settles it when it has `user_words`: the user's quote, or where they said it. An entry without `user_words` is an analyst's note, and the choice stays open.
- **Every decision carries its scope.** Reusing it for an output its scope does not name is a new question for the user.
- **Approval is an entry too.** When the user agrees to a roadmap, write an entry that `approves` the phase, with their words, before running anything. A phase file never records its own approval.
- **Flush before a compaction.** If a clean session could not resume without the chat, write what is missing first.
- **Missing or stale state is repaired before more analysis.**

## Layout

```text
docs/analysis/
  index.yaml          # read first: the active phase and the next action
  brief.md            # the study brief: question, design, methods preview
  decisions.yaml      # the decision ledger: every ruling and approval, with its scope
  phases/<id>.yaml    # one per task: its roadmap and each output's choices
  golden/<id>.yaml    # the phase's headline numbers, written when it closes
  results.yaml        # only if the project opted into the regression registry
```

A **project record** is one of these files or `docs/LESSONS.md`. It settles a choice only through an entry with `user_words` whose scope covers the output, or, with no `docs/analysis/`, a ruling in `docs/LESSONS.md` labelled as the user's.

The resume hook, `/causal-powers:roadmap` and the referee read the index and the decisions; the hook also reads the active phase's `status`. Logs and long prose go in files the YAML points to. Older `artifact_registry.yaml`, `handoffs/`, `runs/`, `evidence/`, `scratch/` and phase `topology` are left in place; nothing reads them.

## index.yaml

```yaml
updated: 2026-07-10
active_phase: phase-2-primary-spec
next_action: estimate the stacked design on the validated panel
blockers: []
read_for_current_task:
  - phases/phase-2-primary-spec.yaml
  - decisions.yaml
```

Under about 40 lines. `next_action` is an instruction a fresh session can follow, never a history. Phase status lives only in the phase file.

## decisions.yaml

```yaml
decisions:
  - id: excl-pos-switch
    date: 2026-06-12
    user_words: chat 2026-06-12, "flag them, but only for the basket trend"
    decision: flag stores whose till system changed in 2019 (excl_pos_switch)
    why: the switch doubles recorded basket counts
    scope: [basket-trend]
    sample_delta: 412 of 50118 store-days flagged
  - id: deflate-cpi
    date: 2026-06-13
    decision: deflate revenue to 2019 dollars with CPI-U
    why: the trend needs a real series; not yet shown to the user
    scope: [revenue-trend]
  - id: approve-phase-2
    date: 2026-07-10
    user_words: "Yes, go with that plan. Run the three checks in parallel."
    approves: phase-2-primary-spec
    decision: steps and outputs as shown; the shortlist runs as parallel subagents
    scope: [phase-2-primary-spec]
```

`why` is written when the choice is made, not at the end. `scope` is `global` or the ids of the outputs it covers. `user_words` is a quote, or where the words are: a chat date, a saved email. Optional: `sample_delta` for rows dropped or flagged, `depends_on`, `supersedes`.

An entry without `user_words` records what the code does now; it is asked before it moves a headline. When the user rules, add an entry with their words that `supersedes` it. In `docs/LESSONS.md` the first entry reads `(user rule, 2026-06-12, basket-trend)`, and `global` reads "every output". An entry written before this field counts as the user's only if its text says the user decided it, and when.

**An approval** names its phase in `approves` and covers the steps and outputs as shown, never a choice left `open`. Changing them needs a new approval. An `approved_by_user:` line or `status: approved` in a phase file is not one. If nothing approves the active phase, ask once whether the roadmap stands and record the answer.

`global` covers study-level choices (unit, sample frame, outcome definition) and the user's ruling on rows wrong for every use (an exact duplicate, a reversal, a test account). Dropped rows of any number are asked first, once per source.

**Flag, do not drop.** The built panel is the universe every output starts from. An exclusion that is not `global` becomes a flag column named for its reason (`excl_pos_switch`); each output filters on the flags its own decisions list. Write one shared panel, never a filtered copy per output.

**Changing a decision.** List its dependents first: outputs whose `applies` names it and entries whose `depends_on` names it. Show the user how each would move, get the call, then add an entry that `supersedes` it. Its id is one no entry has used, and the entry it replaces gains `superseded_by` with that id, so a note citing the old decision leads to the current one.

## phases/<id>.yaml

One per task: the agreed roadmap and the choices behind each output.

```yaml
id: phase-2-primary-spec      # matches the filename
updated: 2026-07-10
status: in_progress           # planned | in_progress | done | superseded
goal: effect of the mandate on overdose deaths per 100,000, county-year
steps: [build the county-year panel, raw trends by cohort, stacked design, BJS imputation]
out_of_scope: [robustness beyond the approved shortlist]
outputs:
  - id: fig1-raw-trends
    applies: [panel-unit]
    choices: {unit: county-year (panel-unit), missing_rows: open, window: open}
  - id: tab2-main-estimate
    applies: [panel-unit]
    choices: {comparison: open, event_date: open, weights: open, cluster: state (standard)}
```

A cell holds a value with the id of the entry that settled it, a value marked `standard` for the author's standing answer, or `open`. Shown for approval, the outputs form one grid: choices down the side, outputs across. Progress goes to `status`, `index.yaml` and `decisions.yaml`; the steps and outputs change only with a new approval.

## Building a dataset: phase 1

Its `steps` follow the build order in `skills/data-contracts/SKILL.md`. Write each step's choices to `decisions.yaml` every couple of actions: a session compacts at a random moment, and reasons go first. A single already-clean file needs no phase.

## golden/<id>.yaml

```yaml
phase: phase-1-build-panel
numbers:
  - value: 31420
    unit: county-years
    population: every county, 2010-2019, no exclusions
    as_of: data/intermediate/panel.parquet, built 2026-07-08
    script: code/02_build_panel.R
```

When to write it, and what to do when a later count differs: `skills/data-contracts/SKILL.md`.

## Optional: the regression registry

Only when the user or the project asks for one. `scripts/save-regression-result.R` fits an R `fixest` regression and records it in `results.yaml` in one call. Fields and recovery: [references/result-registry.md](references/result-registry.md).

## Before a compaction

Write to disk: the decisions and approvals since the last write with the user's words, the gotcha just hit, the next step as an instruction in `next_action`, and any open choice in `blockers`. Suggest `/compact` only at a phase boundary, never mid-step.

## Resuming

Read `index.yaml`, then the files in `read_for_current_task`, then do `next_action`. A project with only a root `analysis-plan.md` or `docs/analysis/current.yaml` predates this layout: copy its goal, active phase, next action, decisions and blockers into these records, and leave the old file in place.
