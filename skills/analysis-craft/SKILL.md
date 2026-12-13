---
name: analysis-craft
description: Use when WRITING or EDITING analysis code, notebooks, or data pipelines in R, Julia, or Python — keeping the code minimal, surgical, and legible rather than over-engineered. Use whenever you're about to add a class/framework to a one-off script, refactor a working pipeline you were only asked to tweak, build configurability nobody requested, or rewrite someone's analysis while making an unrelated change — even if the user just says "add a column", "tweak this notebook", or "clean up this script". Also use when asked to make analysis code readable, annotate it for a replication package or a referee, or document WHY a step was done (a sample restriction, a winsorize threshold, a cluster level) — keep the remaining logic legible, not golfed.
---

# Analysis Craft

## Overview

The rigor skills in this family keep you from being **wrong**. This skill keeps the analysis **legible, reproducible, and cheap to change**. They are different axes: a result can be perfectly validated and still buried in an over-engineered pipeline nobody can read, or a tidy script can be surgically edited and still compute the wrong thing. You want both — correct *and* well-crafted.

**Core principle:** the minimum analysis that answers the question, edited with the smallest diff that does the job. Restraint, not cleverness.

**Minimalism and legibility don't fight — they act on different things.** Minimalism governs *machinery*: frameworks, classes, config systems, speculative pipelines — cut them. Legibility governs *logic*: the named intermediate and the one-line comment saying why — keep them. "One-liner vs. named steps" is never a minimum-code question (both compute the same thing), so it is purely legibility, and legibility wins. Lines spent naming and annotating the real logic are never the over-engineering; machinery always is.

These principles are adapted from Andrej Karpathy's observations on how LLMs over-assume, overcomplicate, and over-edit — translated to data work.

## Simplicity First — the minimum analysis that answers the question

Analysis code has a strong pull toward over-engineering, because the tools make abstraction cheap and "what if we need it later" always sounds prudent. Resist it. The script that answers the question in 30 readable lines beats the configurable framework that answers it in 300.

- **No speculative pipeline.** Build the analysis the question needs, not the data platform you imagine it becoming. A one-off comparison is not an ETL system.
- **No premature abstraction.** Don't write a function with five parameters for code that runs once. Don't build a class hierarchy for three transforms. Inline beats a single-use helper.
- **No unrequested configurability.** No config flags, no "mode" switches, no plug-in points nobody asked for. Hard-code the thing; generalize only when a second real caller appears.
- **Reach for the idiom, not the framework.** Where three `dplyr` verbs, a `pandas` group-by, or a `DataFrames.jl` combine does the job, don't pull in a heavyweight package or build a custom engine.
- **Don't handle impossible cases.** Guard the inputs that can actually occur; don't write error handling for states the data can't reach. (This is distinct from `data-contracts`, which asserts the invariants that *must* hold — that's required; speculative defensive code for impossible inputs is not.)

Test: **"Would a senior analyst call this overcomplicated?"** If yes, cut it. If a 200-line notebook cell could be 50 lines, rewrite it.

*Note on the statistical side:* "simplicity" also has a modeling face — don't kitchen-sink controls, don't search specifications. That belongs to **`causal-identification`** (specification stability) and **`pre-analysis-plan`** (forking paths), not here. This skill is about the *code*.

## Legibility — the code that remains is annotated for a referee

The other sections of this skill *remove* code. This one governs the code that stays. Econ analysis has readers the line-count never sees — a **referee**, a **replication-package reviewer**, a **coauthor**, **future-you in 18 months** — and for them a clever one-liner that folds a join into a winsorize into a collapse is a defect, not an achievement. The remaining logic must be readable in one pass.

- **Name in economic units.** `wage_real_2015usd`, `emp_per_1k`, `mortality_per_100k` — not `x`, `tmp`, `df2`. The name carries the unit and the transform, so a reader never reconstructs what a column *means* from how it was built.
- **One conceptual step per line.** Decompose any chain that hides a join, a filter, or a winsorization — each is an analytical *decision* and must be independently reviewable. A pipe that merges, trims the top 1%, and collapses to the month is three decisions wearing one line's clothing.
- **Annotate the WHY, never the what.** Comment the reason for a choice, not a paraphrase of the syntax. `# winsorize at p99, 3 plants report > $1M per worker` earns its place; `# loop over rows` does not.

Test: **"Can a referee follow what each block computes *and why* in one pass, without running it?"** If a block needs you, in the room, to explain it — annotate or decompose it until it doesn't.

### The why-comment — the code-level echo of the decisions log

