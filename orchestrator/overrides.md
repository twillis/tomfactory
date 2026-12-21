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
- 2026-12-03, run 202 (FR-177 follow-up): the first test writer and final review to run under FR-177 both had
  the one question ("would this test still pass if the behaviour were wrong?") in their prompts, and neither
  applied it: the writer's contrary-wording checks pass by construction (an assert that cannot fail, a reworded
  prompt never read), one checks "not stale", which "a yes is not stale" contains, and the review accepted. Merged
  on the operator's "A" as no worse than before. Lesson: a prompt that asks an agent to break its own test is not
  a gate. Points at a mechanical one: the factory mutates the behaviour (or the prompt's wording) and requires a
  new test to fail, as the orchestrator's hand check of E1's lock did (run 193). Backlogged; designed after run 203.
- 2026-12-03, run 203 (target_a through-a-link sections), the first real run under the trim (FR-177): planned in
  one round for $3.34 (runs 196 and 198: 3-4 rounds, $6.62-8.22), but five real defects came back as notes, none
  of them test mechanics: a create page offering Add on a read-only section, rows that may post and break every
  save, one rule written twice (twice over), a link read from labelling's filtered list, a containment slot left
  undefined. Sent back on the operator's "A". Evidence for his lean (2026-12-03) to revert the trim: the arguing it
  dropped was cheap, and the check now lets correctness and design defects through as notes. Decide after 203.
- 2026-12-03, the dialogue trim (FR-177, runs 201 and 202) reverted on the operator's word ("revert the trim for
  sure") after run 203: planning was cheaper (one round, $1.55 and $3.34), but real correctness and design defects
  came back as notes, and the tests the trimmed process produced were weak in all three runs. The run records and
  retros of 201 and 202 are kept. What stands: the measurement (386 objections), the playbook's run-kind rule, and
  the backlogged idea of a mechanical check (mutation) for tests that cannot fail.
- 2026-12-11, spike run 224 (the first C++ target codebase): a probe whose build failed was reported by
  `probe_ran` with only make's last line ("[100%] Building CXX object ... extension.cpp.o"), not the
  compiler's error, so the probe step had to ask the orchestrator to re-run setup for the error text (one
  measurement round trip). Then the findings misread the run's own history: "the factory reported that the setup
  command failed, but the probe still ran and passed", where the failure was run_probe attempt 1 and the pass attempt
  2 (orchestrator's rebuild of the head, contained: setup exit 0, probe passed). Points at: the probe_ran check's
  excerpt of a failed setup (show its error lines, not its tail), and write_findings reading the step list.
- 2026-12-20, run 263 (the workbench page), propose_breaks and check_scenario_breaks: rejected the run because no
  break of its code failed "A reply's markdown cannot run anything in the page" (FR-194). The scenario guards existing
  behaviour (sanitising), the plan said so, and none of the 16 breaks on either try touched that path. The
  orchestrator broke it by hand on the run's branch (`setMarkdown` drawing `marked.parse` unsanitised): the scenario
  failed ('taken' == 'Workbench'). The operator merged. Points at `prompts/propose_breaks.md`: for a scenario the plan
  names as a guard on existing behaviour, propose a break that bypasses the guarded behaviour in the run's code.
- 2026-12-20, run 266 (a target codebase's base repo owning every query), propose_breaks and check_scenario_breaks:
  rejected for FR-194 on the guard scenario "A row the query cannot see cannot be got, updated or removed", which held
  before the run and which the plan named as a guard. The second such rejection in a day (run 263 above). The
  orchestrator broke it by hand on the run's checkout: get reading without the base, and update and delete written
  without it, each failed the scenario at its Then step; unbroken it passed. The run also ended before its
  architecture review, docs and converge, so 1,500 changed lines went unreviewed by the factory; the orchestrator
  reviewed the diff against the plan (no defect; six untrue docstrings, fixed by hand) and the operator merged. Same
  point as run 263, now twice: `prompts/propose_breaks.md` must propose, for every guard scenario the plan names, a
  break that bypasses the guarded behaviour in the run's code.
- 2026-12-21, run 268 (a target codebase's system columns made traits), converge: rejected for FR-197, two doc
  sentences still untrue after the documenter's second try. Both said a remove deletes a row of any table without the
  withdrawal columns, leaving out ref-data, which retires; the final review also named four stale docstrings. The
  build was otherwise accepted on every count, and all 24 breaks were caught, the operator's guard scenarios
  included: the first run under run 267's rule, which held. The orchestrator fixed the six texts by hand, the full
  suite passed, and the operator merged. Points at the documenter: a rule stated as "every table without X does Y"
  needs its exceptions checked against the code before it is written.
