# Lessons

A per-project record of the silent failures that bit a real analysis, of what was
tried and why the work changed direction, and of the choices the user settled. The
model consults it at the start, before a join and before reporting; the referee
reads it on every audit, so a settled choice is not raised again. It belongs to
*your* project, not to the plugin, so this copy ships empty.

<!--
One dated paragraph per lesson, a bold sentence first. Add an issue heading once
several lessons share a topic. Two made-up examples of the shape:

- **Basket counts double in stores whose till system changed** (2026-06-12). The
  2019 switch records each basket twice. Caught by counting baskets per store-month
  around the switch. Any outcome built from basket counts has the same exposure.
- **Reversal rows are dropped** (user rule, 2026-06-10, every output). The source
  owner confirmed they are already netted in quantity_net.

What to write:
- What did we try and see? Name the outcome, the design and the data.
- Why did it matter? Say why we stopped or switched, if that is known.
- Where else might it matter? Name the shared feature and where the likeness ends.

A decision carries one label: who ruled and when, as in (user rule, 2026-06-10),
with the output it was made for. A note without the label is an observation, and
the referee treats it as open. When the project has docs/analysis/decisions.yaml the
ruling goes there, and this file names the decision id at most.

Keep no summary of the current specification here. It goes stale the day a
ruling changes it; a session reads the specification from the ledger, or from the
plan where there is no ledger.

Routine reruns stay out. /causal-powers:consolidate checks this file against
later rulings and retired work, proposes the few lines to change and waits for you.
-->
