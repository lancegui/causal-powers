# Causal Powers on OpenCode

Causal Powers is built for Claude Code, where hooks deliver each rule at a fixed
moment. OpenCode runs none of those hooks, so this page says what carries over,
what does not, and which OpenCode tool stands in for each Claude Code tool the
files name.

## What the installer puts where

`scripts/install-codex.sh --opencode` copies `skills/` to
`~/.config/opencode/skills` and writes the card, `hooks/session-context.md`, as a
managed block in `~/.config/opencode/AGENTS.md`. With `--project .` it writes
`<repo>/.agents/skills` and `<repo>/AGENTS.md`, which OpenCode also reads. The
block ends with the absolute path of the installed skills directory.

## What carries over

- **The card.** OpenCode combines the repo-root `AGENTS.md` and the global one
  at session start: the principles, the author's standards, the red-lines and
  the index of references.
- **The reference files.** OpenCode discovers each `SKILL.md` and offers it
  through its `skill` tool. `disable-model-invocation` is a Claude Code field,
  so a reference may be offered from its description. Read one by path when the
  card's index points to it. A reference still in context is not loaded again:
  the `skill` tool re-injects the full body on every call.
- **The seven commands.** `roadmap`, `referee`, `choices`, `check`, `voice`,
  `tidy`, `consolidate`, invoked through the `skill` tool. A command body says `$ARGUMENTS`
  where Claude Code substitutes what was typed; here the text given with the
  request is the task. Where a body says `${CLAUDE_PLUGIN_ROOT}/skills`, use the
  installed skills directory. An eighth, `diagnose`, reads Claude Code
  transcripts only and stops elsewhere.

## What does not carry over

| On Claude Code | On OpenCode |
|---|---|
| First new script is refused once with the script voice and the standards | Read `code-style` before the first script, as the card says |
| A referee is dispatched when code with new choices runs | Invoke `referee` before reporting a result |
| The reply is held until it carries a Choices I made table | The card asks for the table; nothing enforces it |
| Inline analysis code is refused | Write analysis code to a script file yourself |
| Acquisition and commit rules arrive before the first search or commit | The card carries the principle; the full text is `hooks/text/acquisition-card.md` and `commit-card.md` in the repository |
| Prompt nudges on "check these numbers", "that looks wrong", a looked-up date | Invoke `check`, or read `wrong-number-debugging` |
| Subagents are told to return open choices and every candidate value | Put those two rules in the prompt of each `task` call |
| `docs/analysis/index.yaml` is read back at session start and before compaction | Open `docs/analysis/index.yaml` first in a new session, and flush the records before compacting |

## Tool names

| The files say | On OpenCode |
|---|---|
| `Agent` or `Task` (dispatch a subagent) | `task`, one call per subagent, each in its own session |
| `Skill` (invoke a skill) | the `skill` tool |
| `TodoWrite` | `todowrite` / `todoread` (off for subagents by default) |
| `Read`, `Write`, `Edit`, `Bash`, `Grep`, `Glob` | `read`, `write`, `edit`, `bash`, `grep`, `glob` |

## The referee and independent runs

The `referee` agent definition is `agents/referee.md` in the repository; the
installer does not copy `agents/`. To run a referee read, start a `task` with
that file as its instructions (a web install keeps a clone at
`~/.causal-powers/repo`), give it the scripts, outputs and logs, and withhold
your own conclusion. A shortlist of independent robustness runs goes out the
same way, one `task` per run, or runs one at a time in the main session.
Durable state stays with the primary agent, under `docs/analysis/`.

## With causal-conductor

[causal-conductor](https://github.com/lancegui/causal-conductor) is a separate OpenCode plugin by
the same author. If it is installed, its lanes line up with the phase file's
`steps` and `outputs` (`skills/analysis-state-management/SKILL.md`) as follows:

| In the phase file | causal-conductor lane | What it does |
|---|---|---|
| discovery before a plan is drafted | `explorer` | Reads code and state; never a step |
| an independent piece among the `outputs` | `fixer` | Runs exactly one pre-specified piece and returns a structured result |
| an entry of `steps` | `fixer`, in order | The build, clean and estimate steps that must run in sequence, one step per call |
| a review pass | `oracle` | Reads a fixer's output against the source: the referee read, or `result-verification` on request |

A `decisions.yaml` approval entry that says how the shortlist runs already answers
whether independent pieces run inline or fan out. It is not asked again. causal-conductor also keeps the first load of each skill and stubs
later duplicates, and it blocks mutating tools until the current phase file is
approved. Neither is present without it.
