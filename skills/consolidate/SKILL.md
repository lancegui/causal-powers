---
name: consolidate
description: Check docs/LESSONS.md against later rulings, retired work and repetition, and propose the few lines to change.
disable-model-invocation: true
---

# Consolidate

Scope: $ARGUMENTS (default: all of `docs/LESSONS.md`)

In Codex, take the scope from the prompt that came with the invocation.

Read `docs/LESSONS.md`, and all of `docs/analysis/decisions.yaml` if the project has one. Change no file until the user has approved a proposal. Run no analysis and read no scripts; looking up whether a file or folder a note names still exists is fine.

A note is a top-level bullet or a free paragraph; sub-bullets belong to their parent. A ruling is a ledger entry, or a note that says the user decided it, in whatever words: `(user rule, 2026-11-06)`, "user-approved", a heading that says "agreed" over its bullets. A note that only cites a decision id is a pointer, not a ruling. A script, or a choice made twice, is not approval.

Look for three things, in this order. Start at the top of the file, because that is what a new session reads first.

## 1. Notes a later ruling overtook

Take each note that states a specification or a conclusion: the estimator, the sample, the controls, the outcome definition, the reference period, a classification year, which estimate is the headline. Find every later ruling on the same subject, in the ledger and in this file. Where they disagree the note is stale.

- An unlabeled note against a later ruling: the ruling stands. Propose one line beneath the note naming each ruling that overtook it, with dates. The note stays.
- Two rulings that disagree: the later one replaces the earlier where it names the earlier ruling or its subject outright; then propose the same line. Otherwise ask.
- A ruling that rebuilt an outcome or a sample dates every number quoted before it. Give that one row naming the ruling, not a row per note.
- An undated note cannot be placed before or after a ruling: ask.
- An open question that a later note appears to answer: ask whether it is closed.
- An approach abandoned for a reason a later note undermines: ask whether to reopen it.

## 2. Notes about work the project no longer has

A note about a script, estimator, source or folder that is gone or sits in an archive folder, or a to-do that looks done. Say what you looked up; where only the code could tell, write "not checked". Ask whether each moves to `docs/archive/LESSONS-retired.md`. A note that is also stale gets one row, here. This is the only step that shortens the file much.

## 3. Repetition

Merge notes that say the same thing about the same output. The merged note keeps every source date, the narrowest scope among them, the reason, and for a failure the check that catches it. Notes written for different outputs, or naming none, stay apart. Merging two rulings is always a question, because rulings made for different outputs are two decisions and one sentence covering both widens each.

## Show, then wait

If the three steps found nothing, say so and stop. Otherwise show:

1. One table, a row per finding, stale notes first: line number, the note in a few quoted words, what was found, the source that shows it (decision id or line, with its date), the proposed change, and whether it needs an answer.
2. The exact text of every line you would add or change. A line you add gives the reason the record gives, or "reason not recorded". Apart from an approved merge or move, nothing in the file is reworded, regrouped or deleted.
3. Look-alike pairs left apart, for the user to choose.
4. Faults in the ledger that make a citation ambiguous, left for the user: an id used for two decisions, a decision overtaken and not marked superseded, a rule cited that has no entry.
5. Counts for the lessons file: notes before and after, rulings before and after. The two ruling counts match unless a row above accounts for the gap.

## After approval

- Copy the current file to `docs/archive/LESSONS-<today>-full.md`; add a suffix if that name is taken.
- Apply the approved rows to `docs/LESSONS.md` and no others.
- Leave `decisions.yaml`, the analysis files and your own memory as they are.

Then offer a local commit of the files you wrote.
