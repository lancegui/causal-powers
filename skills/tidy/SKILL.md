---
name: tidy
description: Survey the repo, propose moves and renames by convention, then offer a local commit.
disable-model-invocation: true
---

# Tidy

Scope: $ARGUMENTS (default: the whole repo)

Read `${CLAUDE_PLUGIN_ROOT}/skills/project-organization/SKILL.md`. Then survey before touching anything: `git status`, untracked files, and the tree two levels deep.

Show one table: path, what it is (script, raw data, intermediate, output, figure, scratch, unknown), proposed action (keep, move to, rename to, ignore, ask). Mark every file you cannot place as "ask".

Wait for the user's answer. Then:

- apply only the approved moves and renames, with `git mv` for tracked files;
- delete nothing; scratch the user wants gone is listed for them to remove;
- leave `data/raw` exactly as it is;
- fix paths inside scripts that a move breaks, and list each edit.

Offer one local commit with the message drafted. Pushing is the user's call.
