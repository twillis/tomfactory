# Where a human judged differently from the factory

The calibration log (the operator's "A", 2026-12-03, after Anthropic's "Harness design for long-running apps": its
evaluator was tuned by reading where its judgment diverged from the human's and editing its prompt). One line each
time the operator or the orchestrator overrides, mends or catches what a factory step let through, or a step
flags what a human then rules is fine. Every so often, a run on tomfactory reads this file and improves the
prompts it points at; an entry it answers is marked with that run.

Each line: date, run, the step that judged, what it judged, what the human found, the prompt it points at.

- 2026-12-03, run 193 (target_c E1), test writer and mend_tests: six lock tests "edited" a signed visit's rows
  with the values they already held, so the framework ran no check and the lock was never asked; three builds and a mend
  could not see it. The orchestrator mended it by hand (send a changing value) and proved it by removing the lock.
  Points at `prompts/write_tests.md`, `prompts/mend_tests.md`: a refusal test must change something.
- 2026-12-03, run 192 (target_a plain links), plan check and retro: called constitution B4 a conflict; the operator
  read B4 ("the choice MUST be declared") as compatible, since a plain link is a declared choice. Points at
  `prompts/dialogue_check.md`: read a MUST for its purpose before calling a conflict.
- 2026-12-03, run 193, the plan: put user-visible rules (a second Sign refused, another patient's row, the chart
  not editable directly) in unit tests only; the operator: "i thought the gherkin was going to be the spec". The
  orchestrator now drafts such behavior as scenarios first. Points at `prompts/dialogue_planner.md`: name behavior
  beyond the scenarios as a question for the operator, not a test.
- 2026-12-03, run 195 (glue review): FR-175 was needed because no judge read whether a Then step's glue asserts
  its sentence. Answered by run 195.
- 2026-12-03, runs 199 and 200 (target_c E2 tidy): the orchestrator chose the wrong run kind twice. 199 was a
  `change` whose every new test was already true, so red could never pass (a change needs one test that fails
  first); 200 was a `tidy-tests` whose request also asked for backlog edits, which a tidy may not make (it has no
  architect step and may change only tests), so its review refused good tests three times. Merged by hand on the
  operator's "A". Rule for requests: tests that only pin what is there, with nothing to build, are `tidy-tests`, and
  carry no docs or backlog edits; those go in a hand commit after merge. Points at `factory request --kind` help
  text, and a plan check that refuses a request whose asks its run kind cannot make.
