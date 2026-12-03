# Changelog

## Unreleased

### Added

- **A codebase's own generate command (FR-171).** A codebase may name, in its committed `.factory.toml`, a
  `generate_command` with `generate_inputs` and `generate_outputs`. After an agent step whose own change touched an
  input, the factory runs the command, contained as the tests are (its tools, no network, its home read-only), judges
  what it wrote with the guard from FR-170, and commits it with the step's work. A non-zero exit fails the step as a
  check, and the next attempt is told what the generator printed.
  - Set all three or none. A command without inputs or outputs is refused when the settings are read, naming the
    missing one.
  - Every step that can write files is told, by `prompts/fragments/generating.md`, not to write by hand what the
    generator writes. A generated file may still be edited by hand afterwards (the operator's ruling "a", 2026-12-02).
  - Where it lives: the settings and `generate_argv` in `factory/config.py`; the generator step, `context_for` and
    `verify` in `factory/driver.py`; `run_generator` in `factory/checks.py`.
  - To see it: `pytest tests/test_generate.py`. The tests use a scratch generator, never a named codebase.

### Changed

- **What agents are told (FR-172).** Ten frictions from the change record of 2026-12-02 are answered in the prompts and
  personas. Each is a sentence the agents read; none changes a check.
  - The planner takes a blocking point that names its fix in the next round, or declines it with a reason the plan
    check can read. Every point and note is taken or declined in one line.
  - A point still blocking after two rounds in a row, or the run's attempt limit if lower, goes to the operator. The
    count is `dialogue.STUCK_AFTER`; it was the attempt limit.
  - Every dialogue speaker is told that approval restarts an unbuilt run from main's head (FR-125), so no plan asks
    for main to be merged into a run's branch.
  - The plan check marks each claim about a library, a tool or the database as verified, saying how, or unverified.
  - The test writer writes one test for each behaviour the plan says the documentation will state.
  - The build and a code tidy are told the complexity limit is theirs. `limits` names `readability_limit` where
    readability is measured, and the paths the longest line does not measure.
  - The documenter is told it writes nothing outside its paths, the codebase's root included.
  - Converge lists every declined or untaken note that the build applied anyway.
  - The architect closes an entry by deleting its line from the backlog and appending it to `backlog-done.md`, leaving
    every other line of both files as it is.
  - The retro is told that where the factory's figures and its own reading disagree, the figures stand.
  - Where it lives: `prompts/`, `personas/planner.md`, `_limits` in `factory/driver.py`, and `STUCK_AFTER` in
    `factory/dialogue.py`.
  - To see it: `pytest tests/test_what_agents_are_told.py tests/test_dialogue.py`.

### Notes for the operator

- The factory's record of the tests after the build: `820 passed, 63 skipped, 5 deselected, 1 warning in 228.19s`.
- `tests/test_generate.py` adds 146 lines, within the codebase's budget of 300.
- Smells the factory recorded, not fixed in this change:
  - `specs/001-near-loop-factory/spec.md:352`: the FR-171 line is longer than the 120-character limit.
  - Cognitive complexity over 15: `config.read_target_config` (17), `driver.run_step` (21), `driver.verify` (41).
- Not done here, and left for you:
  - `README.md`'s "A codebase that needs things installed" section does not yet list the three settings. The
    architect's backlog holds this as a Warning.
  - The orchestrator's playbook, if it describes the settings a codebase may name.
- Known gaps, in `docs/backlog.md`: a generator that cannot be contained ends the run with the agent-failure wording;
  a failed generator leaves its half-written files for the next attempt; a generator shares the step's whole time limit.
- For FR-172, the factory's record of the tests after the build: `836 passed, 63 skipped, 5 deselected, 1 warning in
  229.37s (0:03:49)`. Coverage is not measured on this codebase.
- This run adds 79 lines of tests, within the codebase's budget of 300.
- Smells the factory recorded for FR-172, not fixed in this change:
  - Lines longer than 120 characters: `prompts/dialogue_planner.md:50` (176), `specs/001-near-loop-factory/changes/2026-12-02-frictions-from-runs-151-to-168.md:1` (145), `specs/001-near-loop-factory/contracts/workflow.md:188` (259), `specs/001-near-loop-factory/spec.md:301` (1692) and `:334` (697).
  - Cognitive complexity over 15: `dialogue.close_round` (20).
- Not done here, and left for you:
  - `README.md` lines 708 to 712 still say documentation is not measured, and that the writers are told the limit
    with the test budget only. The change does not reword them, and the code now names the unmeasured paths and the
    complexity limit. `specs/001-near-loop-factory/spec.md`'s FR-101 says the same. Both are in `docs/backlog.md`.
  - `factory/checks.py`'s `lines_within_length` docstring, which is hand-built, still says documentation is not
    measured. The plan check's note names it; this run did not check it.
  - Whether `specs/` should be unmeasured by `lines_within_length`: a choice in `.factory.toml`, which is hand-built.
