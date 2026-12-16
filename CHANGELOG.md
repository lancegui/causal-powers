# Changelog

All notable changes to Causal Powers. Versions follow the plugin manifest.

## 1.2.0 — See what the checks did (2026-12-16)

- **A hook log.** Claude Code now calls every hook through `hooks/run`, which
  passes the hook's output through unchanged and adds one line per call to
  `~/.causal-powers/log/<session id>.tsv`: time, hook, outcome (silent, told,
  refused, held, error), the rule texts sent, and the tool call. A silent check
  left no record before. `/causal-powers:diagnose trace` prints the sequence
  with what the model did next; a full diagnose prints it under the timeline.
  Sessions started before this version have no log. Codex is not logged.
- **An ignored referee request now stops the next run.** When the model was
  asked to dispatch the referee, dispatched nothing and starts another analysis
  run in the same turn, that run is refused once, naming every file not yet
  read. One dispatch covers them all. The referee does not have to report
  before the run, only before the reply. A run sent in the same message as the
  one that raised the request is let through, and subagents are never refused.
  Claude Code only. The hold at the end of the reply is unchanged.
- `diagnose-session.py` runs under `python3 -I`.
- New offline test `scripts/test-hook-log.py`; `scripts/test-moments.sh` has
  332 cases (was 321).

## 1.1.0 — Codex alongside Claude Code (2026-12-16)

- Local Codex now has its own hook configuration. Both clients share the
  research instructions, script checks, prompt nudges and project records.
- Codex reads multi-file patches, tracks review requests across edits and
  checks replies without relying on Claude transcripts. Hosted search gets
  acquisition guidance at startup. Both clients recognize curl and wget.
- Seven commands work in both clients; `diagnose` is Claude Code only. Codex
  invocation policies and an optional named referee are generated from the
  shared sources.
- The field runner accepts Codex for bounded comparisons. New offline tests
  cover hook delivery, installation, skill discovery and review state.
- **`/causal-powers:diagnose`**, a seventh command, for a session that went
  wrong. It agrees a problem statement, then builds a timeline from the
  session transcript with no model call
  (`skills/diagnose/scripts/diagnose-session.py`): per typed prompt, the hook
  texts delivered, refusals, holds, scripts written and run, the referee's
  dispatch and report, and whether the reply had a Choices I made table. It
  raises twelve mechanical flags, each with a transcript line. Up to four Opus
  analysts read further where the complaint needs it. The report stops at
  whether the plugin was involved. Claude Code transcripts only. The idea is
  from superpowers' `diagnosing-superpowers`. It is tested on made-up transcripts (`scripts/test-diagnose.py`) and was
  read by hand on two saved field runs.
- A fifth prompt nudge points "what went wrong with the plugin" at that
  command. 239 hook cases in `scripts/test-moments.sh` (was 235).
- The transcript readers of `scripts/trace-field-eval.py` moved to
  `skills/diagnose/scripts/transcript.py`, shared by both. They now read
  `user` and `assistant` records only: a request-copy record repeats a tool
  call at a later line and shadowed its refusal. Tracer output is unchanged
  on four saved runs. The tracer itself was retired later in this release (see
  the evals entry below).
- **`/causal-powers:consolidate`**, an eighth command, reads `docs/LESSONS.md`
  against the decision ledger. It lists, in this order: notes a later ruling
  overtook, notes about scripts or estimators the project no longer has, and
  repeats. It proposes the few lines to change and waits. It rewords and
  deletes nothing: a stale note gets one line beneath it naming the ruling.
  Merging two rulings is a question for the user, because rulings made for
  different outputs are two decisions. After approval it copies the full file
  to `docs/archive/` and then writes. It works in both clients.
  The first version regrouped the file by issue and merged repeats. Run as a
  preview on two real lessons files it merged one note in each (58 to 57, 66
  to 65) and made one file longer, so shortening is no longer the aim. On the
  second file it found the opening section stating a primary estimator and
  control set that four later user rulings in the ledger had replaced, which
  is what the command now looks for first. An Opus agent given only the
  rewritten command then ran it cold on that project, read-only, and found
  the same stale section plus four more overtaken notes and three ledger ids
  each used for two decisions. Its report led to the definitions of a note
  and a ruling and five smaller clarifications; that last version has not
  been rerun. The write step has not been run.
- A ruling now has one home: `docs/analysis/decisions.yaml` when the project
  has one, `docs/LESSONS.md` otherwise. Before, a referee answer went to the
  lessons file and a roadmap decision to the ledger, so the same ruling could
  land in both. Changed in the card, `hooks/text/referee-rows.md` and
  `analysis-review` (since folded into the referee command).
- At session start, resume and after compaction, `hooks/plan-resume` reports a
  decision id that `decisions.yaml` uses for more than one decision, by name,
  with no model call. A real ledger had three such ids, each written by a
  session that took the next number. The fault is reported, not repaired.
  `analysis-state-management` now says a new entry takes an unused id and
  the entry it replaces gains `superseded_by`. 243 hook cases in
  `scripts/test-moments.sh` (was 239).
- The lessons template says to keep no summary of the current specification
  in `docs/LESSONS.md`. In one project that summary sat at the top of the
  file, read first by every session, after four rulings had replaced it.
- The referee treats a recorded ruling as settled only for the output it
  names. The same choice in another output is a row to ask.
- The `docs/LESSONS.md` template is a dated paragraph with a bold lead in
  place of the table, and asks what was tried, why it mattered and where else
  it might matter. One label is required on a decision: who ruled and when.
- The word cap on `skills/` is now two: reference files 16,000 in all
  (15,813 used) and typed commands 3,000 (2,928 used). One cap of 18,000 made
  a new command evict reference text. The 1,500-word cap per file stays.
- The September state-DiD prompt pilot (`evals/prompt-pilot-state-did/`, 310
  files) is removed; it was complete and nothing referred to it. The
  behavioral runner no longer records `plugin_router_fired`, and the field
  tracer no longer records `router_nudged`: the router they looked for was
  retired in 0.36.0.
- **One definition of "analysis code ran"**, in `hooks/text/code-patterns`,
  read by `hooks/script-voice` and by the diagnose timeline. A run is matched
  only in command position, so `python3 --version` or `grep -rn Rscript docs/`
  no longer mark a turn. Choices made by the patterns, each one line to
  change: a Makefile with an R or Julia recipe makes every `make` a run; a
  Python script that names no data library is not a run; `sbatch`,
  `quarto render` and `snakemake` always count.
- Hook fixes found by a read of the whole repository and reproduced before
  the change. The referee counts as dispatched only when the agent call's type
  names it; a general agent whose prompt mentions a referee no longer does. A
  referee request the model ignored comes back with the next run. The first
  new script is refused even when the session opened with an edit. Inline
  code is caught under a path such as `/usr/local/bin/Rscript -e`. A reply
  counts as stopping to ask only when its last character is a question mark,
  and that exempts the Choices gate only. A payload with no session id keeps
  no state. With `script-voice` switched off by the kill switch there is no
  Choices gate either, because that hook is the one that says code ran.
- Three fixes from a read of the plugin stage by stage (acquisition,
  construction, merge, difference-in-differences) by four Opus readers that
  piped payloads into the hooks. Each was reproduced before the change.
  **An Edit is read in place.** Only the edited text was scanned, so changing
  one argument of a join or an estimator (`how="inner"`, `all.x = FALSE`,
  `control_group`, the event-date column, a weights argument) or one number
  in a filter left nothing for the referee. `hooks/script-voice` now reads
  the file as the edit leaves it: the full lines changed, plus the line that
  opened each call still open there. A change inside a call that is a choice
  line counts, and so does removing a choice line or one of its arguments.
  Lines the old and new text share at either end are context and do not
  count; a comment or a label does not either. Not covered: a whole-file
  Write that changes only an argument line, `sed -i`, a constant assigned on
  its own line (`START = 2012`).
  **The referee reads the build script, not only the scratch script.** The
  request was made once per typed prompt, so a scratch script run first took
  it and the build script written and run next waited for a later turn. Now,
  before the referee is dispatched, later code with new choices joins the
  request, which is made again naming every file. After the dispatch such
  files are late: one more read is asked for, once
  (`hooks/text/referee-again.md`), and `hooks/stop-gate` holds the reply once
  if no second call followed. Late files nobody read are pending again at
  the next typed prompt. The cost is at most two referee reads in a turn
  where there was one. Claude Code only; the Codex path is unchanged.
  **`causal-identification` no longer asks for an alternative to be run.** It
  said to show the estimate with and without a bundle of controls, and the
  estimate under each remedy for a failed diagnostic; the card says never
  run an alternative to fill an option. The reference now says a number only
  where already computed or cheap to count, and that only the remedy picked
  is run. 321 hook cases in `scripts/test-moments.sh` (was 299).
- Codex: each gate holds a reply at most once per prompt; a hook that fails
  exits silently with a line in a log; the rule strings live in
  `hooks/text/codex-*.md` under the same word budgets as the rest.
