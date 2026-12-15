---
name: analysis-state-management
description: The docs/analysis/ records (index, phases, decisions, artifacts, handoffs), how to flush them before compaction and resume from them.
disable-model-invocation: true
---

# Analysis state

The rules:

- **One default read.** A session reads `docs/analysis/index.yaml` first, then only the records it lists, then continues from its `next_action`. Nothing else is read by default.
- **Small records, updated where they change.** Each fact lives in one YAML file; the smallest record that changed is the one edited.
- **Every decision carries its scope.** An entry in `decisions.yaml` says which outputs it was made for, or `global`; reusing it outside that scope is a new question for the user.
- **Approval is never written into a phase file.** The model writes these files, so it could stamp its own approval. Approval is the user's words in the conversation.
- **Flush before a compaction.** The state must let a clean session resume without the chat. If it cannot yet, write what is missing first.
- **Missing or stale state is repaired before more analysis.**

## Layout

```text
docs/analysis/
  index.yaml              # the only default read
  decisions.yaml          # decision ledger
  artifact_registry.yaml  # output -> file and producing script
  results.yaml            # regression pointers, only when the registry is used
  phases/<id>.yaml        # one per phase: the plan and its outputs
  runs/ handoffs/ evidence/ scratch/   # optional, referenced by path
```

Logs, diffs and long prose go in files the YAML points to.

## index.yaml

```yaml
updated: 2026-07-10
active_phase: phase-2-primary-spec
next_action: estimate the stacked design on the validated panel
blockers: []
read_for_current_task:
  - phases/phase-2-primary-spec.yaml
latest_handoffs:
  build-panel: handoffs/build-panel_2026-07-08.yaml
```

Under about 40 lines. `next_action` is one or two lines written as an instruction a fresh session can follow; history goes in a dated file, never appended to it. Phase status lives only in the phase file. There is no separate `current.yaml`.

## decisions.yaml

```yaml
decisions:
  - id: drop-reversal-rows
    date: 2026-06-10
    decision: drop 412 rows with negative quantity
    why: source owner confirmed they are reversals already netted in quantity_net
    scope: global
    sample_delta: 50118 -> 49706
  - id: excl-pos-switch
    date: 2026-06-12
    decision: flag stores whose till system changed in 2019
    why: the switch doubles recorded basket counts
    scope: [basket-trend]
    depends_on: [orders-customers-join]
    basis: [evidence/pos-switch-counts.yaml]
    supersedes: []
```

`why` is written when the choice is made, not at the end. `global` is for study-level choices (unit, sample frame, outcome definition) and for rows wrong for every use (an exact duplicate, a reversal, a test account). A rule proposed but not yet agreed is recorded as a blocker or an `open` choice, not as a decision.

**Flag, do not drop.** The built panel is the universe every output starts from. A row removed from it leaves every output, including ones its reason never touched. Every exclusion that is not `global` becomes a flag column named for its reason (`excl_pos_switch`) and each output filters on the flags its own decisions list. Write one shared panel, not a filtered copy per output.

**Changing a decision.** List its dependents first: outputs whose `applies` names it and decisions whose `depends_on` names it. Show the user how each would move, get the call, then add a superseding entry.

## phases/<id>.yaml

```yaml
id: phase-2-primary-spec      # matches the filename
updated: 2026-07-10
status: planned               # planned | in_progress | done | superseded
goal: estimate the primary specification
scope: [construct outcome panel, estimate primary spec]
out_of_scope: [robustness beyond the approved shortlist]
acceptance_checks: [totals reconciled to source, primary estimate reproduced clean]
plausibility_threats:
  - threat: denominators mix county populations across census vintages
    check: compare rates under fixed-vintage denominators
topology:
  nodes:
    - id: build-panel
      kind: spine
    - id: main-estimate
      kind: leaf
      depends_on: [build-panel]
      applies: [panel-unit]
      choices: {unit: county-year, sample: open, missing_rows: not observed, weights: population, window: 2010-2019}
outputs: []
```

`plausibility_threats` and `topology.nodes` are never empty; a single spine node is a valid topology. Each leaf that produces a number, table or figure lists the decisions it `applies` and its `choices`, each filled or `open`. Shown for approval, the leaves form one grid with choices down the side and outputs across. Approving the phase does not approve an `open` cell. Each independent piece of work is its own leaf.

A change to scope, topology or acceptance checks after approval is a new draft for approval. Progress goes to `index.yaml`, `runs/`, `handoffs/`, the registry or the ledger, never into the approved phase contract.

`status` takes only the four values above. A phase file holding `approved` anywhere is an error to fix.

## Building a dataset: phase 1

The data phase keeps a checklist in its phase file, worked in order:

1. Sources and provenance: each source, its grain, and anything done to it upstream.
2. Each join: keys, which side is unique, rows before and after, who did not match.
3. Dedup: the key that defines a duplicate, which record wins, how many rows went.
4. Missingness: the NA map per source at load, and the rule for each column, with its effect on the sample.
5. Recodes: every collapse, bucket, unit conversion and derived variable, with its rule.
6. Reconciliation: the built panel's key totals against the raw sources.

The ledger is written after every couple of actions, not at the end. A long cleaning session compacts at a random moment, and the reasons are the first thing lost. A single already-clean file needs no phase; say so in one line and load it.

## artifact_registry.yaml

```yaml
artifacts:
  production_score:
    path: Detection/results/score_2007_2010.parquet
    produced_by: Detection/scripts/18d_deploy_production_score.R
    last_verified: 2026-07-08
```

For outputs that are not registered regressions.

## Regression registry

The registry is opt-in. When a project uses it, R regressions are fit and recorded in one call through `scripts/save-regression-result.R`; the fields and rules are in [references/result-registry.md](references/result-registry.md). Registered results are not copied into the artifact registry or run records.

## Handoffs

```yaml
date: 2026-07-08
phase: phase-1b
status: complete
files_touched: [Detection/scripts/02_build_panel.R]
commands_run: [Rscript Detection/scripts/02_build_panel.R]
large_outputs: [logs/phase-1b.log]
open_choices: []
next_prompt: continue from docs/analysis/index.yaml and verify the production run
```

A delegated worker past half its context writes a handoff and stops rather than starting a new phase.

## Before a compaction

Write to disk: the decisions made since the last write with their reasons, the gotcha just hit, the next step as an instruction in `next_action`, and any open choice in `blockers`. Suggest `/compact` only at a phase boundary, never mid-step. The test: could a clean session continue from `index.yaml` and the files it names alone?

## Resuming

Read `index.yaml`, then the files in `read_for_current_task`, then do `next_action`. A legacy root `analysis-plan.md` or a `current.yaml` is converted by extracting the goal, active phase, next action, decisions and blockers into the records above, then moved to `scratch/`.
