# Run 221: accepted

*A change run, started 2026-12-11 13:27 UTC, took 27m 02s, an estimated $5.31 of agent time.*

## The request

Ask (from the operator, through the orchestrator): a run restarted from main's head is built on main's head, every time.

The operator, 2026-12-11: "the bugs are our first priority". Three warnings in `docs/backlog.md`, all about restarting a run when the codebase moved (FR-125, FR-173):
1. Under "From run 212 (target_c E8)": a restart from main's head is recorded but the checkout does not move, when the plan is then found stale and re-planned.
2. Under "From run 20261203-103251-frictions-commands", `factory/inputs.py`: `_codebase_moved` reports only the last `restarted_from` event, so after two restarts `recheck_plan` hears of only the second move.
3. Same section, `factory/operations.py`: `_moved_since_approval` takes the step a moved run carries on at from `dialogue_step.on_moved` by hand, where approval asks `engine.after_wait("approve", dialogue_step, moved=True)`; the route should have one home.

Measured by the orchestrator on main at d4bea6b, 2026-12-11, with a throwaway test (below, not committed), using the existing helpers in `tests/test_dialogue.py`: a sprint run agreed, approved without a driver, ended needs-me at `baseline`; main then gains NOTES.md; `operations.resume` restarts it (`base_commit` becomes the new head, the run waits at `dialogue_check`); `recheck_plan` says stale, the dialogue writes plan 2, it is agreed and approved, and the run ends accepted. But when `write_tests` runs, its checkout has no NOTES.md, and the branch's log is `Plan: Plan 2` on `Plan: Add hello.py` on the OLD head. The printed facts:
- old 36cbf44, moved 238fbd2, `base_commit` after: 238fbd2
- at write_tests: head f052fce, NOTES.md present: False, log: f052fce Plan 2 / a380faa Plan 1 / 36cbf44 files / 5d23968 base
- the run's branch contains the moved head: False
When the plan is still current after the move, the checkout does follow the head (run 220, 2026-12-11, resumed after main moved and its baseline ran on the new head), so the fault is on the stale-plan path.

The probe, whole:
```python
"""Throwaway probe for run 212's restart bug. Not to be committed."""
from factory import operations
from factory.store import open_store
from tests.conftest import aligned_round, commit_files, drive_with, git
from tests.fake_agent import FakeAgent
from tests.test_dialogue import BUILD_TO_THE_END, not_driven, sprint, start  # noqa: F401


import pytest


@pytest.mark.fr("FR-125")
def test_probe_stale_replan_after_resume(home, sprint, fake_notify, monkeypatch):
    run, _ = start(sprint, aligned_round())
    operations.agree(run.id)
    monkeypatch.setattr(operations, "launch", not_driven)
    approved = operations.approve(run.id)
    print("after approve:", approved.state, approved.current_step, approved.outcome)
    from factory import driver
    run = driver.end_run(open_store(home), run.id, "needs-me", "stopped at baseline")
    print("after end_run:", run.state, run.outcome, run.current_step)
    old = run.base_commit
    moved = git(commit_files(sprint, {"NOTES.md": "merged meanwhile\n"}), "rev-parse", "HEAD")
    stale = {"envelope": {"verdict": "stale", "findings": ["NOTES.md is new"]}}
    seen = {}

    def write_tests(call):
        cwd = call["cwd"]
        seen["head"] = git(cwd, "rev-parse", "--short", "HEAD")
        seen["notes"] = (__import__("pathlib").Path(cwd) / "NOTES.md").exists()
        seen["log"] = git(cwd, "log", "--oneline", "-6")
        return BUILD_TO_THE_END[0]

    from tests.conftest import in_process
    fake2 = FakeAgent([stale, *aligned_round("Plan 2, on the new head."), write_tests, *BUILD_TO_THE_END[1:]])
    monkeypatch.setattr(operations, "launch", in_process(fake2))
    print("before resume:", open_store(home).get("runs", run.id).outcome)
    resumed = operations.resume(run.id)
    print("after resume:", resumed.state, resumed.current_step, resumed.base_commit == moved)
    operations.agree(run.id)
    done = operations.approve(run.id)
    print("old", old[:7], "moved", moved[:7], "base now", done.base_commit[:7])
    print("outcome", done.outcome, done.reason)
    print("seen at write_tests:", seen)
    print("branch has moved head:", moved in git(sprint, "log", "--format=%H", done.branch))
```

Hand-built files involved: `factory/engine.py` (`after_wait`) and `factory/workflows.py` are read, not changed; if the fix needs either changed, say so in the plan and the operator's edit comes before approval. `factory/workspace.py` and `factory/operations.py` are not hand-built.

Out of this run: the generator warnings, the LangGraph checkpoint warning, and every suggestion in the backlog. The highest requirement number is FR-179.

## The dialogue

