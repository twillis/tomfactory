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