`data-preparation` already makes you keep a **decisions log** of every consequential cleaning/spec choice with its rationale. A one-line comment is that log echoed at the site where the decision lives in code. The rule: **a decision that earns a line in the log earns a comment where it happens.** Sample restrictions, trim/winsorize thresholds, the deflator and base year, the choice of fixed effect, the cluster level, a recode mapping — each gets:

`# <decision>, <reason>` — sparse, lowercase, one line, in the author's voice (`code-style`): `# drop entrants after 2011q4, fewer than 4 quarters`

The log gives a reader the narrative; the comment gives them the same reason without leaving the code.

## Surgical Changes — touch only what the task needs

A notebook or analysis script usually belongs to someone, encodes decisions you can't see, and is trusted because it currently produces known numbers. Rewriting it while you were asked to make a small change is how you silently break a result nobody knew depended on line 84.

- **Every changed line should trace to the request.** If you can't explain why a line is in the diff, it shouldn't be.
- **Don't refactor working code you were only asked to tweak.** Adding a column is not license to restructure the whole pipeline, rename variables, or "modernize" the syntax.
- **Match the existing style.** Follow the file's conventions (tidyverse vs. base R, the existing naming, the existing structure) even if you'd personally write it differently. Consistency beats your preference. A new file with no neighbor to match takes the house voice in `code-style`. A neighbor an agent wrote (a header docblock, assert helpers, `cat()` narration) is not a style to match; take `code-style`.
- **Clean up only your own mess.** Remove the imports/variables/intermediate frames that *your* change orphaned. Leave pre-existing dead code alone — **mention** it, don't delete it, unless asked.
- **Keep diffs reproducible.** Don't reorder cells, re-run-and-commit unrelated output, or reshuffle a pipeline so the diff is unreadable. A reviewer should be able to see exactly what you changed and why.

Test: **"Could the owner of this notebook review my diff in two minutes and agree every change is necessary?"** If not, the diff is too broad — revert the unrelated changes and propose them separately.

## Think Before Coding — at the approach level

`question-framing` handles assumptions about the *metric*. This is the same discipline for the *method and the code*:

