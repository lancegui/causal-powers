---
name: voice
description: Rewrite a script into the author's voice without changing what it computes.
disable-model-invocation: true
---

# Voice

File: $ARGUMENTS

In Codex, use the file named in the prompt.

Read [code-style](../code-style/SKILL.md) and the voice text for the file's language in the Causal Powers package's `hooks/text/` (`voice-r.md`, `voice-julia.md` or `voice-python.md`). The package root is `${CLAUDE_PLUGIN_ROOT}` on Claude Code. On Codex, use the package root from session context or the installed card. If the skill is loaded directly from the package, that root is two directories above this skill directory. Then rewrite the file in that voice.

- The rewrite changes form only. Every value the script computes, every file it writes and every row it keeps stays the same.
- If the author wrote the file, its own style wins over the summary; change only what departs from his own habits elsewhere in the file.
- Where a change of form could change behavior (a pipe reordered around a filter, a join given an explicit key, a helper inlined), list the line and say why it is safe.
- Remove header docblocks, narration, check helpers and assert batteries; keep the bare checks at data boundaries.

Finish with a short list of what changed, by kind. Do not rerun the script unless the user asks.
