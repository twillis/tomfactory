# Backlog

Maintenance notes from the architect. Each entry can be handed to the factory as a request of its own
(`--tidy code` or `--tidy tests` for most). A **Warning** will cause trouble if left; a **Suggestion** would make
the code better. Closed entries are in `docs/backlog-done.md`.

## From run 20261211-155945-backlog-tidies (the backlog's tidies, in one run)

### factory/driver.py

- **Suggestion** — `factory/driver.py` `prompt`: give the fragments and what attaches each (rules, speckit, dialogue, asking, deleting, generating, scenarios) one table, so the rule has one home. (S9; the operator's direction.)

### factory/checks.py (hand-built: the operator's edit)

- **Suggestion** — `factory/checks.py` `run_generator` (line 318): word its timeout note through `_unfinished`, and change the two tests that pin "was stopped at its time limit of" (`tests/test_generate.py:157`, `GEN_STOPPED` in `tests/test_workflow.py`); the timeout sentence still has two homes. (S9; the architect's note on the plan, not taken.)

### factory/workspace.py

- **Suggestion** — `factory/workspace.py` `files_changed_since_base`: delete it; `touched_since` took its only caller. (S9.)

### factory/cli.py

- **Suggestion** — `factory/cli.py` `request` (line 143) and `watch` (line 320): say "Run N is queued, number P in line …" through one function; the two wordings of one message already differ. (S9.)

### factory/run_record.py

- **Suggestion** — `factory/run_record.py` `render` (complexity 21): extract the ended run's sections (how it went, the review, what changed) as one function. (Ideal: readable top to bottom.)

### tests

- **Suggestion** — `tests/test_carrier.py` `test_a_checkpoint_thread_is_kept_only_while_its_run_may_go_on_from_it`: build the thread id with `carrier._thread`, not its own f-string, so the key format has one home. (S9; coupling.)

## From run 20261213-234732-factory-kinks (five kinks from a target codebase's runs 224 to 240)

- **Warning** — `factory/workflows.py` (hand-built) `plan`: the plain planner of change and tidy runs has no `edits` key or `plan_edits_allowed` check, so a plan without a dialogue can still give the build a hand-built file that its guard undoes (run 240's kink). (S2; FR-184.)
- **Suggestion** — `factory/operations.py` `answer`: have `_answer_batch` and `_resume_paused` only record, and reopen-then-carry-on once in `answer`, dropping their `ended` parameter; the FR-180 reopen is written three times, and a new answer path must remember it. (S9.)
- **Suggestion** — `factory/engine.py` (hand-built) `next_step`: the FR-183 End reason names the CLI command `factory answer`; let the pure engine say a question waits and have the run record or notification add the command, so renaming it leaves the decision layer alone. (Layers; coupling.)
- **Suggestion** — `factory/workflows.py` (hand-built) `dialogue_planner`: give it the `hand_built` paths as an input, so it does not learn them by spending a round sent back by `plan_edits_allowed` (mind driver.py:262's scenarios fragment). (S2.)

## From the operator, 2026-12-03 (ideas, not yet asked for)

- **Idea** (the operator, 2026-12-12, from a list of mental models; most were found already built in) — regression to
  the mean: a run's odd incident becomes a playbook, override or prompt rule only on its second sighting. Today one
  run's incident becomes a standing rule ("run 181's request said …"), so some rules may be noise made law. Record
  the first sighting where the second can be matched to it; review the standing rules once against that test.
- **Idea** (the operator, 2026-12-12, same list) — second-order thinking: the plan check asks of each plan "what does
  this make someone do, or make harder, later, and for whom?". No step asks it today; the architect judges the code's
  shape, not what follows from the change. The example: evidence carried into asks flowed into plans, records, the
  specification and the public history (scrubbed 2026-12-11).
- **Idea** (the operator, 2026-12-12, same list) — Pareto on cost: a report, from the runs' own records, of which
  steps drive the spend, per run kind and per codebase, so the expensive few are tuned first. Planning was about 60%
  of cost on the early runs and about $11 of run 222's $16; nothing reads these figures across runs today.
- **Idea** (the operator, 2026-12-11) — a setting for where a codebase's factory artifacts are kept (its run records,
  retros and backlog), which may be outside the codebase, so a public repository need not carry them; today run
  records are fixed at `docs/runs/` (`run_record.py`) and travel on the run's branch. Then one change moves this
  codebase's `docs/` working files there and points the setting at it (his words: "then we can make one change
  where we move the folder and configure it to look at that").
- **Idea** — project-defined gates: a codebase names its own checks and what a failure does, beyond the factory's (his words: "a way for a project to define it's gates beyond what the factory does. Bc gherkin might not be a thing on every project"). FR-175 put a Gherkin duty in the factory's own prompts; a project gate would hold it instead.
- **Idea** — first project gate to design (his "A", after Anthropic's "Harness design for long-running apps"): an evaluator that drives the running app (a browser through the pages, forms and actions) before the final verdict; unit tests and HTTP calls miss end-to-end failures. Design it after target_c E2.
- **Idea** — an invariant hunt (Anthropic's "Finding logic bugs without general-purpose bug oracles"): an agent proves the operator's rulings hold, informally, and returns each gap as a failing test. Tried by hand on target_c after E2 first; a run kind only if it finds real gaps.
- **To do (his "A")** — converge sends a weak Then step (FR-175) to `mend_tests` instead of only reporting it; a hand-built change to `factory/engine.py` and `factory/workflows.py`, and FR-059 amended to name the route.
- **Idea** (the operator's "A", 2026-12-03, after run 202) — a mechanical answer to FR-177's question: after the build, the factory breaks the behaviour a new test claims to prove (a mutation of the change's own lines, or of a prompt's required wording) and requires that test to fail; a test that still passes is sent back. FR-177's prompts alone did not make the writer or the review apply the question (run 202's retro). Design after run 203, on real work.
