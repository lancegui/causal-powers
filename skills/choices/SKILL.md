---
name: choices
description: The Choices I made table for the work done so far, read from the scripts that ran.
disable-model-invocation: true
---

# Choices

Scope: $ARGUMENTS (default: everything this session shipped)

Build the Choices I made table from the scripts that actually ran, not from memory. Open each script and walk it top to bottom.

One row per construction or estimation choice the code made, defaults included: unit and collapse; sample and each exclusion with rows dropped; each join with unmatched rows and where they went; missing versus zero; zeros under a log; deflator; weights; fixed effects; clustering; window; event date; comparison group.

Columns:

| choice | where (file:line) | used | main alternative | headline under it | settled by |
| --- | --- | --- | --- | --- | --- |

- "headline under it" is a number only if it was already computed. Otherwise write "not run". Do not run alternatives to fill the column.
- "settled by" is one of: the user (quote or date), a project record (`docs/LESSONS.md` or a decision id), the author's standard, or "nobody: default". Rows marked "nobody" go first.
- A decision reused from an earlier output gets its own row with the scope it was made for.

End with the rows that are still open as questions, each with a recommendation.
