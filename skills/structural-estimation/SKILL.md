---
name: structural-estimation
description: The structural model card, per-parameter identification, Monte-Carlo recovery, integration checks, and counterfactuals that re-solve equilibrium.
disable-model-invocation: true
---

# Structural Estimation

**Model card before machinery.** No estimation code is written until a model card is on file and the user has signed it. A load-bearing change to the card (conduct, the random-coefficient distribution, what is a primitive and what is held fixed, the estimand) goes back to the user before any code changes.

**Identification per parameter.** Every parameter has a named source of variation or a named moment that moves it and not its neighbours. Convergence is not identification.

**Recovery at the estimate.** Simulate from the model at known parameters, start far away, and show the estimator comes back. Do it across the parameter space and again at the θ̂ the real data produced.

**Twice the nodes.** Rerun the real estimate with twice the quadrature nodes or simulation draws. If the likelihood or θ̂ moves, the integral is not resolved and θ̂ is not yet an estimate.

**Counterfactuals re-solve equilibrium.** Prices, entry, bids, or policies that respond to the change are recomputed. Holding an endogenous object fixed is reduced form with extra steps.

Structural work is written in Julia as the paper's equations. Go structural only when the question needs a world the data does not contain, a welfare number, or a mechanism reduced form cannot separate. If a quasi-experiment answers it, the quasi-experiment wins.

## The model card

Write the card as soon as the model is roughly understood, before it is right. A row left blank on day one is the useful finding: it marks a parameter nobody can yet identify. Save it under `docs/analysis/` with the other decision records.

1. **Target counterfactual and the decision it informs.** Name the world ("post-merger prices", "uptake if search cost were zero") and why reduced form cannot reach it. The finished scenario set is not needed yet.
2. **Primitives estimated, and what is calibrated or held fixed.** A primitive must be invariant to the policy studied. An elasticity is not a primitive; the taste and cost parameters behind it are.
3. **Model.** Utility or payoff, the equilibrium concept, and the map from primitives to observables, with every subscript defined.
4. **Identification, per parameter.** What moves each one, the instrument or shifter it leans on, and the one untestable assumption the counterfactual rests on.
5. **Estimation plan.** Estimator, moments or likelihood, instruments, and the recovery design.
6. **Counterfactual design.** A sketch now, finished after recovery and fit pass. It does not gate estimation.

The card meets the paper's presentation standard: equations with subscripts and levels defined, the economic intuition for each mechanism, and the precedent for the model class.

Every fix to the estimator beyond a rename or one-liner gets a three-line spec first: what is wrong, what changes, and what fixed looks like (recovers θ★ from a distant start; gradient matches finite differences).

## Identification questions the author asks

For each parameter, say which feature of the data would move if the parameter moved. Heterogeneity parameters need variation in who faces which choice set, never one market. A price coefficient needs cost shifters that move price for reasons unrelated to demand. Dynamic parameters need state variation over time. Sensitivity of estimates to moments (Andrews, Gentzkow and Shapiro) makes the map explicit.

One line per common class:

- **Demand (logit to BLP) with supply.** Which instruments move the random coefficients, as opposed to the mean price coefficient? Differentiation instruments (Gandhi and Houde) are the usual answer.
- **Dynamic discrete choice.** What separates the discount factor from payoff scale? Usually nothing, so it is fixed and stated as fixed.
- **Entry and games.** Which equilibrium-selection rule is assumed, and is the model point- or set-identified?
- **Auctions.** Private or common values, and does variation in the number of bidders let the data say which?
- **Consideration sets.** What shifter moves the choice set but not utility?
- **Search.** Is there observed search behaviour, or does identification lean on the shape of price dispersion alone?

**Consideration and search need a shifter.** Preferences and consideration are not separately identified without a variable that moves the set or the search but not utility: ad exposure, shelf or result position, a default, the rollout of a comparison tool. Without one, stop and tell the user before estimating.

## Recovery

Recovery catches both a coding error in the objective and a parameter the data cannot pin down. It comes before real data, in one harness script per model; its result goes in the phase golden. There are no per-script probe or pin files.

- Simulate at θ★, estimate from a θ₀ far from θ★, and check that it returns. Several θ★ draws across the space, several starts, many seeds.
- Shrink the sample (N, markets, draws) to make it cheap. Never shrink the dimension of θ; a smaller toy certifies nothing.
- Vary N and confirm the spread of θ̂ tightens.
- Profile each parameter around the optimum; a flat axis is an unidentified parameter. Then check the smallest eigenvalue of the Hessian (or G'WG). A near-zero value is a ridge the profiles miss, and its eigenvector names the combination.
- Pass when mean |θ̂ − θ★| is within about two Monte-Carlo standard errors. Tolerances are in MC-SE units, never percent of θ★, which is vacuous at θ★ = 0.

Then the two runs on the real estimate: recovery repeated at θ̂, because a failure can live only in the region the data put you in (a large σ); and the rerun at twice the nodes. A σ̂ of 8.74 that moved with the node count is the case this catches.

The reps run with `@everywhere` and `pmap`, `Random.seed!(k)` inside each rep, inside the one script. Gradient checks, starting values, tolerances, and what to save: `skills/structural-estimation/references/estimation-and-gradients.md`.

## Fit before counterfactuals

Recovery proves the algorithm, not the model. Before any counterfactual:

- Match moments that were not targeted (second choices, a held-out moment).
- Refit on a subset of markets or periods and predict the rest.
- Set the model-implied own-price elasticity at observed prices beside a credible reduced-form or IV estimate on the same data. A large gap is misspecification; resolve it before extrapolating.

## Counterfactuals

- Re-solve the equilibrium under the changed primitives: Bertrand prices after a merger, the dynamic program after a subsidy, the entry game after a cost change, the bid function after a new reserve, search and pricing after a search-cost cut.
- One scenario per mechanism the model adds over reduced form. Change that primitive, hold the rest, re-solve, read the difference. Each scenario names its mechanism, the primitive changed, the result in welfare or other interpretable units, and the assumption it leans on hardest.
- When that assumption is shaky, propose its plausible range (conduct, discount factor, the consideration form, θ drawn from its estimated distribution) as one of the approved robustness checks, and report the envelope once it has run.
- An implausible counterfactual is traced to a data step first, then to the model.

## The model is the user's choice

Utility form, the random-coefficient distribution, conduct, the consideration or search mechanism, and the estimator are the user's decisions. Bring the threat, the candidate changes, and a recommendation. A switch from Bertrand to collusion or an added random coefficient is never made to tame a magnitude.

## Tools

Hand-roll the estimator in Julia: Optim with ForwardDiff, JuMP with Ipopt for MPEC, Sobol or Halton draws from QuasiMonteCarlo.jl. `pyblp` (Conlon and Gortmaker) is a cross-check on a BLP estimate, not the default tool.