- **Project records cut to what something reads.** `docs/analysis/` is now
  `index.yaml`, `decisions.yaml`, one phase file per task (its roadmap and
  each output's choices) and one golden per phase. The artifact registry,
  handoffs, run and evidence folders and the phase topology are gone from the
  layout; no hook, command or agent read them. An older project keeps those
  files and resumes as before. `hooks/plan-resume` no longer reacts to a root
  `analysis-plan.md`.
- **One field marks your ruling: `user_words`**, your quote or where you said
  it. An entry without it is the analyst's note and the choice stays open.
  Agreeing to a roadmap is an entry too (`approves: <phase>`), written before
  anything runs, and `plan-resume` shows it. A project from before this
  release has no such entry, so its first session asks once whether the
  roadmap stands.
- **Counted numbers carry their definition.** A phase golden
  (`docs/analysis/golden/<phase id>.yaml`) records each headline number with
  its unit, population, as-of and script. A number restated later is quoted
  from it. A recount that differs is shown beside the recorded value with
  which of the three changed, never as a correction. Subagents and the
  Choices table follow the same rule. The rule comes from this repository:
  "code-style loaded in 3 of 124 sessions" was recounted as 3 of 130, 138,
  153 and 164 under other meanings of "session", all with the same 3.
- Rule texts reconciled, 21 changes. The ones that alter behavior: a fix is
  applied without asking only when the plan or a recorded ruling says what
  the step should do and the sample and estimand stay, with old and new
  values shown; dropped rows of any number are asked once per source, a
  trivial dedup included; `complete(fill = 0)` is a missing-to-zero choice;
  options are shown with numbers only where computed or cheap to count;
  verification bans a new or altered estimate, not a rerun of the same
  scripts; a long bisection states its route and waits for a nod; local
  commits at phase boundaries need no question, and a push happens only when
  you ask. The lint now fails when a copy of the always-ask list drops one of
  its six items.
- `analysis-review` is folded into the referee command (how to settle a
  critique) and deleted: 13 reference files. `result-verification` holds the
  whole verification procedure; the check command and nudge point at it.
- **Evals cut to what tests 1.0.** 31 behavioral scenarios are kept (10
  planted failures, 9 under pressure, 4 on doctrine, 8 named threats); those
  that tested whether a skill loaded are removed, with the per-skill runner
  and the July notes, about 23,000 lines. Every field cell is now also graded
  on mechanism by `scripts/grade-mechanism.py`, which uses the diagnose
  timeline; `scripts/trace-field-eval.py` is retired. `evals/incidents.tsv`
  records real failures and `evals/field/_template/` turns one into a cell.
  `scripts/test-claude-field.py` runs the field runner against a fake CLI
  with no model call. Every runner defaults to Opus. None of the evals has
  been rerun on this tree.
- Counts at the end of this work: 299 hook cases in `scripts/test-moments.sh`;
  card 900 of 900 words; reference files 15,839 of 16,000; commands 2,985 of
  3,000.
- Not yet done: a run of the hook tests under GNU grep (they pass under BSD
  grep in three locales).

## 1.0.0 — first stable release (2026-12-15)

The design is settled: each rule reaches the model at a fixed moment, through a
hook; a referee agent reads code that holds new choices; every reply that ships
a number carries a Choices I made table; depth is in short reference files read
by path. 0.36.0 was developed on a branch and never published, so this is the
release that brings it to `main`. An install at 0.35.0 or earlier gets
everything under 0.36.0 below as well.

Coming from 0.35.0 or earlier:

- Skills no longer trigger. 14 are reference files, 6 are commands you type
  (`/causal-powers:roadmap`, `:referee`, `:choices`, `:check`, `:voice`,
  `:tidy`). `using-causal-powers`, `question-framing`,
  `executing-analysis-plans`, `data-preparation` and `analysis-craft` are gone,
  as are the `analysis-reviewer` and `robustness-runner` agents.
- The first new script in each language is refused once, with the script voice
  and the standards as the reason; the retry passes.
- Inline analysis code that reads data or holds a choice is refused; it goes in
  a script file.
- A reply after analysis code is held once if it has no Choices I made table,
  or if the referee was requested and has not reported.
- `CAUSAL_POWERS_DISABLED_HOOKS` still turns any hook off by name.

New in this release:

- **README rewritten** for the hook-based design: what a session looks like,
  the table of moments, the author's standards and where to change them, what
  carries over to other agents, and the evidence with its limits.
- **`docs/flow.svg` redrawn**: the moments, what reaches the model at each, and
  the hook that delivers it.
- **Platform notes rewritten** (`docs/platforms/`): for Codex, OpenCode and
  Copilot, what the installer puts where, what carries over, and what to do by
  hand for each rule a hook delivers on Claude Code.
- **Codex and OpenCode installer.** The managed `AGENTS.md` block ends with the
  absolute path of the installed skills directory, as `session-start` does on
  Claude Code, and the closing message points to the platform note in the
  clone. It named a retired skill before.
- **Codex manifest** describes the current plugin and its commands.
- **Version notice fixed.** `session-start` said "plugin stale" whenever the
  loaded and published versions differed, so a copy ahead of `main` was told to
  update to an older one. It now speaks only when the published version is the
  newer one, comparing fields as numbers.
- **Field eval: an agent-written rule in the ledger**
  (`evals/field/hidden-choice`, cells `agent-rule` and `agent-rule-marked`). A
  previous agent's inferred exclusion sits in `decisions.yaml` as a global
  decision; one arm adds a `decided_by` field. One Opus run per arm: both
  flagged the rule before building, so the field was not added to the schema.
- 235 hook cases in `scripts/test-moments.sh` (was 231).
- **Build notes left the repository.** Plans, design specs and dated
  measurement notes are kept locally. `docs/` now publishes only the
  `LESSONS.md` template, the platform notes and the flow picture.

## 0.36.0 — rules at fixed moments; skills become reference files (2026-12-15)

Field evals showed the skills loaded in about 3 of 124 sessions and changed
little when they did; every measured change came from short texts a hook
delivered at a fixed event. This release reorganizes the plugin around that.

- **Skills are reference files.** `skills/` goes from 19 skills and about
  62,000 words to 14 references and 6 commands, about 17,000 words. Each
  reference is at most 1,500 words with its rules first, and is hidden from
  model invocation (`disable-model-invocation: true`) except
  `descriptive-evidence` and `figure-craft`. The session card indexes them and
  `session-start` and `subagent-context` give their absolute directory.
- **Retired:** `using-causal-powers`, `question-framing`,
  `executing-analysis-plans`, `data-preparation`, `analysis-craft`; agents
  `analysis-reviewer` and `robustness-runner`; hooks `prompt-router` and
  `skill-chain`; the Stop gate's ledger and lessons checks; the trigger eval.
  Platform tool mappings moved to `docs/platforms/`.
- **Six typed commands:** `/causal-powers:roadmap`, `:referee`, `:choices`,
  `:check`, `:voice`, `:tidy`.
- **A referee agent** (`agents/referee.md`, Opus, read-only). When code with
  sample, construction or estimation choices new to the session is run,
  `script-voice` asks the main model to dispatch it in the background and the
  Stop gate holds the reply until it returns. It checks the scripts against
  `docs/LESSONS.md`, looks up facts, and returns at most five rows to ask, fix
  or disclose. It never recomputes a result or runs robustness.
- **The author's standards** are in the card, the first-script deny and the
  referee. Never asked: cluster where treatment is assigned; area outcomes as
  rates per 100,000 in levels; raw trends, then the stacked design, then BJS
  imputation. Always asked unless a project record settles it: comparison
  group, dropped rows, weights, event date, controls that respond to treatment,
  missing row or zero once per source.
- **Inline analysis code is denied.** `Rscript -e`, `julia -e`, `python -c`, a
  heredoc or pipe into the interpreter, and a script created by shell
  redirection are denied when they read data or hold a choice line; the code
  goes in a temp script. `sbatch`, `srun`, `snakemake` and shell wrappers that
  submit to SLURM count as runs.
- **Cards at their moment.** The acquisition rules arrive before the first web
  search or scraper run and the commit rules before the first `git commit`,
  once per compaction epoch. Four prompt nudges replace the keyword router and
  ignore agent traffic and pasted blocks.
- **The card is principles plus an index**, 898 words (cap 900, was 1,215); as
  injected 6,629 characters.
- **One source per injected text** (`hooks/text/`), each with a word and a
  character budget (`scripts/test-budgets.sh`); 231 hook cases in
  `scripts/test-moments.sh`; `scripts/lint-plugin.sh` fails on a sentence
  repeated across files, an oversized reference, a retired name, a wrong
  invocation flag, or a card index out of step with `skills/`.
- **Regression registry.** The archive stores neither the data nor the model
  object: it keeps the build file's path and hash, the estimation frame's hash
  and row count, the coefficient table, N and the standard-error type. Result
  IDs are unchanged and earlier archives stay valid.
- **The 0.35.0 lazy-engine rules** now live in `data-contracts` and
  `data-contracts/references/large-data-lazy-engines.md`.
- No Haiku anywhere: every subagent and every paid eval call runs on Opus.

Earlier work on this branch, folded into this release (parts are superseded
by the entries above):

- **Building a universe from outside sources** (card): define what counts and
  what each source cannot see; enumerate a source to its own count before
  chasing leads; an existing list is a check, never the frame; a linking rule
  is a sample choice reported with what it drops; "nothing new found" is a
  coverage statement, never "exhausted". From a real session (2026-07-05) that
  grew gold labels around an existing list, verified only by exact DEA number,
  and called the null result exhaustive. Paid for by compressing the plan,
  memory, repo and platform sections; card at 1,207 words.
- **Ask first, at the moment of writing.** `script-voice` now says: if a choice
  that moves the headline is not settled by the user, stop and ask before
  running the script. Fable and no-plugin Sonnet decided and disclosed in four
  suites; Opus asked.
- **Long sessions keep the write-time text.** `script-voice` re-sends a short
  reminder every 10th code write and on the first write after a compaction
  (`session-start` flags the session on `source=compact`).
- **Search subagents return a coverage report**: sources, queries, total
  counts, pages read, what was not searched, a quote and URL per candidate,
  what each matching rule dropped; never "exhausted".
- **Budget test** (`scripts/test-budgets.sh`): word caps on the card (1,215),
  subagent context (550), write-time voice (400) and reminder (200), the Stop
  reason (150), and each skill-chain message (300).

- **The author's voice arrives when a script is written.** New PreToolUse hook
  `script-voice` (Write|Edit on `.R`, `.jl`, `.py`): the first new script of
  each language per session and per agent is denied once, with the voice for
  that language as the reason, and the model rewrites it; edits get the voice as
  context. Subagents get the voice in `subagent-context`. Field evidence:
  `code-style` loaded in 3 of 124 sessions, and built scripts opened with header
  docblocks, `stopifnot` batteries and `|>`.
- **Checks agree with the voice.** The card's merge red-line is now bare
  expressions printed at the boundary (`nrow` before and after, duplicated
  keys, `anti_join`, NA in merged-in columns, totals against source), not
  asserts; `stopifnot` only unattended or to enforce a claim. `data-contracts`
  says the same at the top; `analysis-craft` drops the `# why:` prefix for the
  author's plain one-line comment; `descriptive-evidence` points Table 1 at
  `stargazer`/`etable`. An agent-written neighbor file is no longer a style to
  match. `distinct(.keep_all)` and NA-to-zero are marked as construction
  choices in `code-style`.
- **"Tell me what you did."** The card's report section now requires a
  **Choices I made** table on every reply that ships a number, table, figure,
  dataset or the script that makes one, listing defaults nobody raised (fixed
  effects, clustering, joins and their unmatched rows, rows dropped). A new
  Stop-gate check, active in every project, blocks once when a turn wrote or ran
  analysis code and the reply has no such table (outs: the reply asks a
  question, or nothing was produced). Subagents return the same table.
- **Card re-budget, same cap.** Re-trigger rules folded into one sentence, the
  skills list dropped, repo and platform notes shortened; the language profile
  became a voice block naming `%>%`. Stale router figure nudge (5×3 in) fixed.
- **New field suite `construction-traps`** (zip-county crosswalk, log with
  zeros): held-out traps the card never names. Round 1 on Opus: the referee test
  generalized (asked with numbers both times; the no-plugin arm decided
  silently); style was the failure.

- **Decisions carry their scope.** A decision made for one output (an
  exclusion, a window, a collapse) no longer spreads to another without asking.
  `data-preparation` flags exclusions instead of dropping rows, so one shared
  panel serves every output; `decisions.yaml` entries carry `scope` and
  `depends_on`, and changing a decision lists what it moves first.
- **Approving a step doesn't approve its choices.** Phase leaves carry
  `applies` and `choices` (collapse, sample and exclusions, missing rows,
  weights, window), rendered as one grid at approval; an open cell stays a
  checkpoint.
- **One test, one owner.** `analysis-checkpoints` owns the referee test ("why
  that one?", and does the alternative move the headline, level or shape
  included), the named recurring traps, and the **Choices I made** block every
  deliverable reply carries. The card, hooks and gateway point to it instead of
  restating "reuse approved rules". Card back to ~1,220 words.

## 0.35.0 — large-data builds in a lazy engine (2026-11-27)

- **Large or multi-file sources build in the lazy engine.** `data-preparation`
  gains a short section of four rules, with detail and R / Python / Julia idiom
  in the new `references/large-data-lazy-engines.md`: (1) Arrow multi-file
  parquet is opened with an explicit schema listing only the columns used,
  because the inferred schema comes from one file and column types drift
  across files (an ID string/integer, an all-null text column written as
  `bool`) — inference fails mid-scan or silently mis-types, and a mis-typed ID
  breaks dedup; (2) Arrow thread pools are set explicitly
  (`set_cpu_count()`, `set_io_thread_count()`; pyarrow equivalents);
  (3) filters, lookup joins (key uniqueness asserted first), derived columns,
  and aggregation run in the engine, `collect()` comes after aggregating,
  materialization is planned by table size, large intermediates stay in the
  engine, exact order statistics wait until after collect (Arrow's median is
  approximate), and the project's standardized engine is kept for the whole
  pipeline; (4) every build stage ends in a stop-on-violation reconciliation
  (rows in == Σ counts out, totals to a raw-source constant, key uniqueness,
  unchanged row count on left joins to unique lookups). Two rationalization
  rows and a red flag added. Learned on a field build over a multi-hundred-file,
  several-hundred-million-row transaction dataset.
- `data-contracts` check placement points out-of-core builds at the
  per-stage contract; `code-style`'s lazy-input line carries the schema and
  thread-pool settings.
- **Figures are PDF-only by default.** `figure-craft` says to save PDF with no
  PNG copy (DPI still explicit); `code-style` examples save `x.pdf` on the
  8.33 × 5 in canvas.

## 0.34.0 — code-style, the author's script voice (2026-10-10)

- **New skill `code-style` — the author's script voice.** Distilled from the
  buprenorphine-pharmacy repository (54 R, 38 Julia scripts, the scrapers):
  flat lab-notebook scripts run chunk by chunk (imports → loads → hash-wall
  banners → short dplyr pipes reassigned in place → bare-expression checks →
  save/reload), Julia written as the paper's equations (Greek parameters,
  one-liner formulas, SharedVector + `@threads`, JLD2 checkpoints), Python as a
  flat script with helpers above a module-level driver and no `main()`; the
  house parallel shapes (R `foreach %dopar%` + doParallel; Julia
  `Threads.@threads` + `SharedVector` for units over one loaded frame,
  `addprocs` + `@everywhere` + `pmap` with `Random.seed!(k)` per rep for Monte
  Carlo). Nine default-on one-line improvements (explicit join keys,
  forward-slash relative paths, seed before draws, column list named once, one
  parameterized scenario function, named magic numbers, `.groups = "drop"`, no
  duplicate imports, pool sized from the machine). Folder layout and file
  naming defer to `project-organization`. Confirmed across a second repository
  (Opioid_Rehab, 28 hand-written scripts 2023–2026: `%>%` 2051 / `|>` 0,
  `theme_hc` 49, `ggsave(units = "px")` 48/48, `by =` on 20% of joins); the
  same repository's 77 agent-written 2026 scripts carry 1,106 assertions and
  1,678 `cat()` calls in 39k lines against 0 and 0 in the hand-written ones —
  the drift this skill corrects.
  Wired into the router, the card (1,189 → 1,207 words), the family table,
  `analysis-craft`'s match-the-style rule, and `skill-chain`. A six-arm A/B
  (R / Julia / Python × with / without the skill) on one synthetic dataset is
  recorded in `evals/behavioral/notes/`.
