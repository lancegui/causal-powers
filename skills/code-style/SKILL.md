---
name: code-style
description: The author's script voice in R, Julia and Python, the house parallel shapes, and the default-on one-line improvements.
disable-model-invocation: true
---

# Code Style

**A script is a lab notebook.** It runs top to bottom, chunk by chunk, in an editor with a live REPL. Imports, then loads, then chunks of 5 to 30 lines under hash-wall banners. No entry point, no indirection.

**Proportionality.** Write the smallest code that answers the question. No speculative pipeline, no single-use helper with five parameters, no mode switch nobody asked for. Generalize when a second real caller appears.

**The surgical edit.** When changing an existing script, every changed line traces to the request. Do not restyle, rename or reorder working code on the way past. Remove only what your change orphaned; mention other dead code instead of deleting it. A neighbor file the author wrote sets the style; one an agent wrote (header docblock, assert helpers, `cat()` narration) does not.

**Save and reload at each heavy step.** `saveRDS`, `write_parquet` or `@save` right after anything expensive, and the next chunk starts by reading it back. Any chunk can be re-entered from disk.

**Scratch code goes in a temp script file**, run from there. Never `Rscript -e` and never a heredoc. A shell wrapper (`run.sh`) is only for SLURM submissions of long jobs.

**A function only when the body runs per unit** (inside `map_dfr`, `foreach`, `Threads.@threads`) or would otherwise be pasted twice. Define it right above its first use. Julia helpers shared across scripts live in `code/lib/utility.jl`.

## Names, comments, paths

- Objects are snake_case and named in the economics: `stock_out_rate`, `coef_by_pharmacy`, `distance_from_default`. The main table is `df`; a key vector is `ids`; a lookup is named for what it is (`pharm_link`, `bup_ndc`). A derived table gets its own name, not `df2`.
- Comments are sparse, lowercase, one line, and give the reason: `# need to remove default pharmacy or purchased pharmacy is 50 miles away`. A sample cut, trim threshold, deflator or cluster level gets a reason comment at its site. Commented-out code is a toggle and stays.
- Paths are relative to the repo root with forward slashes. No `setwd()`, no `here::here`.

## R

- The library block adds `data.table` (for `fread` of big delimited text, `sep = "*"` on the raw claims), `purrr` and `broom` when looping fits, `slider` or `zoo` for rolling windows.
- Big inputs stay lazy: `open_dataset("data/raw/pharmacy_claims") %>% filter() %>% select() %>% collect()`, with `collect()` as late as possible, and an explicit `schema =` on a multi-file dataset (`skills/data-contracts/references/large-data-lazy-engines.md`).
- Idioms: `ids <- df %>% distinct(internal_member_id) %>% pull()`; join a trimmed lookup, `left_join(pharm_link %>% select(pharmacy_id, BUYER_DEA_NO), by = "BUYER_DEA_NO")`; `case_when` for three or more branches; a calendar via `tidyr::complete(date = seq(min(date), max(date), by = "day"))`; windows via `slide_index_dbl(.x, .i = date, .f = sum, .before = days(30), .after = -1)`.
- `distinct(key, .keep_all = TRUE)` keeps the first record; `ifelse(is.na(x), 0, x)` and `complete(..., fill = list(x = 0))` turn a missing row into a zero. All three are construction choices: comment them and list them in the Choices I made table.
- Summary statistics: `stargazer(type = "text", summary.stat = c("mean", "sd", "min", "p25", "median", "p75", "max"))`; tables via `etable(..., tex = TRUE)`.
- Per-unit fits are a `map_dfr` with a size guard and a `tryCatch`, then a printed count of the units that returned `NULL`, so the dropped units stay visible:

```r
coef_by_pharmacy <- map_dfr(pharmacy_ids, function(pid) {
  data_subset <- inventory %>% filter(pharmacy_id == pid)
  if (nrow(data_subset) < 10) return(NULL)
  model <- tryCatch(glm(shipment_exist ~ predict_sales + lag_inventory, data = data_subset,
                        family = binomial(link = "probit")), error = function(e) NULL)
  if (is.null(model)) return(NULL)
  tidy(model) %>% mutate(pharmacy_id = pid)
})
length(pharmacy_ids) - n_distinct(coef_by_pharmacy$pharmacy_id)   # units too small or failed
```

## Julia

- Core `using` set: DataFrames, LinearAlgebra, Statistics, Random, Distributions, Optim, ForwardDiff, JLD2, Parquet2 or CSV, Base.Threads, SharedArrays, SpecialFunctions, Plots. 4-space indent. Subset with a mask: `df = df[df.availability .== 1, :]`.
- Slice the parameter vector where the model does: `β = θ[1:34]; λ = θ[35:70]`. Use matrix algebra where the math is matrix algebra (`δ = X * β`), a loop only where the math is a loop.
- `function ... end` for anything with a loop or branch; `!` when it mutates; type annotations only on hot paths. Inside a root-finding hot loop a callable struct replaces a closure (`struct FMinusC{F,T} f::F; c::T end`).
- The coefficient table is built from the column list that built `X`: `DataFrame(Column_Name = consumption_cols, Theta_Value = θ_hat, se = se)`.
- Estimation ends `θ_hat = Optim.minimizer(result)`, `@save` at once, then `se = sqrt.(diag(inv(ForwardDiff.hessian(...))))`.
- When a script must also run as `julia file.jl`, `@show` replaces the bare expression. A scratch block at the bottom that unrolls one unit (`i = 1`) is normal.

