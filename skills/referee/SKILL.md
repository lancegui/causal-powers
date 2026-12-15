---
name: referee
description: Referee read of the whole pipeline behind a headline number, by the referee agent.
disable-model-invocation: true
---

# Referee

Headline or scope: $ARGUMENTS

Dispatch the `causal-powers:referee` agent on the whole pipeline behind this headline. If no headline was named and the session has more than one, ask which.

Give the agent:

- the headline number or exhibit, and the user's question in a sentence or two;
- every script from raw data to that number, in run order, with paths;
- the outputs and logs those scripts wrote;
- the project root, so it can read `docs/LESSONS.md` and `docs/analysis/`;
- the reference directory `${CLAUDE_PLUGIN_ROOT}/skills`, for depth on a design.

Do not give it your conclusion or your own list of worries: it reads cold. It flags and looks up facts; it does not re-estimate, and neither do you on its behalf.

When it returns, answer every row. An ask row goes to the user as a question with the two options and the fact that separates them. A fix row is fixed, and if the fix moves a number the user has seen, say the old and new value. A disclose row becomes a line in Choices I made. Report its "Not visible to me" list as it stands.
