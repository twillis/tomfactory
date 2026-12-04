# Backlog

Maintenance notes from the architect. Each entry can be handed to the factory as a request of its own
(`--tidy code` or `--tidy tests` for most). A **Warning** will cause trouble if left; a **Suggestion** would make
the code better. Closed entries are in `docs/backlog-done.md`.

## From run 20261203-021306-generate-command-2 (FR-171, a codebase's generate command)

### factory/driver.py

- **Warning** — `factory/driver.py` `verify` (complexity 41): split it into one function per stage (guards, question, generator, own checks, smells), each returning a `StepResult` or None; `result` is reassigned in six places, and which failure wins depends on the order of the `if result.passed` blocks. (Ideal: readable top to bottom.)
- **Warning** — `factory/driver.py` `generate`: when a step may change a generate input but not `generate_outputs`, its next attempt in a row counts the earlier generated files as its own change and fails as a guard; take the generated files out of the step's own change. (Tidy left by the plan.)
- **Warning** — `factory/driver.py` `generate`: a failed generator leaves what it half-wrote for the next attempt, which runs over it; undo the generator's own files when it fails. (Tidy left by the plan.)
- **Warning** — `factory/driver.py` `generate`: give the generator a time limit of its own instead of the step's whole `doing.timeout`, and have its timeout say "the generator" rather than `next_step`'s "the build step was stopped at its time limit". (Tidy left by the plan.)
- **Suggestion** — `factory/driver.py`: compute `workflow.reply_failure` once in `run_step` and pass it to `generate` and `verify`; today both call it, and `generate` re-derives "the step failed or asked" that `verify` also decides. (S9.)
- **Suggestion** — `factory/driver.py` `generate`/`verify`: say "could not be contained" one way; the generator returns a `CheckResult` with `contained=None` that `verify` reads as a sentinel, while every other check raises `sandbox.Unavailable` caught in `verify`; let the generator's `Unavailable` reach the same `except`. (Explicit interfaces.)
- **Suggestion** — `factory/driver.py` `verify`: when `generated_inside` fails, put only the files outside `generate_outputs` in the `guard` event's `files`, as the check's note does; today it also lists files the generator was allowed to write. (Explicit interfaces.)
- **Suggestion** — `factory/driver.py` `prompt`: put the `deleting` and `generating` fragments under one `if step.capabilities == "read+edit"`; the test is written twice, and a third writer-only fragment would add a third copy. (S9.)

### factory/checks.py (hand-built: the operator's edit)

- **Suggestion** — `factory/checks.py` `run_generator`: return the finished `CheckResult` named `generate` (pass on exit 0, time-limit note, `_said` on failure), so turning a command into an outcome has its one home in checks.py and `driver.generate` keeps only when it runs and `context.generated`. (S9; layers.)

### factory/workflow.py (hand-built: the operator's edit)

- **Warning** — `factory/workflow.py` `next_step`: a `generate` failure on a build whose verdict is `test_defect` follows `build`'s route to `mend_tests`, handing the test writer a generator failure it cannot fix; do not apply the verdict route when the failed check is `generate`. (Layers.)
- **Suggestion** — `factory/workflow.py` `next_step`: give a check that could not be contained its own reason instead of "the agent program failed during the X step", which both the generator and verify's existing check-unavailable path get. (Explicit interfaces.)

### factory/config.py

- **Suggestion** — `factory/config.py` `read_target_config`: derive the tuple-conversion list from the `TargetConfig` fields typed `tuple` instead of a hand-kept list of names; each new list setting must be added in two places, and a missing one is silently left a list. (S9.)

### README.md

- **Warning** — `README.md` "A codebase that needs things installed" (about line 601): add `generate_command`, `generate_inputs` and `generate_outputs` beside `setup_command`; the plan check's note to give it to the builder was not taken, and the documenter cannot reach README.md. (S9: a reader can tell where a thing lives.)

## From run 20261203-103250-frictions-prompts (FR-172, what agents are told)

### prompts and personas

