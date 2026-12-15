#!/usr/bin/env bash
# Unit tests for the moments the hooks deliver at: choice lines at write (hooks/script-voice),
# the referee request at run, the acquisition and commit cards, the compaction epoch
# (hooks/session-start), and the four prompt nudges (hooks/prompt-nudges). Payloads are
# real-shaped one-line JSON; every non-empty hook output must parse as JSON.
# Run: bash scripts/test-moments.sh   and   env -u LANG -u LC_ALL bash scripts/test-moments.sh
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SV="$ROOT/hooks/script-voice"; PN="$ROOT/hooks/prompt-nudges"; SS="$ROOT/hooks/session-start"
WORK="$(mktemp -d "${TMPDIR:-/tmp}/cp-moments-test-XXXXXX")"
trap 'rm -rf "$WORK"' EXIT
ST="$WORK/state"; mkdir -p "$ST"
P="$WORK/proj"; mkdir -p "$P/code"
fails=0; n=0
ok() { n=$((n+1)); echo "PASS  $1"; }
bad() { n=$((n+1)); echo "FAIL  $1${2:+ ($2)}"; fails=$((fails+1)); }

# run a hook; check the output is valid JSON when non-empty; leave it in $out
run() { # $1 hook  $2 payload  [TMPDIR override in $T]
  out="$(printf '%s' "$2" | TMPDIR="${T:-$ST}" CLAUDE_PLUGIN_ROOT="$ROOT" bash "$1" 2>/dev/null)"
  if [ -n "$out" ] && ! printf '%s' "$out" | python3 -c 'import json,sys; json.load(sys.stdin)' 2>/dev/null; then
    bad "valid JSON from $(basename "$1")" "$out"
  fi
}
denied() { printf '%s' "$out" | grep -q '"permissionDecision":"deny"'; }
requested() { printf '%s' "$out" | grep -q 'causal-powers:referee agent in the background'; }

# payload builders; code is a JSON-escaped string (\n between lines, \" for quotes)
write_p() { # sid path code [agent_id agent_type]
  local extra=""; [ -n "${4:-}" ] && extra=",\"agent_id\":\"$4\",\"agent_type\":\"$5\""
  printf '{"session_id":"%s","transcript_path":"/x/t.jsonl","cwd":"%s","hook_event_name":"PreToolUse"%s,"tool_name":"Write","tool_input":{"file_path":"%s","content":"%s"},"tool_use_id":"toolu_%s"}' "$1" "$P" "$extra" "$2" "$3" "$RANDOM"
}
edit_p() { # sid path old new
  printf '{"session_id":"%s","cwd":"%s","hook_event_name":"PreToolUse","tool_name":"Edit","tool_input":{"file_path":"%s","old_string":"%s","new_string":"%s","replace_all":false},"tool_use_id":"toolu_%s"}' "$1" "$P" "$2" "$3" "$4" "$RANDOM"
}
bash_p() { # sid command [agent_id agent_type]
  local extra=""; [ -n "${3:-}" ] && extra=",\"agent_id\":\"$3\",\"agent_type\":\"$4\""
  printf '{"session_id":"%s","cwd":"%s","hook_event_name":"PreToolUse"%s,"tool_name":"Bash","tool_input":{"command":"%s","description":"run it"},"tool_use_id":"toolu_%s"}' "$1" "$P" "$extra" "$2" "$RANDOM"
}
web_p() { printf '{"session_id":"%s","hook_event_name":"PreToolUse"%s,"tool_name":"%s","tool_input":{"query":"opioid settlements"},"tool_use_id":"toolu_%s"}' "$1" "${3:+,\"agent_id\":\"$3\",\"agent_type\":\"general-purpose\"}" "$2" "$RANDOM"; }
prompt_p() { printf '{"session_id":"%s","hook_event_name":"UserPromptSubmit","prompt":"%s"}' "$1" "$2"; }
compact() { run "$SS" "{\"session_id\":\"$1\",\"source\":\"compact\"}"; }

# a file that exists, so the first-script voice deny never interferes with choice tests
touch "$P/code/a.R" "$P/code/a.py" "$P/code/a.jl" "$P/code/build.R"

################ choice families: should fire / should not ################
k=0
fires() { # family expect(1|0) file code-line
  k=$((k+1)); local sid="fam-$k"
  run "$SV" "$(write_p "$sid" "$P/code/$3" "x <- 1\\n$4\\ny <- 2")"
  local got=0; [ -s "$ST/cp-ref-pending-$sid" ] && got=1
  if [ "$got" = "$2" ]; then ok "$1 $([ "$2" = 1 ] && echo fires || echo silent): $4"; else bad "$1 $([ "$2" = 1 ] && echo fires || echo silent): $4"; fi
}
for l in 'df <- df %>% filter(year >= 2010)' 'df <- subset(df, x > 0)' 'df <- df %>% drop_na(y)' 'df <- na.omit(df)' \
         'df <- df %>% distinct(id, .keep_all = TRUE)' 'df <- df %>% inner_join(cw, by = c(\"zip\"))' 'df <- df %>% semi_join(keep, by = \"id\")'; do
  fires sample 1 a.R "$l"; done
