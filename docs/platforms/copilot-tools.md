# Causal Powers on GitHub Copilot

Causal Powers is built for Claude Code, where hooks deliver each rule at a fixed
moment. On GitHub Copilot CLI most of those hooks do not run, so this page says
what carries over, what does not, and which Copilot tool stands in for each
Claude Code tool the files name.

## What carries over

- **The card.** Copilot reads the repo-root `AGENTS.md` and
  `.github/copilot-instructions.md`. Keep the card (`hooks/session-context.md`)
  in whichever your setup loads: the principles, the author's standards, the
  red-lines and the index of references. `scripts/install-codex.sh --project .`
  writes it as a managed block in `<repo>/AGENTS.md` and copies `skills/` to
  `<repo>/.agents/skills`.
- **The reference files and the seven commands.** Copilot discovers each
  `SKILL.md` and offers it through its `skill` tool.
  `disable-model-invocation` is a Claude Code field, so a reference may be
  offered from its description. Read one by path when the card's index points
  to it. A reference still in context is not loaded again: the `skill` tool
  re-injects the full body on every call.
- **Three hooks, where the host runs plugin hooks.** `session-start`,
  `plan-resume` and `prompt-nudges` emit Copilot's output shape when
  `COPILOT_CLI` is set. Copilot lacks the write and run checks, referee request
  and Stop gate provided here for Claude Code and local Codex.

## What does not carry over

| On Claude Code | On Copilot |
|---|---|
| First new script is refused once with the script voice and the standards | Read `code-style` before the first script, as the card says |
| A referee is dispatched when code with new choices runs | Invoke `referee` before reporting a result |
| The reply is held until it carries a Choices I made table | The card asks for the table; nothing enforces it |
| Inline analysis code is refused | Write analysis code to a script file yourself |
| Acquisition and commit rules arrive before the first search or commit | The card carries the principle; the full text is `hooks/text/acquisition-card.md` and `commit-card.md` in the repository |
| Subagents are told to return open choices and every candidate value | Put those two rules in any brief you hand to another agent |

## Tool names

| The files say | On Copilot CLI |
|---|---|
| `Skill` (invoke a skill) | the `skill` tool |
| `Read`, `Write`, `Edit` | Copilot's file read, create and edit tools |
| `Bash` | Copilot's shell tool |
| `Grep`, `Glob` | Copilot's search tools |
| `Agent` or `Task` (dispatch a subagent) | a subagent tool if your setup has one; otherwise run the piece in the main session |
| `TodoWrite` | Copilot's plan surface, plus `docs/analysis/` |

## The referee and independent runs

The `referee` agent definition is `agents/referee.md`. With no subagent tool, do
the referee read in the main session after the scripts are written and before
any result is reported, following that file. A shortlist of independent
robustness runs is run one at a time.

## Keep docs/analysis yourself

Open `docs/analysis/index.yaml` first in a new session, keep it and the records
it names current as you work, and flush them before you compact or end a session.
