# Change record: a tidy is held to the scenarios that ran before it

Proposed by the orchestrator from run 295's record.

**How it works today.** `scenarios_pass` holds every run to every scenario in the codebase's hand-built feature
files (FR-192). Only a change run built one scenario at a time excuses those still to come (FR-205). A feature the
operator has signed off but no run has built yet has no test on main, so a tidy run beside it can never pass: a tidy
binds no new scenario. On 2026-12-25 run 295 was stalled this way, and the feature had to come off main until the
tidy merged. The `@wip` tag cannot help: a run may not edit a hand-built file to take the tag off, and the sign-off is
of the file's exact bytes.

**The operator.** 2026-12-25: chose "let tidies run beside unbuilt features" next, and signed off the scenarios.

**Proposed** (scenarios: `features/tidying-beside-an-unbuilt-feature.feature`, signed off 2026-12-25 with "Yes"):

1. A tidy is held to the operator's scenarios that its baseline ran; a scenario the baseline did not run is left for
   the run that builds it, and the tidy's record names it as left.
2. A tidy that leaves a scenario failing which the baseline ran is still sent back naming it.

Change runs are unchanged: one beside a feature it is not building is still held to it. The check is hand-built
(`factory/checks.py`): the orchestrator writes that part from the plan; the run writes the scenarios' glue and tests.
