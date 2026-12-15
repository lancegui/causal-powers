---
name: data-contracts
description: Where checks go in an analysis script, the exact idioms for a load and a join, how many checks a task earns, and the phase golden.
disable-model-invocation: true
---

# Data contracts

The rules, in the order a script meets them:

- **The NA map at first load.** Every data frame gets one per-column missingness count the moment it is read or built, before any transform.
- **The join protocol.** Every merge gets its keys named, its row count printed on both sides, its duplicated keys and unmatched rows shown, the NA in the columns it brought in counted, and a total traced back to the source.
- **Print and look.** A check is a bare expression left in the script at the boundary it guards.
- **Missing values are counted, never dropped by the check.** Removing, imputing or zero-filling them is a sample choice for the user.
- **Estimation carries no asserts.** A model fit on a frame whose load and joins were checked in the same run needs nothing of its own.
- **The check budget is the NA map plus the join protocol.** Beyond those, each check names the threat it probes; a check that names none is not written.
- **One golden per phase.** When a phase closes, its few headline numbers go to `docs/analysis/golden/<phase-id>.yaml`. A rerun is compared to them only when the user asks.

## At a load

```r
df <- read_parquet("data/intermediate/panel.parquet")
nrow(df)
summary(df)
colSums(is.na(df))
```

Julia: `describe(df, :nmissing)`. Python: `df.isna().sum()`.

The map is taken early because almost every later step treats a missing value quietly. `feols` drops incomplete rows and notes it in a line that scrolls past; a group `min()` turns the whole group to `NA` from one bad cell; a mean runs over fewer rows than the reader assumes. With the map in hand, the loss is predictable before the estimator makes it ("this spec loses 212 rows to missing `region`").

## Around a join

```r
nrow(df)
nrow(rates)
rates %>% count(fips, year) %>% filter(n > 1)
anti_join(df, rates, by = c("fips", "year")) %>% count(year)
df <- df %>% left_join(rates, by = c("fips", "year"))
nrow(df)
colSums(is.na(df[, c("pop", "rate")]))
sum(df$deaths); sum(raw_deaths$deaths)
```

What each line catches:

- The duplicated-key count on the side meant to be unique catches fan-out, the failure that triples a total without an error. An unintended many-to-many is a bug, never a result.
- `anti_join` shows who did not match. Count it by year, state or category: unmatched rows piled in one place are a coverage gap, not noise.
- The NA count on the merged-in columns catches the left join that kept its row count and filled its new columns with nothing.
- The total against the source catches whatever the other three miss.
- A join key that is re-released over time (county FIPS, CBSA, industry or diagnosis codes, any crosswalk) also needs both sides on the same vintage. A vintage mismatch shows up only as a low match rate.

Compare float totals with `all.equal`. In Python, `merge(..., validate="many_to_one", indicator=True)` does the cardinality and the unmatched count in one call; prefer the tool's own enforcing argument to a separate line checking the same thing.

## The check budget

A script earns the NA map at each load and the full join protocol at each merge, and nothing by default beyond them. A further check names a threat seen in this data (a format change between source years, a key the join argument does not enforce); a check against a hypothetical is an inventory and is not written.

Checks live in the pipeline script, never in a parallel set of check scripts. One project grew 55 check scripts against 9 estimation scripts while the two bugs that bit (an NA-spreading group `min()` and silently dropped rows) had no check at all. Placement is the rigor; count is not.

`stopifnot` appears in two places only: a script that runs unattended, and a line that enforces a claim made in the text. The usual claim is identical samples: `stopifnot(nobs(m_a) == nobs(m_b))` for two specifications reported as run on the same rows.

## Building a dataset

Checking a dataset while it is built follows the same protocol at each step, in this order: each source loaded with its NA map and its grain stated; each join with its protocol; each dedup with its key, the record that wins, and the number of rows it removed; each recode with its exact rule and units; then the finished panel's row count and key totals traced to the raw sources. The record of this sequence lives in `docs/analysis/` (see `skills/analysis-state-management/SKILL.md`).

A source that is already a 30 percent sample, or already filtered, miscounts by a factor nobody sees in the code. Write the provenance of each column (source file, derivation rule and units, upstream filtering) next to the build while it is fresh.

A failed reconciliation is never closed by adjusting the total. It means a step corrupted the data; bisect to that step.

## Large or multi-file sources

When a source is too big to read whole, the build runs in a lazy engine (R `arrow` with `dplyr`, `pyarrow`, polars lazy frames, chunked partial sums in Julia) and four rules apply. Idiom in three languages: `skills/data-contracts/references/large-data-lazy-engines.md`.

1. Open multi-file parquet with an explicit schema listing only the columns used: `open_dataset(files, schema = SCH)`. The inferred schema comes from one file, and types drift across files; an ID read as an integer loses its leading zeros and stops matching, with no error.
2. Set Arrow's thread pools yourself (`set_cpu_count()`, `set_io_thread_count()`); the defaults take every core, and memory peaks with them.
3. Filters, joins to small lookups, derived columns and the group-by all run in the engine; `collect()` comes after the aggregation. Arrow's quantiles are approximate, so an exact median waits for the collected table.
4. Each stage ends by reconciling: rows in equal the summed counts out, totals match a constant fixed from the raw source, each aggregated table is unique on its key. Such a build runs unattended, so here a violation stops the script.

## Estimation runs

A specification, a robustness variant or a placebo run on the validated frame adds no asserts. The checks upstream already fixed its sample. The exception is a run that reads raw data on its own, such as a standalone rerun or a delegated spec that rebuilds its input: that load is a new boundary and gets its NA map.

## The phase golden

At each phase boundary (clean dataset built, primary result in hand) write the headline numbers the phase already computed to `docs/analysis/golden/<phase-id>.yaml`: row counts, key totals, the primary coefficient and its N. Each carries its value, the unit counted, the population, the as-of (a date or the build file) and the script. Recording runs nothing and is not a verification. A rerun is compared to the golden only when the user asks.

A number restated later is quoted from its entry, not from memory. A recount that differs is never reported as a replacement: say whether the unit, the population or the as-of differs, or the data changed, and show both values. One golden per phase, committed with the phase. Never one per script, never an expectations file per fixture, never a hash pin per intermediate.

The golden and a structural model's Monte-Carlo recovery harness are the only committed check artifacts.
