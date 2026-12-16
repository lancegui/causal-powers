# Causal Powers

**An economist's discipline for data analysis, causal inference and econometrics, delivered to the model at the moment a choice is made.**

A plugin for [Claude Code](https://docs.claude.com/en/docs/claude-code) and [Codex](https://developers.openai.com/codex/), in R, Julia and Python. The name is a homage to [superpowers](https://github.com/obra/superpowers).

In software the dangerous bug is loud: a stack trace points near its cause. In empirical work it is silent. The code runs clean and returns a confident, wrong number: a join fans out and revenue triples, a filter chosen for one figure leaks into the next table, a missing quarter becomes a zero. And the choices that move a headline (who is in the sample, how a measure is built, what is compared) get made by the agent on the way through and reported as settled.

Causal Powers does two things about that. It makes the agent **ask before it uses an open choice** that a referee would question, and it makes every reply that ships a number **show every choice the code made**, defaults included.

![The flow: each rule arrives at the moment its choice is made](docs/flow.svg)

## What you see in a session

- **A roadmap before a multi-step task.** A short numbered plan, with the open choices in one grid (options, what each does to the headline, a recommendation), agreed before anything runs.
- **Questions where the choice is yours.** The comparison group, dropped rows, weights, the event date, controls that could respond to treatment, a missing row versus a zero. Each comes with numbers under the alternatives.
- **Scripts in a lab-notebook voice.** Flat, top to bottom, explicit join keys, bare checks at each load and join, no assert batteries.
- **A referee read.** When code with new sample, construction or estimation choices runs, a `referee` agent reads the scripts in the background and returns the always-asked choices the code touched plus at most five more rows, each to ask about, fix or disclose.
- **A Choices I made table** under every result:

  | Choice | Used | Main alternative | Headline under it |
  |---|---|---|---|
  | What is averaged | all pharmacy-quarters, pooled: 665 g | one mean per pharmacy | 517 g |
  | Rows dropped | none | quarters under 100 g | 720 g |
  | Missing quarters | not observed | counted as zero | not run |
  | Join | many-to-one on `pharmacy_id`, 0 unmatched | none | same |

  (Rows from a field-eval fixture: average quarterly shipments for independent pharmacies.)

- **Verification only when you ask.** Reconciling to source and reproducing from a clean session run on request, never on their own.

## Install

### Claude Code

```text
/plugin marketplace add lancegui/causal-powers
/plugin install causal-powers@causal-powers
```

Restart Claude Code so the hooks load. Nothing else to configure: the rules arrive on their own during data work.

```text
/plugin update causal-powers@causal-powers      # update, then restart
/plugin uninstall causal-powers@causal-powers
```

Requires Claude Code v2.1 or later, which loads `hooks/hooks.json` from an installed plugin.

### Codex

Use the local Codex CLI with Bash and Python 3. From a checkout of this version, run

```bash
codex plugin marketplace add "$PWD"
codex plugin add causal-powers@causal-powers
```

Review the plugin hooks in `/hooks` or **Settings → Hooks**, then start a fresh session. Codex requires your trust before the hooks run. For a named referee, run `bash scripts/install-codex.sh --referee-only` from the same checkout. The plugin also carries the referee brief for use without the named role.

You can use both clients on the same project. Each reads the shared project records. Each has its own installation, hook state and permissions. See [Codex setup and limits](docs/platforms/codex-tools.md) for updates, hosted search, cloud orchestration and the skills-only option.

## Commands

Type these commands yourself. In the Codex plugin use `$` in place of `/`, for example `$causal-powers:roadmap update Figure 3`.

| Command | What it does |
|---|---|
| `/causal-powers:roadmap` | Agree a short numbered plan for a task, with its open choices as one grid, before anything runs |
| `/causal-powers:referee` | Referee read of the whole pipeline behind a headline number; also how to settle a coauthor's or a journal's critique |
| `/causal-powers:choices` | The Choices I made table for the work so far, read from the scripts that ran |
| `/causal-powers:check` | Verify numbers: reconcile to source, reproduce twice from a clean session, match text to exhibits |
| `/causal-powers:voice` | Rewrite a script into the house voice without changing what it computes |
| `/causal-powers:tidy` | Survey the repo, propose moves and renames, then commit the applied moves locally |
| `/causal-powers:diagnose` | Find what went wrong with the plugin in a session, with transcript lines as evidence. Claude Code only |
| `/causal-powers:consolidate` | Check `docs/LESSONS.md` against later rulings, retired work and repetition; propose the few lines to change, then wait |

## How it works

Both clients use the same card, references and research rules. Claude Code loads `hooks/hooks.json`. Local Codex loads `hooks/codex.json` and translates patch and tool events into the shared checks.

| Moment | What reaches the model | Hook |
|---|---|---|
| Session start, `/clear`, compaction | The card of principles and the index of reference files | `session-start` |
| The same, and a resumed session | The state of the work from `docs/analysis/`: active phase, next action, the latest decision, the roadmap approval if one is recorded, and any decision id used twice | `plan-resume` |
| You type a request | One short rule when your own words ask to check numbers, say a number looks wrong, ask for a looked-up date, ask for a referee read, or ask what went wrong with the plugin in a session. Pasted text and agent traffic are ignored | `prompt-nudges` |
| The first new script in each language | The write is refused once; the reason carries the script voice and "ask before an open choice", and for R and Julia the econometric standards. The retry passes. Edits are never refused | `script-voice` |
| Analysis code is run | If it holds choices not seen before in the session, the main model is asked to dispatch the referee in the background. A request left unanswered comes back with the next run. More such code run later in the same turn joins the request; if the referee was already dispatched, one more read is asked for. On Claude Code, if the model was asked, dispatched nothing and starts another run, that run is refused once. What counts as a run is defined once, in `hooks/text/code-patterns` | `script-voice` |
| Inline analysis code (`Rscript -e`, `python -c`, a heredoc into the interpreter) | Refused when it reads data or holds a choice (Python only when it names a data library): the code goes in a script file so it can be read | `script-voice` |
| First web search, download or scraper run, first `git commit` | Acquisition rules and commit rules. Codex gives hosted-search guidance at session start because hosted search has no local hook | `script-voice`, `session-start` |
| A subagent starts | Return an open choice to the dispatcher; return every candidate for a looked-up fact; report the Choices table | `subagent-context` |
| The reply | Three holds, each at most once per prompt you type: a requested referee read was not dispatched; code with new choices ran after the dispatch and no second read followed; or analysis code ran and the reply has no Choices I made table and does not end in a question | `stop-gate`, `codex.py` |

On Claude Code each check, silent ones included, adds one line to a log under `~/.causal-powers/log/`. Type `/causal-powers:diagnose trace` to see the session's checks in order: when each ran, what it asked, and what the model did next. The log stays on your machine and quotes file names and commands. `CAUSAL_POWERS_DISABLED_HOOKS=hook-log` turns it off.

Every hook honors a kill switch, `CAUSAL_POWERS_DISABLED_HOOKS`, a comma-separated list of hook names. On Claude Code, `session-start` also checks once a day whether a newer version is published.

### The referee

`agents/referee.md` reads an analysis the way a referee at an economics journal reads a paper: not "is the code clean" but "why that choice, and would the number survive the other one". It reads the scripts cold, checks them against `docs/LESSONS.md` and `docs/analysis/decisions.yaml`, looks up facts in the data read-only, and returns the always-asked choices the code touched plus at most five more rows, each marked ask, fix or disclose. It never edits, re-estimates, runs robustness or picks an option for you. The main model answers every row before it reports.

### Reference files

Depth on demand. Each is `skills/<name>/SKILL.md`, at most 1,500 words, with its rules in the first 200. Two stay model-invocable (`descriptive-evidence`, `figure-craft`); the rest are read by path when a task needs them, or typed as `/causal-powers:<name>`.

| Reference | What it holds |
|---|---|
| `analysis-checkpoints` | What the model may decide alone and what goes to you; fixes that move a seen number; the scope of a decision; batch runs |
| `analysis-state-management` | The `docs/analysis/` records (index, decisions, one phase file per task, the phase golden), resume and compaction, the optional regression registry |
| `causal-identification` | Order of work for difference-in-differences, the always-ask list, per-design diagnostics, presenting a design |
| `code-style` | The script voice in depth: R, Julia, Python, the parallel shapes, default-on improvements |
| `data-contracts` | Checks at data boundaries: the NA map, the join protocol, the check budget, large sources in a lazy engine |
| `descriptive-evidence` | Comparability, the composition check, rates not counts, Table 1 |
| `figure-craft` | House theme and palette, black-and-white legibility, size and fonts, event-study plots, checking the PDF |
| `pre-analysis-plan` | What a plan locks before outcomes are seen; confirmatory and exploratory in the write-up |
| `predictive-modeling` | The Prediction Spec, deployment-matched splits, leakage checks, baseline first |
| `project-organization` | Folder layout, naming, tracked and ignored files, local commits at phase boundaries |
| `result-verification` | The three verification passes and the report table; only on request |
| `structural-estimation` | The model card, per-parameter identification, recovery at the estimate, counterfactuals that re-solve equilibrium |
| `wrong-number-debugging` | Bisecting a pipeline to the step where a number went wrong |

## When something goes wrong

Sometimes a session misbehaves: a rule never arrived, the referee was asked for and never ran, a reply shipped a number with no Choices I made table, or the model left the agreed plan. Type `/causal-powers:diagnose`, or ask "what went wrong with causal powers in this session". For an earlier session, name it by id or path.

The command agrees a problem statement with you first. It then reads the session transcript and builds a timeline with no model call: for each prompt you typed, which hook text arrived, what was refused or held, which scripts were written and run, whether the referee was dispatched and reported, and whether the reply carried the table. Where the complaint needs reading, it dispatches up to four analysts (choices, plan, numbers already seen, conflicting instructions). Every finding cites a transcript line. The report says whether the plugin was involved and stops there; a fix is proposed only when you ask for one after reading it.

The report and timeline are written under `~/.causal-powers/diagnose/`, outside your repository, because they quote your project. Claude Code transcripts only in this version.

## The author's standards

The plugin is opinionated by design: it carries one empirical microeconomist's standing answers, so the model does not ask about them and does not improvise them.

**Never asked.** Cluster where treatment is assigned. Area outcomes as rates per 100,000, in levels. For difference-in-differences: raw trends first, the stacked design under staggered adoption, BJS imputation for the headline.

**Always asked, unless a project record settles it.** The comparison group. Dropped rows, of any number. Weights. The event date, enacted or effective. Controls that could respond to treatment. A missing row or a zero, once per source.

**Language by task.** R for cleaning, description, reduced form, figures and prediction. Python for scraping, tooling and deep learning. Julia for structural models. Stated in the plan, never silently switched.

If your standards differ, they live in three short files: `hooks/session-context.md` (the card), `hooks/text/author-standards.md` and `hooks/text/voice-*.md`. Fork and edit them, or override per project in `docs/LESSONS.md`.

## Project records

Empirical projects run for weeks across many sessions and, often, several agents. Two things live in your project, not in the plugin:

- **`docs/analysis/`** holds the state of the work: `index.yaml` (active phase, next action), `decisions.yaml` (each decision with its reason and its scope), one small file per task (the agreed roadmap and each output's choices), and one golden per phase (its headline numbers). A fresh session reads the index and resumes; nothing depends on rereading a long plan. An entry in `decisions.yaml` is your ruling only when it carries `user_words`, your quote or where you said it; without that it is the analyst's note and the choice is still open. Agreeing to a roadmap is recorded the same way. A decision made for one figure is not reused for another output without asking. A number in the golden carries its unit, its population, its as-of and its script, so a later count that differs is shown beside it with what changed, never as a correction.
- **`docs/LESSONS.md`** holds what went wrong in this project, what was tried and why the work changed direction, and what you ruled. The model consults it at the start, before a join and before reporting, and the referee reads it on every audit, so a settled choice is not raised again. A ruling is written once: in `decisions.yaml` when the project has one, here otherwise. `/causal-powers:consolidate` reads the file against the ledger. It lists the notes a later ruling overtook, the notes about scripts or estimators the project no longer has, and the repeats, and proposes the few lines to change. It rewords and deletes nothing, asks before merging two rulings, and copies the full file to `docs/archive/` before it writes.

An opt-in regression registry for R (`skills/analysis-state-management/scripts/save-regression-result.R`) fits and records a `fixest` result in one call, keeping the build file's hash, the estimation frame's hash and row count, the coefficient table and the standard-error type.

## Skills-only installation and other agents

For Codex without trusted plugin hooks, OpenCode and GitHub Copilot, the card and plain `SKILL.md` files provide a fallback. Use just one install method per client to avoid duplicate guidance.

One installer serves Codex and OpenCode. It copies `skills/` into the directory the agent scans and writes the card as a managed block in `AGENTS.md`:

```bash
# Codex, user scope
curl -fsSL https://raw.githubusercontent.com/lancegui/causal-powers/main/scripts/install-codex.sh | bash
# OpenCode, user scope
curl -fsSL https://raw.githubusercontent.com/lancegui/causal-powers/main/scripts/install-codex.sh | bash -s -- --opencode
# one repository, either agent
curl -fsSL https://raw.githubusercontent.com/lancegui/causal-powers/main/scripts/install-codex.sh | bash -s -- --project .
```

Re-run it to update; `--uninstall` removes the skills and the managed block and leaves the rest of your `AGENTS.md` alone. From a clone: `./scripts/install-codex.sh` (`--symlink` keeps the skills live). It needs `bash`, `git` and `python3`. What differs on each agent: [Codex](docs/platforms/codex-tools.md), [OpenCode](docs/platforms/opencode-tools.md), [Copilot](docs/platforms/copilot-tools.md).

## Evidence

The plugin is instrumented, and its design follows what the measurements showed. Eval runs keep full session transcripts, so they stay local; each number below says what was counted and names the published file that reports it.

- **Does each hook fire, and only when it should?** `scripts/test-moments.sh` exercises the shared hooks and `scripts/test-stop-gate.sh` the two holds on a reply. `scripts/test-codex-hooks.py` and `scripts/test-codex-patch.py` replay Codex events. `scripts/test-codex-plugin.py` tests a clean install with the local CLI. `scripts/test-diagnose.py` runs the diagnose timeline on made-up sessions. `scripts/test-hook-log.py` checks the hook log and that logging leaves each hook's output unchanged. `scripts/test-budgets.sh` checks text budgets and `scripts/lint-plugin.sh` checks the references and generated Codex files. None of these calls a model.
- **Does it change what the agent does?** `scripts/run-field-eval.py` runs realistic requests in a small project. Eight suites: a looked-up fact with several candidate dates, the script voice, asking before an open normalization, an event table from raw records, a hidden construction choice, choices the card never names, a referee read of a difference-in-differences, and building a universe from outside sources. Each cell is graded on its outcome by the suite and on mechanism by `scripts/grade-mechanism.py`, which reads the session with the timeline `/causal-powers:diagnose` uses. Cases and results: [`evals/field/README.md`](evals/field/README.md) and each suite's README. A failure in a real session is recorded in [`evals/incidents.tsv`](evals/incidents.tsv), and `evals/field/_template/` turns one into a cell.
- **Does it catch a planted failure?** `scripts/run-behavioral-eval.py` compares baseline, card and plugin arms on 31 scenarios (10 planted silent failures, 9 under pressure, 4 on doctrine, 8 named threats). They were last run on 2026-08-24, before 1.0, and have not been rerun since. See [`evals/behavioral/README.md`](evals/behavioral/README.md).

Why the rules arrive by hook: in the plugin-arm field cells run on 12 and 13 December 2026 before 22:00 (124 cells, one run of one request each), the model loaded the `code-style` skill in 3.

One matched example, reported in `evals/field/README.md` (Opus, one run per arm): the same request before and after the write-time hook went from a 127-line script with 11 `stopifnot` calls and a header docblock to 98 lines with none of either and bare checks after each join, and the Choices table went from 3 rows to at least 9. One run per arm is an example, not an estimate.

What is not yet measured is stated where it applies. Field runs are small (one to three per cell). Of the 158 Claude Code field cells run from 12 to 15 December 2026, 76 ran on Opus, 78 on Fable and 4 on Sonnet; most ran on copies of the plugin older than 1.0, and long sessions are only partly covered.

## Repository layout

```
causal-powers/
├── hooks/            # the hooks, the card (session-context.md) and every injected text (hooks/text/)
├── agents/           # referee
├── codex/agents/     # generated Codex role for the same referee
├── skills/           # 13 reference files and 8 typed commands
├── evals/            # behavioral/ (planted silent failures), field/ (realistic requests), incidents.tsv
├── scripts/          # hook tests, budgets, lint, eval runners, install-codex.sh
├── docs/             # LESSONS.md template, platform notes, the flow picture
├── AGENTS.md         # the card, for agents that read AGENTS.md (a link to hooks/session-context.md)
├── .claude-plugin/   # Claude Code plugin and marketplace manifests
└── .codex-plugin/    # Codex plugin manifest
```

Release history: [`CHANGELOG.md`](CHANGELOG.md).

## Contributing and feedback

Issues and pull requests are welcome. If you disagree with a default, open an issue and make the case, ideally with a session where it went wrong: the rules here were each added for a failure that happened.

## Credits

Built on ideas from [superpowers](https://github.com/obra/superpowers) (hooks that make a discipline present by default, human-in-the-loop gates), [Andrej Karpathy's notes](https://github.com/multica-ai/andrej-karpathy-skills) (state the success criterion, evidence before assertion), [ECC](https://github.com/affaan-m/ecc) (layered hooks, learning from what failed) and [planning-with-files](https://github.com/othmanadi/planning-with-files) (the disk as working memory).

## License

[MIT](LICENSE) © Lance Gui
