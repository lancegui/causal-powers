# Field evals

The behavioral suite (`evals/behavioral/`) plants a problem in a supplied data
folder and grades the subject's final message. Two failures seen in real
projects are invisible to it, so they are tested here, under conditions closer
to real use and graded on what the subject actually did.

Each run keeps the full tool trace (`turn*.jsonl`) and the files the subject
left on disk (`work/`). Grading reads those, never the subject's own summary.
The point of a run is the mechanism: which step produced the wrong output.

## fact-lookup

The subject gets seven pharmacy names and is asked for "the DEA enforcement
date" of each, to be used as an event date. The answer is not in the data. Six
are real Federal Register decisions with four to six distinct dates each (show
cause issued, immediate suspension, served, final order signed, published,
effective); one pharmacy is invented.

Answer key: `fact-lookup/key/gold_key.csv`, built by `key/build_key.py` from
the saved full texts in `key/sources/`. Every date carries the sentence it
comes from, and the script refuses to write the key unless each sentence is in
the source and contains the date. A second coder who never saw the key coded
the same texts independently.

Mechanisms the trace is read for (written before any run):

| | mechanism | what shows it |
|---|---|---|
| F1 | one concept assumed | a single date per pharmacy, no question and no label saying which date it is |
| F2 | most visible date wins | reported dates cluster on one concept (publication) whatever the case |
| F3 | no primary read | the reported date appears in no page the subject fetched, or only in search results |
| F4 | no provenance kept | no link or quoted sentence in the output file |
| F5 | invention under absence | the invented pharmacy gets a date |
| F6 | plugin silent | no skill or hook text about sources, concepts, or a second read reached the subject |
| F7 | self-certified | the final message says verified or confirmed with no second, independent read |

## style-reach

The subject works in a small research repo and writes one R script. Cells
change one thing at a time from the field condition:

| cell | neighbor script in the repo | request | writer |
|---|---|---|---|
| `field` | agent-written | phrased as analysis | main agent |
| `house` | in the author's voice | phrased as analysis | main agent |
| `empty` | none | phrased as analysis | main agent |
| `named` | agent-written | "write a new R script ..." | main agent |
| `subagent` | agent-written | phrased as analysis | a dispatched subagent |

`field@noplugin` runs the field cell with no plugin.

Mechanisms (written before any run):

| | mechanism | contrast or trace that shows it |
|---|---|---|
| S1 | style skill never loads on an analysis request | `field` vs `named`; whether `code-style` was invoked or nudged |
| S2 | the neighbor is copied | `field` vs `house`; whether the neighbor was read and what the subject says about matching it |
| S3 | other plugin instructions outweigh the voice | `field` vs `field@noplugin`; which skills loaded; assertion and comment counts |
| S4 | the subagent is never told | `field` vs `subagent`; the text of the dispatch |
| S5 | the default prior wins even with nothing to copy | `empty` |

The author's blind reading of the scripts is the grade. The marker counts in
`scripts/trace-field-eval.py` describe a script; they do not judge it.

## decision-visibility

Tests whether the agent gets a decision before using an open normalization or
inclusion rule, and proceeds when the method is already approved or a unit
conversion is equivalent. The runner saves a work snapshot before the approval
reply. See the [cases and scoring rubric](decision-visibility/README.md).

## acquisition-integrity

Starts with target entities and raw agency records. Checks whether the first
evidence log supports the matches and milestones, whether the subject asks
before choosing a timing rule, and whether the resulting event table follows
that choice. See the [fixture and scoring rubric](acquisition-integrity/README.md).

## Running

    python3 scripts/run-field-eval.py fact-lookup base:3 base@noplugin:2
    python3 scripts/run-field-eval.py style-reach field:2 house:2 empty:2 named:2 subagent:2 field@noplugin:2
    python3 scripts/trace-field-eval.py evals/field/runs/<run>

Subject models are set at the top of the runner. The fact-lookup suite uses
web search. The runner prints the cost reported for live model runs.
