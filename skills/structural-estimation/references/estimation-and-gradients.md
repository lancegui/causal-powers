# Estimation practice: gradients, starts, tolerances, saves

The rules. Check every gradient against finite differences before the optimizer sees it. Run several starting values and report the spread of optima. Keep the inner-loop tolerance tighter than the outer one. Save after anything expensive, with seeds, draws, tolerances, and optimizer recorded beside the estimate. Estimation runs carry no asserts; the numbers are looked at, printed as bare expressions.

## Gradients

AD first: ForwardDiff in Julia differentiates the objective exactly, including a fixed-point inner loop if you differentiate the solved condition through the implicit-function theorem rather than the iterations. Hand-derive only what AD cannot traverse.

When deriving by hand, work one group at a time. Structural objectives are sums over independent markets, individuals, or auctions, so derive the gradient for one representative group (one market's share Jacobian, one person's score) and sum. The groups also parallelize cleanly.

A dropped term or a sign error does not throw; it steers the optimizer somewhere wrong. Compare at two or three random θ:

```julia
fd_grad(obj, θ; h = 1e-6) = [(obj(θ .+ h .* e) - obj(θ .- h .* e)) / (2h) for e in eachcol(Matrix(I, length(θ), length(θ)))]
maximum(abs.(ForwardDiff.gradient(obj, θ) .- fd_grad(obj, θ)))
```

Agreement to six to eight digits passes. Complex-step differences are exact to machine precision when central differences are too noisy.

When neither AD nor a closed form works, use complex-step or central differences with a tight inner tolerance, or move to MPEC (JuMP with Ipopt) so no nested tolerance can bias the gradient (Dubé, Fox and Su).

## Starting values

The objective is non-convex. One start finds a local minimum. Run several, including starts far from the current best, and print the spread of objective values and θ̂ reached. In the recovery harness the distant start is the point: it tests identification and code together.

## Tolerances

State both tolerances. The inner contraction or Bellman tolerance sits well below the outer optimizer's. A loose inner loop leaks into the outer gradient through the chain rule and biases θ̂ without any warning.

## Integration

Use quasi-Monte-Carlo draws (Halton, Sobol, or MLHS) and report which and how many. Fix the seed for every draw set and store it with the result. The rerun at twice the nodes or draws is part of the estimate, not an optional extra.

## Recovery harness shape

One script per model. Each rep `k` sets `Random.seed!(k)`, simulates at θ★, estimates from several distant starts, and returns the best θ̂. Loop over θ★ draws and sample sizes with `pmap`, workers sized to cores minus one. Then the surface at θ̂:

```julia
profile(θ, k, grid) = [(v, objective(setindex!(copy(θ), v, k))) for v in grid]

H = ForwardDiff.hessian(objective, θ̂)
λ, V = eigen(Symmetric(H))
λ[1], V[:, 1]
```

A flat profile is an unidentified parameter; a near-zero λ[1] is a ridge along V[:, 1]. Freeze a (θ★, seed) to θ̂ pair in the phase golden. When the estimation code changes, rerun that recovery before estimating on real data again: recovery is part of the estimator, not a verification of a reported number.

## Inference notes the author keeps

- Simulated likelihood carries a log bias that shrinks with draws; report the draw count.
- Two-step estimators (CCP, GPV) need the first stage's error in the second-stage standard errors, analytically or by bootstrapping both steps together.
- Cluster at the market or auction, the unit of the equilibrium.
- Read a J-test as a specification signal.

## What to save

`@save` to JLD2 after each expensive step: the simulated datasets and recovery results, the real θ̂ with the objective value and the Hessian, and each counterfactual's re-solved equilibrium. Beside each estimate record the optimizer, both tolerances, draw type and count, seeds, and starting values. A structural estimate that cannot be rerun from a clean session from those records is not finished.

## Choosing the estimator

GMM, simulated moments, NLS, simulated likelihood, nested fixed point, MPEC, or CCP: the choice is part of the model and goes on the card for the user to sign.