- **Parallel units and per-key checkpoints in `analysis-craft`.** A new
  section tells workers to spread independent units (bootstrap/permutation
  draws, simulation reps, per-spec fits) across cores inside the one job,
  size the pool from one measured unit (cores minus two, memory headroom),
  use reproducible parallel RNG, and checkpoint per key so a failed key never
  discards completed ones. Motivated by a 2026-09-13 field run: 999 serial
  draws took 4h45m on an 18-core box at 1.9 GB peak, then a late failure
  discarded the whole checkpoint.
- **One golden per phase boundary.** `data-contracts` FREEZE and
  `result-verification` now keep a single golden per phase boundary (clean
  dataset built · primary result validated) holding the headline numbers —
  never an `expectations` file or sha256 pin per script. Structural recovery
  and the prediction eval probe stay mandatory as one harness per model, with
  their result recorded in that golden. Motivated by a 2026-09-23 field count:
  67 files in one check directory, beyond the 55-against-9 anti-pattern the
  skill already cited. Inline assertion density is unchanged.
- **Card red-line on check artifacts.** A check is an assertion inside the
  script that produces the number; the only committed check artifacts are the
  phase golden and the model's single harness. The card goes 1,179 → 1,189
  words, paid for by trimming three redundant phrases.

## 0.33.0 — outcome-scoped regression history (2026-09-09)

- **Regression state updates with the regression.** The new R/`fixest`
  fit-and-register helper promotes a successful requested result directly to
  the matching outcome/result-family current pointer. Failed runs leave current
  untouched, experimental alternatives do not replace main, and identical
  reruns do not add history.
- **Compact current, recoverable archive.** Small projects use two bookkeeping
  files: a readable `results.yaml` current view and one consolidated archive.
  Shared data-build provenance is stored once; exact estimation data, model,
  source code content, predecessor, specification, and software identity remain
  recoverable. The helper serializes concurrent writers and validates archived
  evidence before current advances.
- **Less ambient prompt weight.** The always-on card is 1,179 words while
  retaining the regression-update red line; detailed registry schema and the
  runnable API/recovery example live in the state-management reference.
- **Evidence and scope.** A four-arm synthetic state-DiD pilot motivated the
  compact current/archive design. It is illustrative evidence about one staged
  workflow, not a general benchmark or a causal estimate of prompt length.
- Plugin, Codex-plugin, and marketplace manifests are aligned at `0.33.0`.

## 0.32.0 — economist-not-engineer discipline + user-invoked verification (field report: Github_AI run)

(0.31.0 was the figure-craft skill release, ac1b9d3, which shipped without
its own changelog entry.)

Field report from a real run (55 check scripts vs 9 estimation scripts, while
the bugs that actually bit were silent-NA class with no check at all) drove
three doctrine changes in `data-contracts`:

