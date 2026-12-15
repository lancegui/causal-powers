---
name: descriptive-evidence
description: Use when the deliverable describes the data rather than estimating an effect, a counterfactual or a prediction - a trend, a growth plot, summary statistics or a Table 1, a distribution, a descriptive map or choropleth, or the motivating facts of a paper - so that comparability, composition and rates are settled before the fact is reported.
---

# Descriptive evidence

**Settle comparability before computing.** Real or nominal (name the deflator and base year), per capita or total (name the denominator), and whose experience the weights represent. These go in the methods preview; an open one that changes what the fact means is asked before the number is built.

**Run the composition check on anything that moves or differs.** Before believing an aggregate change or gap, split it into the change within groups and the change in the mix, and plot the subgroups. Check who is in the sample in each period.

**Maps show rates, not counts.** An area-level map shows a rate per population in levels (deaths per 100,000). A count map shows where people live.

**Keep the verbs descriptive.** "Rose alongside", "is higher among", "is concentrated in". A striking fact motivates a causal question; it does not answer it.

**A fact you will report survives about three alternative cuts** (another deflator, weighting, window or denominator), agreed in the plan. A fact that flips under one is narrowed to where it holds.

## Comparability

- **Denominator.** A count and a rate per 100,000 can move in opposite directions when population moves. Hold the denominator fixed across the series. Changing per 1,000 to per 100,000 is display; changing the population it is divided by is not.
- **Deflation.** Dollar series are real, with the deflator (CPI, PCE, a sector index) and base year in the figure note.
- **Weights.** Survey, population, value and equal weights answer different questions. A pooled per-patient rate and an equal-weight mean of site rates are different facts. The same weights are used in the aggregate, the table and the figure.
- **Unit and collapse.** Name what one row is. Collapsing a panel to one value per unit (one year, pooled unit-years, each unit's mean) changes medians and shapes on an unbalanced panel and is asked about.
- **Window.** A trend that starts in a trough or ends at a peak belongs to the window. State it.
- **Order of operations.** A ratio of totals differs from a mean of unit ratios. Say which.

## The composition check

When an aggregate moves, compute the within part (mix held at the base period) and the between part (group values held fixed). If most of the change is between, the sentence is about the mix. Use shift-share for aggregates over industries or regions, and Oaxaca for a gap between two groups. Facet by subgroup before averaging; Simpson's paradox is invisible in the aggregate and plain in the facets.

Selection into the sample is the same failure over time. If units enter or exit, or a source's coverage or definition changes, show the trend for a fixed cohort beside the trend for everyone reporting. A break that lines up with a coverage change is a measurement artifact until shown otherwise. In one project a correlation of 0.55 between repositories became insignificant within them; the between and within facts are reported as different facts.

Before trusting a missing row as zero, compare each source's coverage window with the panel's. A file that starts in 2013 coded as zero in 2012 makes a trend.

## Plausibility of a level

Internal checks show the number is computed right, not that it measures what its name says. When the level matters, set it against one outside anchor: a known shock that should move it, an independent estimate of the same quantity, or a wider definition along the dimension the source might miss. A gap of an order of magnitude is explained with a mechanism (a narrower construct, a coverage limit) in the fact's own sentence. Changing the construct to match the benchmark is a metric change and the user's decision.

## Distributions

Report the median, key percentiles and the spread alongside the mean for anything heavy-tailed, and show the shape (histogram, density or ECDF) when skew, a mass at zero or a cap carries the point. A log axis suits multiplicative quantities. A mean that moves without a change in shape and a shape change without a moving mean are different facts.

## Figures

Axes show the agreed quantity in levels. An index to a base year is a comparison choice and goes in the methods preview. Show the points or a band under any smoother. Avoid two y-axes; their scales can manufacture co-movement. Figures are saved as PDF, and the PDF itself is looked at before reporting.

## Maps

- The mapped quantity is a rate per population in levels unless total burden is the question, and then the count is labelled as such.
- The spatial unit is an aggregation choice: county, tract and ZIP can give opposite patterns. Pick it deliberately and state it.
- State the colour breaks (quantile, equal interval, Jenks) and the number of bins; do not search for the breaks that dramatize.
- The spatial join gets the same checks as any merge. A point-in-polygon join silently drops points outside every polygon, and a point-to-owner join double plots. Print rows before and after and list the unmatched points.
- A map shows where, not why.

## Table 1

Built with `stargazer(type = "text")` or `fixest::etable`; `modelsummary` only where the project already uses it. The header states the unit of observation, the sample period, the weights and the N. Columns are the groups the paper compares (treated and comparison, by period where it matters). Rows report mean and SD, with the median for heavy-tailed variables. Dollar rows are real with the base year in the note; area outcomes are rates per 100,000. The note states exclusions with counts. Totals reconcile to the source.

## Adjusted associations

A regression with controls reported as a correlate table keeps descriptive verbs. A mediator or collider among the controls garbles a descriptive association as surely as a causal one.
