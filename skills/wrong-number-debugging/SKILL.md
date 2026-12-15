---
name: wrong-number-debugging
description: How to bisect a pipeline to the step where a number went wrong, explain it, and fix it at that step.
disable-model-invocation: true
---

# Wrong-number debugging

The rules:

- **No patch before a location.** A `distinct()`, a `drop_na()` or a filter added until the number looks reasonable hides the bug and ships it.
- **Bisect.** Check the number at the middle of the pipeline; the half where it is already wrong holds the bug. A ten-step pipeline localizes in three or four looks.
- **Compare against an independent count.** At each step the number is right or wrong relative to something computed another way: the raw file's total, the source's published count, a distinct count of IDs.
- **Name the mechanism in one sentence before touching code.** "The join fanned out because `npi` repeats in the 2019 file." No sentence, no fix.
- **Fix at the step, not at the output.** A dedup slapped on the final table leaves the bad step in place for the next output.
- **A fix that changes the sample, the specification or the estimand is not a fix.** Winsorizing, dropping outliers, adding a control or restricting the sample is a design choice for the user.
- **Say which seen numbers move.** A fix that cites the plan or a recorded ruling for what the step should do is applied, and each seen number it moves is shown with old and new values before anything is built on it. A fix with no such line is asked first.

## Reproduce, then agree the route

Pin the wrong number to a deterministic case: same input, same seed, same value. A number that changes between runs has hidden state (row order, an unseeded draw, an object left in memory), and that is the bug. Shrink to the fewest rows that still show it.

When the bisection will take more than two looks, state the route in two to four lines (stages to check, in what order, where you start) and get a nod. The user often knows which source changed and reorders the search for free. The route is a diagnosis; any drop or merge it suggests comes back to the user.

## Where to look

Walk the pipeline and print the number after each step:

- **After the load.** Already wrong here means the source or the extract, not the code.
- **After each join.** The first suspect. A clean 2x or 3x inflation is a fan-out; a shortfall is an inner join or a key that did not match.
- **After each filter.** A comparison on a column with `NA` drops those rows in R and keeps or drops them differently elsewhere.
- **After each collapse.** Wrong grain, a sum over a fanned-out join, one value per unit picked from a panel.
- **After each recode or type cast.** `"1,000"` parsed to `NA`; a stray level such as `"unknown"` or a trailing space.

Other usual causes: units (dollars and cents, a percent stored as a share), a time zone or resample that duplicates a period, and surgery done upstream (the file was already sampled or filtered).

```r
nrow(df)
df %>% count(npi, year) %>% filter(n > 1) %>% nrow()
anti_join(a, b, by = c("npi", "year")) %>% count(year)
table(df$category, useNA = "always")
sum(df$claims); sum(raw$claims)
```

## Restore or change

Before editing, answer one question: does this fix restore the analysis that was agreed, or change it?

- Restore: the plan or a recorded ruling says what the step should do, and the fix keeps the sample and estimand (a wrong join key, a unit conversion, a broken date parse). Fix it at the step and show old and new values.
- Change: anything that alters who is in the sample or what is estimated, or a fix no written line supports. Bring the threat, the options with their numbers where already computed, and a recommendation to the user.

## Close it

Leave a bare-expression check at the step that broke, of the kind that would have shown it, and confirm it shows the old failure when pointed at the broken version.

Write one line to `docs/LESSONS.md`: the symptom, the cause, the check that would have caught it. Create the file if it does not exist. A lesson that would bite any project, stripped of this dataset, can be proposed to the user as a change to the plugin; never edit a skill on your own.
