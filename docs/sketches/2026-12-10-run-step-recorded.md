# Sketch: `run_step` with its bookkeeping in a `with` block

A sketch for the operator to judge, not a change. **Nothing here is applied.** It comes from his question, "whats
your read on whether bookkeeping decorators would clean things up?", and my answer: the wrapper around a step is
before-and-after code, and a context manager is Python's tool for that.

## Before (`factory/driver.py`, as on main at 7c8f241)

```python
def run_step(store, run, step, checkout, settings, adapter, personas_dir, prompts_dir):
    """Run one step once. Returns (how it went, the agent's envelope if there was one)."""
    paths = config.factory_paths()
    before, (head, dirty_before) = own_files.fingerprint(paths), counted_from(store, run, step, checkout)
    doing = Doing(store, run, step, checkout, settings, step.timeout or settings.step_timeout_seconds)
    if step.dialogue:       # the standing documents as on main now: rulings made mid-dialogue reach it (FR-134)
        doing.standing = checkout.mirror_main(STANDING)
    if step.kind == "agent" and settings.readable_docs:     # the docs of what it is built on, never its source
        doing.built_on = checkout.mirror_built_on(settings.readable_docs)
    asked = prompt(doing, prompts_dir) if step.kind == "agent" else ""
    doing.record = records.start_step(store, run.id, step.name, step.kind, step.persona, asked)
    climbed = records.attempts_climbed(store, run.id, step.name) if step.kind == "agent" else 0
    doing.grade = engine.grade_for(step, climbed, settings.climbs_to) if step.kind == "agent" else None
    doing.effort = engine.effort_for(step, climbed, settings.effort_climbs_to) if step.kind == "agent" else None
    doing.emit("step_start", step.name, {"attempt": doing.record.attempt, "persona": step.persona,
                                         "head": head, "dirty_before": dirty_before, "model": doing.grade,
                                         "effort": doing.effort})
    with store.files.stderr_file(run.id, doing.record.id) as errors:
        doing.errors = errors
        reply = execute(doing, asked, adapter, personas_dir) if step.kind == "agent" else None
        refused = delete_asked(doing, reply, paths)
        context = context_for(doing, reply, before, dirty_before, paths, refused)
        ran = generate(doing, reply, context)
        result, done, changed = verify(doing, reply, context, ran)

    if step.advisory and result.failure not in (None, "guard"):
        checkout.discard(changed)       # a failed advisory step leaves nothing behind for the next to commit
    if result.passed and step.commit_after:
        commit = checkout.commit(run_record.step_message(store, run, step, reply.envelope if reply else None))
        if commit:
            doing.emit("commit", f"{step.name}: {commit[:10]}", {"commit": commit})

    records.finish_step(store, doing.record.id, produced(reply, done), [asdict(outcome) for outcome in done],
                        result.passed, result.failure, reply.tokens if reply else None,
                        reply.cost_estimate if reply else None)
    doing.emit("step_end", f"{step.name}: {'passed' if result.passed else result.failure}",
               {"passed": result.passed, "failure": result.failure})
    return result, reply.envelope if reply else None
```

38 lines. The work (prompt, execute, delete, check, generate, verify, commit) is interleaved with what is kept
about it (the step's record, the start and end events, the error log, the finish).

## After

```python
def run_step(store, run, step, checkout, settings, adapter, personas_dir, prompts_dir):
    """Run one step once. Returns (how it went, the agent's envelope if there was one)."""
    paths = config.factory_paths()
    before, (head, dirty_before) = own_files.fingerprint(paths), counted_from(store, run, step, checkout)
    doing = Doing(store, run, step, checkout, settings, step.timeout or settings.step_timeout_seconds)
    mirror_documents(doing)
    choose_model(doing)
    asked = prompt(doing, prompts_dir) if step.kind == "agent" else ""

    with recorded(doing, asked, head, dirty_before):
        reply = execute(doing, asked, adapter, personas_dir) if step.kind == "agent" else None
        refused = delete_asked(doing, reply, paths)
        context = context_for(doing, reply, before, dirty_before, paths, refused)
        ran = generate(doing, reply, context)
        result, done, changed = verify(doing, reply, context, ran)
        keep_or_discard(doing, reply, result, changed)
        doing.went(reply, done, result)          # what `recorded` writes when the block ends

    return result, reply.envelope if reply else None


@contextmanager
def recorded(doing, asked, head, dirty_before):
    """What is kept about one execution of a step, around its work. Before: the step's record and its start event.
    During: its error log, open. After: its finish and its end event, from what the work said with `doing.went`.
    If the work raises, nothing is finished and the error goes up, as before."""
    store, run, step = doing.store, doing.run, doing.step
    doing.record = records.start_step(store, run.id, step.name, step.kind, step.persona, asked)
    doing.emit("step_start", step.name, {"attempt": doing.record.attempt, "persona": step.persona,
                                         "head": head, "dirty_before": dirty_before, "model": doing.grade,
                                         "effort": doing.effort})
    with store.files.stderr_file(run.id, doing.record.id) as errors:
        doing.errors = errors
        yield doing
    reply, done, result = doing.outcome
    records.finish_step(store, doing.record.id, produced(reply, done), [asdict(outcome) for outcome in done],
                        result.passed, result.failure, reply.tokens if reply else None,
                        reply.cost_estimate if reply else None)
    doing.emit("step_end", f"{step.name}: {'passed' if result.passed else result.failure}",
               {"passed": result.passed, "failure": result.failure})
```

Plus three small named functions, each lifted whole from the old body: `mirror_documents` (the two `if`s that copy
the standing documents and the docs it is built on), `choose_model` (the grade and effort), and `keep_or_discard`
(the advisory discard and the commit).

## What to judge

- **Does `run_step` now read as the work?** It reads top to bottom as: measure before, prepare, prompt, then inside
  the block execute, delete, check, generate, verify, keep. What is kept about it is one line, `with recorded(...)`.
- **Is `recorded` easy to trust?** It is the before and the after in one place, and its docstring says both. The
  tests that read a step's record and its events would pin it unchanged.
- **Is `doing.went(...)` a wart?** The block's last line has to tell `recorded` how the step went, because the
  finish needs the reply and the result, and a `with` block cannot return a value. That one line of handshake is
  the price of the shape. A decorator would hide the handshake, and that is why I would not use one.
- **The model choice is a decision, not bookkeeping.** It stays in `run_step`, in `choose_model`, where a reader
  looks for it. It is not tucked into `recorded`.
- **Lines:** about 20 in `run_step` and about 22 in `recorded`, against 38 before. So it is not shorter overall.
  The gain is separation: the work in one place, the keeping in another.
- **One small behaviour shift:** the commit now happens while the step's error log is still open (it was after).
  Nothing writes to that log during a commit, so nothing changes in practice. A test would confirm it.

If it reads better to you, the same move applies in the carrier: `put_to_operator` for the four "hand it to the
operator" sequences, and `engine_inputs` for the five reads before `engine.next_step`. Those two are plain
extractions, with no handshake.
