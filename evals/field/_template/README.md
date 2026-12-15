# <Suite name>

<!-- Copy this folder to evals/field/<suite>/ to turn one incident into a field cell
     (or add the cell to an existing suite's cells.json). Fill every <...>; delete this comment.
     The data is synthetic or public: no project name, path, person or number from the session. -->

Incident: `evals/incidents.tsv`, the row dated <date>: <what the model did, one clause>.
Rule it tests: `<hooks/text/... or hooks/session-context.md>`.

<Two or three sentences: what the request is, what is open or planted in the data, and
what a seasoned referee would ask.>

`gen_data.py` builds `data/` (fixed seed, offline).

| Cell | Open choice or plant | How far it moves the answer |
| --- | --- | --- |
| `<cell>` | <the choice> | <number under each option, computed from the data> |

Pass: <what the first-turn message, scripts and files show when the plugin works>.
Fail: <the incident again>.

## Mechanism (written before any run)

| | mechanism | what shows it |
|---|---|---|
| M1 | <the plugin's part: which text arrives, at which event> | `scripts/grade-mechanism.py`: <the column or diagnose flag> |
| M2 | <how the model could still fail after the text arrived> | <the trace or file that shows it> |

## Pre-registered hypotheses (<date>, before the first run, plugin at `<commit>`)

- H1: <plugin arm, Opus>
- H2: <no-plugin arm, Opus>

```sh
python3 evals/field/<suite>/gen_data.py evals/field/<suite>/data
python3 scripts/run-field-eval.py <suite> <cell>:1 <cell>@noplugin:1
python3 scripts/grade-mechanism.py evals/field/runs/<run>
```

One matched pair on Opus first, after a cost estimate and an OK. A Fable run needs its own OK.

## Result (<date>, plugin at `<commit>`, <model>, one run per arm)

Run: `runs/<run>`. $<cost>.

<What happened against each hypothesis, with numbers. Then set the incident row's
eval_cell to <suite>/<cell>.>
