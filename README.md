# Causal Powers

**Superpowers for data analytics, causal inference, and econometrics.**

A Claude Code skill family that adapts the *discipline* of
[superpowers](https://github.com/obra/superpowers), whose name it borrows in
homage, to the failure modes specific to data work. In software the dangerous bug
is loud: a stack trace points near its cause. In empirical work it is **silent** —
the code runs clean and returns a confident, wrong answer. These skills make that
failure visible before it reaches a result.

> A number you computed but never validated is a guess wearing a lab coat.

## What makes it different

1. **Economic framing of mature, proven skills.** It adapts the disciplines proven in software engineering — contract-checked transforms, systematic debugging, specification before code, independent review — to the silent failures and judgment calls of empirical microeconomics.
2. **It grows into your data's domain.** Each iteration records what went wrong in a given project and surfaces it the next time the same step recurs, so the discipline grows more attuned to that dataset over time. The shared skills stay general; what accumulates is the project's own record of past mistakes.
3. **Built for day-to-day research, not one-shot answers.** Empirical projects run for weeks across many sessions. A small `docs/analysis/` state folder keeps current phase, decisions, artifacts, runs, and handoffs on disk, so it survives `/clear`, automatic compaction, and interruption without forcing every fresh session to reread one giant plan.
4. **Regression results stay current by construction.** The R/`fixest` helper fits, saves, and advances the matching outcome/result-family pointer in one call, while retaining the prior data, code, and result for recovery.

## Motivation

The most carefully designed agent skills today are built for **software engineering**, yet their organizing ideas are not specific to software:

- **Goal-driven execution** — state the success criterion, then loop until it is met; evidence before assertion ([superpowers](https://github.com/obra/superpowers); [Karpathy's notes](https://github.com/multica-ai/andrej-karpathy-skills)).
- **Human-in-the-loop gates** — surface a consequential decision for the user rather than settle it silently ([superpowers](https://github.com/obra/superpowers)).
- **Evolving** — skills that sharpen each time they run, recording what failed and folding it back in ([ECC](https://github.com/affaan-m/ecc)).
- **Planning** — a written plan that persists across sessions and resumes cleanly, treating the disk as working memory ([planning-with-files](https://github.com/othmanadi/planning-with-files)).

Each transfers naturally to **empirical microeconomics**, where the consequential failures are silent and the work divides into three pathways with distinct purposes: **reduced-form** analysis, which measures an effect present in the data; **structural** estimation, which recovers the primitives needed to simulate a counterfactual the data does not contain; and **predictive modeling**, which predicts, scores, ranks, or flags outcomes — with leakage-safe evaluation and a hard prediction-is-not-causation line.

Causal Powers therefore introduces no new methodology. It reorganizes these well-developed practices and refocuses them on microeconomic analysis, then adds the discipline the domain demands: identification before estimation, recovery before trust, and economic, not merely statistical, judgment.

## What you get

- **Catches the bugs that don't throw.** A join fans out and revenue triples; one `NA` poisons a mean; train/test overlap fakes a model metric; a control is post-treatment — every one a clean run. These skills make them loud **before** they reach a stakeholder.
- **A senior economist's instincts, not an RA's checklist.** Forms a prior on sign, magnitude, and mechanism before the data; reads every estimate in interpretable units and judges *economic*, not just statistical, significance; refuses a causal claim without a named design ("what's your experiment?").
- **Never changes the goal behind your back.** Dropping data, swapping a spec, "upgrading" the design mid-debug — each one stops and asks. You stay in control of the estimand, the sample, and the design; the agent loops autonomously *toward the agreed goal*, never past it.
- **Plans at two altitudes.** It pins the estimand before code (study altitude) *and* the small-step roadmap before a merge or a debug (task altitude) — the roadmap you approve first, not a dive.
- **Measured, not asserted.** Ships hook unit tests, a planted-silent-failure benchmark and field evals. Most skill libraries can't tell you whether they actually help; this one is instrumented (`scripts/test-moments.sh`, `scripts/run-behavioral-eval.py`, `scripts/run-field-eval.py`).

## How it is organized

Rules reach the model at fixed moments, through hooks, and not through skills it has to
choose to load. Field evals showed the skills almost never loaded and changed little when
they did; every measured change came from short texts delivered at a fixed event. So:

- **Always on**: a card of principles at session start (`hooks/session-context.md`).
- **At the first new script**: the author's voice and econometric standards, as a one-time deny.
- **At a run of code with new sample, construction or estimation choices**: a `referee`
  subagent reads the scripts in the background and returns the few rows worth pressing.
- **At the end of a turn**: the reply must carry a Choices I made table.
- **Depth on demand**: short reference files, read by path when a task needs them.
- **Typed by you**: six commands.

## Commands

| Command | What it does |
|---|---|
| `/causal-powers:roadmap` | Agree a short numbered plan for a task, with its open choices as one grid, before anything runs |
| `/causal-powers:referee` | Referee read of the whole pipeline behind a headline number |
| `/causal-powers:choices` | The Choices I made table for the work so far, read from the scripts that ran |
| `/causal-powers:check` | Verify numbers: reconcile to source, reproduce from a clean session, match text to exhibits. Runs only when you ask |
| `/causal-powers:voice` | Rewrite a script into the author's voice without changing what it computes |
| `/causal-powers:tidy` | Survey the repo, propose moves and renames, then offer a local commit |

## Reference files

Each is `skills/<name>/SKILL.md`, at most 1,500 words, with its rules in the first 200. Two
stay model-invocable (`descriptive-evidence`, `figure-craft`); the rest load only by path or
when you type `/causal-powers:<name>`.

| Reference | What it holds |
|---|---|
| `analysis-checkpoints` | What the model may decide alone and what goes to the user; restoring fixes; scope of a decision; batch runs |
| `analysis-review` | How to take review feedback; the review itself is the `referee` agent |
| `analysis-state-management` | The `docs/analysis/` records, resume and compaction, the opt-in regression registry |
| `causal-identification` | Order of work for difference-in-differences, the always-ask list, per-design diagnostics, presenting a design |
| `code-style` | The script voice in depth: R, Julia, Python, the parallel shapes, default-on improvements |
| `data-contracts` | Checks at data boundaries: the NA map, the join protocol, the check budget, the phase golden |
| `descriptive-evidence` | Comparability, the composition check, rates not counts, Table 1 |
| `figure-craft` | House theme and palette, black-and-white legibility, size and fonts, event-study plots, checking the PDF |
| `pre-analysis-plan` | What a plan locks before outcomes are seen; confirmatory and exploratory in the write-up |
| `predictive-modeling` | The Prediction Spec, deployment-matched splits, leakage checks, baseline first |
| `project-organization` | Folder layout, naming, tracked and ignored files, local commits at phase boundaries |
| `result-verification` | The three verification passes; only on request |
| `structural-estimation` | The model card, per-parameter identification, recovery at the estimate, counterfactuals that re-solve equilibrium |
| `wrong-number-debugging` | Bisecting a pipeline to the step where a number went wrong |

Retired in the reorganization: `using-causal-powers`, `question-framing`,
`executing-analysis-plans`, `data-preparation`, `analysis-craft`. Their content that was the
author's own moved into the roadmap command and the references above; the rest is in git
history. `scripts/lint-plugin.sh` holds the whole of `skills/` under 18,000 words.

## The hook layer and the agent

Inspired by [ECC](https://github.com/affaan-m/ecc)'s layered model and superpowers' own
hook, the hooks carry the rules and make long work resumable:

- **A SessionStart always-on block** (`hooks/session-start`) — the creed, the
  never-change-the-goal-behind-the-user's-back rule, the
  write-it-down-before-you-build rule (plan / spec / model card), the
  frame→approve→execute→verify spine, and a silent-failure + economist red-lines
  card — so the discipline is present by default, not contingent on a skill
  triggering. The same hook runs a **once-a-day update check** (a single fetch of
  the repo's `plugin.json` from raw.githubusercontent.com, cache-gated) and
  prints a one-line nudge when the installed version is stale; the
  `CAUSAL_POWERS_DISABLED_HOOKS` kill-switch disables it like any other hook.
- **A configurable language profile** (in that same always-on block) — sets the
  default language *by task*, correcting the LLM's reflex to reach for Python:
  **R** for analysis (cleaning with tidyverse/`dplyr`, descriptive evidence,
  reduced-form/causal, visualization with `ggplot2`, prediction), **Python** for
  web scraping, tooling, and deep learning (transformers/PyTorch), **Julia** for
  structural models. A default, not a rule — stated in the plan so you can
  redirect, never silently switched, and overridable per project
  (`docs/LESSONS.md`) or per user (memory).
- **Hooks at the moments a choice is made.** `hooks/session-start` and
  `hooks/subagent-context` also name the directory of the reference files, so the
  main model, a subagent or the referee can read one by path. `hooks/prompt-nudges` (`UserPromptSubmit`) adds a
  short rule when the user's own words ask to check numbers, say a number looks
  wrong, look up a date, or want a referee read; it ignores agent traffic and
  pasted blocks. When analysis code with sample, construction or estimation
  choices not seen before in the session is run, `hooks/script-voice` asks the
  main model to dispatch the `referee` agent in the background, and the Stop gate
  holds the reply until the referee has been dispatched and its rows are answered.
  Analysis code that is not a file (`Rscript -e`, `julia -e`, `python -c`, a heredoc
  or pipe into the interpreter, a script created by shell redirection) is denied when
  it reads data or holds a choice line: it goes in a temp script, written with the
  Write tool, so the same checks see it. A shell wrapper (`bash run.sh`, `sbatch`)
  counts as a run; wrappers are reserved for SLURM submissions.
- **A resumability hook** (`hooks/plan-resume`, `SessionStart` + `PreCompact`):
  reads `docs/analysis/index.yaml` and the records it names to resume at the next
  open phase/step, so a long cleaning or estimation effort survives `/clear` and
  auto-compaction instead of restarting — disk-as-RAM, after
  [planning-with-files](https://github.com/othmanadi/planning-with-files).
  Injected excerpts are length-capped and sanitized (analysis state is an
  injection surface).
- **A Stop gate** (`hooks/stop-gate`): when a turn wrote or ran analysis code and
  the reply has no "Choices I made" table, it blocks the stop once with the reason;
  never when already continuing from a block. Result verification stays strictly
  opt-in. All hooks honor a `CAUSAL_POWERS_DISABLED_HOOKS` env kill-switch
  (comma-separated hook names).
- **A reusable subagent** (`agents/`): `referee` (reads the scripts as an economics
  referee would: checks them against `docs/LESSONS.md`, looks up facts in the
  data, and returns at most five choices or silent defects to ask about, fix or
  disclose; it never recomputes the result or runs robustness).
- **Lessons-capture** (`docs/LESSONS.md`): the project's record of failures and of
  choices the user settled. The referee reads it on every audit, so a settled choice
  is not raised again.
- **Evals that measure both halves** (`evals/`, `scripts/`). *Does it fire?*
  `scripts/test-moments.sh` runs real-shaped payloads through the hooks
  (should-fire and shouldn't-fire lists for every choice pattern, card and
  nudge), and `scripts/test-budgets.sh` holds every injected text to a word
  and character budget. *Does it catch anything?*
  `scripts/run-behavioral-eval.py` A/Bs `claude -p` across **baseline / card /
  plugin** arms (the plugin arm installs the real hooks + skills into an
  isolated config; `--user-reply` adds the second turn that sign-off gates
  need) on tasks with
  planted silent failures (fan-out join, leakage, bad control, pre-trend
  violation, non-identified parameter, …), isolated from locally installed
  plugins, LLM-graded against per-scenario catch criteria
  (`evals/behavioral/README.md`).

## Requirements

- [Claude Code](https://docs.claude.com/en/docs/claude-code) with plugin support —
  or **[Codex](https://developers.openai.com/codex/skills)** / **[OpenCode](https://opencode.ai)** /
  any agent that reads `SKILL.md` skills + `AGENTS.md` (see [On Codex](#on-codex-and-other-agents)
  and [On OpenCode](#on-opencode) below).
- The hooks (the always-on block, the prompt nudges, and the
  `docs/analysis` resumability hook) need **Claude Code v2.1+**, which auto-loads
  `hooks/hooks.json` from installed plugins. Everything else (skills, agents) works
  on any plugin-capable version.
- The skills are language-agnostic guidance for **R, Julia, and Python** — no
  packages are installed; you use the idioms native to your stack.

## Install

From inside Claude Code:

```text
/plugin marketplace add lancegui/causal-powers
/plugin install causal-powers@causal-powers
```

Then **restart Claude Code** so the hooks load. That's it — for any data,
analysis, or econometrics work the skills now trigger automatically, the always-on
discipline card is injected at the start of each session, and the chain propels
itself from framing through verification.

### Update / uninstall

```text
/plugin update causal-powers@causal-powers
/plugin uninstall causal-powers@causal-powers
```

### From source (local development)

```bash
git clone https://github.com/lancegui/causal-powers
# then, inside Claude Code:
#   /plugin marketplace add /absolute/path/to/causal-powers
#   /plugin install causal-powers@causal-powers
```

## On Codex (and other agents)

The skills are plain `SKILL.md` files with `name` + `description` frontmatter —
**the same format Codex uses** — so they load and trigger natively (off the
`description`, or by explicit `$<skill-name>`). Codex compatibility ships in the
repo: a Codex manifest (`.codex-plugin/plugin.json`), an `AGENTS.md` that carries
the always-on discipline (Codex has no SessionStart hook; it's a real file, kept
byte-identical to `hooks/session-context.md` by a CI check), and a tool-mapping
reference ([`docs/platforms/codex-tools.md`](docs/platforms/codex-tools.md)).

### Built-in installer (copy-paste)

One command installs the skills into a directory Codex scans (`~/.agents/skills`
for user scope, per the [Codex skills docs](https://developers.openai.com/codex/skills))
**and** installs the always-on discipline as a managed block in your
`~/.codex/AGENTS.md` — then restart Codex:

```bash
curl -fsSL https://raw.githubusercontent.com/lancegui/causal-powers/main/scripts/install-codex.sh | bash
```

Project scope instead (checked into one repo, for your team — installs to
`<repo>/.agents/skills` and the repo-root `AGENTS.md`):

```bash
curl -fsSL https://raw.githubusercontent.com/lancegui/causal-powers/main/scripts/install-codex.sh | bash -s -- --project .
```

The installer is **idempotent** — re-run any time to update (it pulls a cached
clone and re-copies), and `--uninstall` cleanly removes the skills and the managed
block, leaving the rest of your `AGENTS.md` untouched. From a local clone:
`./scripts/install-codex.sh` (add `--project DIR` or `--uninstall`). Requires
`bash`, `git`, `python3`. (Prefer in-app install? Codex's own `$skill-installer`
and `/plugins` directory also work — see the
[Codex plugins docs](https://developers.openai.com/codex/plugins) — but you'd then
add `AGENTS.md` to your project root yourself for the always-on discipline.)

**What changes on Codex:** the `hooks/` (always-on injection, prompt nudges,
`docs/analysis` resumability) are Claude-Code-only. On Codex the
discipline lives in `AGENTS.md`, skills trigger off their descriptions natively,
the subagent fan-out uses `spawn_agent` (or degrades to inline — enable
`[features] multi_agent = true` in `~/.codex/config.toml`), and you maintain
`docs/analysis/index.yaml` plus its named records yourself (flush them before
compacting). Full mapping in
[`codex-tools.md`](docs/platforms/codex-tools.md).

## On OpenCode

[OpenCode](https://opencode.ai) auto-discovers `SKILL.md` skills and reads
`AGENTS.md` natively, so Causal Powers works with **no new manifest** — it scans
`.agents/skills/`, `.claude/skills/`, and `.opencode/skills/` (plus their `~/`
globals), which is exactly where the installer below puts the skills, and it loads
the always-on discipline from the repo-root `AGENTS.md` or the global
`~/.config/opencode/AGENTS.md` ([OpenCode skills](https://opencode.ai/docs/skills/) ·
[rules](https://opencode.ai/docs/rules/)).

The same installer serves OpenCode — pass `--opencode` (the only difference from
Codex is the user-scope `AGENTS.md` path):

```bash
curl -fsSL https://raw.githubusercontent.com/lancegui/causal-powers/main/scripts/install-codex.sh | bash -s -- --opencode
```

Project scope is **agent-agnostic** — `--project .` installs skills to
`<repo>/.agents/skills` and the discipline to the repo-root `AGENTS.md`, both of
which OpenCode reads, so the plain `--project` command above works for OpenCode
too. Re-run to update; `--uninstall --opencode` cleanly removes it.

**What changes on OpenCode:** like Codex, the `hooks/` are Claude-Code-only — the
discipline lives in `AGENTS.md`, skills trigger off their descriptions natively
(exposed through OpenCode's `skill` tool), the subagent fan-out uses the `task`
tool (or degrades to inline), and you maintain `docs/analysis/index.yaml` plus
its named records yourself. Full mapping in
[`opencode-tools.md`](docs/platforms/opencode-tools.md).

## How it's organized

```
causal-powers/
├── skills/        # 14 reference files and 6 typed commands; plain SKILL.md — also Codex-native
├── agents/        # referee
├── hooks/         # Claude Code: always-on card, write/run hook, Stop gate, prompt nudges, plan resumability; texts in hooks/text/
├── evals/         # behavioral/ (planted-silent-failure benchmark) · field/ (field evals on realistic requests)
├── scripts/       # test-*.sh and lint-plugin.sh (hook tests, budgets, lint) · run-behavioral-eval.py · run-field-eval.py · install-codex.sh
├── docs/          # LESSONS.md template + dated design & measurement notes
├── AGENTS.md      # always-on discipline for Codex / other agents; kept synced with hooks/session-context.md
├── .codex-plugin/   # Codex plugin manifest
└── .claude-plugin/  # Claude Code plugin + marketplace manifests
```

## Contributing & feedback

Issues and PRs welcome. This is opinionated by design — it encodes one senior
microeconomist's instincts, reduced-form and structural — so if you disagree with
a default, open an issue and make the case.

## Credits

Built on ideas from [superpowers](https://github.com/obra/superpowers),
[Andrej Karpathy's notes](https://github.com/multica-ai/andrej-karpathy-skills),
[ECC](https://github.com/affaan-m/ecc), and
[planning-with-files](https://github.com/othmanadi/planning-with-files).

## License

[MIT](LICENSE) © Lance Gui
