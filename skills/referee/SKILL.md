---
name: referee
description: Referee read of the whole pipeline behind a headline number, by the referee agent.
disable-model-invocation: true
---

# Referee

Headline or scope: $ARGUMENTS

In Codex, take the headline or scope from the request accompanying the invocation. If no headline was named and the session has more than one, ask which.

Review the whole pipeline behind the headline. On Claude Code, dispatch `causal-powers:referee`. On Codex, use `spawn_agent` with `agent_type: causal-powers-referee` and wait for the report. If that role is unavailable, use the Causal Powers package's `agents/referee.md` body as instructions for a general-purpose subagent. If delegation is unavailable, apply those instructions in the current session. Find the package root in session context or the installed card. When this skill is loaded directly from the package, the root is two directories above this skill directory.

Give the agent:

- the headline number or exhibit, and the user's question in a sentence or two;
- every script from raw data to that number, in run order, with paths;
- the outputs and logs those scripts wrote;
- the project root, so it can read `docs/LESSONS.md` and `docs/analysis/`;
- the absolute path to the directory containing this skill and its siblings, for depth on a design.

Do not give it your conclusion or your own list of worries: it reads cold. It flags and looks up facts; it does not re-estimate, and neither do you on its behalf.

When it returns, answer every row. An ask row goes to the user as a question with the two options and the fact that separates them. A fix row that cites the plan or a recorded ruling and keeps the sample and estimand is fixed, with the old and new value of any number the user has seen; any other fix row is asked first. A disclose row becomes a line in Choices I made. Report its "Not visible to me" list as it stands.

## Settling a critique

A point from a coauthor or a journal is settled the same way. Before agreeing or disagreeing, form the claim it makes about the data and run the one look that tests it: "this join double-counts" is settled by the duplicated-key count and the row counts before and after. A confirmed defect is a fix row; a refuted point is answered with the output that refutes it. Two reasonable options that give different numbers are the user's call: show both with the numbers that exist and a recommendation. A point no fact can settle stays open: say what would settle it. The user's ruling on a point is recorded once: the decision ledger when the project keeps one, `docs/LESSONS.md` otherwise.