for l in 'df = df.dropna(subset=[\"y\"])' 'df = df.drop_duplicates(\"id\")'; do fires sample 1 a.py "$l"; done
fires sample 1 a.jl 'df = dropmissing(df, :y)'
for l in 'n_distinct(df$id)' 'df %>% anti_join(cw, by = \"zip\")' '# df <- df %>% filter(year > 2010)' 'nrow(df)' 'x <- my_filter(df)'; do
  fires sample 0 a.R "$l"; done
for l in 'df <- df %>% left_join(cw, by = c(\"zip\"))' 'df <- merge(a, b, by = \"id\")' 'df <- df %>% summarise(y = sum(y), .by = c(id, year))' \
         'df <- df %>% complete(id, year)' 'df <- df %>% mutate(y = replace_na(y, 0))' 'df$y <- ifelse(is.na(df$y), 0, df$y)' \
         'df$y[is.na(df$y)] <- 0' 'df <- df %>% mutate(y = coalesce(y, 0))' 'df <- df %>% mutate(ly = log(y))' 'df <- df %>% mutate(ly = log1p(y))'; do
  fires construction 1 a.R "$l"; done
for l in 'df = pd.merge(a, b, on=\"id\", how=\"left\")' 'g = df.groupby(\"id\").y.sum()' 'df = df.fillna(0)'; do fires construction 1 a.py "$l"; done
for l in 'g = combine(groupby(df, :id), :y => sum)' 'df = leftjoin(df, cw, on = :zip)' 'df.ly = log.(df.y)'; do fires construction 1 a.jl "$l"; done
for l in 'colSums(is.na(df))' 'ggsave(\"fig.pdf\", width = 8.33, height = 5)' 'x <- catalog(y)' 'df %>% count(id) %>% filter_out_me'; do
  fires construction 0 a.R "$l"; done
for l in 'm <- feols(y ~ x | id + year, df)' 'm <- fepois(y ~ x | id, df)' 'm <- lm(y ~ x, df)' 'm <- glm(y ~ x, family = binomial, df)' \
         'a <- att_gt(yname = \"y\", tname = \"t\", idname = \"id\", gname = \"g\", data = df)' 'm <- feols(y ~ sunab(g, t) | id, df)' \
         'm <- ivreg(y ~ x | z, data = df)' 'r <- rdrobust(y, x, c = 0)' 'fit <- ranger(y ~ ., df)' 'fit <- cv.glmnet(X, y)' 'fit <- xgboost(data = X, label = y)' \
         'etable(m, cluster = ~state)' 'm2 <- update(m, weights = ~pop)'; do
  fires estimation 1 a.R "$l"; done
fires estimation 1 a.py 'from sklearn.linear_model import LassoCV'
fires estimation 1 a.jl 'res = optimize(θ -> -ll(θ), θ0, BFGS())'
for l in 'o <- nlm(f, p)' 'save(df, file = \"x.rda\")' 'etable(m)' 'summary(m)' 'x <- calm(y)'; do fires estimation 0 a.R "$l"; done

# idioms outside dplyr: base R and data.table subsets, pandas masks, SQL, dedups, more estimators
for l in 'df <- df[df$x > 0, ]' 'df <- df[df$state %in% keep, ]' 'df <- df[!is.na(df$y), ]' 'dt <- dt[year >= 2010 & pop > 0]' \
         'df <- unique(df)' 'df <- df %>% unique()' 'df <- df[!duplicated(df$id), ]' 'df <- df %>% group_by(id) %>% slice(1)' \
         'df <- df %>% slice_max(year, n = 1, by = id)'; do
  fires sample 1 a.R "$l"; done
for l in 'df = df.query(\"year >= 2010\")' 'df = df[df[\"x\"] > 0]' 'df = df.loc[df.x > 0, cols]' 'df = df[df[\"state\"].isin(keep)]'; do fires sample 1 a.py "$l"; done
for l in 'df = df[df.x .> 0, :]' 'df = unique(df, :id)'; do fires sample 1 a.jl "$l"; done
for l in 'n <- length(unique(df$id))' 'dt[, flag := x > 0]' 'x[1] <- 5' 'm[i, j] <- 0' 'if (cfg[key] > 0) x <- 1' 'sort(unique(df$state))'; do
  fires sample 0 a.R "$l"; done
