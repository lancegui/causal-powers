# Causal Powers

**An economist's discipline for data analysis, causal inference and econometrics, delivered to the model at the moment a choice is made.**

A plugin for [Claude Code](https://docs.claude.com/en/docs/claude-code), in R, Julia and Python. The name is a homage to [superpowers](https://github.com/obra/superpowers).

In software the dangerous bug is loud: a stack trace points near its cause. In empirical work it is silent. The code runs clean and returns a confident, wrong number: a join fans out and revenue triples, a filter chosen for one figure leaks into the next table, a missing quarter becomes a zero. And the choices that move a headline (who is in the sample, how a measure is built, what is compared) get made by the agent on the way through and reported as settled.

Causal Powers does two things about that. It makes the agent **ask before it uses an open choice** that a referee would question, and it makes every reply that ships a number **show every choice the code made**, defaults included.

![The flow: each rule arrives at the moment its choice is made](docs/flow.svg)

## What you see in a session

- **A roadmap before a multi-step task.** A short numbered plan, with the open choices in one grid (options, what each does to the headline, a recommendation), agreed before anything runs.
- **Questions where the choice is yours.** The comparison group, dropped rows, weights, the event date, controls that could respond to treatment, a missing row versus a zero. Each comes with numbers under the alternatives.
- **Scripts in a lab-notebook voice.** Flat, top to bottom, explicit join keys, bare checks at each load and join, no assert batteries.
- **A referee read.** When code with new sample, construction or estimation choices runs, a `referee` agent reads the scripts in the background and returns at most five rows to ask about, fix or disclose.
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

Inside Claude Code:

```text
/plugin marketplace add lancegui/causal-powers
/plugin install causal-powers@causal-powers
```

Restart Claude Code so the hooks load. Nothing else to configure: the rules arrive on their own during data work.

```text
/plugin update causal-powers@causal-powers      # update, then restart
/plugin uninstall causal-powers@causal-powers
```

Requires Claude Code v2.1 or later, which loads `hooks/hooks.json` from an installed plugin. No packages are installed; the guidance uses the idioms of your own stack. For Codex, OpenCode and Copilot see [Other agents](#other-agents).

## Commands

Typed by you. The model does not invoke them on its own.

| Command | What it does |
|---|---|
| `/causal-powers:roadmap` | Agree a short numbered plan for a task, with its open choices as one grid, before anything runs |
| `/causal-powers:referee` | Referee read of the whole pipeline behind a headline number |
| `/causal-powers:choices` | The Choices I made table for the work so far, read from the scripts that ran |
| `/causal-powers:check` | Verify numbers: reconcile to source, reproduce from a clean session, match text to exhibits |
| `/causal-powers:voice` | Rewrite a script into the house voice without changing what it computes |
| `/causal-powers:tidy` | Survey the repo, propose moves and renames, then offer a local commit |

## How it works

Rules reach the model at fixed moments, through hooks, and not through skills it has to choose to load. Field evals on realistic requests showed the skills loaded in about 3 of 124 sessions and changed little when they did. Every measured change in behavior came from a short text delivered at a fixed event. Version 1.0 is organized around that finding.

| Moment | What reaches the model | Hook |
|---|---|---|
| Session start, resume, compaction | The card of principles (898 words) and the index of reference files; the state of the work from `docs/analysis/index.yaml` | `session-start`, `plan-resume` |
| You type a request | One short rule when your own words ask to check numbers, say a number looks wrong, ask for a looked-up date, or ask for a referee read. Pasted text and agent traffic are ignored | `prompt-nudges` |
| The first new script in each language | The write is refused once; the reason carries the script voice, the econometric standards and "ask before an open choice". The retry passes. Edits are never refused | `script-voice` |
| Analysis code is run | If it holds choices not seen before in the session, the main model is asked to dispatch the referee in the background | `script-voice` |
| Inline analysis code (`Rscript -e`, `python -c`, a heredoc into the interpreter) | Refused when it reads data or holds a choice: the code goes in a script file so it can be read | `script-voice` |
| The first web search or scraper run; the first `git commit` | The acquisition rules (define the universe, count each source, never call a search complete); the commit rules (no raw data, no secrets, push is your call) | `script-voice` |
| A subagent starts | Return an open choice to the dispatcher; return every candidate for a looked-up fact; report the Choices table | `subagent-context` |
| The reply | Held once if the referee has not reported, or if code ran and the reply has no Choices I made table | `stop-gate` |

Every hook honors a kill switch, `CAUSAL_POWERS_DISABLED_HOOKS`, a comma-separated list of hook names. `session-start` also checks once a day whether a newer version is published and says so in one line.

### The referee

`agents/referee.md` reads an analysis the way a referee at an economics journal reads a paper: not "is the code clean" but "why that choice, and would the number survive the other one". It reads the scripts cold, checks them against `docs/LESSONS.md`, looks up facts in the data read-only, and returns at most five rows, each marked ask, fix or disclose. It never edits, re-estimates, runs robustness or picks an option for you. The main model answers every row before it reports.

### Reference files

Depth on demand. Each is `skills/<name>/SKILL.md`, at most 1,500 words, with its rules in the first 200. Two stay model-invocable (`descriptive-evidence`, `figure-craft`); the rest are read by path when a task needs them, or typed as `/causal-powers:<name>`.

| Reference | What it holds |
|---|---|
| `analysis-checkpoints` | What the model may decide alone and what goes to you; fixes that move a seen number; the scope of a decision; batch runs |
| `analysis-review` | How to take review feedback; the review itself is the `referee` agent |
| `analysis-state-management` | The `docs/analysis/` records, resume and compaction, the opt-in regression registry |
| `causal-identification` | Order of work for difference-in-differences, the always-ask list, per-design diagnostics, presenting a design |
| `code-style` | The script voice in depth: R, Julia, Python, the parallel shapes, default-on improvements |
| `data-contracts` | Checks at data boundaries: the NA map, the join protocol, the check budget, large sources in a lazy engine |
| `descriptive-evidence` | Comparability, the composition check, rates not counts, Table 1 |
| `figure-craft` | House theme and palette, black-and-white legibility, size and fonts, event-study plots, checking the PDF |
| `pre-analysis-plan` | What a plan locks before outcomes are seen; confirmatory and exploratory in the write-up |
| `predictive-modeling` | The Prediction Spec, deployment-matched splits, leakage checks, baseline first |
| `project-organization` | Folder layout, naming, tracked and ignored files, local commits at phase boundaries |
| `result-verification` | The three verification passes; only on request |
| `structural-estimation` | The model card, per-parameter identification, recovery at the estimate, counterfactuals that re-solve equilibrium |
| `wrong-number-debugging` | Bisecting a pipeline to the step where a number went wrong |

## The author's standards

The plugin is opinionated by design: it carries one empirical microeconomist's standing answers, so the model does not ask about them and does not improvise them.

**Never asked.** Cluster where treatment is assigned. Area outcomes as rates per 100,000, in levels. For difference-in-differences: raw trends first, the stacked design under staggered adoption, BJS imputation for the headline.

**Always asked, unless a project record settles it.** The comparison group. Dropped rows, of any number. Weights. The event date, enacted or effective. Controls that could respond to treatment. A missing row or a zero, once per source.

**Language by task.** R for cleaning, description, reduced form, figures and prediction. Python for scraping, tooling and deep learning. Julia for structural models. Stated in the plan, never silently switched.

If your standards differ, they live in three short files: `hooks/session-context.md` (the card), `hooks/text/author-standards.md` and `hooks/text/voice-*.md`. Fork and edit them, or override per project in `docs/LESSONS.md`.

## Project records

Empirical projects run for weeks across many sessions and, often, several agents. Two things live in your project, not in the plugin:

- **`docs/analysis/`** holds the state of the work: `index.yaml` (active phase, next action), `decisions.yaml` (each decision with its reason and its scope), and one small file per phase. A fresh session reads the index and resumes; nothing depends on rereading a long plan. A decision made for one figure is not reused for another output without asking.
- **`docs/LESSONS.md`** holds what went wrong in this project and what you ruled. The model consults it at the start, before a join and before reporting, and the referee reads it on every audit, so a settled choice is not raised again.

An opt-in regression registry for R (`skills/analysis-state-management/scripts/save-regression-result.R`) fits and records a `fixest` result in one call, keeping the build file's hash, the estimation frame's hash and row count, the coefficient table and the standard-error type.

## Other agents

The hooks, the referee dispatch and the Stop gate are Claude Code mechanisms. On **Codex**, **OpenCode** and **GitHub Copilot**, what carries over is the card, as `AGENTS.md`, and the reference files and commands, as plain `SKILL.md` files. The rules that hooks deliver on Claude Code are not delivered there; the card tells the agent to read `code-style` before its first script and to keep `docs/analysis/` current itself.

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

The plugin is instrumented, and its design follows what the measurements showed.

- **Does each hook fire, and only when it should?** `scripts/test-moments.sh` runs 235 cases of real-shaped payloads through the hooks. `scripts/test-budgets.sh` holds every injected text to a word and character budget. `scripts/lint-plugin.sh` fails on a sentence repeated across files, a reference over 1,500 words, or `skills/` over 18,000 words.
- **Does it change what the agent does?** `scripts/run-field-eval.py` runs realistic requests in a small project and grades the tool trace and the files left on disk, never the agent's own summary. Suites: a looked-up fact with several candidate dates, a hidden construction choice, an inherited decision reused outside its scope, building a universe from outside sources, a referee read of a difference-in-differences. Cases and results: [`evals/field/README.md`](evals/field/README.md) and each suite's README.
- **Does it catch a planted failure?** `scripts/run-behavioral-eval.py` compares baseline, card and plugin arms on tasks with a planted silent failure (a fan-out join, leakage, a bad control, a pre-trend violation, a parameter that is not identified). See [`evals/behavioral/README.md`](evals/behavioral/README.md).

One matched example from the field evals, the same request before and after the write-time hook (Opus, one run per cell): the script went from 127 lines with 11 `stopifnot` calls and a 12-line header docblock to 98 lines with none of either and bare checks after each join, and the Choices table went from 3 rows to 10.

What is not yet measured is stated where it applies. The eval runs are small (often one to three runs per cell), most are on Opus, and long sessions are only partly covered.

## Repository layout

```
causal-powers/
├── hooks/            # the hooks, the card (session-context.md) and every injected text (hooks/text/)
├── agents/           # referee
├── skills/           # 14 reference files and 6 typed commands
├── evals/            # behavioral/ (planted silent failures) and field/ (realistic requests)
├── scripts/          # hook tests, budgets, lint, eval runners, install-codex.sh
├── docs/             # LESSONS.md template, platform notes, dated design and measurement notes
├── AGENTS.md         # the card, for agents that read AGENTS.md (a link to hooks/session-context.md)
├── .claude-plugin/   # Claude Code plugin and marketplace manifests
└── .codex-plugin/    # Codex plugin manifest
```

The notes under `docs/` and `docs/plans/` are dated records of how the design got here. Where one disagrees with this README, the README and the code are current. Release history: [`CHANGELOG.md`](CHANGELOG.md).

## Contributing and feedback

Issues and pull requests are welcome. If you disagree with a default, open an issue and make the case, ideally with a session where it went wrong: the rules here were each added for a failure that happened.

## Credits

Built on ideas from [superpowers](https://github.com/obra/superpowers) (hooks that make a discipline present by default, human-in-the-loop gates), [Andrej Karpathy's notes](https://github.com/multica-ai/andrej-karpathy-skills) (state the success criterion, evidence before assertion), [ECC](https://github.com/affaan-m/ecc) (layered hooks, learning from what failed) and [planning-with-files](https://github.com/othmanadi/planning-with-files) (the disk as working memory).

## License

[MIT](LICENSE) © Lance Gui
