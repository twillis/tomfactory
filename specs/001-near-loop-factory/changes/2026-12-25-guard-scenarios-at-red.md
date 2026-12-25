# Change record: a scenario that guards what is already there passes red on its own tests

Proposed by the orchestrator from run 294's record.

**How red works today.** With a `red_command`, red runs the run's own test files alone (FR-152). It settles there only
when a test among them fails; then each passing new test must be named in `already_true` (FR-176). When none fails,
red falls back to the whole suite, which passes, so red fails with "the new tests pass before anything was built".
Building one scenario at a time (FR-205) makes this common: a scenario whose tests all guard behaviour already there
can never pass red. Run 294 lost three reds this way, about 25 minutes, and its test writer invented a failing test
to get through.

**The operator.** 2026-12-25: "Let's add just focused test for each scenario for quickness and the whole suite at
review time".

**Proposed** (scenarios: `features/guard-scenarios-at-red.feature`, signed off 2026-12-25 with "Yes"):

1. When the run's tests run alone and none fails, and every one of them is named as a guard, red passes there,
   without the whole suite.
2. When they run alone, none fails, and some are not named as guards, red sends the tests back naming each of those,
   without the whole suite.

The red check is hand-built (`factory/checks.py`): the orchestrator writes that part from the plan; the run writes the
scenarios' glue and the tests.