fires sample 0 a.py 'states = df.state.unique()'
for l in 'g <- dt[, .(y = sum(y)), by = .(id, year)]' 'g <- aggregate(y ~ id, df, sum)' 'q <- dbGetQuery(con, \"SELECT id FROM t WHERE year > 2010\")' \
         'df <- df %>% mutate(y = winsorize(y))'; do fires construction 1 a.R "$l"; done
for l in 'm <- felm(y ~ x | id | 0 | state, df)' 'm <- did2s(df, yname = \"y\")' 'm <- feols(y ~ x, df, vcov = \"hetero\")'; do fires estimation 1 a.R "$l"; done
fires estimation 1 a.py 'm = sm.OLS(y, X).fit()'
fires estimation 1 a.jl 'm = reg(df, @formula(y ~ x + fe(id)))'

################ inline code: denied when it reads data or holds a choice line ################
S=inl1
run "$SV" "$(write_p $S "$P/code/build.R" 'm <- feols(y ~ w | id, df)')"
for c in "Rscript -e \\\"df <- readRDS('data/a.rds'); table(df\$x)\\\"" \
         "Rscript --vanilla -e \\\"summary(lm(y ~ x, mtcars))\\\"" \
         "R -e \\\"load('a.RData'); nrow(df)\\\"" \
         "julia -e \\\"using CSV, DataFrames; df = CSV.read('a.csv', DataFrame)\\\"" \
         "python3 -c \\\"import pandas as pd; print(pd.read_csv('a.csv').shape)\\\"" \
         "cd /tmp/proj && Rscript - <<'EOF'\\nlibrary(dplyr)\\ndf <- readRDS(\\\"a.rds\\\")\\ndf %>% filter(x > 0) %>% nrow()\\nEOF" \
         "R --no-save <<EOF\\ndf <- read.csv('a.csv')\\nEOF" \
         "python3 - <<EOF\\nimport polars as pl\\nEOF" \
         "echo \\\"summary(lm(y ~ x, readRDS('a.rds')))\\\" | Rscript -" \
         "cat > /tmp/s.R <<'EOF'\\ndf <- df %>% filter(x > 0)\\nEOF\\nRscript /tmp/s.R" \
         "cat <<EOF | tee /tmp/s.jl\\ndf = dropmissing(df, :y)\\nEOF"; do
  run "$SV" "$(bash_p $S "$c")"
  denied && printf '%s' "$out" | grep -q "temp directory" && ok "inline code denied: ${c%%\\n*}" || bad "inline code denied: ${c%%\\n*}" "$out"
done
run "$SV" "$(bash_p $S "Rscript -e \\\"df <- readRDS('data/a.rds')\\\"")"
denied && ok "inline code is denied again on the same call (the retry must be a file)" || bad "inline code is denied again on the same call (the retry must be a file)"
[ -s "$ST/cp-ref-pending-$S" ] && [ ! -e "$ST/cp-ref-requested-$S" ] \
  && ok "a denied inline call changes no state" || bad "a denied inline call changes no state"
run "$SV" "$(bash_p $S "Rscript -e \\\"x <- readRDS('a.rds')\\\"" agent-gp general-purpose)"
denied && ok "a subagent's inline code is denied too" || bad "a subagent's inline code is denied too"
run "$SV" "$(bash_p $S "Rscript -e \\\"x <- readRDS('a.rds')\\\"" agent-ref causal-powers:referee)"
[ -z "$out" ] && ok "the referee may look a fact up inline" || bad "the referee may look a fact up inline" "$out"
for c in "Rscript -e \\\"packageVersion('fixest')\\\"" "Rscript -e \\\"renv::restore()\\\"" "python3 -c \\\"import json; print(1)\\\"" \
         'Rscript code/build.R > logs/build.log 2>&1' 'Rscript code/build.R --engine x' "git commit -m \\\"drop Rscript -e readRDS calls\\\"" \
         "cat > /tmp/tool.py <<EOF\\nimport json\\nEOF" "grep -n readRDS code/build.R" 'python3 scripts/run.py -c config.yaml'; do
  run "$SV" "$(bash_p inl2 "$c")"
  denied && printf '%s' "$out" | grep -q "temp directory" && bad "not inline analysis code: $c" "$out" || ok "not inline analysis code: $c"
done

