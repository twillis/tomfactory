---
kind: reading log
subject: tomfactory, read for a portfolio piece
started: 2026-12-10
---

# Reading tomfactory to own it

His goal (2026-12-10): "get this ready for a portfolio piece which means i need to understand and be
accountable for the code". Method chosen: a guided read in the order a run moves through the code
(cli → operations → driver → workflow → checks → agent/sandbox), one module per sitting. Whatever he
cannot explain or would not defend goes on the refactor list below. Tidy runs take the list after;
the hand-built files are his to change. "If we need to build a web ui for this we should do that but
lets try it this way."

## How we read

Since 2026-12-10 afternoon: `src/code-reader`, a local reading app (his ask: "take a step back and make this
work properly instead of this claude artifact thing"). `uv run python -m reader serve <root>` serves
http://127.0.0.1:8765/ : file left, conversation right, ask about the whole file or one line. Conversations
live outside the reviewed repo, in `2026_projects/reviews/<root>/<path>.jsonl` (his "a"). Claude keeps
`reader wait <root>` running in the background; it exits when he asks, and Claude answers with
`reader answer <root> <path> <id>` (text on stdin). The claude.ai page (slug c1754bc4-...) is retired; its
conversation was carried over.

## The layers (from each module's docstring)

- Presentation: cli
- Control: operations, driver, workflow, tables, checks, dialogue, records, run_record
- Effect: agent, sandbox, proc, workspace, speckit, notify, own_files
- Data: config, store
- No layer named: known_good, outline

## Sittings

| # | Module | Date | What he can now explain | Open |
|---|--------|------|-------------------------|------|
| 1 | cli.py | 2026-12-10 | presentation only: args → one operation → print; text for people, JSON for programs (viewer, orchestrator) | — |
| 3 | driver.py (started) | 2026-12-10 | "I can tell what its doing"; tired, stopped early | pick up at drive() |
| 2 | operations.py | 2026-12-10 | "a bunch of state machine operations and more robust than I expected"; run kinds; workspace = the run's checkout | `_waiting` → `_run_awaiting_decision`? |

## Open questions for the factory (not refactors)

- Where the run's legal transitions live. His words on driver.py, 2026-12-10: "theres like a lot of state mgmt
  going on which is understandable, and im not sure its a good thing to have mutations spread everywhere I would
  have to think about it some." Measured: every write goes through records.py, but which transition is legal from
  which state is checked in operations.py (Refused), driver.py and dialogue.py; no one table of states and moves.
  A design change; he wants to think about it.

- The orchestrator is outside the factory. His comment on cli.py, 2026-12-10: "that makes me think theres a
  gap in the factory if youre the orchestrator calling all the sub commands". Everything between runs
  (requests, measurements, merges, canary, what next) lives in prose (orchestrator/playbook.md, /factory), with no
  tests or records. He settled it (chat, 2026-12-10): "if I clone the factory and run the factory the orchestration is included
  not that I have to run the factory from Claude". A problem statement, not yet a design.

- The bookkeeping clouds the interesting bits. His words, 2026-12-10: "a lot of stuff I've seen so far is stuff
  similar to bookkeeping that looks an awful lot like sidekiq and having that inlined is noise for someone figuring
  out how it all works". LangGraph (run 217) takes the loop, but the bookkeeping inside a step stays inline: the
  step and event records, notifications, attempt counts, and the run record written at the end. His next thought,
  the same day: "maybe decorators. Or something else bc it really clouds up the interesting bits but we can
  review later". To review with him: where the bookkeeping sits in driver.py and carrier.py once run 217 lands,
  and whether a decorator or context manager around a step (or a LangGraph node) could hold it.
  Measured after run 217 (2026-12-10): three shapes, not one. The wrapper around a step is before-and-after code, so a context manager fits it (sketch: docs/sketches/2026-12-10-run-step-recorded.md). "Hand it to the operator", in four places, and the five reads before engine.next_step are plain extractions. A decorator would hide the rule that every record is written before a node returns. His read of the sketch: "i mean it does read better".

## Refactor list

Items carry his words where they came from him.

| Item | Where | Why | Source |
|------|-------|-----|--------|
| Rename argparse's dispatch attribute `run` (set_defaults(run=...), args.run(args)) to `handler`: "run" also means a factory run, and he read it as one | cli.py:27, 39, 116 | a name used for two things | his question on cli.py:27, 2026-12-10; agreed ("yes I agree") |
| Rename "table" (a run's list of steps) to "pipeline": tables.py, operations.table, resolved_table, table_for, TABLES, the `factory table` command, the docs | tables.py, workflow.py, operations.py, cli.py:103, 122 | he read "table" as a database table | his question on cli.py:123, 2026-12-10: "pipeline resonates better I think". Touches hand-built files: done by hand on a branch for his review, not by a tidy run |
| A function's name says what it does: handlers that only show something are `print_…` (table → print_pipeline, plan, questions, status, show → print_run, ideals); handlers that act keep their verb | cli.py:122, 154, 170, 243, 266, 337 | names should say what they do | his comment on cli.py:122: "since this function just prints stuff it should say so"; then "thats a general rule for me, for clarity." Applies to every module read |
| Agreed ("the split rec im good with"): `_open` also reconciles dead runs and starts the next queued run; split into `_open()` + `_catch_up(store)` so the side effect shows at each call | operations.py:65-74 | a name that hides what it does | his comment on operations.py:73: "based on function name i would not have expected start_next to be called here." |
| Under item 3: `_find` → `_find_run` (his); `_waiting` → `_run_awaiting_decision` (proposed) | operations.py:90, 103 | names say what they do | his comment on operations.py:90: "should be _find_run I think" |
| Item 2 revisited and settled: the steps form a graph, so not "pipeline": **workflow** (his "2. workflow seems right"). Agreed ("my pick is 1 as well"): tables.py → workflows.py, workflow.py → engine.py (hand-built: by hand) | tables.py, workflow.py | the word should match the shape | his comment: a headline said "you should be doing a graph instead of a pipeline" |
| Candidate: move driver.py's input gathering (`Sources` and its ~25 functions, lines 416-694, ~280 lines) to its own module (inputs.py) | driver.py | his rule: "any module approaching 1000 lines kind of indicates that the module is doing too much" (driver 816, operations 811, checks 773) | his comment on driver.py, 2026-12-10 |

## Done on branch `portfolio-renames` (2026-12-10, by hand, uncommitted, for his review)

He asked: "do all the changes and then come up with how it might be layered organizationally". Done by hand,
not by factory runs: the renames cross the hand-built files (engine, workflows, .factory.toml), which a run may
not touch. All items above are on the branch: `run` → `handler`; tables.py → workflows.py and workflow.py →
engine.py (with TABLES → WORKFLOWS, table_for/table_of/resolved_table → workflow_*; `factory table` →
`factory workflow`); print-only handlers → print_workflow, print_plan, print_questions, print_status, print_run,
print_step (`ideals` kept: with --edit it acts); `_open` split with `_catch_up`; `_find_run`;
`_run_awaiting_decision`; driver's prompt inputs → inputs.py (driver 816 → 515 lines). README module map updated.
Three tests that pinned the old words were updated with them. The layering proposal: docs/layering-proposal.md.