- **Warning** — `prompts/dialogue_planner.md` and `personas/planner.md` priority 9: say "goes to the operator" without the number "two rounds"; the count lives in `dialogue.STUCK_AFTER` (and is one for an attempt limit of 1), so changing it means editing two prose files and the phrase pinned in `tests/test_what_agents_are_told.py`. (Explicit interfaces; the architect's note in the dialogue, not taken.)
- **Suggestion** — `prompts/dialogue_planner.md` "What to do": delete the old "A blocking point you settle: take it, or decline it … A note you may take or leave; one you leave, decline …" sentences, which the new "taken or declined in one line" sentence now says, and rewrap the line, which runs past 120. (S9.)

### factory/dialogue.py

- **Suggestion** — `factory/dialogue.py` `close_round` (complexity 20): extract the rounds-in-a-row loop as a named function and name `stuck_after = min(run.attempt_limit, STUCK_AFTER)` (line 57 is now over 120); the rest is a flat sequence and reads fine. (Ideal: readable top to bottom.)

### factory/config.py

- **Suggestion** — `factory/config.py` `TargetConfig`: give "readability is measured" (a `readability_command` and a `readability_report`) one home as a property, used by `driver._limits` (line 475) and, at the operator's edit, `checks.py:543`; today the condition is written in both, so the prompt can name a limit the check does not measure. (S9.)

### factory/workflow.py (hand-built: the operator's edit)

- **Suggestion** — `factory/workflow.py` `round_outcome`: take the stuck cap (`min(attempt_limit, 2)`) into the rule itself, so `dialogue.close_round` passes the attempt limit and the stuck rule has one home; today half of it is in `dialogue.py`. (Layers.)

### factory/checks.py (hand-built: the operator's edit)

- **Suggestion** — `factory/checks.py` `lines_within_length` docstring (about line 230): "Documentation is not measured" is untrue for `specs/`; say the lines under `docs_paths` are not measured, as `_limits` now does.
- **Suggestion** — `.factory.toml` (hand-built): decide whether `specs/` (whose FR lines run long by convention) should be unmeasured by `lines_within_length`; today every FR line is a line-length smell. (Plan's note.)

### README.md and the specification

- **Warning** — `README.md` lines 708-712 and FR-101 (`specs/001-near-loop-factory/spec.md:282`): replace "documentation is not" measured with "lines under the documentation paths are not", and add the complexity limit to what `limits` tells the writers; both now contradict `_limits` (the plan check's notes, not taken). (S9.)

### tests

- **Suggestion** — `tests/test_tuning.py` `test_points_still_blocking_after_the_attempt_limit_are_put_to_the_asker_as_before`: delete it; its case (attempt limit 2) is a row of `tests/test_dialogue.py`'s parametrised stuck test, and its name no longer describes the rule. (S9: each behaviour tested once.)

## From run 20261203-103251-frictions-commands (FR-173, the factory's commands and its driver)

### factory/operations.py

- **Warning** — `factory/operations.py` `_moved_since_approval`: take the step a moved run carries on at from `workflow.after_wait("approve", dialogue_step, moved=True).step`, not `dialogue_step.on_moved` by hand; today approval routes through `workflow` and resume restates the rule, so a change to it there leaves resume behind. (Layers: the route's one home is workflow.)
- **Suggestion** — `factory/operations.py`: name "the state a step implies" once (`_state_at(step, steps)`), used by `_launch_at` and `resume`; `resume` re-reads the table after a restart only to compute the state `_launch_at` then computes again. (S9.)

### factory/driver.py

- **Warning** — `factory/driver.py` `_codebase_moved`: span from the first `restarted_from` event's `from` to the last one's `to`; now that resume can restart a run approval already restarted, `recheck_plan` is told only of the second move. (The plan check's note, not taken; FR-125.)
- **Suggestion** — `factory/driver.py` `fill`: let a step's entry name inputs that are not Markdown (raw check output such as `{{failure}}`) so `outline.nested` leaves them as they are; today every unfenced input is rewritten and nothing can opt out. (S7: name where a derived behaviour is overridden.)

### factory/run_record.py

- **Suggestion** — `factory/run_record.py` `render`: nest the approved plan under `## The approved plan` with `outline.nested`, as `driver.fill` now does; the run's record file still has the outline break FR-173 fixed in prompts. (S9; tidy left by the plan.)

### factory/cli.py

- **Suggestion** — `factory/cli.py` `watch`: say, or refuse, when `factory watch <id>` names a queued run, which still waits until it starts and ends. (Tidy left by the plan.)

### factory/checks.py (hand-built: the operator's edit)

- **Suggestion** — `factory/checks.py:498` `run_test_files`: use `checkout.touched_since_base()` in place of its own `files_changed_since_base() | dirty()`, the last copy of that expression. (S9; left by the plan.)

## From run 20261203-172035-glue-review (FR-175, the final review judges a Then step's glue)

### prompts

- **Warning** — `prompts/review.md` and `prompts/converge.md` "Acceptance scenarios": the four reading rules are written twice and nothing checks they match; when converge routes a weak Then step to mend_tests (the orchestrator's follow-up), move them into one fragment, `prompts/scenarios.md`, attached by `driver.prompt` to both final reviews, leaving each prompt only its outcome. (S9: one home.)
- **Suggestion** — `prompts/review.md` and `prompts/converge.md` "Acceptance scenarios": pass the hand-built list as an input filled from `TargetConfig.hand_built` instead of telling the reviewer to read the `hand_built` key of `.factory.toml`, so the setting's name and file live only in `factory/config.py` and drop "If there is no `.factory.toml`", a case `read_target_config` already refuses. (Coupling; the operator chose reading the file, Q492 "a", so for the operator to take or leave.)

## From run 20261203-235535-dialogue-trim (FR-177, planning stops arguing test mechanics)

### prompts

- **Suggestion** — `prompts/plan.md` and `prompts/dialogue_planner.md` "What every plan says, and does not": the FR-177 bullet is copied in both, held together by a match test (run 202); make it one fragment both get from `factory/driver.py` (hand-built) and drop the match test. (S9: one home.)
- **Warning** — `prompts/recheck_plan.md:24-26` (and FR-177's re-check sentence): ask the one question only of planned tests that "What the codebase gained" could affect; as written it re-reviews every test the plan check already passed and can send an approved plan back for what the dialogue settled. (Layers: one job per step.)
- **Suggestion** — `prompts/review.md` and `prompts/converge.md` "Every new test": a second section written twice beside "Acceptance scenarios"; put it in the same shared fragment the FR-175 warning above proposes, leaving each prompt only its consequence (reject, or report). (S9: one home.)

### orchestrator (the operator's edit)

- **Warning** — `orchestrator/playbook.md:151` ("At the approval") still recommends against approval for a test expectation the design cannot meet, now a note in the plan check; and line 185 names only FR-175's Then steps; bring both in line with FR-177. (Left for the operator at merge by the plan.)

### tests

- **Suggestion** — `tests/test_cycle.py` FR-175 and FR-177 prompt-text tests: move them to `tests/test_what_agents_are_told.py`, and replace the `" ".join(...split())` copies in `test_tuning.py`, `test_dialogue.py:136`, `test_who_answered.py` and `test_what_agents_are_told.py:42` with `conftest`'s `read` and `flat`. (S9: one obvious place; helpers moved by run 202.)
- **Suggestion** — `tests/test_cycle.py` `holds_and_fails_reworded`: its second assert checks only that `contrary` lacks `phrase`, true by construction; reword the raw prompt and run the whole `read`/`section`/`passage` check on it, as the architect test's `scattered` case does. (FR-177's own question.)
- **Suggestion** — `tests/test_cycle.py` `test_the_planner_names_what_each_test_proves…`: drop the `plan` case; the match test already ties `plan.md`'s bullet to `dialogue_planner.md`'s, so it tests one behaviour twice. (S9: each behaviour once.)

## From the operator, 2026-12-03 (ideas, not yet asked for)

- **Idea** — project-defined gates: a codebase names its own checks and what a failure does, beyond the factory's (his words: "a way for a project to define it's gates beyond what the factory does. Bc gherkin might not be a thing on every project"). FR-175 put a Gherkin duty in the factory's own prompts; a project gate would hold it instead.
- **Idea** — first project gate to design (his "A", after Anthropic's "Harness design for long-running apps"): an evaluator that drives the running app (a browser through the pages, forms and actions) before the final verdict; unit tests and HTTP calls miss end-to-end failures. Design it after bttr_emr E2.
- **Idea** — an invariant hunt (Anthropic's "Finding logic bugs without general-purpose bug oracles"): an agent proves the operator's rulings hold, informally, and returns each gap as a failing test. Tried by hand on bttr_emr after E2 first; a run kind only if it finds real gaps.
- **To do (his "A")** — converge sends a weak Then step (FR-175) to `mend_tests` instead of only reporting it; a hand-built change to `factory/workflow.py` and `factory/tables.py`, and FR-059 amended to name the route.
- **Idea** (the operator's "A", 2026-12-03, after run 202) — a mechanical answer to FR-177's question: after the build, the factory breaks the behaviour a new test claims to prove (a mutation of the change's own lines, or of a prompt's required wording) and requires that test to fail; a test that still passes is sent back. FR-177's prompts alone did not make the writer or the review apply the question (run 202's retro). Design after run 203, on real work.