### Round 1

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: None: three backlog warnings that name their own fixes, the orchestrator's measurement, and FR-125 and FR-173 settle everything, so the plan is proposed in round 1.):

- nothing to raise

The architect:

- A note for the planner: Changes 1 and 2 each build the query 'restarted_from events since the run's last <approved|agreed> event' by hand, in factory/driver.py and factory/inputs.py; give it one home in factory/records.py beside events_after (e.g. events_since(gw, run_id, kind, since_kind)) and use it in both, so set_aside reads `back_to = run.base_commit if not approvals or restarts_since else approvals[-1].payload['commit']` without comparing ids, and inputs.py never imports gt (S9 one home; S3 persistence through the repo).
- A note for the planner: factory/operations.py _moved_since_approval: compute `then = engine.after_wait('approve', dialogue_step, moved=True).step` once and pass `{run.current_step, then}` as `needed` as well as returning it, so dialogue_step.on_moved is not named by hand anywhere and the step checked is always the step the run carries on at (the backlog entry's point: the route's one home is the engine).

The plan check:

- Blocking: Tests, row `after a re-plan` of the FR-125 parametrised test: it passes before the build, so the red check (factory/checks.py:511-517, FR-176) rejects the test writer's step. Worked from its setup: plan 1 agreed; main gains NOTES.md; approval restarts the run (restart 1); stale; plan 2 agreed; main gains OTHER.md; approval restarts the run again (restart 2). Today's `_codebase_moved` reports only the last restart, `checkout.moved(restart2.from, restart2.to)`, which runs from the NOTES.md head to the OTHER.md head. So the prompt already names OTHER.md and not NOTES.md. Fix: the plan names this row as behaviour already there that the test keeps (it guards 'only moves since the last agreement' against the backlog's first-to-last version), and the test writer lists it in `already_true` with that reason. The `two restarts` row does fail first: today it names only OTHER.md.
- A note for the planner: Verified by reading factory/store.py:315-324 and :240-248: `query` orders by primary key when no order is given, and accepts a list that mixes a dict with `gt(...)`, as records.py:313 already does. So the plan's `restarts[-1].id > last_approval.id` and its `[{...}, gt('id', ...)]` hold.
- A note for the planner: Verified by reading records.py:137-145: the `restarted_from` payload has `from` (the base before) and `to`, so the span from moved[0]['from'] to moved[-1]['to'] in change 2 is well formed. Workspace.moved prints since[:10], so the original base's short id appears in the prompt, as the `two restarts` row expects.
- A note for the planner: Verified by reading engine.py:107-109 and :398-403: `after_wait('approve', dialogue_step, moved=True)` returns `Run(step.on_moved)` when on_moved is set, and `_moved_since_approval` only picks a step that has on_moved. So change 3 changes no behaviour, as the plan says.
- A note for the planner: Verified by reading operations.py:494-503: resume restarts the run before it writes its record commit and launches the driver. So `run.base_commit` is the new head when `set_aside` runs, and the record commit goes to `-aside-N`, as the plan states.
- A note for the planner: Test 1 fails first: before the fix, `set_aside` goes back to the old-head approval commit, so NOTES.md is missing at write_tests and the moved head is not on the branch. After the fix, back_to is base_commit, the moved head, so every assertion holds.
- A note for the planner: In the `two restarts` row, the run is ended needs-me while waiting at recheck_plan (not_driven sets current_step there). On resume, `needed` is {recheck_plan, recheck_plan}, and `_built` is empty because the record file is excluded, so the second restart happens as the row expects.
- A note for the planner: The planned rows say `still` for the recheck reply, but tests/test_dialogue.py has no shared `still`: the existing test defines it locally as `{'envelope': {'verdict': 'accept', 'findings': []}}`. The test writer needs that same shape.
- A note for the planner: Change 2 needs `from factory.store import gt` in inputs.py, which does not import store today. The `_codebase_moved` docstring ('since the dialogue read it') stays true and could add 'every restart since the plan was agreed'.
- A note for the planner: `set_aside`'s new branch `last_approval is None or restarted_since` falls back to base_commit for both. A restart with no approval cannot happen (both restart paths need an agreed or approved plan), so if that fallback were ever wrong, it would be wrong silently. Worth one comment at the line saying why base_commit is right there (B6 is the framework-only, so this is a note).

### Round 2

The analyst:

- nothing to raise

The planner (aligned: yes; how much dialogue this needs: None beyond this round: the three backlog entries name their own fixes, and the orchestrator's measurement, FR-125 and FR-173 settle the rest. Round 2 only takes the plan check's blocking point and the architect's notes.):

- nothing to raise

The architect:

- A note for the planner: factory/operations.py approve (line 357) still names the step a moved run carries on at by hand, in `_restart_if_moved(store, run, {step.name, step.on_moved})`; give it the same treatment as change 3, `{step.name, engine.after_wait('approve', step, moved=True).step}`, so after this run the engine is the only place that knows the moved route (S9 one home; the operator's ideal of explicit interfaces between layers; it changes no behaviour, and the existing approve-after-move test covers it).

The plan check:

- A note for the planner: Verified by reading factory/records.py:17 and :311-313: records.py already imports `gt` from factory.store, so `events_since` beside `events_after` needs no new import. factory/inputs.py:12 already imports `records`, so change 2 needs no import and the round-1 note about importing `gt` there no longer applies.
- A note for the planner: Verified by reading factory/operations.py:357-363 and :419: in approve, `_restart_if_moved` runs before the `approved` event is written. `agreed` is written once per agreement. Walking the `two restarts` row: agreed, then restart 1, then approved, then restart 2. So events_since('restarted_from', 'agreed') returns both restarts, and the span runs from the original base to the OTHER.md head. Walking the `after a re-plan` row: restart 1 comes before agreed #2, so only restart 2 is returned. Both rows' In/Out sets hold.
- A note for the planner: Verified by reading factory/carrier.py:206-207: `set_aside` is also reached by any later Replan, not only by recheck_plan. Take a run that was resumed after a move and found still current, so it has no new approval: the new rule sends its checkout back to base_commit, the moved head. That is correct, because the old approval's commit sits on the old head. The plan's comment at the call site could say 'whichever came later' covers this case too.
- A note for the planner: Verified by reading factory/engine.py:398-403: `after_wait(decision, step, steps=(), moved=False)` takes `moved` as a keyword, so change 3's call `engine.after_wait('approve', dialogue_step, moved=True)` binds correctly.
- A note for the planner: Verified by reading factory/workflows.py:186-189 and factory/inputs.py:48-56: recheck_plan's inputs are request, plan (the last approved plan, which is plan 2 by then), codebase_moved, constitution, ideals, test_paths, docs_paths and failure. None of them lists the checkout's files. So the `after a re-plan` row's 'Out: NOTES.md' holds, provided the test writer keeps 'NOTES.md' out of plan 2's text.
- A note for the planner: In the test, find the recheck_plan prompt by its step, not as the last call with the reviewer persona. dialogue_check also uses that persona, and so may later review steps in BUILD_TO_THE_END. Also, each row's recheck runs on a different fake: in `two restarts` it is the fake patched in at resume, in `after a re-plan` it is the fake from `start`.
- A note for the planner: factory/operations.py:357 in `approve` still names `step.on_moved` by hand in the `needed` set. The backlog entry this run answers covers only `_moved_since_approval`, so leaving it is consistent with the entry. The planner may still want to compute it from `engine.after_wait` in the same way, so that 'the route has one home' is true of both callers.

The planner proposed plan version 1; it was agreed, and approved.

## The approved plan (version 1)

### A run restarted from main's head is built on main's head

This is for the operator. When they resume a run after main has moved, the build must contain what main gained (FR-125, FR-173). The operator, 2026-12-11, in the ask: "the bugs are our first priority". No new requirement is added. These are fixes to FR-125 and FR-173 as they stand in `specs/001-near-loop-factory/spec.md`. `factory/engine.py` and `factory/workflows.py` are read, not changed, so no hand edit is needed before approval.

#### Cause (read from the code)

In the probe, `operations.resume` restarts the run correctly: `Workspace.move_to` resets the checkout and `records.restart_from` sets `base_commit`. The fault comes after that:

1. `recheck_plan` says stale.
2. The carrier takes `Replan` and calls `driver.set_aside(store, run, checkout)`.
3. `set_aside` (`factory/driver.py:446`) sets `back_to` to the `commit` on the run's last `approved` event.
4. On the resume path, that event belongs to plan 1 and was recorded on the old head, before the restart. So the checkout is reset to the old head, and plan 2 is built there.

On the approve path, the `approved` event (`operations.py:363`) is recorded after `_restart_if_moved`. That is why `test_a_plan_found_stale_goes_back_to_the_dialogue` passes. `Workspace.move_to` is correct and stays as it is.

#### Changes (builder)

##### 0. `factory/records.py`: one home for "events of a kind since the last event of another kind"

Add this beside `events_after`. It uses `gt` exactly as `events_after` already does:

```python
def events_since(gw, run_id, kind, since_kind):
    """A run's `kind` events recorded after its last `since_kind` event; all of them if it has none."""
    marks = gw.query("events", {"run_id": run_id, "kind": since_kind})
    after_last_mark = [gt("id", marks[-1].id)] if marks else []
    return gw.query("events", [{"run_id": run_id, "kind": kind}, *after_last_mark])
```

`gw.query` orders by primary key when it is given no order (`factory/store.py`), so `marks[-1]` is the latest. Changes 1 and 2 both use this function. Neither builds the query by hand, and `inputs.py` does not import `gt` (S3, S9).

##### 1. `factory/driver.py` `set_aside`: back to the later of the last approval and the last restart

```python
approvals = store.query("events", {"run_id": run.id, "kind": "approved"})
restarted_since_approval = records.events_since(store, run.id, "restarted_from", "approved")
# With no approval, or a restart after it, the run's base is the head it last started from. A restart without an
# approval cannot happen today: both restart paths need an agreed plan, so base_commit is right there too.
back_to = run.base_commit if not approvals or restarted_since_approval else approvals[-1].payload["commit"]
```

The rest of the function stays the same. The docstring becomes: "put its checkout back to what was last approved, or to the head it last restarted from, whichever came later (FR-125, FR-173)".

`run.base_commit` is already the new head when the driver runs, because `resume` restarts the run before it writes its record commit and launches (`operations.py:494-503`).

**How this differs from the current code:** today the target is always the last approval's commit. The change is needed because resume (FR-173) can restart a run after it was approved.

**Side effect:** on the resume path, the record commit that `resume` writes on the new head goes onto an `-aside-N` branch. Step records already go there whenever a plan is found stale.

##### 2. `factory/inputs.py` `_codebase_moved`: every move since the plan was agreed

```python
def _codebase_moved(src):
    """What the codebase gained since the dialogue read it: every restart since the plan was agreed, for the
    re-check of a plan approved or resumed after (FR-125, FR-173)."""
    moved = records.events_since(src.store, src.run.id, "restarted_from", "agreed")
    return src.checkout.moved(moved[0].payload["from"], moved[-1].payload["to"]) if moved else ""
```

`inputs.py` already imports `records`. The `restarted_from` payload has `from` and `to` (`records.py:137-145`).

**How this differs from the backlog entry:** the entry spans from the first restart to the last. This version spans only the restarts since the last `agreed` event, which is recorded once, at `operations.py:419`. FR-125 says "moved since the commit the dialogue read". After a stale re-plan, plan 2's dialogue has already read the first move, so the re-check of plan 2 must not report that move again.

##### 3. `factory/operations.py` `_moved_since_approval`: the route has one home

```python
then = engine.after_wait("approve", dialogue_step, moved=True).step
restarted = _restart_if_moved(store, run, {run.current_step, then})
return then if restarted else None
```

After this, `dialogue_step.on_moved` is named by hand nowhere in the function. The step the new workflow must contain is always the step the run carries on at, and that step comes from the engine's route. The `next(... if entry.on_moved)` that finds `dialogue_step` stays as it is. `engine.after_wait('approve', step, moved=True)` returns `Run(step.on_moved)` when `on_moved` is set (`engine.py:107-109`, `:398-403`), so behaviour does not change.

#### Tests (test writer, `tests/test_dialogue.py`, written first)

These use the file's existing helpers: `start`, `stopped`, `aligned_round`, `BUILD_TO_THE_END`, `not_driven`, `in_process`, `prompts_of`, `commit_files`, `git`.

The recheck reply "still" has no shared helper. Define it as the existing test does: `{"envelope": {"verdict": "accept", "findings": []}}`. Define "stale" as `{"envelope": {"verdict": "stale", "findings": ["NOTES.md is new"]}}`.

1. `@pytest.mark.fr("FR-173")` **a run resumed after main moved, whose plan is then found stale, is built on the moved head.** This is the orchestrator's probe, made into a test.
   - Setup: use `stopped(...)` to get a run that ended needs-me at `baseline`. Main gains `NOTES.md`.
   - Patch `launch` to `in_process(FakeAgent([stale, *aligned_round("Plan 2, on the new head."), write_tests_spy, *BUILD_TO_THE_END[1:]]))`.
   - Then call `resume`, `agree`, `approve`.
   - Assert: the outcome is `accepted`; at `write_tests` the checkout has `NOTES.md`; the moved head is in `git log --format=%H <branch>`; `base_commit` is an ancestor of the branch (`git merge-base --is-ancestor`).

2. `@pytest.mark.fr("FR-125")`, one parametrised test: **the plan check is told of every move since the plan was agreed, and of none before it.** Each row gives its setup, the files expected in the `# Reviewer` prompt at the last `recheck_plan`, and the files expected not to be there.
   - `two restarts`:
     - The run is agreed, and main gains `NOTES.md`.
     - It is approved with `launch` patched to `not_driven`. This restarts it at `recheck_plan`. It is ended needs-me.
     - Main gains `OTHER.md`.
     - It is resumed with an in-process fake: `[still, *BUILD_TO_THE_END]`.
     - In: `NOTES.md`, `OTHER.md`, and the original base's short id. Out: none.
   - `after a re-plan`:
     - The run is agreed, and main gains `NOTES.md`.
     - Approval finds the plan stale, and plan 2 is agreed.
     - Main gains `OTHER.md`.
     - Approval re-checks, with `still`.
     - In: `OTHER.md`. Out: `NOTES.md`.
     - **This row is behaviour already there that the test keeps.** Today's `_codebase_moved` reports only the last restart, which runs from the `NOTES.md` head to the `OTHER.md` head. The row guards "only the moves since the last agreement" against the backlog's first-to-last version. The test writer lists it in `already_true` with that reason, so the red check (FR-176, `factory/checks.py`) accepts it.

Change 0 has no test of its own. It is covered through the two tests above, at the level where the behaviour lives (S9).

Change 3 changes no behaviour. It is covered by the existing `test_resume_of_an_unbuilt_approved_run_restarts_from_the_moved_head`, which asserts that the run carries on at `recheck_plan`.

The plan adds no new refusals. The existing ones (something was built; the new head gives another workflow) keep their existing tests.

#### Docs (documenter)

`CHANGELOG.md` gets one entry with two points:
- A run resumed after main moved, whose plan is then re-planned, is now built on the moved head.
- The plan check is told of every move since the plan was agreed.

The README needs no change: it does not describe where `set_aside` puts the checkout back.

#### Backlog (architect only)

This run answers three entries. The architect moves them to the closed entries in `docs/backlog-done.md`, naming this run:
- "a restart from main's head is recorded but the checkout does not move." (under "From run 212 (target_c E8)")
- "`factory/inputs.py` `_codebase_moved`: span from the first `restarted_from` event's `from` to the last one's `to`". Close it with the difference noted: the span runs from the last agreement.
- "`factory/operations.py` `_moved_since_approval`: take the step a moved run carries on at from `engine.after_wait(\"approve\", dialogue_step, moved=True).step`"

One entry is left for a later tidy, for the architect to add: when `set_aside` runs on the resume path, it puts only the run's own record commit on an `-aside-N` branch, which leaves a side branch with nothing built on it.

#### Out of scope

Per the ask: the generator warnings, the LangGraph checkpoint warning, and every backlog suggestion, including "`_state_at(step, steps)`" in `operations.py`.

## The estimate

Five steps after approval: write tests, build, check, document, architect. The code change is small, about 15 lines across records.py, driver.py, inputs.py and operations.py, and the tests are about 70 lines: one test and one parametrised test with two rows. That is about 20–30 minutes of steps and about $4–7, in line with runs 202, 201 and 195.

Beside it, from the factory's own records, the last 5 runs of this kind on this codebase that were accepted:

- Run 219 (accepted, 2026-12-11): 31 minutes of steps, $9.49
- Run 217 (accepted, 2026-12-10): 51 minutes of steps, $16.62
- Run 202 (accepted, 2026-12-04): 21 minutes of steps, $4.08
- Run 201 (accepted, 2026-12-03): 25 minutes of steps, $6.41
- Run 195 (accepted, 2026-12-03): 19 minutes of steps, $4.37

## Notes raised on this plan, not taken into it

Notes never hold the dialogue open; the plan above is what is built. Reply with any you want taken.

- the architect: factory/operations.py approve (line 357) still names the step a moved run carries on at by hand, in `_restart_if_moved(store, run, {step.name, step.on_moved})`; give it the same treatment as change 3, `{step.name, engine.after_wait('approve', step, moved=True).step}`, so after this run the engine is the only place that knows the moved route (S9 one home; the operator's ideal of explicit interfaces between layers; it changes no behaviour, and the existing approve-after-move test covers it).
- the plan check: Verified by reading factory/records.py:17 and :311-313: records.py already imports `gt` from factory.store, so `events_since` beside `events_after` needs no new import. factory/inputs.py:12 already imports `records`, so change 2 needs no import and the round-1 note about importing `gt` there no longer applies.
- the plan check: Verified by reading factory/operations.py:357-363 and :419: in approve, `_restart_if_moved` runs before the `approved` event is written. `agreed` is written once per agreement. Walking the `two restarts` row: agreed, then restart 1, then approved, then restart 2. So events_since('restarted_from', 'agreed') returns both restarts, and the span runs from the original base to the OTHER.md head. Walking the `after a re-plan` row: restart 1 comes before agreed #2, so only restart 2 is returned. Both rows' In/Out sets hold.
- the plan check: Verified by reading factory/carrier.py:206-207: `set_aside` is also reached by any later Replan, not only by recheck_plan. Take a run that was resumed after a move and found still current, so it has no new approval: the new rule sends its checkout back to base_commit, the moved head. That is correct, because the old approval's commit sits on the old head. The plan's comment at the call site could say 'whichever came later' covers this case too.
- the plan check: Verified by reading factory/engine.py:398-403: `after_wait(decision, step, steps=(), moved=False)` takes `moved` as a keyword, so change 3's call `engine.after_wait('approve', dialogue_step, moved=True)` binds correctly.
- the plan check: Verified by reading factory/workflows.py:186-189 and factory/inputs.py:48-56: recheck_plan's inputs are request, plan (the last approved plan, which is plan 2 by then), codebase_moved, constitution, ideals, test_paths, docs_paths and failure. None of them lists the checkout's files. So the `after a re-plan` row's 'Out: NOTES.md' holds, provided the test writer keeps 'NOTES.md' out of plan 2's text.
- the plan check: In the test, find the recheck_plan prompt by its step, not as the last call with the reviewer persona. dialogue_check also uses that persona, and so may later review steps in BUILD_TO_THE_END. Also, each row's recheck runs on a different fake: in `two restarts` it is the fake patched in at resume, in `after a re-plan` it is the fake from `start`.
- the plan check: factory/operations.py:357 in `approve` still names `step.on_moved` by hand in the `needed` set. The backlog entry this run answers covers only `_moved_since_approval`, so leaving it is consistent with the entry. The planner may still want to compute it from `engine.after_wait` in the same way, so that 'the route has one home' is true of both callers.

## How it follows the ideals

- Well-defined layers: the event query lives in records.py, the repo layer, and the moved run's route comes from the engine. driver.py, inputs.py and operations.py only ask those layers and do not rebuild them.
- Readable code: set_aside names its intermediate values (approvals, restarted_since_approval), says in one comment why base_commit is the right fallback, and compares no ids.
- Following the language: plain Python functions and list queries, in the style records.py already uses.
- Parametrised tests: the two FR-125 cases are one test with a table of rows.

## How it went

| Step | Attempt | Result |
|------|---------|--------|
| dialogue_analyst | 1 | passed |
| dialogue_planner | 1 | passed |
| dialogue_architect | 1 | passed |
| dialogue_check | 1 | passed |
| dialogue_analyst | 2 | passed |
| dialogue_planner | 2 | passed |
| dialogue_architect | 2 | passed |
| dialogue_check | 2 | passed |
| baseline | 1 | passed |
| write_tests | 1 | passed |
| red | 1 | passed |
| build | 1 | passed |
| test | 1 | passed |
| architecture_review | 1 | passed |
| document | 1 | passed |
| converge | 1 | passed |
| retro | 1 | passed |
| finish | 1 | passed |

**Outcome: accepted.** the tests pass and the review found the result matches the request, the plan and the ideals

## The review: accept

- All four code changes (records.events_since, set_aside's target, _codebase_moved's span, _moved_since_approval's route) are built as the approved plan wrote them, and engine.py and workflows.py are untouched.
- The orchestrator's probe is now a test. It failed before the build because write_tests ran without NOTES.md, and passes after it, so a resumed run whose plan is re-planned is built on main's moved head.
- The two-restarts row failed before the build because recheck_plan was not told of NOTES.md, and passes after it. The after-a-re-plan row passed both times; it guards the choice to count only moves since the last agreement.
- The three backlog warnings are closed in docs/backlog-done.md with this run named, and the difference in the _codebase_moved entry is stated there.
- Still open, as the plan left it: approve's `needed` set in factory/operations.py names `step.on_moved` by hand, so the moved route is not yet in one place. It is recorded as a backlog warning to give the factory as a later request.

## Sprint review

For the operator at merge: what to take into the next request.

### Unbuilt

- none

### Requirement changes proposed

- none

### Ideals reported broken

- none

### Implementation details

- Test 1 checks that `base_commit` equals the moved head and that the moved head is in the branch's `git log`. The plan asked for `git merge-base --is-ancestor`; this is the same claim checked another way.
- The `two-restarts` row checks the original base's short id as `From <first 10 characters> `, which is the format `Workspace.moved` produces. It also checks that the after-a-re-plan row does not start from the original base, which the plan did not ask for.
- The test finds the recheck_plan prompt by its text ('re-check an agreed plan'), not by the persona. That follows the plan check's note, which was a test-writing instruction, not a design note.
- The changelog entry has more bullets than the two points the plan named (where it lives, the side effect, how to see it). Both required points are there.
- Besides the entry the plan named (the `-aside-N` branch with nothing built on it), the architect added three backlog entries. One is the declined note about `approve`'s `needed` set, recorded as a warning rather than applied to the code. The other two are a suggestion to simplify `set_aside`'s rule and a suggestion for a shared `section` test helper. None of them changes code.
- I cannot see whether the test writer listed the `after-a-re-plan` row in `already_true`; that is in the run's record, not the diff. The first run before the build is consistent with it: that row passed and the other two tests failed.

### Architect's warnings

- factory/operations.py approve (line 357): build needed as {step.name, engine.after_wait('approve', step, moved=True).step} so the engine is the only place that knows the moved route; resume now asks the engine and approve does not.
- factory/driver.py set_aside: on the resume path it puts only the run's record commit on an -aside-N branch, leaving a side branch with nothing built on it; skip the side branch when only the record was committed since back_to.

### Architect's suggestions

- factory/driver.py set_aside: take back_to from the latest approved or restarted_from event (its commit or to), one rule in place of the two-query conditional, so it no longer silently depends on approve writing 'approved' after _restart_if_moved.
- tests/conftest.py: add one section(text, heading) helper that cuts up to the next '## ', and use it in tests/test_dialogue.py told_at_the_last_recheck and tests/test_cycle.py:436, so the test does not depend on the order of headings in prompts/recheck_plan.md.

## What changed

A run resumed after main has moved, whose plan is then found stale, is now built on main's new head; before this run its checkout went back to the head its plan was approved on, so the build lacked what main gained (FR-173). The cause was `driver.set_aside`, which returned a re-planned checkout to the last approval's commit. It now returns to the later of the last approval and the last restart. The plan check (FR-125) is also told of every move since the plan was agreed, not only the last one, so a run restarted twice hears of both moves, and a move its re-planned dialogue already read is not reported again. Operators should know two things the request did not cover. On the resume path, the record commit that `resume` writes on the new head goes onto an `-aside-N` branch, which has nothing built on it. And `approve`'s `needed` set in `factory/operations.py` still names `step.on_moved` by hand; the architect's backlog holds that. The factory's record: 928 passed, 63 skipped, 5 deselected, 1 warning; 86 lines of tests added, 1 removed or rewritten, no test file deleted, within the budget of 300; no smells recorded; coverage not measured. To see the fix, run `pytest tests/test_dialogue.py -k "stale_is_built_on_the_moved_head or every_move_since"`. I documented the change as the approved plan describes it, and wrote no code, test or backlog entry.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- none

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 1): passed. The test command's last line: `928 passed, 63 skipped, 5 deselected, 1 warning in 312.00s (0:05:11)`
- Lines of tests this run added: 86; the codebase's budget for one run: 300, so within it.
- Lines of tests this run removed or rewrote: 1; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: none.
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
..............................................................FF........ [ 94%]
....                                                                     [100%]
=================================== FAILURES ===================================
_ test_a_run_resumed_after_main_moved_whose_plan_is_then_found_stale_is_built_on_the_moved_head _

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_run_resumed_after_main_0/home')
sprint = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_run_resumed_after_main_0/target')
fake_notify = [('Run 1: your agreement to plan version 1, proposed in round 1', 'Add a greeting'), ('Run 1: needs-me', 'stopped by o...'), ('Run 1: accepted', 'the tests pass and the review found the result matches the request, the plan and the ideals')]
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x77779b5cfb60>

    @pytest.mark.fr("FR-173")
    def test_a_run_resumed_after_main_moved_whose_plan_is_then_found_stale_is_built_on_the_moved_head(
            home, sprint, fake_notify, monkeypatch):
        run = stopped(home, sprint, monkeypatch)        # approved on the old head, then stopped at baseline
        moved = main_gains(sprint, "NOTES.md")
        seen = {}
    
        def write_tests(call):
            seen["has NOTES.md"] = (pathlib.Path(call["cwd"]) / "NOTES.md").exists()
            return WRITE_TESTS
    
        fake = FakeAgent([STALE, *aligned_round(PLAN_2), write_tests, *BUILD_TO_THE_END[1:]])
        monkeypatch.setattr(operations, "launch", in_process(fake))
        operations.resume(run.id)
        operations.agree(run.id)
        done = operations.approve(run.id)
        assert done.outcome == "accepted", done.reason
>       assert seen == {"has NOTES.md": True}                   # the tests are written on the moved head
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E       AssertionError: assert {'has NOTES.md': False} == {'has NOTES.md': True}
E         
E         Differing items:
E         {'has NOTES.md': False} != {'has NOTES.md': True}
E         Use -v to get more diff

tests/test_dialogue.py:668: AssertionError
_ test_the_plan_check_is_told_of_every_move_since_the_plan_was_agreed_and_of_none_before_it[two-restarts] _

home = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_the_plan_check_is_told_of0/home')
sprint = PosixPath('/tmp/pytest-of-twillis/pytest-0/test_the_plan_check_is_told_of0/target')
fake_notify = [('Run 1: your agreement to plan version 1, proposed in round 1', 'Add a greeting'), ('Run 1: needs-me', 'stopped by o...'), ('Run 1: accepted', 'the tests pass and the review found the result matches the request, the plan and the ideals')]
monkeypatch = <_pytest.monkeypatch.MonkeyPatch object at 0x7777987d2ac0>
setup = <function restarted_twice at 0x77779c38a4b0>
told = ['NOTES.md', 'OTHER.md'], not_told = [], from_the_first_base = True

    @pytest.mark.fr("FR-125")
    @pytest.mark.parametrize("setup, told, not_told, from_the_first_base", [
        (restarted_twice, ["NOTES.md", "OTHER.md"], [], True),          # both restarts since the one agreement
        (replanned_then_moved, ["OTHER.md"], ["NOTES.md"], False),      # plan 2's dialogue already read NOTES.md
    ], ids=["two-restarts", "after-a-re-plan"])
    def test_the_plan_check_is_told_of_every_move_since_the_plan_was_agreed_and_of_none_before_it(
            home, sprint, fake_notify, monkeypatch, setup, told, not_told, from_the_first_base):
        first_base = git(sprint, "rev-parse", "HEAD")
        run, fake = setup(home, sprint, monkeypatch)
        assert run.outcome == "accepted", run.reason
        moved = told_at_the_last_recheck(fake)
>       assert [name for name in told if name not in moved] == []
E       AssertionError: assert ['NOTES.md'] == []
E         
E         Left contains one more item: 'NOTES.md'
E         Use -v to get more diff

tests/test_dialogue.py:718: AssertionError
=========================== short test summary info ============================
FAILED tests/test_dialogue.py::test_a_run_resumed_after_main_moved_whose_plan_is_then_found_stale_is_built_on_the_moved_head
FAILED tests/test_dialogue.py::test_the_plan_check_is_told_of_every_move_since_the_plan_was_agreed_and_of_none_before_it[two-restarts]
2 failed, 74 passed in 28.80s
```

### After the build

```text
........................................................................ [  7%]
........................................................................ [ 14%]
........................................................................ [ 21%]
........................................................................ [ 29%]
........................................................................ [ 36%]
........................................................................ [ 43%]
........................................................................ [ 50%]
................ssss....................................ssssssssssssssss [ 58%]
sssssssssssssssssss..........ssssssssssssssssssssssss................... [ 65%]
........................................................................ [ 72%]
........................................................................ [ 79%]
........................................................................ [ 87%]
........................................................................ [ 94%]
.......................................................                  [100%]
=============================== warnings summary ===============================
tests/test_own_code.py::test_the_factorys_own_code_is_measured_and_reported_never_failed
  /home/twillis/.tomfactory/workspaces/221/tests/test_own_code.py:37: UserWarning: The factory's own code, reported, not judged: 5800 non-blank lines; 13 of its 502 functions have a cognitive complexity over 15, the highest: factory/workflows.py:overridden (42), factory/driver.py:verify (41), factory/operations.py:stages (32), factory/engine.py:next_step (31), factory/cli.py:print_run (28), factory/dialogue.py:transcript (22), factory/run_record.py:render (21), factory/dialogue.py:close_round (20), factory/agent.py:run_agent (18), factory/checks.py:envelope_valid (18)
    warnings.warn(f"The factory's own code, reported, not judged: {non_blank_lines()} non-blank lines; "

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
928 passed, 63 skipped, 5 deselected, 1 warning in 312.00s (0:05:11)
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| dialogue_analyst | 1 | standard | passed | 0.2 | $0.18 |
| dialogue_planner | 1 | standard | passed | 1.8 | $0.77 |
| dialogue_architect | 1 | standard | passed | 0.9 | $0.37 |
| dialogue_check | 1 | standard | passed | 1.4 | $0.64 |
| dialogue_analyst | 2 | standard | passed | 0.1 | $0.14 |
| dialogue_planner | 2 | standard | passed | 0.8 | $0.33 |
| dialogue_architect | 2 | standard | passed | 0.6 | $0.31 |
| dialogue_check | 2 | standard | passed | 1.5 | $0.58 |
| baseline | 1 | - | passed | 4.8 | $0.00 |
| write_tests | 1 | standard | passed | 1.7 | $0.70 |
| red | 1 | - | passed | 0.5 | $0.00 |
| build | 1 | standard | passed | 0.5 | $0.31 |
| test | 1 | - | passed | 5.2 | $0.00 |
| architecture_review | 1 | standard | passed | 1.3 | $0.67 |
| document | 1 | light | passed | 0.3 | $0.01 |
| converge | 1 | standard | passed | 0.4 | $0.29 |
| retro | 1 | light | passed | 1.0 | $0.01 |
| finish | 1 | - | passed | 0.0 | $0.00 |

Total: 23.2 minutes of steps, $5.31.
Waiting for the operator, and between steps: 3.8 minutes.
The dialogue's speakers: $3.32 in all, the sum of their rows above.

## Commits on the run's branch

- `248238a Plan: A run restarted from main's head is built on main's head`
- `5a5776c Tests: Two tests in tests/test_dialogue.py. The first is the…`
- `347e673 Build: Re-planning after a resume now builds on main's moved head…`
- `03a3d82 Backlog: A sound, small fix in the right place: set_aside now goes…`
- `377be25 Docs: A run resumed after main has moved, whose plan is then found…`
- `b54abbb Retro: Run 20261211-132723-restart-builds-on-head fixed the stale-plan…`