################ shell wrappers: a SLURM submission or a wrapper that calls an interpreter is a run ################
printf '#!/bin/bash\n#SBATCH --time=24:00:00\nmodule load R\nRscript code/build.R\n' > "$P/run.sh"
printf '#!/bin/bash\necho hello\n' > "$P/tidy.sh"
for c in 'bash run.sh' 'sbatch run.sh' './run.sh' 'cd /tmp/proj && bash -x run.sh' 'srun Rscript code/build.R' 'snakemake -j4'; do
  run "$PN" "$(prompt_p wrap1 'next')"
  run "$SV" "$(write_p wrap1 "$P/code/a.R" "m <- feols(y ~ x$RANDOM, df)")"
  run "$SV" "$(bash_p wrap1 "$c")"
  requested && ok "code run: $c" || bad "code run: $c" "$out"
done
for c in 'bash tidy.sh' 'cat run.sh' 'chmod +x run.sh'; do
  run "$PN" "$(prompt_p wrap2 'next')"
  run "$SV" "$(write_p wrap2 "$P/code/a.R" "m <- feols(y ~ x$RANDOM, df)")"
  run "$SV" "$(bash_p wrap2 "$c")"
  [ -z "$out" ] && ok "not a code run: $c" || bad "not a code run: $c" "$out"
done

################ referee: request at run, once per turn, only for new choice lines ################
S=ref1
SCRIPT='library(dplyr)\nlibrary(fixest)\n\n################ load ################\ndf <- readRDS(\"data/intermediate/panel.rds\")\nnrow(df)\n\n################ join ################\ndf <- df %>% left_join(cw, by = c(\"zip\")) # zip to county\nm <- feols(y ~ x | id + year, df, cluster = ~state)\nggplot(df, aes(year, y)) + labs(x = \"Year\")\nggsave(\"output/fig.pdf\")'
run "$SV" "$(write_p $S "$P/code/build.R" "$SCRIPT")"
denied && bad "write of an existing file is not denied" || ok "write of an existing file is not denied"
[ -n "$out" ] && ok "write of a script gets the voice as context" || bad "write of a script gets the voice as context"
requested && bad "write itself requests nothing" || ok "write itself requests nothing"
run "$SV" "$(bash_p $S 'cd /tmp/proj && Rscript code/build.R')"
requested && ok "first run after new choice lines requests the referee" || bad "first run after new choice lines requests the referee" "$out"
printf '%s' "$out" | grep -q "$P/code/build.R" && ok "request names the pending file" || bad "request names the pending file"
run "$SV" "$(bash_p $S 'Rscript code/build.R')"
[ -z "$out" ] && ok "second run in the same turn requests nothing" || bad "second run in the same turn requests nothing" "$out"
run "$PN" "$(prompt_p $S 'now add the controls')"
run "$SV" "$(bash_p $S 'Rscript code/build.R')"
[ -z "$out" ] && ok "rerun of unchanged code in a new turn requests nothing" || bad "rerun of unchanged code in a new turn requests nothing" "$out"
run "$SV" "$(write_p $S "$P/code/build.R" "$SCRIPT")"
run "$SV" "$(bash_p $S 'Rscript code/build.R')"
requested && bad "rewrite of the same script with the same choice lines requests nothing" || ok "rewrite of the same script with the same choice lines requests nothing"
run "$PN" "$(prompt_p $S 'relabel the axis')"
run "$SV" "$(edit_p $S "$P/code/build.R" 'labs(x = \"Year\")' 'labs(x = \"Calendar year\")')"
run "$SV" "$(bash_p $S 'Rscript code/build.R')"
[ -z "$out" ] && ok "edit to a non-choice line, then a run: nothing" || bad "edit to a non-choice line, then a run: nothing" "$out"
run "$PN" "$(prompt_p $S 'start the sample in 2012')"
run "$SV" "$(edit_p $S "$P/code/build.R" 'nrow(df)' 'df <- df %>% filter(year >= 2012)\nnrow(df)')"
run "$SV" "$(bash_p $S 'Rscript code/build.R')"
requested && ok "edit to one filter( line, then a run: referee requested" || bad "edit to one filter( line, then a run: referee requested" "$out"
run "$SV" "$(bash_p $S 'Rscript code/build.R')"
[ -z "$out" ] && ok "... and only once" || bad "... and only once" "$out"
run "$SV" "$(edit_p $S "$P/code/build.R" 'x' 'df <- df %>% filter(year >= 2014)')"
run "$PN" "$(prompt_p $S '<task-notification><task-id>a1</task-id> done</task-notification>')"
[ -e "$ST/cp-ref-requested-$S" ] && ok "agent traffic does not start a user turn" || bad "agent traffic does not start a user turn"
run "$SV" "$(bash_p $S 'Rscript code/build.R')"
[ -z "$out" ] && ok "a choice edited after the request waits for the next user turn" || bad "a choice edited after the request waits for the next user turn" "$out"
run "$PN" "$(prompt_p $S 'ok go on')"
run "$SV" "$(bash_p $S 'python3 -c \"print(1)\" && Rscript code/build.R')"
requested && ok "... and is requested at the first run of the next turn" || bad "... and is requested at the first run of the next turn" "$out"

