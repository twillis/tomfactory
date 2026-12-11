# Backlog

Maintenance notes from the architect. Each entry can be handed to the factory as a request of its own
(`--tidy code` or `--tidy tests` for most). A **Warning** will cause trouble if left; a **Suggestion** would make
the code better. Closed entries are in `docs/backlog-done.md`.

## From run 20261203-021306-generate-command-2 (FR-171, a codebase's generate command)

### factory/config.py

- **Suggestion** — `factory/config.py` `read_target_config`: derive the tuple-conversion list from the `TargetConfig` fields typed `tuple` instead of a hand-kept list of names; each new list setting must be added in two places, and a missing one is silently left a list. (S9.)

## From run 20261203-103250-frictions-prompts (FR-172, what agents are told)

### prompts and personas

- **Warning** — `prompts/dialogue_planner.md` and `personas/planner.md` priority 9: say "goes to the operator" without the number "two rounds"; the count lives in `dialogue.STUCK_AFTER` (and is one for an attempt limit of 1), so changing it means editing two prose files and the phrase pinned in `tests/test_what_agents_are_told.py`. (Explicit interfaces; the architect's note in the dialogue, not taken.)
- **Suggestion** — `prompts/dialogue_planner.md` "What to do": delete the old "A blocking point you settle: take it, or decline it … A note you may take or leave; one you leave, decline …" sentences, which the new "taken or declined in one line" sentence now says, and rewrap the line, which runs past 120. (S9.)

### factory/dialogue.py

- **Suggestion** — `factory/dialogue.py` `close_round` (complexity 20): extract the rounds-in-a-row loop as a named function and name `stuck_after = min(run.attempt_limit, STUCK_AFTER)` (line 57 is now over 120); the rest is a flat sequence and reads fine. (Ideal: readable top to bottom.)

### factory/config.py

- **Suggestion** — `factory/config.py` `TargetConfig`: give "readability is measured" (a `readability_command` and a `readability_report`) one home as a property, used by `inputs.py`'s limits (line 79) and, at the operator's edit, `checks.py:633`; today the condition is written in both, so the prompt can name a limit the check does not measure. (S9.)

### factory/engine.py (hand-built: the operator's edit)

- **Suggestion** — `factory/engine.py` `round_outcome`: take the stuck cap (`min(attempt_limit, 2)`) into the rule itself, so `dialogue.close_round` passes the attempt limit and the stuck rule has one home; today half of it is in `dialogue.py`. (Layers.)

### .factory.toml (hand-built: the operator's edit)

- **Suggestion** — `.factory.toml` (hand-built): decide whether `specs/` (whose FR lines run long by convention) should be unmeasured by `lines_within_length`; today every FR line is a line-length smell. (Plan's note.)

### README.md and the specification

- **Warning** — `README.md` line 744 and FR-101 (`specs/001-near-loop-factory/spec.md:282`): replace "documentation is not" measured with "lines under the documentation paths are not", and add the complexity limit to what `limits` tells the writers; both now contradict `_limits` (the plan check's notes, not taken). (S9.)

### tests

- **Suggestion** — `tests/test_tuning.py` `test_points_still_blocking_after_the_attempt_limit_are_put_to_the_asker_as_before`: delete it; its case (attempt limit 2) is a row of `tests/test_dialogue.py`'s parametrised stuck test, and its name no longer describes the rule. (S9: each behaviour tested once.)

## From run 20261203-103251-frictions-commands (FR-173, the factory's commands and its driver)

### factory/operations.py

- **Suggestion** — `factory/operations.py`: name "the state a step implies" once (`_state_at(step, steps)`), used by `_launch_at` and `resume`; `resume` re-reads the table after a restart only to compute the state `_launch_at` then computes again. (S9.)

### factory/inputs.py

- **Suggestion** — `factory/inputs.py` `fill`: let a step's entry name inputs that are not Markdown (raw check output such as `{{failure}}`) so `outline.nested` leaves them as they are; today every unfenced input is rewritten and nothing can opt out. (S7: name where a derived behaviour is overridden.)

### factory/run_record.py

- **Suggestion** — `factory/run_record.py` `render`: nest the approved plan under `## The approved plan` with `outline.nested`, as `inputs.fill` now does; the run's record file still has the outline break FR-173 fixed in prompts. (S9; tidy left by the plan.)

### factory/cli.py

- **Suggestion** — `factory/cli.py` `watch`: say, or refuse, when `factory watch <id>` names a queued run, which still waits until it starts and ends. (Tidy left by the plan.)


## From run 20261203-172035-glue-review (FR-175, the final review judges a Then step's glue)

### prompts

- **Warning** — `prompts/review.md` and `prompts/converge.md` "Acceptance scenarios": the four reading rules are written twice and nothing checks they match; when converge routes a weak Then step to mend_tests (the orchestrator's follow-up), move them into one fragment, `prompts/scenarios.md`, attached by `driver.prompt` to both final reviews, leaving each prompt only its outcome. (S9: one home.)
- **Suggestion** — `prompts/review.md` and `prompts/converge.md` "Acceptance scenarios": pass the hand-built list as an input filled from `TargetConfig.hand_built` instead of telling the reviewer to read the `hand_built` key of `.factory.toml`, so the setting's name and file live only in `factory/config.py` and drop "If there is no `.factory.toml`", a case `read_target_config` already refuses. (Coupling; the operator chose reading the file, Q492 "a", so for the operator to take or leave.)

## From run 20261210-171618-langgraph-carrier (FR-178, LangGraph carries a run)

### factory/carrier.py

- **Suggestion** — `factory/carrier.py` `_step`: record the question with `measure=result.failed_check.name == "measure"`, the value `engine.next_step` reads, instead of calling `engine.asks_to_measure(envelope)` a second time after `driver.verify` did. (S9: one home per rule; the architect's note on the plan, not taken.)
- **Suggestion** — `factory/carrier.py` `carry`: delete the run's checkpoint thread from `checkpoints.db` when its graph reaches END (and the old thread when a restart changes `base_commit`), so the cache holds only live runs; measure LangGraph's thread deletion first. (Tidy left by the plan.)

### factory/cli.py

- **Suggestion** — `factory/cli.py:256-257`: tell a measurement from a question by the open question's recorded `measure` flag, not by re-reading the last step's checks, now that the carrier records the flag. (S9: one home; left by the plan.)

## From run 20261211-132723-restart-builds-on-head (FR-125, FR-173, a restarted run is built on main's head)

### factory/operations.py

- **Warning** — `factory/operations.py` `approve` (line 357): build `needed` as `{step.name, engine.after_wait("approve", step, moved=True).step}` instead of naming `step.on_moved` by hand, so the engine is the only place that knows the moved route; `_moved_since_approval` now asks the engine and approve still does not. (Layers: the route's one home; the architect's note on the plan, not taken.)

### factory/driver.py

- **Suggestion** — `factory/driver.py` `set_aside`: take `back_to` from the latest `approved` or `restarted_from` event (its `commit` or `to`), one rule in place of a two-query conditional and a comment about a case that cannot happen; today it silently depends on `approve` writing `approved` after `_restart_if_moved`. (Ideal: readable top to bottom; S9.)
- **Warning** — `factory/driver.py` `set_aside`: on the resume path it moves only the run's own record commit onto an `-aside-N` branch, leaving a side branch with nothing built on it; skip the side branch when nothing but the record was committed since `back_to`. (Tidy left by the plan.)

### tests

- **Suggestion** — `tests/conftest.py`: add one `section(text, heading)` helper (up to the next `## `) and use it in `tests/test_dialogue.py` `told_at_the_last_recheck` and `tests/test_cycle.py:436`; the new helper names the heading that follows in `prompts/recheck_plan.md`, so reordering the prompt changes what the test reads. (S9: one home.)

## From run 20261211-143033-generator-fails-cleanly (FR-171, the generator fails cleanly, on its own time)

### factory/store.py (hand-built: the operator's edit)

- **Suggestion** — `factory/store.py`: the `steps.failure` CHECK spells out `engine.FAILURES` a second time, and each new failure kind needs a migration; derive it, or say why not. (S9: one home; the plan's entry.)
- **Warning** — `factory/store.py` `_v4`–`_v9`: give "remake a table to widen a CHECK" one helper, `_widen(db, table, old, new, indexes)`, that raises when `old` is not in the table's SQL; the recipe is copied six times, the copies already disagree on the quoted name (`_v4`–`_v7` vs `_v8`–`_v9`), and a `replace` that matches nothing leaves the CHECK unwidened silently, to fail mid-run at the first record of the new value. (S9; ideal: loud over silent.)

### factory/engine.py (hand-built: the operator's edit)

- **Warning** — `factory/engine.py` `next_step`: test `uncontained` before the advisory branch (line 280), so an advisory step whose check could not be contained ends needs-me instead of going on with nothing said. (The architect's note on the plan; ideal: loud over silent.)
- **Suggestion** — `factory/engine.py` `failed`/`next_step`: let a timed-out check's note name its own limit and have `next_step` read the note for every check timeout, so `driver._generated` can call `engine.failed` instead of restating its timeout-or-check rule, and `next_step` loses its `_failed_on(result, GENERATOR)` special case. (S9: one home per rule.)

## From the operator, 2026-12-03 (ideas, not yet asked for)

- **Idea** — project-defined gates: a codebase names its own checks and what a failure does, beyond the factory's (his words: "a way for a project to define it's gates beyond what the factory does. Bc gherkin might not be a thing on every project"). FR-175 put a Gherkin duty in the factory's own prompts; a project gate would hold it instead.
- **Idea** — first project gate to design (his "A", after Anthropic's "Harness design for long-running apps"): an evaluator that drives the running app (a browser through the pages, forms and actions) before the final verdict; unit tests and HTTP calls miss end-to-end failures. Design it after target_c E2.
- **Idea** — an invariant hunt (Anthropic's "Finding logic bugs without general-purpose bug oracles"): an agent proves the operator's rulings hold, informally, and returns each gap as a failing test. Tried by hand on target_c after E2 first; a run kind only if it finds real gaps.
- **To do (his "A")** — converge sends a weak Then step (FR-175) to `mend_tests` instead of only reporting it; a hand-built change to `factory/engine.py` and `factory/workflows.py`, and FR-059 amended to name the route.
- **Idea** (the operator's "A", 2026-12-03, after run 202) — a mechanical answer to FR-177's question: after the build, the factory breaks the behaviour a new test claims to prove (a mutation of the change's own lines, or of a prompt's required wording) and requires that test to fail; a test that still passes is sent back. FR-177's prompts alone did not make the writer or the review apply the question (run 202's retro). Design after run 203, on real work.
