---
kind: retro
run: "20261217-004935-coordinator-command"
date: 2026-12-16
outcome: "every recorded step passed; converge accepted; one constitution S9 break is open for the operator at merge"
cost: "$6.15"
minutes: "28.8"
---

# Retro: `tomfactory` opens the coordinator (FR-186)

Run record: [[20261217-004935-coordinator-command]]

## What worked

- Every step passed on its first attempt, except the dialogue, which ran a second round. The test run after the build reported `1030 passed, 67 skipped, 5 deselected` with no failures.
- The run added 120 lines of tests against a budget of 300, and deleted no test file. Two lines were removed or rewritten.
- The operator answered the refinement question with option a, and the answer confirmed the operator's own `operator.md` already holds the rules. The repository keeps only a pointer to it.
- The build's refusal wording was corrected to avoid the FR-041 rule on the word `claude`, before merge.

## What did not

- Cost and waiting: the dialogue cost $3.12 of the $6.15 total, about half. Waiting between steps took 43.9 minutes, more than the 28.8 minutes of step work.
- The plan's wording "Claude Code's `claude`" would have broken the FR-041 test (the word `claude` is allowed only in `agent.py`). The plan check did not catch it.
- The architecture review had to infer the backlog "done" entry format from the end of the file, because the review's "what to produce" section does not state it.
- The passed count does not match the baseline. The plan's measured figure at main was 1,083 passing; the test run reports 1,030 passed. The changelog says they agree, but that rests on the total (1,030 + 67 + 5 = 1,102). The record gives no skip count at main, so the gap of 53 is not explained.
- The step figures do not sum exactly to the stated totals. The rows add to $6.13 (stated $6.15) and the dialogue rows to $3.11 (stated $3.12). These are reported as stated; the difference is probably rounding.
- The smell records are garbled. The planner's smell text is cut off at "beside the factor;", and the build's smell cites `specs/001-near-loop-factory/spec.md:419 (910)`, which is not a file this change touched.
- In round 2, the architect's notes asked both to "close the whole entry" and not to add the "him" tidy. The two rulings conflict on the entry's pronoun clause. The planner read the note as a ruling and said so.

## The refinement

- Round 1 asked 3 questions: 1 question to the operator and 2 measurements, both answered by the orchestrator. The record given for this retro does not include the measurement answers, so this section says what should have been settled first, not what the measurements showed.
- **Who writes `operator.md` (question, answered by the operator).** Two rulings disagreed: the request says the section "moves" into `operator.md`, while the run "may not write" that file. The request could have said who finishes the move. The operator's answer was "a. The operator's ~/.tomfactory/operator.md already exists, reviewed by him on 2026-12-16, and holds every rule of the playbook's "How to talk to him" section … Nothing about him stays in the repository; the run only removes the section and leaves the pointer." A ruling stating option a would have settled it before the run.
- **`claude` with a leading `---` front matter (measurement).** This could have been measured before the request was written. The prompt is the whole `orchestrator/factory.md`, and its first line is `---`, so whether Claude Code reads it as an unknown option was predictable. The measurement should run on a scratch system before the ask.
- **`uv tool install --editable .` and the package directory (measurement).** This could have been measured before the request. The whole launch depends on the installed package finding `orchestrator/factory.md`.
- **Dependency list.** Not complete. The plan had to add two constraints from existing tests that the list did not name: the README module-map row that `tests/test_docs.py` requires for each new module in `factory/` (the planner found it on attempt 1), and the FR-041 rule on the word `claude` (the build found it). The plan also added design pieces (`agent.interactive`, `config.ORCHESTRATOR_DIR`, the `conftest.py` section helper) that the list did not mention.

## Opportunities

1. **Request template:** name the existing tests that bind new modules, `tests/test_docs.py` (a module-map row per module in `factory/`) and FR-041 (the word `claude` only in `agent.py`), in the request's "depends on" list.
2. **Plan check:** grep the plan's new text for the word `claude` outside `agent.py` before approving the plan.
3. **Converge step:** add a verdict that stops on a broken constitution MUST. Today its only verdicts are accept or rework, and a broken ideal does not stop the run.
4. **write_tests:** check `tests/conftest.py` for an existing helper, such as `section`, before writing a new one. This is S9's one-home rule.

## Threats

- **S9 (a MUST) is broken and open.** `tests/test_coordinator.py` adds `between` and `flat` helpers that repeat `tests/conftest.py`'s `section(text, heading)`. The architect saw it and logged it to the backlog; converge accepted the run anyway. The rule was missed at write_tests, and again at architecture review, where it was seen but not fixed. The operator decides at merge.
- **The launch is verified only by reading.** The tests check the command line, by design, and do not start Claude Code. The `--` and package-directory answers are not in the record given here, so nothing shows that `tomfactory` opens Claude Code with the file as its first prompt. Check this before merge.
- **The rules live in one file outside the repository.** Once the playbook section is removed, the only copies are the operator's `operator.md` and the quote in the run record. If that file is lost, the rules are lost.