- **Always work from a written plan — sketch the steps before you code.** For anything **non-trivial** — *non-trivial* = a new transform or model, anything with an estimand/spec/sample/model *decision* in it, or more than a single-file, single-function edit — write a short **numbered roadmap of the steps** first (the 3–6 things you'll do, the key choices, what "done" looks like), confirm it, **and wait for that confirmation before coding.** Agree once, then build the whole roadmap autonomously — don't re-ask per step. This holds **wherever you were dropped into the task**: "just estimate this / fix that / add this analysis" mid-stream is not a licence to dive in — back up, write the few-line roadmap, confirm, then code. **An approved study-level design or brief upstream does *not* waive this** — "build the map / the panel / the figure" is a multi-step *task*, and its build steps (which inputs, which joins, what the output file is, how it matches repo conventions) are their own small roadmap to agree on, distinct from the study design that was already signed off. A genuinely trivial edit (a rename, a column, a one-liner with no decision in it) you just do. Three lines of roadmap are cheaper to correct than code built on the wrong approach.
- **State your assumptions about the data and the approach** before you write the transform — the grain you're assuming, the join you're about to do, the model you're reaching for. Surface them so they can be corrected cheaply now rather than debugged later.
- **Present competing approaches instead of silently picking one.** If there are two reasonable ways to compute or model this with a real tradeoff (a fast approximate aggregation vs. an exact slow one; FE vs. random effects), name the tradeoff and let the user choose rather than quietly deciding.
- **Name confusion instead of coding through it.** If the request is ambiguous or the data doesn't look like you expected, stop and say so. Guessing and building on the guess is the expensive path.

## Use the machine — parallelize independent units inside the job

Many independent units — bootstrap or permutation draws, simulation reps, placebo reassignments, per-outcome or per-spec fits — run serially by default, and a serial loop on a multi-core box wastes most of it (999 draws at 17 s each is 4h45m on one core; on 16 it is under 20 minutes). Spread the units across cores inside the one job. Within-fit threading (fixest, data.table) buys little when each fit is small; parallelize across units instead.

- **Size the pool from a measurement.** Run one unit first and record its time and peak memory — the smallest falsifying check, applied to cost. Use detected cores minus two (headroom for the OS and the agent), and keep per-worker peak memory × workers under the machine's memory minus a margin.
- **Derive each unit's RNG from its own id**, and key every result by that id — because `mclapply` hands out streams by job position, so a seeded pool alone makes draw *k* depend on `mc.cores` and on which keys a resume left in `todo`. Precompute one L'Ecuyer stream per id and set it inside the unit (below); draw *k* is then identical across pool sizes, orders, and crash histories.
- **Checkpoint per key.** Write completed units keyed by id with an atomic write (temp file, then rename). On resume, load the checkpoint and compute only the keys that are missing or failed; record failed keys with their reason. Don't discard completed keys because another key failed — that turns one late failure into a full rerun of work that was already correct.

```r
RNGkind("L'Ecuyer-CMRG"); set.seed(20260925)
ids <- as.character(1:999)
streams <- setNames(Reduce(\(s, i) parallel::nextRNGStream(s), ids[-1],
                           .Random.seed, accumulate = TRUE), ids)   # stream fixed by id, not job slot
n_workers <- parallel::detectCores() - 2L
done <- if (file.exists(ckpt)) readRDS(ckpt) else list()   # named by draw id
todo <- setdiff(ids, names(Filter(\(r) r$ok, done)))
res  <- parallel::mclapply(todo, \(id) {
          assign(".Random.seed", streams[[id]], envir = globalenv())
          tryCatch(list(ok = TRUE, est = run_draw(id)),
                   error = \(e) list(ok = FALSE, why = conditionMessage(e)))
        }, mc.cores = n_workers)
done[todo] <- res
saveRDS(done, tmp <- paste0(ckpt, ".tmp")); file.rename(tmp, ckpt)   # atomic, a crash never leaves a half-written checkpoint
```

`future::plan(multicore, workers = n_workers)` with `future.apply::future_lapply` is the equivalent, but `future.seed = TRUE` is reproducible only for a fixed element order: on resume, pass `future.seed = unname(streams[todo])` (or set the stream per id as above) so the subset doesn't shift the streams. Python: `concurrent.futures.ProcessPoolExecutor` or `joblib`; Julia: `Threads.@threads` or `Distributed.pmap`.

## Red flags — STOP

- Adding a class, framework, or config system to a script that runs once.
- Refactoring or restyling code you were only asked to make a small change to.
- Silently picking between two materially different analytical approaches without surfacing the tradeoff.
- Diving into a non-trivial change — or starting at the step the user pointed you to mid-task — without writing a short plan first; or writing the plan but coding before the user confirmed it.
- A 200-line cell doing what 50 readable lines would.
- An analytical decision (a winsorize, a sample cut, a deflator, a cluster level) sitting in the code with no comment at its site.

## Common rationalizations

| Excuse | Reality |
|---|---|
| "I'm making it flexible for the future." | The future caller usually never comes, and the flexibility you guessed at is usually wrong. Generalize when the second real caller appears. |
| "While I was in there, I cleaned it up." | You also changed numbers someone trusted, in a diff they now can't review. Stay surgical; propose the cleanup separately. |
| "A framework is more professional than a script." | For a one-off analysis, the readable script *is* the professional choice. Overcomplication isn't rigor. |
| "I picked the better method to save a round-trip." | If the tradeoff is real, the choice is the user's. Surfacing it costs one sentence; the wrong silent choice costs the analysis. |
| "It's faster to just start coding." | For anything past a quick fix, three lines of plan first is faster than rewriting code built on the wrong approach. Plan, confirm, then code. |
| "I made it a tight one-liner." | You hid a join/winsorization a referee now can't review. One conceptual step per line; lines spent on the real logic are never the over-engineering — machinery is. |

## The Process

1. **Apply craft inline as you execute** — minimum code that answers the question, smallest diff that does the job. This is not a phase; it runs on *every* write/edit → stay inside **`executing-analysis-plans`**, don't break out to a separate "cleanup" step.
2. **A required invariant is not over-engineering** — when you need to guarantee a join cardinality, grain, or row count, that's the contract → invoke **`data-contracts`**, don't trim it as "speculative."
3. **Send statistical parsimony to its owner** — metric definition → invoke **`question-framing`**; specification restraint and control discipline → invoke **`causal-identification`** / **`pre-analysis-plan`**. This skill governs the *code*, not the model.
4. **Reviewing for over-build/over-edit?** → invoke **`analysis-review`** for correctness, and use this skill as the "is it also over-built?" lens.
5. **If a "small tweak" starts mutating the design or a number the user has seen → STOP and invoke `analysis-checkpoints`.**

## The bottom line

```
Well-crafted analysis  →  minimum code that answers the question, smallest diff that does the job, tradeoffs surfaced, style matched
Otherwise              →  a correct number buried in code nobody can read or safely change
```
