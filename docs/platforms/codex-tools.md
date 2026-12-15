# Causal Powers on Codex

Causal Powers is built for Claude Code, where hooks deliver each rule at a fixed
moment. Codex runs no plugin hooks, so this page says what carries over, what
does not, and which Codex tool stands in for each Claude Code tool the files name.

## What the installer puts where

`scripts/install-codex.sh` copies `skills/` to `~/.agents/skills` (project scope:
`<repo>/.agents/skills`) and writes the card, `hooks/session-context.md`, as a
managed block in `~/.codex/AGENTS.md` (project scope: `<repo>/AGENTS.md`). The
block ends with the absolute path of the installed skills directory.

## What carries over

- **The card.** Codex reads `AGENTS.md` at the start of every session: the
  principles, the author's standards, the red-lines and the index of references.
- **The reference files.** Each is a plain `SKILL.md` with `name` and
  `description`. `disable-model-invocation` is a Claude Code field; Codex may
  still offer a reference from its description. Read one by path when the card's
  index points to it, or invoke it as `$<name>`.
- **The six commands.** `$roadmap`, `$referee`, `$choices`, `$check`, `$voice`,
  `$tidy`. A command body says `$ARGUMENTS` where Claude Code substitutes what
  was typed; on Codex the text after the name is the task. Where a body says
  `${CLAUDE_PLUGIN_ROOT}/skills`, use the installed skills directory.

## What does not carry over

| On Claude Code | On Codex |
|---|---|
| First new script is refused once with the script voice and the standards | Read `code-style` before the first script, as the card says |
| A referee is dispatched when code with new choices runs | Type `$referee` before reporting a result |
| The reply is held until it carries a Choices I made table | The card asks for the table; nothing enforces it |
| Inline analysis code is refused | Write analysis code to a script file yourself |
| Acquisition and commit rules arrive before the first search or commit | The card carries the principle; the full text is `hooks/text/acquisition-card.md` and `commit-card.md` in the repository |
| Prompt nudges on "check these numbers", "that looks wrong", a looked-up date | Type `$check`, or read `wrong-number-debugging` |
| Subagents are told to return open choices and every candidate value | Put those two rules in the brief you give a spawned agent |
| `docs/analysis/index.yaml` is read back at session start and before compaction | Open `docs/analysis/index.yaml` first in a new session, and flush the records before compacting |

## Tool names

| The files say | On Codex |
|---|---|
| `Agent` or `Task` (dispatch a subagent) | `spawn_agent`, then `wait_agent`, then `close_agent` |
| `Skill` (invoke a skill) | `$<name>`, or follow the file |
| `TodoWrite` | `update_plan` |
| `Read`, `Write`, `Edit`, `Bash` | your native file and shell tools |

## The referee

The `referee` agent definition is `agents/referee.md` in the repository; the
installer does not copy `agents/`. To run a referee read on Codex, spawn an agent
with that file as its instructions (a web install keeps a clone at
`~/.causal-powers/repo`), give it the scripts, outputs and logs, and withhold
your own conclusion. Subagents need multi-agent enabled in `~/.codex/config.toml`:

```toml
[features]
multi_agent = true
```

Without it, do the read in the main session after the scripts are written and
before any result is reported. The same applies to a shortlist of independent
robustness runs: spawn one agent per run, or run them one at a time.
