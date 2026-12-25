# Change record: a run builds its scenarios one at a time (built by run 293, merged 2026-12-25)

Proposed by the orchestrator, the second part of the scenario-workflow changes (the backlog's 2026-12-23 entry on
operator sign-off and one-scenario build steps; its sign-off half was built by run 291).

**How a run builds today.** After its plan is approved, a run writes every test, runs one red, builds everything,
then runs green. A wrong turn in one scenario is found only after the whole feature is built, mixed with the rest.

**The operator.** 2026-12-23: "one scenario per run. small steps that can be confirmed matching the executable spec".
2026-12-25, choosing between one run per scenario and one plan with a build loop per scenario: "A" (one plan per
feature, then each scenario in turn; planning is the costly, aligning part and is paid once).

**Proposed** (scenarios: `features/building-one-scenario-at-a-time.feature`, signed off 2026-12-25 with "Yes"):

1. A run builds the scenarios it binds one at a time, in the order the feature file gives them: each fails before
   its build and passes after it, and each scenario's build is a commit of its own on the run's branch, naming it.
2. A scenario whose build leaves it failing is tried again on its own; the scenarios already built keep their
   commits.
3. A scenario's build that makes an earlier scenario fail is sent back, naming the earlier scenario.
4. The run's record shows each scenario with its failing result, its passing result and its commit.
5. A run that binds no scenarios (a tidy) is built in one step, as before. The reviews (breaks, architecture, final)
   still look at the whole run once, at its end.
