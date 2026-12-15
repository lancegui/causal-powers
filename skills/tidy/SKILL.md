---
name: tidy
description: Survey the repo, propose moves and renames by convention, then commit them locally.
disable-model-invocation: true
---

# Tidy

Scope: $ARGUMENTS (default: the whole repo)

In Codex, scope the survey to the paths or areas named in the prompt.

Read [project-organization](../project-organization/SKILL.md). Then survey before touching anything: `git status`, untracked files, and the tree two levels deep.

Show one table: path, what it is (script, raw data, intermediate, output, figure, scratch, unknown), proposed action (keep, move to, rename to, ignore, ask). Mark every file you cannot place as "ask".

Wait for the user's answer. Then:

- apply only the approved moves and renames, with `git mv` for tracked files;
- delete nothing; scratch the user wants gone is listed for them to remove;
- leave `data/raw` exactly as it is;
- fix paths inside scripts that a move breaks, and list each edit.

Commit the applied moves locally, unless the user has declined commits. Push only when the user asks.