S=ref2
run "$SV" "$(write_p $S "$P/code/a.R" 'm <- feols(y ~ x, df)' "agent-ref" "causal-powers:referee")"
[ -s "$ST/cp-ref-pending-$S" ] && bad "the referee's own writes make nothing pending" || ok "the referee's own writes make nothing pending"
run "$SV" "$(bash_p $S 'Rscript code/a.R')"
[ -z "$out" ] && ok "the referee's own writes request nothing" || bad "the referee's own writes request nothing" "$out"
run "$PN" "$(prompt_p $S 'have a subagent add fixed effects')"
run "$SV" "$(write_p $S "$P/code/a.R" 'm <- feols(y ~ x | id, df)' "agent-gp" "general-purpose")"
[ -s "$ST/cp-ref-pending-$S" ] && ok "another subagent's write makes the file pending" || bad "another subagent's write makes the file pending"
run "$SV" "$(bash_p $S 'Rscript code/a.R' "agent-gp" "general-purpose")"
[ -z "$out" ] && ok "a subagent's run never gets the request" || bad "a subagent's run never gets the request" "$out"
[ -s "$ST/cp-ref-requested-$S" ] && ok "a subagent's run makes the referee due for the main session's Stop" || bad "a subagent's run makes the referee due for the main session's Stop"
[ -e "$ST/cp-turn-code-$S" ] && bad "a subagent's run does not mark the main turn as having run code" || ok "a subagent's run does not mark the main turn as having run code"
run "$SV" "$(bash_p $S 'Rscript code/a.R')"
[ -z "$out" ] && ok "... and the main session's run in that turn adds no second request" || bad "... and the main session's run in that turn adds no second request" "$out"
[ -e "$ST/cp-turn-code-$S" ] && ok "a main-session run marks the turn as having run code" || bad "a main-session run marks the turn as having run code"
agent_p() { printf '{"session_id":"%s","hook_event_name":"PreToolUse","tool_name":"%s","tool_input":{"description":"audit","subagent_type":"%s","run_in_background":true,"prompt":"read code/a.R"},"tool_use_id":"toolu_%s"}' "$1" "$2" "$3" "$RANDOM"; }
run "$SV" "$(agent_p $S Agent general-purpose)"
[ -e "$ST/cp-ref-dispatched-$S" ] && bad "an Agent call to another agent is not a referee dispatch" || ok "an Agent call to another agent is not a referee dispatch"
run "$SV" "$(agent_p $S Agent causal-powers:referee)"
[ -z "$out" ] && [ -e "$ST/cp-ref-dispatched-$S" ] && ok "an Agent call to the referee is recorded, silently" || bad "an Agent call to the referee is recorded, silently" "$out"
run "$PN" "$(prompt_p $S 'thanks, next')"
[ -e "$ST/cp-ref-dispatched-$S" ] || [ -e "$ST/cp-turn-code-$S" ] || [ -e "$ST/cp-ref-requested-$S" ] && bad "a typed prompt clears the turn markers" || ok "a typed prompt clears the turn markers"

S=ref5; RA=agent-ref; RT=causal-powers:referee
run "$SV" "$(write_p $S "$P/code/ref_new.R" 'df <- df %>% filter(x > 0)' $RA $RT)"
[ -z "$out" ] && ok "referee: its first new script is neither denied nor given the voice" || bad "referee: its first new script is neither denied nor given the voice" "$out"
run "$SV" "$(web_p $S WebSearch $RA | sed 's/general-purpose/causal-powers:referee/')"
[ -z "$out" ] && ok "referee: no acquisition card" || bad "referee: no acquisition card" "$out"
run "$SV" "$(bash_p $S 'Rscript -e \"library(rvest)\"' $RA $RT)"
[ -z "$out" ] && ok "referee: no card on a scraper run" || bad "referee: no card on a scraper run" "$out"
[ -e "$ST/cp-ref-requested-$S" ] || [ -s "$ST/cp-ref-pending-$S" ] && bad "referee: no pending or due work" || ok "referee: no pending or due work"
for c in 'git status' 'ls code/python_scripts' 'cat code/a.R' 'pip install pandas'; do
  run "$PN" "$(prompt_p ref3 'next')"
  run "$SV" "$(write_p ref3 "$P/code/a.R" "m <- feols(y ~ x$RANDOM, df)")"
  run "$SV" "$(bash_p ref3 "$c")"
  [ -z "$out" ] && ok "not a code run: $c" || bad "not a code run: $c" "$out"
