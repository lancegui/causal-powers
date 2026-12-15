# Causal Powers on Codex

## Install alongside Claude Code

Use a local Codex client with plugin hooks, Python 3.9 or later and Bash.
The discovery test uses Codex CLI 0.177.4. From a checkout of this version run

```bash
codex plugin marketplace add "$PWD"
codex plugin add causal-powers@causal-powers
codex plugin list --marketplace causal-powers --json
```

If the marketplace already points to this checkout, skip the first command.
After a pull, repeat the add and list commands and check the installed version
against `.codex-plugin/plugin.json`. For a Git marketplace, refresh the snapshot
with `codex plugin marketplace upgrade causal-powers` first.

**Review the hooks** in `/hooks` in the CLI or **Settings → Hooks** on desktop.
Check that the six registrations point to `hooks/codex.py` in the installed
package. Trust the definitions you have reviewed, then open a fresh thread.
Changed hooks can require another review. The installer never grants trust.
To remove the Codex plugin, run `codex plugin remove causal-powers@causal-powers`.
Claude Code has a separate plugin installation.

Type `$causal-powers:roadmap`, `$causal-powers:referee`, `$causal-powers:choices`,
`$causal-powers:check`, `$causal-powers:voice`, `$causal-powers:tidy` or
`$causal-powers:consolidate` followed by the task. The plugin only allows implicit invocation for
`descriptive-evidence` and `figure-craft`. The card names the installed
reference directory so the model can read individual files by path.
`$causal-powers:diagnose` is installed but reads Claude Code transcripts only;
in Codex it says so and stops.

## How the two clients work together

Both clients read the same `docs/LESSONS.md` and `docs/analysis/` in the research
project. An instruction for one output stays scoped to that output. To hand
off work, record the next action and unresolved questions in the project.
Session markers, hook approvals and in-flight agents are local to each client.
Avoid editing the same script or ledger entry concurrently.

| Moment | Behavior in local Codex |
|---|---|
| Start, resume, clear, fork or return from compaction | Load the shared principles, commands and any project snapshot. After compaction, give the voice reminder, acquisition and commit notices once more. |
| User message | Run the same five small prompt reminders as Claude Code. |
| Script change | Inspect added lines in each file in an `apply_patch` operation. A first new script can pause the entire patch once. An edit alone leaves the patch unblocked. |
| Local shell | Apply the shared inline-code, download, scraper, commit and review checks. A later batch of changes can reopen review in the same turn. |
| Hosted search | The local hook cannot intercept it. The acquisition guidance is given at session start. |
| Delegation and completion | Give workers the shared subagent instructions. For the named referee, track completion through `SubagentStop`. |
| Reply | Use the final message and session markers to request missing review or disclosure once. Questions can go back to the user. |

**Compaction.** Claude Code runs `plan-resume` on `PreCompact`, and its output
tells the summarizer to keep the plan pointer, every choice the user settled and
the open questions. Codex 0.177.4 has `PreCompact` and `PostCompact` events, but
their output carries only `continue`, `stopReason`, `suppressOutput` and
`systemMessage`, none of which reaches the summary, so the plugin registers
neither. A Codex summary keeps what Codex's own summarizer keeps. After it,
`SessionStart` with source `compact` re-injects the card and the
`docs/analysis/` snapshot and starts a new epoch for the notices. A ruling that
lives only in the conversation can be lost: write it to `docs/LESSONS.md` or a
decision record when the user gives it.

These hooks observe proposed edits and commands. They cannot prove that a
command succeeded, a review was correct or every consequential choice was
caught. Hook coverage depends on local execution and orchestration. Cloud
orchestration and managed-only policies can exclude local plugin hooks.
See [Codex hooks](https://learn.chatgpt.com/docs/hooks) and
[plugin installation and lifecycle hooks](https://developers.openai.com/plugins/build/plugins#bundled-mcp-servers-and-lifecycle-hooks).

## Optional named referee

Codex loads [custom agents](https://learn.chatgpt.com/docs/agent-configuration/subagents)
from an agents directory. From the plugin checkout run one of the following.

```bash
bash scripts/install-codex.sh --referee-only
bash scripts/install-codex.sh --referee-only --project /path/to/research-project
```

The first installs `causal-powers-referee.toml` under `$CODEX_HOME/agents`
(default `~/.codex/agents`). The second installs it under the project's
`.codex/agents/`. Repeat after updates. Add `--uninstall` to remove this managed
role. It inherits the parent's permissions. Read-only review is part of
the instructions. With no named role, the hook directs an available worker
to read the same brief in `agents/referee.md`. If delegation is unavailable,
the model labels its own review **Inline review**. A generic worker's
completion cannot be identified automatically, so a reminder can still appear.

## Skills only

Use `bash scripts/install-codex.sh` for a skills-only installation or add
`--project /path/to/project` for one project. This copies skills, including their
invocation policies, and adds the principles to `AGENTS.md`. Commands have
short names such as `$roadmap` here. Without trusted hooks the model must
apply the rules itself. Keep the source checkout available for the referee
brief and language-specific text. Avoid combining this installation with
the native plugin in the same client.

## Maintainers

Edit the shared `skills/*/SKILL.md` and `agents/referee.md` sources, then run
`python3 scripts/sync-codex-skills.py`. The linter checks generated files
against those sources. Run the following from the checkout.

```bash
bash scripts/lint-plugin.sh
bash scripts/test-install-codex.sh
python3 scripts/test-codex-plugin.py
python3 scripts/test-codex-patch.py
python3 scripts/test-codex-hooks.py
python3 scripts/test-codex-field.py  # Python 3.11+
```

These checks require no paid model calls. The CLI test installs in a
temporary home and checks discovery without trusting or running any hooks.
For live comparisons, see the [field evaluation guide](../../evals/field/README.md).