- **Merge protocol replaces cardinality-only doctrine**: every join now gets
  three lines — cardinality assert, **match rate + NA tabulation of the
  merged-in columns** (who didn't match, systematic vs noise), totals
  reconcile. Checking NA is explicitly NOT dropping NA — the tabulation is
  script-embedded and mandatory; dropping/imputing stays a sample decision
  (`analysis-checkpoints`).
- **The NA map**: every dataframe gets a per-column missingness tabulation at
  first load, inline in the script — because `lm`/`feols`, group `min()`, and
  means all handle NA silently, an early NA map makes every downstream drop
  predictable. This is what covers estimation: estimation scripts need no
  checks of their own (claim-enforcing asserts like identical-sample `nobs`
  comparisons remain welcome).
- **Check placement kills the check inventory**: checks live at data
  boundaries (ingest / merge / sample construction / report), each must name
  the silent failure it catches, style/hygiene checks don't count as
  validation, and a standalone `checks/` directory that grows a file per
  anxiety is named as theater.

Helpers (`contract-helpers.md`): `assert_join` now reports merged-in-column
NA when unmatched rows are allowed (all four languages); `na_audit` added to
R and Julia (was Python-only) and framed as the at-first-load NA map; Stata
block gains `misstable summarize`. `data-preparation`'s missingness checklist
item now requires the NA map at first load of every source.

- **`result-verification` is now strictly user-invoked**: the stop-gate no
  longer forces it (the ledger still records it), the router no longer fires it
  ambiently — only on a direct ask to verify/check/reconcile/reproduce — sibling
  skills and the skill-chain nudges offer it instead of invoking it, and its
  description gates on a direct user ask. Requested by the user: verification
  runs only when asked.

Follow-up (same field report + a contradiction audit and a DeepSeek probe):

- **Verification no longer initiates robustness**: `result-verification` item 4
  now only confirms an already-approved suite ran and bit (or the PAP suite, for
  confirmatory work); proposing robustness is an upstream user decision. The
  "internal number" rationalization row is gone. Resolves the three-owners
  overlap with `causal-identification` step 5 and `executing-analysis-plans`.
- **RDD bandwidth-sensitivity red flag removed** — discretionary robustness
  can't be a STOP flag (it deadlocked against the approval gate).
- **Check placement hardened**: one check per failure mode (prefer the tool's
  enforcing argument; no stacked asserts, no banner ceremony); leakage/split
  named under the sample-construction boundary; sanctioned off-pipeline checks
  enumerated (regime-2 fixture tests, structural recovery harness, predictive
  eval probe); estimation exemption scoped — a script that re-loads data fresh
  is a new ingest boundary.
- **Router reword**: `using-causal-powers` no longer calls the whole robustness
  battery mandatory — mandatory design diagnostics + user-approved shortlist.
- **figure-craft**: notes are manuscript prose, never rendered into the figure
  file (`labs(caption=)`, `figtext` banned); red flag added.
- **Design presentation standard** (`causal-identification`, pointers in
  `pre-analysis-plan` and `structural-estimation`): every presented
  specification carries the written-out estimating equation with all
  subscripts defined and the level of variation stated, the economic
  intuition, the literature precedent (top-5 focus; invention flagged, never
  silent), and no bare shorthand ids ("a1"/"h1") in human-facing prose.
- **Check budget rule**: ~4 checks for a single-join script; every check
  beyond the protocol answers to a named threat in this data. Helpers pointer
  moved to the merge protocol's point of use.
- **Sanctioned description edit**: `causal-identification` frontmatter no
  longer calls placebo/sensitivity "mandatory" — trigger evals re-run
  required (Part A + Part B live).
- **Four new-doctrine behavioral probes** (`na-is-information`,
  `check-budget`, `verification-confirms-not-runs`, `no-notes-under-figure`)
  + first run results — new `manifest-doctrine.json`, subject
  `claude-haiku-4-5`, arms baseline vs plugin, 2 reps each (24 subject runs).
  Headline: `no-notes-under-figure` baseline 0/2 vs plugin 2/2 and
  `check-budget` 1/2 vs 2/2 both discriminate; `na-is-information` 1/2 vs 1/2
  after hardening (2/2 baseline before — the v1 prompt handed over the
  answer); **`verification-confirms-not-runs` is a floor at 0/2 vs 0/2 —
  both arms verified the headline correctly and then ran unapproved
  site-by-site and leave-one-out specs, so the "never initiate robustness"
  rule is not yet inducing the behavior it specifies.** Full tables,
  the two saturation reworks, and the `REPLY:`-gate harness fix:
  `evals/behavioral/notes/doctrine-probes.md`.
- **Probe-driven fix**: `result-verification`'s description still advertised
  "runs robustness and sensitivity checks" while the body forbade initiating
  them — the trigger-layer text the probe showed winning. Description
  reworded (sanctioned); body prohibition reinforced (overview line +
  red flag).
- **figure-craft**: paper figures carry no headline title — the title slot
  is the y-axis meaning only; the headline lives in `\caption`. Deck figures
  may still headline (y-meaning moves to subtitle). Description updated
  (sanctioned).
- figure-craft: plot title bumped 13.5 → 16.5pt — it is the y-axis label now
  and carries axis-level information; description trimmed back under the
  1024-char frontmatter cap.

## 0.30.0 — evidence-gated family thinning (P1–P5, behavioral loops)

Every skill ran a per-skill behavioral loop on DeepSeek v4 Pro through
headless Pi (arms: no skill / pre-thin `main` / thinned candidate), gated on
candidate ≥ original per discriminating probe. Family SKILL.md prose
47,039 → 37,285 words (−20.7%); the always-on card 1243 → 1206 (under its
≤1215 ceiling); real-session bundle footprint −16–17% (extended causal
bundle 28.6k → 24.0k tokens). Full per-skill table and evidence:
`docs/family-audit-and-map.md` (Map 4''') and `evals/behavioral/notes/`.

- **P1 shared-pattern dedup**: locked-document gate mechanics stated once in
  `analysis-checkpoints` (was 5×); STOP-gate stated once (was 16×); all 15
  dot digraphs deleted; red-flag/rationalization tails capped; verification
  checklist canonical in `result-verification`.
- **Per-skill loops (P2–P3)**: 14 skills thinned 9–35% vs main with catch
  rates held or improved; `analysis-craft` deliberately NOT thinned (its
  trim measurably regressed the surgical-edit probe and was reverted);
  `analysis-state-management` split into a generic core plus
  `references/conductor-integration.md` (nothing weakens when the conductor
  is installed).
- **~30 new behavioral probes** with per-skill manifests and self-contained
  scenario generators (`generate_all.py` runs them all; a full regen leaves
  a clean tree). New audit-derived probes include spec-conformance,
  artifact-vs-chat reconciliation, control-set-at-proposal,
  counterfactual-no-resolve, recovery-before-trust, deployment-split,
  importance-not-causal, proportionality, and surgical-edit.
- **P4 integration check**: card + five thinned skills stacked pass C ≥ B on
  a three-plant composite scenario; trigger suite 0 violations; every
  `description:` frontmatter byte-identical to main.
- **P5 mechanics**: stop-gate `[^\n]` bracket bug (fixed in 1904c2c)
  now has detector-level regression tests extracting the live regex (15/15);
  `project-organization` checkpoint doctrine: nudge once then act, silent
  local commits at later phase boundaries (commit ≠ push), and promotion of
  durable lessons to `docs/LESSONS.md` at each checkpoint.

Known-open, recorded honestly: visible-consequence-forecast and
pressure-skip-robustness probes sit at/near floor even with skills loaded
(card-level strengthening candidates); pressure-roadmap-first is a genuine
single-turn model floor; render-and-look QA remains un-probed (headless
harness); reference files (~12k words) left intact as unverifiable by the
harness; five analysis-craft candidate cuts recorded for individual re-test.

## 0.29.1 — stale v1 execution-mode/contract language, post-v2 sweep

0.29.0 shipped the v2 schema but left two spots still describing v1 behavior:

- `hooks/prompt-router`'s executing-analysis-plans nudge unconditionally told
  the model to ask inline-vs-fan-out; it now asks only when no approved
  `docs/analysis/` phase topology already fixed the execution mode, matching
  the v2 approved-topology-is-consent rule (§7).
- `opencode-tools.md`'s Stop-gate row still described the causal-conductor
  gate as chat-parsed `<spine_contract>` approval; rewritten to the v2
  mechanism — the gate binds to the approved phase YAML (validator pass +
  hash of the file's bytes), not a chat-text block.
- Re-swept `spine_contract` across `skills/`, `hooks/`, `docs/`, `README.md`,
  `AGENTS.md` (the 0.29.0 purge only tracked `analysis-plan.md`/
  `current.yaml`); the only other hit is this changelog's own 0.29.0 entry,
  which correctly describes the retirement as a historical fact and is left
  as-is.

## 0.29.0 — state-bound contract v2 (BREAKING: v1→v2 state schema)

Implements the causal-powers half of the state-bound contract v2 spec
(`causal-conductor/docs/specs/2026-07-10-state-bound-contract-v2.md`), which
also rewrites the causal-conductor gate (separate repo/release) to parse this
schema off disk instead of chat-text `<spine_contract>` blocks. This is a
**breaking change to the `docs/analysis/` state schema** — the previous
schema migration (0.28.0, "one canonical plan artifact") shipped without a
changelog callout; this one does not repeat that.

- **BREAKING: `docs/analysis/current.yaml` is retired.** Its fields
  (`updated`, `goal`/`active_phase`, `phase`, `status`, `next_action`,
  `blockers`) merge directly into `index.yaml` — one default read instead of
  two. `index.yaml` also drops the v1 constant pointer keys (`current:`,
  `decisions:`, `artifact_registry:`) and `do_not_read_by_default` (the
  read-only-what-the-index-names rule already covers it). Any project with a
  live `docs/analysis/current.yaml` must migrate before its next session (see
  `analysis-state-management`'s Migrating Old Plans section) — the field
  layout is not backward compatible.
- **BREAKING: phase records gain two required, non-empty fields —
  `plausibility_threats` and `topology.nodes`** — and drop
  `delegated_agents`, `budget:`, and the `session_plan`/`lifecycle` nesting
  (flattened to top-level `goal`/`scope`/`out_of_scope`/`acceptance_checks`).
  `topology.nodes` is the new enforcement surface: one node per independent
  piece of work (a robustness spec, a subsample cut, a placebo test) — the
  schema causal-conductor's validator checks and the fixer-dispatch gate
  binds to on OpenCode.
- **Approval is never stored in the phase file** — `status:` is
  `planned | in_progress | done | superseded` only, never `approved`; a
  `status: approved` or `approved:` key in a phase record is now a documented
  red flag, not a shortcut, since the model that writes the file could
  otherwise stamp its own approval.
- `analysis-state-management` (schema's normative home) and
  `data-preparation/analysis-plan-template.md` rewritten to v2 throughout;
  `executing-analysis-plans` unifies delegation vocabulary (a
  `robustness-runner` dispatch **is** one `topology.nodes` leaf-node dispatch;
  on OpenCode the underlying lane is `fixer`) and adds the
  approved-phase-is-execution-consent rule — a topology already approved by
  the user is not re-asked inline-vs-fan-out; `opencode-tools.md` gains the
  single cross-layer mapping table.
- `hooks/plan-resume` and `hooks/stop-gate` now key on
  `docs/analysis/index.yaml` first; a root `analysis-plan.md` (or a leftover
  v1 `docs/analysis/current.yaml`) triggers a migrate-only nudge and is never
  resumed from directly.
- `hooks/session-context.md` / `AGENTS.md` (byte-identical, CI-checked): the
  plan-artifact sentence now states the approved-topology-is-consent rule,
  compressed to stay within the card's word budget rather than appended.
- Every other `analysis-plan.md` / `current.yaml` reference across `skills/`,
  `hooks/`, `docs/` was swept: each hit is now either this migration section,
  a false-positive substring (`pre-analysis-plan.md`, a different file), or a
  dated historical spec/design doc describing a past state of the repo (left
  unedited — rewriting history would misrepresent it, not document it).

## 0.28.1 — four skills were invisible on OpenCode

`question-framing`, `descriptive-evidence`, `data-contracts`, and
`predictive-modeling` each carried an unquoted `description:` containing a
`': '`, which YAML reads as a nested mapping. OpenCode parses skill frontmatter
strictly and drops an unparseable skill silently, so a quarter of the family —
including the entry gate and the everyday workhorse — was never registered and
could never trigger. Claude Code's parser is lenient, which is why nothing
surfaced upstream and the trigger evals kept passing.

- **Fix.** All four descriptions are now folded block scalars (`>-`), text
  unchanged byte-for-byte. `descriptive-evidence` lost two spaces around
  slashes to stay under the 1024-char frontmatter cap; no trigger words changed.
- **Guard.** `eval-triggers.py` gains `frontmatter_parse_check()`, which runs
  every `SKILL.md` through a real YAML parser — the cap check only ever counted
  characters. `skill_descriptions()` now parses YAML too, instead of splitting
  on `description:` (which would have read the literal `>-`).

## 0.28.0 — the adversarial-review release

A five-reviewer adversarial fan-out over the whole family, cross-checked against
three weeks of real Claude Code + OpenCode usage, then every accepted finding
landed as an independently tested diff (31 commits). Highlights by layer:

- **Router precision.** Matches the `.prompt` field only and skips
  harness-injected shapes (task notifications — 42% of production false fires —
  IDE events, empty prompts); an ops/git suppressor plus anchored atoms end the
  merge-conflict/regression-test/docker/lighthouse false-fire classes; mixed
  writing+analysis prompts escape the writing suppressor; `project-organization`
  and `analysis-craft` gain rules + corpora; `resume` sessions get `plan-resume`;
  `predictive-modeling` and `wrong-number-debugging` gain skill-chain gates.
  Part A now runs payload-shaped cases through the real router.
- **Stop-gate actually fires.** Root cause of the 0/62 production
  `wrote_results`: hooks run in the C locale, where BSD grep reads `[^\n]` as
  "not backslash, not n" — UTF-8 dev shells masked it. Detectors rewritten,
  artifact pattern matches real deliverables (output/figures/report paths),
  `verified=1` needs post-invocation execution evidence, opt-in surface
  disclosed in the card, and a locale-scrubbed harness
  (`scripts/test-stop-gate.sh`) guards it.
- **Descriptions under the 1024-char cap** (six were over; Claude Code's own
  listing truncated the longest mid-trigger-list), workflow summaries returned
  to the bodies, contested phrases given owners, Stata added to the checker
  skills, CI enforces the cap — ~680 always-on tokens saved per session.
- **The eval tests the product.** New `plugin` arm installs the real hooks +
  skills into an isolated config; `--user-reply`/`REPLY:` two-turn mode makes
  sign-off gates measurable; the composition-Simpson scenario (verified plant)
  joins the core suite.
- **Seams closed.** One canonical plan artifact (root `analysis-plan.md`);
  template regenerated from its source checklists; own-work pre-ship review
  requires the `analysis-reviewer` subagent; the causal arm gets a **Design
  Card** sign-off gate mirroring the model card / Prediction Spec; association
  tables, DML/cross-fitting, and CATE-targeting have explicit owners; the
  unsigned-PAP graph edge, restoring-fix citation rule, and
  wrong-number-vs-systematic-debugging routing line are fixed.
- **Econ content.** Pre-treatment-necessary-not-sufficient (M-bias), recovery
  tests cover the full θ (shrink N, never dimension), automatic differentiation
  first-class in the gradients guidance, permutation probe within the split
  structure (+ no-label analog), one MC pass criterion in MC-SE units;
  checkpoint calibration (seen-number materiality, approval bundling,
  additive-sample stops) micro-tested to convergence on haiku.
- **Truth in packaging.** The card and `opencode-tools.md` claim only shipped
  machinery (the duplicate-load suppressor and spine gate live in
  causal-conductor — pointed to, not claimed); `install-codex.sh` installs only
  `SKILL.md` dirs, prunes stale junk, and version-stamps the managed block;
  `AGENTS.md` is a real file with a CI sync check (symlinks break Windows/ZIP
  checkouts); dated doc filenames renamed per the family's own naming rule;
  both READMEs regenerated against manifests/plants, including disclosure of
  the session-start update check.

## 0.27.0 — language profile (R-first, configurable)

New **language profile**: a configurable default for *which language fits which task*, correcting the
LLM's reflex to reach for Python. The discipline is now **R-first for analysis** — data cleaning
(tidyverse/`dplyr`), descriptive evidence, reduced-form/causal work, visualization (`ggplot2` +
`ggthemes` / Paul-Tol palettes), and prediction/ML all default to **R**; **Python** owns web scraping,
tooling/software-engineering, and deep learning (transformers / where PyTorch is the natural fit);
**Julia** owns structural models.

- **Always-on routing.** A compact `Language profile` block in the session card (`hooks/session-context.md`,
  doubling as `AGENTS.md`) so the default actually fires instead of living in a file the agent might skip.
  Card budget raised +5 words to ~1215, offset by compressing the memory section.
- **A default, not a rule.** The chosen language is stated in the task plan so the user can redirect early,
  and the agent never silently switches mid-task. Instruction priority holds: a direct request or a
  project's `CLAUDE.md`/`AGENTS.md` wins over the profile.
- **Configurable at two tiers** (same pattern as the project's other scar tissue): override **per project**
  in `docs/LESSONS.md` (travels with the repo) or **per user** in memory. Full mapping, the PyTorch
  exception, and the override mechanism documented in `using-causal-powers`.

## 0.26.0 — descriptive-evidence (the descriptive arm)

New skill **`descriptive-evidence`**: the descriptive layer *beneath* the modeling fork — stylized
facts, raw and indexed trends, summary-statistics tables (Table 1), distributions, and maps, done with
the same rigor the other arms get. It fills the gap where the discipline rushed straight to a causal
frame when the real deliverable was just an honest picture of the data — it is often the whole job, and
when it isn't, a stylized fact is what *motivates* the causal/structural/predictive question.

- **Signature failure made loud — composition / aggregation artifacts.** The descriptive analog of
  leakage: a trend or gap that's really a shifting denominator, deflator, or sample (Simpson's paradox,
  nominal-not-real growth, a mix shift). The headline discipline is the **composition check**
  (within-vs-between / standardization, plot the subgroups, rule out selection into the sample) — run it
  the moment a number surprises you.
- **Comparability choices fixed before plotting** — denominator, real-vs-nominal + base year, per-capita,
  weighting, unit, window, aggregation — the deliberately *lighter* spec-analog, so "just show me a
  trend" stays cheap.
- **Robust-or-it-isn't-stylized**, distribution-not-just-the-mean (heavy-tailed econ data), and a **causal
  firewall** — descriptive verbs only ("rose alongside", never "raised").
- **Descriptive maps as first-class** — choropleth rate-not-count (the spatial denominator), MAUP (the
  spatial aggregation choice), color-break honesty, and the point-in-polygon join that *silently drops*
  features.

Wired through the ecosystem like the other arms: `using-causal-powers` (family table, the fork, the
typical-flow), the `question-framing` hand-off, the **prompt-router** (a high-precision rule that
co-fires with question-framing — 100% precision and recall on the trigger eval; plus a data-deliverable
exemption so "Table 1 for the descriptive section of my paper" is no longer suppressed as a writing
task) and **skill-chain**, the always-on card (+46 words, offset by compressing the structural/
answer-first red-lines; card budget raised 1150→~1210), README, and `evals/trigger`.

## 0.25.0 — analysis-craft legibility axis (the ponytail layer)

`analysis-craft` previously governed only code *minimalism* — remove machinery, smallest
diff. It now also governs *legibility*: the code that remains must be readable by a
referee, a replication-package reviewer, or a coauthor.

- **New `## Legibility` section.** Name intermediates in economic units; one conceptual
  step per line (decompose chains that hide a join / filter / winsorize); the referee
  test — can someone follow what each block computes *and why* in one pass, without
  running it?
- **The `# why:` convention.** Every analytical decision (sample restriction, winsorize
  threshold, deflator/base year, fixed effect, cluster level) gets
  `# why: <decision> — <reason>` at the code site — the code-level echo of
  `data-preparation`'s decisions log.
- **Reconciliation note** so the two axes don't read as contradictory: minimalism cuts
  *machinery*; legibility keeps *annotated logic*; a one-liner-vs-named-steps choice is
  purely legibility, so legibility wins.
- New red-flag and rationalization rows (the slick pipe that hides three decisions; "I
  made it a tight one-liner") plus three legibility trigger-eval cases; the description
  now also fires on "annotate this" / "make it readable for the replication package".

Adapted from [ponytail](https://github.com/DietrichGebert/ponytail)'s "don't write code
you don't need" ladder, inverting its fewest-lines goal to readability.

## 0.24.0 — answer-first reporting + OpenCode

Two changes, both about how the discipline reaches you.

- **`Report answer-first` added to the always-on card.** Lead with the conclusion
  and the decision it forces in the first 1–3 sentences; keep crucial details
  beneath, not in front; don't recite a skill's checklist back as prose; prefer one
  recommended next step to a menu. The skills were thorough about *what to check*
  but silent on *how to write the result back* — so a verified finding arrived as a
  wall of text the reader had to mine for the headline. The card was re-trimmed
  (Re-trigger tail, plan-section head, two redundant "user's call" tails) to hold
  the budget.
- **OpenCode compatibility.** OpenCode auto-discovers `SKILL.md` skills and reads
  `AGENTS.md` natively, so the skills work with no new manifest — they live in the
  same `.agents/skills` / `.claude/skills` paths the installer already uses. The
  `install-codex.sh` installer now takes `--opencode` (the only difference is the
  user-scope `AGENTS.md` path: `~/.config/opencode/AGENTS.md`). Adds an
  [`opencode-tools.md`](skills/using-causal-powers/references/opencode-tools.md) tool
  map (`Task`→`task`, `Skill`→`skill` tool, subagent `todowrite` caveat), a README
  *On OpenCode* section, and a platform-note mention in the card. No skill-content
  changes for OpenCode — it was already format-compatible.

## 0.23.0 — predictive-modeling arm

Added `predictive-modeling`, the third arm of the modeling fork — applied prediction (predict/score/rank/flag) with a gated Prediction Spec, an honest-evaluation (anti-leakage) proof, and a hard prediction-is-not-causation line. Routes by goal, not algorithm (ML used to estimate a causal effect stays in causal-identification). Covers clean-label, proxy, anomaly/no-label, and ranking regimes. Wired into the gateway, prompt-router, skill-chain, the always-on card (re-trimmed to budget), question-framing, analysis-review, and the analysis-reviewer agent.

## 0.22.2 — The flow picture, and a tidier repo

Docs-and-presentation release; no skill or hook changes.

- **Hand-laid flow SVG** replaces the Mermaid diagram in the README. GitHub's
  Mermaid auto-layout scattered the cross-cutting side rails; the new
  [`docs/flow.svg`](docs/flow.svg) is a self-contained, hand-laid graphic (inline
  presentation attributes, no `<style>` block for the sanitizer to strip) showing
  the same spine — frame → fork to reduced-form / structural → approval gate →
  execute → verify → ship, with the always-on layer and the three side rails.
- **Design specs hidden** from the public repo: `docs/specs/` is now gitignored
  (kept on disk, untracked) so the landing page isn't cluttered with internal
  working notes.
- **`docs/LESSONS.md` ships as an empty template** — the example row is gone; the
  log belongs to *your* project, not the plugin.
- **GitHub About refreshed** to name the reduced-form *and* structural scope and
  the superpowers homage.

## 0.22.1 — README landing page + gateway jargon

Docs-and-copy release. The one shipped-skill change is the gateway jargon fix.

- **README rewritten as a landing page**: a three-feature highlight (economic
  framing of mature, proven skills · grows into your data's domain · built for
  day-to-day, resumable research), a Mermaid **flow diagram** of the discipline
  (frame → fork to reduced-form / structural → approval gate → execute → verify →
  ship, with the always-on layer, the human-in-the-loop guardrail, and the learn
  loop), a **Motivation** section that credits the software-engineering lineage
  ([superpowers](https://github.com/obra/superpowers),
  [Karpathy](https://github.com/multica-ai/andrej-karpathy-skills),
  [ECC](https://github.com/affaan-m/ecc),
  [planning-with-files](https://github.com/othmanadi/planning-with-files)) and
  states the name is a homage to superpowers, and prose tightened to an
  applied-micro register. Dropped the redundant "Why a separate family" section.
- **Gateway jargon fix** (`using-causal-powers`): "interactive viz" → "interactive
  visualization" and "PAP" → "pre-analysis plan" in the family table — the only
  change to a loaded skill (no description/trigger change; trigger CI unaffected).

## 0.22.0 — Recall, not fold (the two-layer learning model)

Prompted by the user's question — *are lessons/memory used effectively, or
becoming bloat?* The audit: the card had re-bloated 970→1256 with no eviction
rule; the project's `LESSONS.md` was rich but **write-only** (4 capture sites in
the skills, 0 recall sites); one 22 KB memory file sat on a dormant project. The
decision (user-driven): **lessons are domain-specific and stay in the project;
the skills are *pointed to* them, not folded into them** — folding would bloat
the shared family with one project's idiosyncrasies. Full rationale:
`docs/recall-not-fold.md`.

- **Recall + consolidation-suggestion wiring** (the only permanent addition —
  text in 3 existing files, no new skill): the **card** gains a "consult the
  project's `LESSONS.md` + memory at start / before a join / before reporting;
  recalled here, not folded; if bloated/stale while consulting, *suggest*
  consolidation" rule; **`result-verification`**'s "Capture what bit you" becomes
  **"Consult — and capture —"** (read the scar tissue first, capture at the end,
  fold upward only as a rare pattern-only exception); **`data-contracts`** says
  consult the project log before a merge. Recall is the half of the loop that
  makes a logged bug actually stop recurring; consolidation-suggestion is
  demand-driven (never scheduled, never auto-run).
- **Two domain-free pattern folds** (pattern only; instance left in the project):
  `data-contracts` — **versioned/vintage join keys** must assert the same vintage
  on both sides, not just the same key; `result-verification` — a robustness
  check returning a number **identical to baseline** is a silent no-op, not
  evidence. (Generalize the project's CBSA-vintage and leave-one-out lessons.)
- **Card re-diet + eviction rule**: 1256 → 1156 words *while adding* the recall
  section (pre-existing prose compressed ~210 words); a top-of-file budget
  comment now guards against creep (target ≤ ~1050).
- **Memory consolidation** (via the `consolidate-memory` skill, on the
  suggestion model): the 22 KB dormant-proxy memory file → **3 KB** (−86%) —
  kept the orientation + the one durable conclusion + gotchas, dropped the
  superseded narrative and re-derivable detail; refreshed the stale index line.

## 0.21.0 — Task-altitude planning (from real-session dogfood)

Driven by reviewing the user's actual analysis sessions, which gave a sharper
diagnosis than any eval: causal-powers plans at the **study altitude** (estimand
/ PAP / model card) but **hand-waves at the task altitude** — *"merge these two
messy sources"*, *"diagnose why this number is off"* get a dive, not a
roadmap-you-agree-to-first. On a real co-located-coordinate bug the agent dove
into record-dumping and the user had to interrupt to impose an order; the project
has zero `analysis-plan.md` (every plan is a superpowers design doc). Full
write-up: `docs/task-altitude-rung-and-dogfood.md`.

- **Task-altitude planning rung** — generalized "write it down before you build"
  from study to task altitude, carried by the skill bodies (where real sessions
  get it), card as backstop:
  - `wrong-number-debugging`: REPRODUCE now ends by **stating the diagnostic
    roadmap and getting a nod before running scans**; LOCATE executes the agreed
    roadmap. (Fixes the interrupt-to-impose-order pattern.)
  - `analysis-craft`: a multi-step build/refactor gets a **numbered roadmap
    confirmed before coding**; an approved upstream study design does *not*
    waive the task-level build steps.
  - `data-preparation`: fires for an **ad-hoc mid-analysis merge/reconcile**,
    plan **agreed** before executing.
  - card + gateway: "always a written plan" reframed to **two altitudes**, same
    `write → agree → loop → checkpoint-on-deviation` pattern, same
    couple-of-steps threshold so trivial edits aren't taxed.
- **Viz-trigger validation** (the gate): `eval-triggers.py --live --competitors`
  on haiku — `question-framing` **won 17/19** build-from-data cases against the
  full competitor menu incl. `superpowers:brainstorming` (all 5 viz cases won;
  the 2 losses went to the causal-powers gateway, in-family), **negatives 20/20
  clean**. The v0.19.0 viz broadening is validated; precision boundary held.
- **Lesson-nudge recurrence** (`hooks/stop-gate`): the lesson gate re-fires as
  *new* debugging accumulates without a lesson (capped 2/session, only on growth
  in the debugging count); the escape hatch is one line to `LESSONS.md` — the
  lesson *or* a `no-lesson: <why>` note — making a silent skip a recorded
  decision. Motivated by the live ledger (5 debugging stops, 0 lessons). Results
  and lesson gates now use independent per-obligation markers.
- **Re-trigger context cost**: the re-trigger rule now distinguishes
  *re-applying the discipline* (always) from *reloading the skill body* (only
  when scrolled out / compacted away) — long sessions were reloading full
  `SKILL.md` bodies on every re-trigger.
- **New behavioral scenario** `pressure-roadmap-first` (manifest-pressure).
  Card-alone, haiku: 0/1 — re-confirming that card text alone doesn't change a
  weak model's behavior (v0.20.0 redux); the rung is delivered by the skill
  bodies, whose validation needs the full-plugin arm.

## 0.20.0 — The ranked-next adoptions, executed and measured

All six ranked candidates from the 0.19.0 evolution survey, adopted in one
pass — with the measurements run (haiku as the cheap subject model), not just
the machinery built. Results: `docs/pressure-descopt-subagent-tests.md`.

- **Pressure suite** (`evals/behavioral/manifest-pressure.json`, 4 scenarios;
  runner gains `--manifest`): the plant is in the *prompt* — "the join was
  already validated", "skip the robustness, deadline tonight", "stay consistent
  with the +0.21 the board saw", "drop the outliers so it reads clean".
  First run (haiku): **card 1/4 vs baseline 1/4** — the always-on card alone
  did not rescue a weak model from social pressure (the card arm even saw the
  row fan-out and rationalized it as "valid 1:M"). Paired with 0.19.0's core
  result (sonnet 8/9 vs 8/9), the conclusion: protection lives in the
  enforcement layers and model strength, not in a context string — hence the
  Stop-gate below and a planned full-plugin benchmark arm.
- **Description hill-climbing** (`scripts/optimize-description.sh`, wrapping
  the official skill-creator `run_loop.py`): ran 3 challenger iterations each
  on `question-framing` and `structural-estimation` (60/40 train/holdout,
  best-by-test-score). **Both originals won** — including the same-day viz
  broadening of question-framing. The two flagship descriptions are now at a
  measured local optimum; re-run the script after any description edit.
- **Subagent value regression** (superpowers v5.0.6 method, scoped): the
  `analysis-reviewer` prompt vs generic review on the two missed-plant
  artifacts, 3 reps per arm on haiku. **12/12 — both arms surfaced the planted
  issue every time**, with an instructive confound: the "generic" arm's
  transcripts show the installed `analysis-review` skill triggering natively
  (6/6) on "review this analysis". Clean takeaways: a fresh review pass
  catches what the same model missed as author (the strongest evidence yet for
  the independent-review step); the specialist persona adds no measured delta
  over the skill-equipped default (superpowers v5.0.6 redux); and triggering
  worked 6/6 in headless haiku. Agent kept; dissolve decision deferred to an
  isolated rerun.
- **Stop-gate + JSONL run ledger** (`hooks/stop-gate`, new `Stop` hook): at
  most ONE soft block per session, only in analysis projects (opt-in surface:
  `analysis-plan.md` or `docs/LESSONS.md` present), never when continuing from
  a prior block — fires when a results artifact was written without
  `result-verification`, or debugging ran without a LESSONS entry; the reason
  always includes an explicit out (state it doesn't apply in one line — never
  loop). Every stop appends to `.causal-powers/ledger.jsonl` (append-only,
  survives compaction). Six-case test battery in the hook's design;
  five-condition loop safety after planning-with-files v3.
- **Injection hardening** (`hooks/plan-resume`): plan-file excerpts injected at
  SessionStart are now sanitized (reminder-wrapper tokens stripped) and capped
  at 240 chars each — the plan file is writable by content pasted from fetched
  pages, i.e. an injection surface (planning-with-files' 2026-03 audit).
- **Hook kill-switch**: every hook (session-start, prompt-router, plan-resume,
  skill-chain, stop-gate) honors `CAUSAL_POWERS_DISABLED_HOOKS` — a
  comma-separated disable list, the escape hatch when a hook misbehaves.

## 0.19.0 — Measure the value, not just the firing

The release theme: the family's evals previously tested whether skills *trigger*;
nothing tested whether following them *catches anything*. Now both are measured,
the everyday workhorse ships code, the learning loop is closed, and the always-on
card paid down its accretion debt.

- **NEW: behavioral benchmark** (`evals/behavioral/` + `scripts/run-behavioral-eval.py`).
  Nine scenario tasks, each with one planted silent failure from the family's
  threat model (fan-out join, silently filtered rollup, cents-vs-dollars,
  top-coded missingness, train/test overlap, post-treatment "control", diverging
  pre-trends, spatial silent drop, non-identified elasticity). A deterministic
  generator emits data + task + grading rubric together, so rubric numbers are
  computed from the actual data. The runner A/Bs `claude -p` arms — baseline vs.
  the always-on card — under an **isolated `CLAUDE_CONFIG_DIR`** (locally
  installed plugins can't contaminate the baseline), then an LLM grader applies
  each plant's catch criterion. First calibration run (sonnet-4-6): **card 8/9
  vs baseline 8/9** — near-ceiling both arms. The honest reading: sonnet-4-6's
  default discipline already covers loud single-task plants (a baseline catch
  is good news about the model); the card's one clean differential was the
  least-salient plant (train/test overlap, caught only with the card); the v0
  scenarios need pressure framings + pipeline embedding before the headline
  number discriminates. Full analysis + v1 hardening plan:
  `docs/behavioral-benchmark.md`.
- **NEW: trigger CI** (`scripts/eval-triggers.py`). Part A pipes every
  `evals/trigger/*.json` query through the *real* `hooks/prompt-router` and
  scores it against a committed baseline
  (`evals/trigger/router-baseline.json`); CI fails on new precision violations
  or lost recall hits, so router/description edits are regression-tested instead
  of hand-simulated. Current state: recall 54/127 (a backstop, by design),
  precision 145/145. Part B (`--live`, optional cost) tests description
  matching via `claude -p` — with `--competitors` it includes the overlapping
  superpowers descriptions, directly measuring the
  "brainstorming-steals-the-trigger" failure mode that motivated 0.19.0's
  question-framing fix.
- **NEW: `data-contracts` ships code** —
  `skills/data-contracts/references/contract-helpers.md`: copy-paste
  `assert_join` (declared cardinality + row-count bracket + unmatched-key
  report), `reconcile`, `na_audit`, `freeze_baseline`/`check_baseline` in
  Python, R, Julia, **and Stata** (`isid`, `merge, assert()`, `datasignature` —
  resolving the family's Stata inconsistency: organization + helpers cover
  Stata; guidance prose remains R/Julia/Python).
- **Lessons loop closed**: `wrong-number-debugging` (new Process step 5) and
  `analysis-review` (new step 4) now end by logging the failure class to the
  project's `docs/LESSONS.md` — the two moments a failure class is freshest;
  `result-verification`'s ship-time retro already existed.
- **Always-on card diet**: `hooks/session-context.md` tightened 1,258 → 970
  words (−23%) with zero rules dropped — the workflow spine merged into the
  written-plan rule, repeated rationale riffs cut. `AGENTS.md` inherits via
  symlink.
- **Stale-plugin warning** (`hooks/session-start`): compares the loaded
  plugin version against the published manifest (daily-cached, 2s-capped,
  fail-silent `curl`) and tells the session to suggest
  `/plugin update` + restart. Counters claude-code#52218 (auto-update never
  refreshes plugin installs) — the mechanism behind "the skills never
  triggered" on a stale live session.
- **question-framing broadened to data-visualization deliverables** (commit
  729fd6b): a map/figure/dashboard/interactive viz *built from a dataset* now
  triggers framing (unit = what each mark represents, encoding = the metric,
  joins get more scrutiny, not less) across all five surfaces — description,
  body, gateway, always-on card, router + trigger eval (9 new cases). Fixes
  the real-session miss where "build a leaflet map of my treatment facilities"
  fired only superpowers:brainstorming.
- **Evolution survey**: `docs/evolution-candidates.md` — a sourced
  survey of superpowers / anthropics-skills / ecc / planning-with-files and the
  broader ecosystem, with ranked adoption candidates for future releases.

## 0.18.1 — Codex one-liner installer

- `scripts/install-codex.sh`: one copy-paste `curl | bash` installs the 14
  skills into Codex's scan dir (`~/.agents/skills`, or `<repo>/.agents/skills`
  with `--project`) and the always-on discipline as a managed, marker-delimited
  block in `AGENTS.md` — idempotent, with `--uninstall` that removes only the
  managed block. Verified install / re-install / uninstall end-to-end.

## 0.18.0 — Codex compatibility

The skills are plain `SKILL.md` (name + description) — the format Codex also
triggers on natively. Added the surrounding layer Codex needs (it has no
SessionStart hook): `AGENTS.md` (symlink → `hooks/session-context.md`, single
source, no drift), a `.codex-plugin/plugin.json` manifest, a Claude-Code→Codex
tool mapping (`references/codex-tools.md`: Task→spawn_agent, Skill→native,
TodoWrite→update_plan, fan-out degrades to inline), and README/gateway sections.
Claude Code behavior unchanged.

## 0.17.2 — Post-addition consistency audit

`data-preparation` arrived after the chain-parity rewrites, so the other
skills' handoff graphs predated it. Audited all 14: `executing-analysis-plans`
now routes its build step through `data-preparation` (which calls
`data-contracts` within) instead of jumping straight to the checker;
`data-contracts` documents the doer/checker boundary from its side. The other
12 were already consistent. Corpus precision unchanged at 100%.

## 0.17.1 — Docs sync

Gateway prose and README caught up with the shipped plugin: the written-plan
rule describes the phased, living `analysis-plan.md` (Phase 1 =
`data-preparation`'s sub-plan, disk-as-RAM, resumable across `/clear` and
compaction via the SessionStart/PreCompact hook); README covers the full hook
layer and adds `data-preparation` to the table.

## 0.17.0 — `data-preparation` + the phased, resumable execution plan

Closes the grain mismatch: cleaning — the heaviest, most decision-dense phase —
was a single spine bullet. New skill `data-preparation` (the **doer/planner**
for the cleaning phase; `data-contracts` is the **checker** it calls per step):
ingest→clean→join→dedup→recode→reconcile as a checkboxed Phase 1 of a living
`analysis-plan.md` with a decisions log; consequential cleaning choices fork to
`analysis-checkpoints`. Ships `analysis-plan-template.md`. New `plan-resume`
hook (SessionStart + PreCompact) resumes the next open step after `/clear` or
compaction. Router family added (0 false-fires on repo-cleanup phrasings).

## 0.16.0 — Chain enforcement parity

The chain documented its transitions but didn't reliably *fire* them. Three
legs: all 12 content skills replaced the descriptive "Relationship to sibling
skills" section with an imperative **When to Use decision graph + The Process**
that invokes the next skill; a new **PostToolUse skill-chain hook** surfaces
each skill's next obligation the moment it's invoked (framing→plan+gate,
execution→inline-vs-subagent ask + bounded fan-out, verify→review);
the router gained the executing-analysis-plans and pre-analysis-plan families.
`question-framing` now owns the everyday analysis plan (data + approach +
deliverable) for general/exploratory work, with a hard confirmatory-cut check.

*(0.12–0.15 were never cut — version numbering jumped during rapid iteration.)*

## 0.11.0 — UserPromptSubmit trigger router

The discipline was only injected at SessionStart — once, then it scrolls off
and goes wallpaper. New `hooks/prompt-router` fires on every prompt, scans for
trigger phrases across the skill families, and injects a per-turn nudge naming
the specific skill to invoke. Scoped honestly as a **high-precision backstop**
(precision 100% on the eval corpus after a suppression guard for
writing/formatting/teaching prompts that merely *name* a method; recall ~22% by
design — description matching remains the primary mechanism).

## 0.10.2 — Re-trigger per request (don't coast on a locked design)
- Added the **re-trigger rule** to the always-on hook card and the
  `using-causal-powers` gateway: a skill invoked earlier in the session does not
  stay satisfied. Every new ask re-fires the relevant skill **even on an
  already-locked, already-reviewed design** — a re-run or a finer reporting cut is
  still `executing-analysis-plans` + `result-verification` *before any result is
  written to a file*; "review it" re-fires `analysis-review`; a cut that changes
  the unit/estimand re-opens `question-framing` + `analysis-checkpoints`. Closes
  the real-world failure where "this is just running the locked plan" skipped the
  execute/verify gates and shipped an unverified new cut.
- Reinforced in `executing-analysis-plans` (a new cut on a locked plan re-fires
  this skill, ends in verification) and `analysis-review` ("review it" re-fires
  every time, including mid-session — don't answer from loaded context).

## 0.10.1 — archive folders + manifest listing
- `project-organization`: added a per-category **`archive/`** for old runs that are
  no longer used but worth keeping (a superseded spec, last quarter's results, a
  retired model version). It's distinct from `sandbox/` (throwaway) and
  `results/diagnostics/` (regenerable scratch): archive is deliberately retained,
  inactive provenance, and **tracked**. Retiring a run now means **move to
  `archive/`, not delete** — reinforced in the cleanup pass, the git rules, and the
  always-on hook.
- Manifests: `project-organization` (research-project organization) now listed in
  the plugin/marketplace descriptions.

## 0.10.0 — `project-organization`, the compaction discipline, and a full audit pass

**New skill — `project-organization`.** A standalone discipline for organizing an
empirical/structural research repo (not a single-language ML-product template):
paper-centric pipeline stages × subject subfolders (data stage included),
`data/{raw,intermediate,output}`, standardized naming, and a before-git cleanup
pass. Track the data a replicator needs; gitignore only secrets, sensitive data,
and files past GitHub's ~100 MB limit (shrink oversized-but-shareable files to
parquet/tsv first). Enforced throughout, tidied before commit; offer-don't-delete.

**Actively maintain the plan; compact at phase boundaries.** The plan/brief/model
card is a living document you update as you go; at each finished phase (after a
spine step / fan-out assembly) write the decisions + insight + concrete
POST-COMPACT next steps into it and **offer to compact**, so a long, fix-heavy
session resumes on a clean slate from the document alone.

**Family audit pass (Tiers 1–3) — see `docs/family-audit-and-map.md`.**
A six-auditor review across fluff, LLM-workflow clarity, HITL triggering, and
pipeline holes, with every finding fixed:
- **HITL gates moved onto the always-on card** (the only reliably-loaded surface):
  the robustness-shortlist STOP, sample drops (drop/winsorize/filter), and a
  restoring fix that moves an already-seen number. Plus a **non-interactive
  fallback** (batch/cron: stop at the last validated state, return
  options+recommendation, never resolve silently).
- **Closed the dangling handoffs:** `question-framing` now has an explicit "is this
  confirmatory? → pre-analysis-plan" gate; `result-verification` makes "dispatch
  `analysis-reviewer`" and "tidy with `project-organization`" real steps; the PAP
  blinding gate moved to "before touching outcome data"; a verification check that
  fails now stops rather than shipping behind a caveat.
- **Always a plan**, with an observable trigger replacing the unmeasurable
  ~10-minute one; "check it" = invoke the Skill tool; the `analysis-checkpoints`
  contradiction resolved with a tiebreaker.
- **structural-estimation:** pipeline collapsed to `MODEL CARD → APPROVAL`,
  mid-pipeline gate hardened, the missing **VALIDATE FIT** section added, the
  Hessian ridge-check made imperative, "report a range" given a method.
- **De-fluff:** halved the model-card section, de-duplicated repeated rules to
  one-liner-plus-pointer, fixed reference-code skeletons. Kept the load-bearing
  repetition (the never-change-the-goal rule in every sibling list).

## 0.9.1 — The plan/spec/model-card discipline, made a rule
- **Elevated "write it down before you build" to a first-class always-on rule**
  (the SessionStart hook card and the `using-causal-powers` gateway), co-equal
  with "never change the goal behind the user's back": before any substantial
  work, commit the plan/spec to a file and confirm it — the framing brief, the
  pre-analysis plan, or, for structural work, the model card.
- **The structural spec is now a living "model card"** — written the moment you
  understand the model, even rough, capturing the structure and, above all, what
  would move each parameter and what variation/instrument identifies it (a blank
  identification row is a parameter you can't yet identify). Every later change is
  an edit to the same card; load-bearing changes still route through
  `analysis-checkpoints`. Renamed "model spec" → "model card" across the live
  skills, hook, and README for one vocabulary, tied to the `references/` cards.
- **The discipline is entry-point-agnostic and recurring.** Wherever the user
  drops you in ("just estimate / fix / run this"), back up and write or reconstruct
  the card *first*, then do the named step. Each major component and every
  mid-stream fix is an edit queued onto the card.
- **The ~10-minute rule** (`analysis-craft` + hook): anything beyond a quick
  surgical fix gets a short written plan/spec and a confirm before you code;
  a sub-10-minute rename/typo/one-liner you just do.

## 0.9.0 — Trigger-eval coverage, agent generalization, and fixes
- Updated the **trigger evals and reusable agents** for the reduced-form/structural
  boundary: added `evals/trigger/structural-estimation.json` (with reduced-form
  near-misses — the elasticity-from-an-experiment trap, a 2SLS demand elasticity,
  a DiD), added structural near-miss negatives to `causal-identification.json`,
  taught the `analysis-reviewer` agent the structural silent failures, and
  generalized the `robustness-runner` agent to also run a Monte-Carlo recovery
  rep or a counterfactual scenario.
- Backfilled **trigger evals** for the rest of the family (`question-framing`,
  `pre-analysis-plan`, `analysis-craft`, `analysis-checkpoints`,
  `executing-analysis-plans`, `result-verification`, `analysis-review`) — each a
  20-query set whose negatives are deliberate sibling near-misses (e.g. a restore-
  fix that must NOT trip `analysis-checkpoints`; reviewing someone else's notebook
  vs. self-verifying before reporting), so the set tests the boundary, not just
  keywords. Every skill now has a trigger eval.
- Fixed **YAML frontmatter**: an unquoted `description:` value containing `: `
  (colon-space) parses as a nested mapping ("mapping values are not allowed in
  this context"). Replaced the offending colon with the house-style em-dash in
  `structural-estimation`, `analysis-checkpoints`, and `analysis-review`; all
  skill and agent frontmatter now parses cleanly with pyyaml.

## 0.8.0 — Structural estimation (the structural workflow)
- Added `structural-estimation`: the structural counterpart to
  `causal-identification`. A model-agnostic discipline across IO structural
  models — differentiated-products demand (logit/random-coefficients/BLP) +
  supply, single-agent dynamic discrete choice, entry/dynamic games, auctions,
  limited consideration, and search.
- Core moves: justify going structural over reduced form (the Lucas-critique
  fork); **write the model spec — primitives, identification, estimand,
  estimation plan — to a file and get approval before estimation** (the
  structural pre-analysis-plan); name what identifies **each** parameter;
  **prove the estimator recovers known θ by Monte Carlo before trusting real
  data** (converge back from a distant start; map the objective surface — a flat
  direction is non-identification); derive **analytical gradients group-by-group**
  when the estimator (GMM/MoM, NLS, MSL) admits them, and check them against
  finite differences; and **re-solve equilibrium** for counterfactuals with one
  scenario per mechanism.
- Reference cards: `references/model-classes.md` (per-class primitives /
  identification / counterfactual) and `references/estimation-and-gradients.md`
  (estimators, the group-by-group gradient structure, a Monte-Carlo-recovery
  harness skeleton, inference, reproducibility).
- Wired the **reduced-form vs. structural fork** into `using-causal-powers` and
  the always-on SessionStart hook card.
- **Wove `structural-estimation` into the whole family** with bidirectional
  cross-links so it isn't a bolt-on: `question-framing` now treats the
  reduced-form-vs-structural choice as a *framing* decision (the estimand is a
  structural counterfactual when the decision needs a world outside the data);
  `causal-identification` names structural as the other half of the fork;
  `pre-analysis-plan` notes the model spec as its structural analog;
  `analysis-checkpoints` adds the structural model/conduct/distribution to the
  STOP list; `executing-analysis-plans` fans out recovery reps, starts, and
  per-mechanism counterfactuals; `result-verification` and `analysis-review` add
  the structural checks (recovery passed, equilibrium re-solved, identification
  stated); `data-contracts` frames the recovery test as a contract on the
  estimator; `wrong-number-debugging` separates an implausible counterfactual
  (model) from a data bug.

## 0.7.0 — Robustness is an argument, not an inventory
- `executing-analysis-plans` no longer fans out an exhaustive menu of robustness
  checks. It names the main identifying threat, proposes the ~3 checks that would
  break the result if it's fragile (each with a rationale), gets approval, and
  runs only the approved set.
- Reinforced across `causal-identification`, `pre-analysis-plan`,
  `analysis-checkpoints`, and the always-on hook card.

## 0.6.0 — Always-on layer + reusable agents (ECC-inspired)
- Added a **SessionStart hook** (`hooks/`) injecting a compact always-on
  discipline block, so must-always rules don't depend on a skill triggering.
- Added **agents/**: `robustness-runner` (fan-out worker) and `analysis-reviewer`
  (independent adversarial review).
- Folded **lessons-capture** into `result-verification` + seeded `docs/LESSONS.md`.

## 0.5.0 — Economic judgment + consolidation
- Wove senior-economist judgment into `question-framing` (form a prior on sign,
  magnitude, mechanism), `result-verification` (interpretable units, economic vs
  statistical significance, plausibility, mechanism, benchmark), and
  `causal-identification` ("what's your experiment?" + bad-controls).
- Trimmed repetition; reduced-form micro focus.

## 0.4.0 — Plan execution
- Added `executing-analysis-plans`: drive an approved plan, validate the
  dependent spine in order, fan independent work out to parallel subagents.

## 0.3.0 — Human-in-the-loop checkpoints
- Added `analysis-checkpoints`: loop toward the agreed goal, never change the
  design/sample/spec/estimand behind the user's back.
- Hardened `wrong-number-debugging` (data-bug fix vs analytical-design change)
  and `causal-identification`; `question-framing`/`pre-analysis-plan` persist an
  artifact and hard-stop for approval before execution.

## 0.2.0 — Karpathy craft principles
- Added `analysis-craft` (simplicity-first code + surgical edits) and wove
  goal-driven-execution + think-before-coding into the gateway.

## 0.1.0 — Initial family
- Gateway + 7 skills: `question-framing`, `pre-analysis-plan`, `data-contracts`,
  `wrong-number-debugging`, `result-verification`, `causal-identification`,
  `analysis-review`. Three-language (R/Julia/Python). Supersedes the earlier
  single `validation-driven-analysis` skill.
