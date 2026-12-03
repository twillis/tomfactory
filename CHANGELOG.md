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