## Python

Python is for scraping, tooling and deep learning. ALL_CAPS constants under the imports, helpers that return a plain dict or `None`, then the driver loop at module level. The loop skips keys already on disk and appends every k records, so a crash costs nothing:

```python
done = set(pd.read_csv(OUTPUT_CSV, dtype={"NDC_NO": str})["NDC_NO"]) if os.path.exists(OUTPUT_CSV) else set()
to_process = df[~df["NDC_NO"].isin(done)]
rows = []
for i, (_, row) in enumerate(to_process.iterrows()):
    print(f"[{i+1}/{len(to_process)}] NDC: {row['NDC_NO']}")
    ...
    time.sleep(DELAY_BETWEEN_REQUESTS)
    if (i + 1) % 10 == 0:
        pd.DataFrame(rows).to_csv(OUTPUT_CSV, mode="a", index=False, header=not os.path.exists(OUTPUT_CSV))
        rows = []
```

`try/except` wraps the network call only.

## Parallel work

Independent units (patients, pharmacies, bootstrap reps, Monte-Carlo draws) run across cores inside the one script. The shape: set up the pool, one body per unit returning its own slice, combine, save at once, reload in the next chunk. Time one unit first and note its peak memory; per-worker memory times workers stays under the machine's memory. The pool is cores minus one, read from the machine (or the job's allocation), never typed. The seed is the first line of a body that draws, keyed to the unit's id, so draw k is the same on any pool size.

R uses `foreach` with `%dopar%`:

```r
num_cores <- detectCores() - 1
cl <- makeCluster(num_cores)
registerDoParallel(cl)

results <- foreach(id = unique_ids, .combine = bind_rows, .packages = c("dplyr", "lubridate")) %dopar% {
  set.seed(id)
  pharm_row <- bup_pharm[bup_pharm$internal_member_id == id, ]
  ...
  tibble(internal_member_id = id, availability = ...)
}

stopCluster(cl)
saveRDS(results, "data/intermediate/availability_analysis.RDS")
results <- readRDS("data/intermediate/availability_analysis.RDS")
```

Variants: `foreach(i = 1:nrow(df))` when the body indexes rows; split `df` into `num_cores` chunks and run a `rowwise()` pipe per chunk; a bootstrap returns one number per rep with `.combine = "c"`. Helpers the body calls go in `.export`. For a long run, checkpoint per id: write completed ids with a temp file then `file.rename`, and on resume compute only missing or failed ids.

Julia, units sharing one in-memory `df`: threads and a `SharedVector`. Preallocate `SharedVector{Float64}(length(ids) * S)`, one `compute_one_patient!` per unit writing its own slice, `Threads.@threads for idx in eachindex(ids)` with a `try ... catch` that records the failing unit (count them after the loop), `@inbounds @simd` on the innermost loop, then `@save`. Start Julia with `-t auto` or the loop runs on one core. A counterfactual scenario is a keyword argument to that one function, not a second copy.

Julia, reps that build their own data (Monte-Carlo recovery): processes, `@everywhere` and `pmap`.

```julia
using Distributed
addprocs(Sys.CPU_THREADS - 1)
@everywhere begin
    using Random, LinearAlgebra, Optim, Distributions
    include($utility_path)
    function likelihood(θ, X, Z, A, Y, D) ... end
end

results = pmap(1:num_simulations) do k
    Random.seed!(k)
    ... simulate X, Z, A, D, Y from θ_true ...
    Optim.minimizer(optimize(θ -> likelihood(θ, X, Z, A, Y, D), zeros(length(θ_true)), LBFGS()))
end
simulation = reduce(hcat, results)
hcat(θ_true, mean(simulation, dims = 2), std(simulation, dims = 2))
@save "results/montecarlo/recovery.jld2" simulation θ_true
```

Threads when units share one loaded dataset; processes when each rep makes its own.

## Default-on improvements

Each is one line in the same voice, applied unasked:

1. Every join names its keys: `by = c("pharmacy_id", "TRANSACTION_DATE")`. A renamed column turns a natural join into a silent cross.
2. Forward-slash relative paths; Julia `include(joinpath(@__DIR__, ...))`.
3. A seed before any draw.
4. In Julia, name the column list once and build both `X` and the coefficient table from it.
5. One scenario function with keyword arguments, called N times, instead of N near-copies.
6. A number used twice gets a name at the top of its chunk (`meters_per_mile <- 1609.34`); a denominator like `59579` is computed with `n_distinct`, not typed.
7. `.groups = "drop"` on every grouped `summarise`.
8. No duplicate or unused `library` or `using` lines.
9. The pool sized from the machine, the seed inside the body.

Anything beyond these is an offer in one line, not a change. Banners, printed checks, commented-out toggles and the absence of tests stay as they are.