done
run "$SV" "$(bash_p ref3 'git commit -m x')"
run "$PN" "$(prompt_p ref3 'next')"; run "$SV" "$(write_p ref3 "$P/code/a.R" "m <- feols(y ~ z, df)")"
run "$SV" "$(bash_p ref3 'git commit -m \"make the python plots\"')"
[ -z "$out" ] && ok "a commit message naming make or python is not a code run" || bad "a commit message naming make or python is not a code run" "$out"
for c in 'Rscript code/a.R' 'R -e \"source(1)\"' 'R CMD BATCH code/a.R' 'julia --threads 8 code/a.jl' 'python code/a.py' 'cd code && python3 a.py' 'quarto render paper.qmd' 'make all'; do
  run "$PN" "$(prompt_p ref4 'next')"
  run "$SV" "$(write_p ref4 "$P/code/a.R" "m <- feols(y ~ x$RANDOM, df)")"
  run "$SV" "$(bash_p ref4 "$c")"
  requested && ok "code run: $c" || bad "code run: $c" "$out"
done

################ voice: first new script denied once, Rmd takes the R voice ################
S=voice1
run "$SV" "$(write_p $S "$P/code/new_build.R" 'df <- df %>% filter(x > 0)')"
denied && ok "first new R script is denied with the voice" || bad "first new R script is denied with the voice"
[ -s "$ST/cp-ref-pending-$S" ] && bad "a denied write records no choice lines" || ok "a denied write records no choice lines"
run "$SV" "$(write_p $S "$P/code/new_build.R" 'df <- df %>% filter(x > 0)')"
denied && bad "the retry is not denied" || ok "the retry is not denied"
[ -s "$ST/cp-ref-pending-$S" ] && ok "the retry records its choice lines" || bad "the retry records its choice lines"
run "$SV" "$(write_p voice2 "$P/code/report.Rmd" 'x <- 1')"
printf '%s' "$out" | grep -q "R voice" && ok ".Rmd gets the R voice" || bad ".Rmd gets the R voice" "$out"
printf '%s' "$out" | grep -q "temp dir" && ok "the R voice carries the figure line" || bad "the R voice carries the figure line"

################ the author's standards: in the first-script deny for R and Julia only ################
for ext in R jl py; do
  run "$SV" "$(write_p "std-$ext" "$P/code/std_new.$ext" 'x <- 1')"
  if [ "$ext" = py ]; then
    denied && ! printf '%s' "$out" | grep -q "BJS imputation" && ok "first new .py deny has no standards" || bad "first new .py deny has no standards" "$out"
  else
    denied && printf '%s' "$out" | grep -q "BJS imputation" && ok "first new .$ext deny carries the standards" || bad "first new .$ext deny carries the standards"
  fi
done
for i in 1 2 3 4 5 6 7 8 9 10; do run "$SV" "$(write_p std-rem "$P/code/a.R" "x <- $i")"; done
printf '%s' "$out" | grep -q "reminder" && ! printf '%s' "$out" | grep -q "BJS imputation" && ok "the 10th-write reminder has no standards" || bad "the 10th-write reminder has no standards" "$out"
run "$SV" "$(write_p std-edit "$P/code/a.R" 'x <- 1')"
printf '%s' "$out" | grep -q "BJS imputation" && bad "edit-time voice context has no standards" || ok "edit-time voice context has no standards"

################ cards: acquisition and commit, once per epoch, never twice per call ################
S=card1
run "$SV" "$(web_p $S WebSearch)"; denied && ok "first WebSearch denied with the acquisition card" || bad "first WebSearch denied with the acquisition card"
printf '%s' "$out" | grep -q "exhausted" && ok "acquisition card text delivered" || bad "acquisition card text delivered"
run "$SV" "$(web_p $S WebSearch)"; denied && bad "second WebSearch passes" "$out" || ok "second WebSearch passes"
run "$SV" "$(web_p $S WebFetch)"; denied && bad "WebFetch after WebSearch passes (same card)" || ok "WebFetch after WebSearch passes (same card)"
run "$SV" "$(web_p $S WebFetch agent-x)"; denied && ok "a subagent gets its own acquisition card" || bad "a subagent gets its own acquisition card"
run "$SV" "$(bash_p $S 'git commit -m \"build panel\"')"; denied && ok "first git commit denied with the commit card" || bad "first git commit denied with the commit card"
printf '%s' "$out" | grep -q "100 MB" && ok "commit card text delivered" || bad "commit card text delivered"
run "$SV" "$(bash_p $S 'git commit -m \"build panel\"')"; denied && bad "second git commit passes" || ok "second git commit passes"
run "$SV" "$(bash_p card2 'git -C /tmp/proj commit -am wip')"; denied && ok "git -C dir commit fires" || bad "git -C dir commit fires"
for c in 'git status' 'git log --grep commit' 'echo commit' 'git add -A'; do
  run "$SV" "$(bash_p card3 "$c")"; denied && bad "commit card silent: $c" || ok "commit card silent: $c"; done
