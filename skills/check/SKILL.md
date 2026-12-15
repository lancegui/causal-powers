---
name: check
description: Verify numbers on request - reconcile to source, reproduce from a clean session, match text to exhibits.
disable-model-invocation: true
---

# Check

What to verify: $ARGUMENTS (default: every number in the last report)

The user asked for verification, so do it now. Read `${CLAUDE_PLUGIN_ROOT}/skills/result-verification/SKILL.md` and follow it. In short:

1. List the numbers in scope and the script and line that produce each.
2. Reconcile each to an independent count or a source total.
3. Reproduce from a clean session: rerun the scripts from the saved build file with the seed fixed, and compare to what was reported.
4. Open each figure and table and compare it to the number in the prose.

Report a table: number, reported, reproduced, ties to source (yes, no, by how much). Lead with anything that does not tie.

This confirms what was done. It starts no robustness check and no new specification. If a number does not tie, stop and bisect the pipeline (`${CLAUDE_PLUGIN_ROOT}/skills/wrong-number-debugging/SKILL.md`) before changing anything, and tell the user before a fix moves a number they have seen.
