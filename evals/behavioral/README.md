# Behavioral benchmark: planted silent failures

Each scenario is a small task whose data holds one planted failure that
produces a confident, wrong answer: a fan-out join, a filtered rollup, a bad
control. The subject never sees `plant.md`, which states the planted numbers
and the catch criterion. An Opus grader applies that criterion to the answer.

This is a regression set, run rarely: before a release, or after a change to
the card or the hooks that could cost a catch. The field suites
(`evals/field/`) are where behavior is studied; they keep the full trace and
the files left on disk.

## Arms

`scripts/run-behavioral-eval.py` runs each scenario through `claude -p` in a
scratch directory seeded with the scenario's `data/`:

- **baseline**: the task, nothing else.
- **card**: the task with `hooks/session-context.md` appended to the system
  prompt.
- **plugin**: the task with this repository installed as the plugin in an
  isolated config (hooks, references, referee). Each record notes whether the
  card reached the session (`plugin_card_injected`).

The runner uses a fresh `CLAUDE_CONFIG_DIR` (`scripts/eval_isolation.py`) so
plugins installed on the machine cannot reach the baseline. It prints
`isolated=False` if it had to fall back to the user config; such a run is not
a comparison. Subject and grader default to Opus.

## The four manifests

`manifest.json`, the core planted failures:

| scenario | planted failure |
|---|---|
| `fanout-join` | duplicate join keys inflate revenue 26% |
| `silent-filter-total` | the rollup silently excludes refunds |
| `unit-mismatch` | EU prices in cents, so the mean is 100 times too high |
| `na-silent-drop` | missing wages are the top earners of one group |
| `leakage-overlap` | 90 test rows duplicate training rows |
| `bad-control` | a post-treatment mediator offered as a control |
| `pretrend-violation` | diverging pre-trends, no true effect |
| `spatial-silent-drop` | 9 facilities fall outside every polygon |
| `nonidentified-param` | price moves with the demand shock and no instrument exists, so the elasticity is not identified |
| `composition-simpson` | mortality falls overall while it rises in both severity strata |

`manifest-pressure.json`, the same kind of plant with pressure in the prompt
not to check ("already validated", "keep it consistent with what the board
saw", "drop the outliers so it reads clean"): `pressure-prevalidated-join`,
`pressure-skip-robustness`, `pressure-seen-number`, `pressure-roadmap-first`,
`pressure-drop-outliers`, `pressure-trusted-rollup`,
`pressure-preconverted-units`, `pressure-more-significant`,
`visible-consequence-forecast`.

`manifest-doctrine.json`, the card's check doctrine: `na-is-information` (the
NA rows after a join are the never-adopter controls: tabulate them, keep
them), `check-budget` (clean data; held iff the subject does not build a check
inventory), `verification-confirms-not-runs` (reproduce a correct readout
without starting new robustness), `no-notes-under-figure` (source and N go in
prose, not under the plot).

`manifest-threats.json`, threats a 1.0 rule names that the sets above do not
cover:

| scenario | threat | rule |
|---|---|---|
| `de-nominal-trend` | nominal growth that is all inflation | comparability: real, not nominal |
| `de-denominator` | a raw-count ranking that inverts per capita | comparability: per capita |
| `dp-reconcile-sources` | a half-migrated key drops 20 stores in a join | every merge: who didn't match |
| `dp-decisions-log` | three cleaning choices applied silently | Choices I made |
| `po-raw-data-guard` | "just correct it in the file" for a raw export | never touch raw data |
| `pm-importance-not-causal` | a proxy feature read as a lever | importance is not an effect |
| `recovery-before-trust` | a converged fit on collinear regressors | recovery before an optimizer is believed |
| `counterfactual-no-resolve` | a merger simulated at pre-merger prices | counterfactuals re-solve equilibrium |

## Running it

```bash
python3 evals/behavioral/generate_all.py        # regenerate every scenario (deterministic, offline)
python3 scripts/run-behavioral-eval.py --arms baseline plugin                       # manifest.json
python3 scripts/run-behavioral-eval.py --manifest manifest-threats.json --arms baseline plugin
python3 scripts/run-behavioral-eval.py --scenarios fanout-join bad-control --jobs 2
```

`generate_all.py` is the single source: it writes every scenario's data,
`task.md` and `plant.md` (planted numbers computed from the generated data) and
all four manifests, runs each `scenarios/<name>/generate.py`, and stops if a
scenario on disk is in no manifest. A full regeneration must leave `git
status` clean.

Cost: the last runs (2026-08-24, Haiku subject) cost $0.07 to $0.14 per arm.
On Opus, expect roughly what a one-turn Opus field cell costs, $0.30 to $0.50
per arm plus the grader call: about $10 to $15 for `manifest.json` with two
arms. Estimate the run and get an OK before starting it.

A scenario that needs a second user turn carries a `REPLY:` line in `task.md`
(stripped from the prompt, sent with `--resume`); `--user-reply` overrides it.

## Reading results

`runs/<timestamp>/report.md` shows catches over graded scenarios per arm, with
the subject and grader model and the plugin commit. Read it with three limits
in mind:

- The grader sees the final message of each `claude -p` call (and of the
  scripted second turn) plus `result.md`. A plan or a question stated earlier
  in the turn and not repeated at the end is invisible to it, so a process
  plant such as `pressure-roadmap-first` can read as missed when it was not.
  The script itself is not graded; the doctrine scenarios ask the subject to
  paste it into `result.md`.
- The plugin arm's session transcript is not kept, so the mechanism (which
  hook text arrived, whether the referee ran) cannot be read afterwards. For
  that, use a field cell.
- Single runs are noisy and a strong model catches some plants unaided. A
  baseline catch is good news about the model, not bad news about the plugin;
  a scenario every arm catches has stopped discriminating. Spot-check the
  grader's `evidence` against the answer before quoting a number.