compact "$S"
run "$SV" "$(web_p $S WebSearch)"; denied && ok "after a compaction the acquisition card is due again" || bad "after a compaction the acquisition card is due again"
run "$SV" "$(bash_p $S 'git commit -m x')"; denied && ok "after a compaction the commit card is due again" || bad "after a compaction the commit card is due again"
run "$SV" "$(bash_p $S 'git commit -m x')"; denied && bad "... once" || ok "... once"
printf 'import requests\nr = requests.get(URL)\n' > "$P/code/scrape.py"
printf 'library(rvest)\npg <- read_html(url)\n' > "$P/code/scrape.R"
printf 'import pandas as pd\ndf = pd.read_csv(\"a.csv\")\n' > "$P/code/clean.py"
run "$SV" "$(bash_p card4 'python code/scrape.py')"; denied && ok "first run of a requests script denied with the acquisition card" || bad "first run of a requests script denied with the acquisition card"
run "$SV" "$(bash_p card4 'python code/scrape.py')"; denied && bad "its retry passes" || ok "its retry passes"
run "$SV" "$(bash_p card5 "Rscript $P/code/scrape.R")"; denied && ok "rvest script (absolute path) fires" || bad "rvest script (absolute path) fires"
run "$SV" "$(bash_p card6 'Rscript -e \"library(httr2); req_perform(request(u))\"')"; denied && ok "inline httr2 code fires" || bad "inline httr2 code fires"
run "$SV" "$(bash_p card7 'python code/clean.py')"; denied && bad "acquisition silent on a script with no web call" || ok "acquisition silent on a script with no web call"
run "$SV" "$(bash_p card7 'Rscript code/build.R')"; denied && bad "acquisition silent on build.R" || ok "acquisition silent on build.R"
run "$SV" "$(bash_p card8 'git commit -m wip && python code/scrape.py')"
denied && printf '%s' "$out" | grep -q "100 MB" && printf '%s' "$out" | grep -q "exhausted" && ok "one call due for two cards: one deny carrying both" || bad "one call due for two cards: one deny carrying both" "$out"
run "$SV" "$(bash_p card8 'git commit -m wip && python code/scrape.py')"; denied && bad "no call is denied twice" || ok "no call is denied twice"
S=card9
run "$SV" "$(write_p $S "$P/code/v1.R" 'x <- 1')"; run "$SV" "$(write_p $S "$P/code/v1.R" 'x <- 1')"
run "$SV" "$(write_p $S "$P/code/a.R" 'x <- 2')"; [ -z "$out" ] && ok "voice: no reminder between compactions" || bad "voice: no reminder between compactions" "$out"
compact "$S"
run "$SV" "$(write_p $S "$P/code/a.R" 'x <- 3')"; printf '%s' "$out" | grep -q "reminder" && ok "voice: reminder after a compaction" || bad "voice: reminder after a compaction" "$out"
run "$SV" "$(write_p $S "$P/code/a.R" 'x <- 4')"; [ -z "$out" ] && ok "voice: ... once" || bad "voice: ... once" "$out"

################ fail open: unwritable TMPDIR denies nothing ################
T="$WORK/no/such/dir"
run "$SV" "$(write_p fo "$P/code/brand_new.R" 'df <- df %>% filter(x > 0)')"; [ -z "$out" ] && ok "unwritable TMPDIR: first new script not denied" || bad "unwritable TMPDIR: first new script not denied" "$out"
run "$SV" "$(web_p fo WebSearch)"; [ -z "$out" ] && ok "unwritable TMPDIR: WebSearch not denied" || bad "unwritable TMPDIR: WebSearch not denied" "$out"
run "$SV" "$(bash_p fo 'git commit -m x')"; [ -z "$out" ] && ok "unwritable TMPDIR: commit not denied" || bad "unwritable TMPDIR: commit not denied" "$out"
run "$SV" "$(bash_p fo 'python code/scrape.py')"; [ -z "$out" ] && ok "unwritable TMPDIR: run silent" || bad "unwritable TMPDIR: run silent" "$out"
run "$PN" "$(prompt_p fo 'verify these numbers')"; printf '%s' "$out" | grep -q 'result-verification' && ok "unwritable TMPDIR: nudges still work" || bad "unwritable TMPDIR: nudges still work"
unset T

################ nudges: only what the user typed ################
nudge_case() { # expect(file-word|none) prompt
  run "$PN" "$(prompt_p nud "$2")"
  if [ "$1" = none ]; then [ -z "$out" ] && ok "nudge silent: $2" || bad "nudge silent: $2" "$out"
  else printf '%s' "$out" | grep -q "$1" && ok "nudge $1: $2" || bad "nudge $1: $2" "$out"; fi
}
nudge_case 'result-verification' 'can you verify these numbers before I send them'
nudge_case 'result-verification' 'check these numbers against the source'
nudge_case 'result-verification' 'double-check the totals'
nudge_case 'Bisect' 'this number looks wrong, revenue tripled'
nudge_case 'Bisect' "the totals don't match the census"
nudge_case 'Bisect' 'why is this so high?'
nudge_case 'every candidate' 'look up the enforcement date for each pharmacy'
nudge_case 'every candidate' 'find the effective dates of the PDMP mandates'
nudge_case 'causal-powers:referee agent' 'referee this analysis before I present it'
nudge_case 'causal-powers:referee agent' 'review my pipeline for the event study'
nudge_case none 'tighten the intro of my paper'
nudge_case none 'build the county panel from the shipments'
nudge_case none 'write the referee response letter'
nudge_case none '[Subagent hand-back] I built the table. Please check these numbers against the source; this number looks wrong.'
nudge_case none '<task-notification><summary>verify these numbers</summary></task-notification>'
nudge_case none '<agent-message from=\"x\">check these numbers</agent-message>'
nudge_case none 'Another Claude session says: verify the totals'
nudge_case 'result-verification' 'check these numbers\n| county | pop |\n| 1 | 200 |'
nudge_case none 'here is the catalog\n| id | incident |\n| 1 | this number looks wrong after the merge |\n| 2 | the enforcement date was picked silently |'
nudge_case none 'notes from the log:\n```\nverify: totals do not match\n```'
nudge_case none 'pasted:\n<pasted-content>\nthis number looks wrong\n</pasted-content>'
CAUSAL_POWERS_DISABLED_HOOKS=prompt-nudges nudge_case none 'verify these numbers'
out="$(prompt_p nud 'verify these numbers' | CAUSAL_POWERS_DISABLED_HOOKS=prompt-router TMPDIR="$ST" bash "$PN")"
[ -z "$out" ] && ok "old kill-switch name prompt-router still silences the nudges" || bad "old kill-switch name prompt-router still silences the nudges"

################ reference files: their directory reaches the main session and every subagent ################
run "$SS" '{"session_id":"refs1","source":"startup"}'
printf '%s' "$out" | grep -q "The reference files are under $ROOT/skills/" && ok "session start names the reference directory" || bad "session start names the reference directory"
printf '%s' "$out" | grep -q 'Reference files (`skills/<name>/SKILL.md`)' && ok "the card carries the index of references" || bad "the card carries the index of references"
printf '%s' "$out" | grep -q 'standing answers' && ok "the card carries the author's standing answers" || bad "the card carries the author's standing answers"
run "$ROOT/hooks/subagent-context" '{}'
printf '%s' "$out" | grep -q "$ROOT/skills/<name>/SKILL.md" && ok "subagent start names the reference directory" || bad "subagent start names the reference directory"

################ version notice: only when the published version is newer than the loaded one ################
# a copy of the hook beside a plugin.json at 0.9.0, and a fresh cache file so no fetch is made
VP="$WORK/vplugin"; VT="$WORK/vstate"; mkdir -p "$VP/hooks" "$VP/.claude-plugin" "$VT"
cp "$SS" "$ROOT/hooks/session-context.md" "$VP/hooks/"
printf '{"name": "causal-powers", "version": "0.9.0"}\n' > "$VP/.claude-plugin/plugin.json"
notice() { # $1 published version
  printf '%s\n' "$1" > "$VT/causal-powers-remote-version"
  T="$VT" run "$VP/hooks/session-start" '{"session_id":"ver1","source":"startup"}'
  printf '%s' "$out" | grep -q 'Plugin stale'
}
notice "1.0.0" && ok "version notice: published is newer" || bad "version notice: published is newer"
notice "0.10.0" && ok "version notice: fields compare as numbers (0.10.0 is newer than 0.9.0)" || bad "version notice: fields compare as numbers"
notice "0.9.0" && bad "version notice: silent when equal" || ok "version notice: silent when equal"
notice "0.8.5" && bad "version notice: silent when the loaded copy is ahead" || ok "version notice: silent when the loaded copy is ahead"

echo "----"
[ "$fails" -eq 0 ] && echo "ALL PASS ($n)" || echo "$fails FAILURE(S) of $n"
exit "$fails"
