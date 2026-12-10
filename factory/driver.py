"""Control: execution. Carries one run forward, a step at a time, until it must wait or has ended.

The driver is general. It names no step and no persona, and decides nothing: it runs
whatever step the run is on, in the way that step's entry says, and asks engine.py what
each result means and what happens next.

One execution of a step has four stages:

  prompt    for an agent step: the persona, the prompt with its inputs filled in, and how to ask
  execute   the agent program runs it, if it is an agent step
  generate  for an agent step that changed one of the codebase's generate inputs, its generator runs (FR-171)
  verify    the always-applied checks, undoing a change the step was not allowed to make;
            then whether it asked a question; then the generator's outcome; then the step's own checks

and then the step is committed if its entry says so, and its record completed.
"""
import json
import os
import pathlib
import signal
import time
from dataclasses import asdict, dataclass, replace

from factory import (agent, checks, config, dialogue, engine, inputs, notify, own_files, proc, records, run_record,
                     sandbox, speckit, workflows, workspace)
from factory.engine import Ask, CheckResult, End, Replan, StepResult, Wait
from factory.workspace import Workspace

# What a dialogue's speakers read from the codebase's main line as it is now, not as at the run's start (FR-134).
STANDING = ("requirements", config.IDEALS_FILE, speckit.CONSTITUTION_FILE)


class Stopped(BaseException):
    """Raised inside the driver when it is told to stop."""


def workflow_of(run) -> list:
    """The steps a run goes through. Decided here only: by its kind, and by its codebase as of its starting commit
    (FR-111), so nothing a step writes can change which workflow it is on."""
    settings = config.read_target_config(run.target, run.base_commit)
    workflow = workflows.workflow_for(speckit.available_at(run.target, run.base_commit), run.run_kind, settings.cycle)
    return workflows.overridden(workflow, settings.steps)         # the project's [steps.<name>] (FR-112)


def advance(store, run_id, adapter=None, personas_dir=None, prompts_dir=None) -> None:
    """Carry a run forward from its current step until it waits or ends."""
    adapter = adapter or agent.get_adapter()
    personas_dir = pathlib.Path(personas_dir or config.PERSONAS_DIR)
    prompts_dir = pathlib.Path(prompts_dir or config.PROMPTS_DIR)
    run = store.get("runs", run_id)
    checkout = Workspace.of(run)
    settings = config.read_target_config(run.target, run.base_commit)
    try:
        steps = workflow_of(run)
        validate(steps, personas_dir, prompts_dir)      # a wrong name is found now, before any paid step
        while True:
            run = store.get("runs", run_id)
            if run.state == "ended":        # ended from outside while we were working
                return
            step = engine.get(run.current_step, steps)
            spent, done = records.so_far(store, run_id)
            boxed = engine.over_budget(steps, step, spent, settings.spike_budget_dollars, done)
            if boxed:                           # a spike at its budget (FR-117)
                end_run(store, run_id, boxed.outcome, boxed.reason)
                return
            result, envelope = run_step(store, run, step, checkout, settings, adapter, personas_dir, prompts_dir)
            asked = None
            if result.failure == "question":    # on record the moment it is asked, whatever happens next
                asked = records.ask(store, run_id, step.name, step.persona, result.failed_check.note)
            attempts = {entry.name: records.attempts_counted(store, run_id, entry.name) for entry in steps}
            earlier = records.defect_reports(store, run_id)[:-1]     # the last is this reply's own, if it is one
            then = engine.next_step(step, result, attempts, run.attempt_limit, records.found(store, run_id), earlier)
            if isinstance(then, End):
                end_run(store, run_id, then.outcome, then.reason)
                return
            if isinstance(then, Wait) and step.dialogue:      # a round has ended (FR-120)
                then = dialogue.close_round(store, run, steps, settings)
                if isinstance(then, Wait):
                    merge_questions(store, run, checkout, settings, adapter, personas_dir, prompts_dir)
                    records.await_operator(store, run_id)
                    now = dialogue.waiting(store, store.get("runs", run_id))
                    tell(store, run_id, f"Run {run_id}: {now['says']}", " ".join(run.request.split()[:12]))
                    return
            if isinstance(then, Wait):
                wait_for_operator(store, run, step, envelope or {})
                return
            if isinstance(then, Replan):        # the requirement changed: back to planning, build set aside
                set_aside(store, run, checkout)
                records.set_plan_aside(store, run_id, result.failed_check.note if result.failed_check else "")
                records.set_state(store, run_id, "planning", current_step=then.step)
                continue
            if isinstance(then, Ask) and then.measure:      # the lead reads documents; it cannot measure (FR-100)
                records.await_operator(store, run_id)
                tell(store, run_id, f"Run {run_id}: a measurement is asked for", then.question)
                return
            if isinstance(then, Ask):           # the lead answers if it can; otherwise the operator is asked
                answered, said = run_step(store, run, workflows.LEAD, checkout, settings, adapter,
                                          personas_dir, prompts_dir)
                if engine.lead_answered(answered, said):
                    records.answer(store, asked.id, said["answer"], "lead")
                    continue                    # the step that asked runs again, with the answer
                records.await_operator(store, run_id)
                tell(store, run_id, f"Run {run_id}: a question for you", then.question)
                return
            records.move(store, run_id, current_step=then.step)
    except Stopped:
        end_run(store, run_id, "needs-me", "stopped by operator")
    except Exception as problem:            # a bug in the factory itself: record it, then let it show
        records.event(store, run_id, "error", f"{type(problem).__name__}: {problem}")
        end_run(store, run_id, "needs-me", f"the factory itself failed: {type(problem).__name__}: {problem}")
        raise


# ---- one execution of one step ----

@dataclass
class Doing:
    """One execution of one step: what it works on, and where what happens is recorded."""
    store: object
    run: object
    step: object
    checkout: Workspace
    settings: object
    timeout: float
    record: object = None
    errors: object = None
    grade: str | None = None       # the grade this attempt runs on (FR-109)
    effort: str | None = None      # the effort this attempt runs at (FR-158)
    standing: tuple | None = None  # a dialogue's speaker: the head of main now, and the files copied from it (FR-134)
    built_on: list | None = None   # an agent step's: the docs of the codebases this one is built on (FR-164)

    def emit(self, kind, summary, payload=None):
        records.event(self.store, self.run.id, kind, summary, payload, step_id=self.record.id)

    def on_child(self, group):
        records.move(self.store, self.run.id, child_pgid=group)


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


def delete_asked(doing, reply, paths) -> list[str]:
    """Delete the files the agent's reply lists under `delete` (FR-135): it has no tool that deletes a file, so the
    factory does it, after the step, inside the checkout only. Returns the paths refused, none deleted then: the
    step fails as a guard. A deletion made is a change like any other, judged by what the step may change."""
    asked = reply.envelope.get("delete") if reply and reply.ok and isinstance(reply.envelope, dict) else None
    if not asked:
        return []
    names = asked if isinstance(asked, list) else [asked]
    refused = checks.refused_deletions(names, doing.checkout.path, paths)
    gone = [] if refused else doing.checkout.delete(names)
    doing.emit("deleted", f"deleted: {', '.join(gone) or 'nothing'}", {"asked": names, "deleted": gone,
                                                                       "refused": refused})
    return refused


def generate(doing, reply, context) -> CheckResult | None:
    """Run the codebase's generator after an agent step whose own change touched one of its generate inputs, unless
    the step failed or asked a question (FR-171). What it changes goes in `context.generated`, for FR-170's guard to
    judge. Returns its outcome, for verify to judge; None if it was not called for."""
    settings, step = doing.settings, doing.step
    if step.kind != "agent" or not settings.generate_command:
        return None
    if not engine.reply_failure(reply, doing.checkout.path, doing.timeout).passed:
        return None
    if engine.question_in(step, reply.envelope) is not None:
        return None
    if not any(config.under(name, settings.generate_inputs) for name in context.changed):
        return None
    after_agent = doing.checkout.dirty()
    try:
        exit_code, output, contained = checks.run_generator(context)
    except sandbox.Unavailable as refused:          # not run at all, rather than run uncontained
        return CheckResult(False, f"the codebase's generator was not run: it could not be contained: {refused}",
                           name="generate")
    context.generated = workspace.changed(after_agent, doing.checkout.dirty())
    files = sorted(context.generated)
    ended = "hit the time limit" if exit_code is None else f"exited {exit_code}"
    said = f"`{settings.generate_command}` {ended}; it wrote: {', '.join(files) or 'nothing'}"
    doing.emit("generated", said, {"exit_code": exit_code, "files": files})
    passed = exit_code == 0
    note = said if passed else f"the codebase's generator failed: {said}"
    return CheckResult(passed, note, output=output, timed_out=exit_code is None, contained=contained,
                       name="generate")


def merge_questions(store, run, checkout, settings, adapter, personas_dir, prompts_dir) -> None:
    """Before the asker sees a round's questions, those from different agents that ask the same thing are merged,
    by the facilitator, so each is answered once (FR-132, FR-151). If it fails, or its merge does not hold, the batches go
    to the asker as they were asked."""
    waiting = dialogue.to_merge(store, run.id)
    if waiting:
        result, said = run_step(store, run, workflows.MERGE, checkout, settings, adapter, personas_dir, prompts_dir)
        dialogue.merge(store, run.id, said if result.passed else None, waiting)


def counted_from(store, run, step, checkout):
    """The checkout's head, and its files as they stood when the run came to this step (FR-108).

    A step's change is everything it changed over all its attempts in a row: work an attempt left before it asked
    a question, or before a check sent it back, is still the step's own when the next attempt keeps it as it is.
    Read afresh when the run comes to the step from another one, or when the head has moved since (a resume, or
    the operator's commit). The lead answering between two attempts does not break the row.
    """
    head = checkout.head()
    earlier = [s for s in store.query("steps", {"run_id": run.id}) if s.name != workflows.LEAD.name]
    if earlier and earlier[-1].name == step.name and not earlier[-1].passed:
        started = store.query("events", {"run_id": run.id, "step_id": earlier[-1].id, "kind": "step_start"})
        payload = started[0].payload if started else {}
        if payload.get("head") == head and "dirty_before" in payload:
            return head, payload["dirty_before"]
    return head, checkout.dirty()


def prompt(doing, prompts_dir) -> str:
    """An agent step's prompt: its own file, then the shared parts that apply to it.

    The shared parts are the rules in order of precedence (for a step given the constitution
    and the ideals), spec kit's instructions (for a step that follows a spec kit command, where
    the codebase uses spec kit), how to ask a question, and the shape of the reply.
    """
    step, run = doing.step, doing.run
    sources = inputs.Sources(doing.store, run, doing.checkout, doing.settings, prompts_dir, doing.standing,
                      doing.built_on)
    given = {name: inputs.INPUTS[name](sources) for name in step.inputs}
    parts = [inputs.fill((prompts_dir / f"{step.name}.md").read_text(), given)]
    if {"constitution", "ideals"} <= set(step.inputs):
        parts.append(inputs.fill(_fragment(prompts_dir, "rules"), given))
    if step.speckit and speckit.available(doing.checkout.path):    # spec kit's scripts, run for the agent
        kit = speckit.prepare(step.speckit, doing.checkout, run.request)
        parts.append(inputs.fill(_fragment(prompts_dir, "speckit"), {"speckit_instructions": kit["instructions"],
                                                             "speckit_context": json.dumps(kit["context"], indent=2)}))
    if step.dialogue:           # how the dialogue works, for every speaker in it (FR-129)
        parts.append(_fragment(prompts_dir, "dialogue"))
    if step.may_ask:            # every agent that may ask is told how, and what it was answered
        earlier = doing.store.query("questions", {"run_id": run.id, "step": step.name})
        answers = "\n\n".join(f"You asked: {q.question}\nThe {q.answered_by} answered: {q.answer}"
                              for q in earlier if q.answer is not None)
        parts.append(inputs.fill(_fragment(prompts_dir, "asking"), {"answers": answers}))
    if step.capabilities == "read+edit":     # it cannot delete a file; the factory does, when asked (FR-135)
        parts.append(_fragment(prompts_dir, "deleting"))
    settings = doing.settings
    if step.capabilities == "read+edit" and settings.generate_command:     # what the factory generates (FR-171)
        parts.append(inputs.fill(_fragment(prompts_dir, "generating"), {
            "generate_command": settings.generate_command,
            "generate_inputs": ", ".join(settings.generate_inputs),
            "generate_outputs": ", ".join(settings.generate_outputs)}))
    parts.append(inputs.fill(_fragment(prompts_dir, "reply"), {"shape": reply_shape(step)}))
    return "\n".join(part.rstrip() + "\n" for part in parts)


def _fragment(prompts_dir, name) -> str:
    return (prompts_dir / "fragments" / f"{name}.md").read_text()


def reply_shape(step) -> str:
    """The JSON object a step must end its reply with, written out from its entry's envelope."""
    def shown(kind):
        if kind == "text":
            return '"…"'
        if kind == "list":
            return '["…"]'
        return '"' + " | ".join(engine.verdicts(step) if kind == "verdict" else kind) + '"'
    return "{\n" + ",\n".join(f'  "{key}": {shown(kind)}' for key, kind in step.envelope.items()) + "\n}"


def execute(doing, asked, adapter, personas_dir):
    """The agent program runs the step. Every refusal it reports goes on the record."""
    reply = adapter(persona=(personas_dir / f"{doing.step.persona}.md").read_text(), prompt=asked,
                    cwd=doing.checkout.path, capabilities=doing.step.capabilities, timeout=doing.timeout,
                    on_event=doing.emit, raw_sink=doing.store.files.raw_sink(doing.run.id, doing.record.id),
                    stderr_file=doing.errors, on_child=doing.on_child, model=doing.grade,
                    effort=doing.effort)
    for denial in reply.denials:
        doing.emit("denied", f"{denial.get('action')}: {denial.get('path')}", denial)
    return reply


def context_for(doing, reply, before, dirty_before, paths, refused) -> checks.CheckContext:
    """What the checks look at. Its `changed` is the step's own change, its deletions with it, taken before the
    codebase's generator runs. `refused`: the deletions the agent asked for that the factory would not make
    (FR-135)."""
    return checks.CheckContext(
        run=doing.run, step=doing.step, checkout=doing.checkout, target_config=doing.settings,
        changed=workspace.changed(dirty_before, doing.checkout.dirty()), envelope=reply.envelope if reply else None,
        before=before, factory_paths=paths, stderr_file=doing.errors, on_child=doing.on_child, timeout=doing.timeout,
        store=doing.store, refused=list(refused))


def verify(doing, reply, context, ran=None):
    """Apply the checks to what `context` holds; `ran` is the generator's outcome, if it ran (FR-171). Returns (how
    the step went, every check's result, the files it and the generator changed)."""
    result = engine.reply_failure(reply, doing.checkout.path, doing.timeout) if reply else StepResult(True)
    envelope = context.envelope
    done = []

    def check(name):
        outcome = checks.get(name)(context)
        done.append(outcome)
        doing.emit("check", f"{name}: {'passed' if outcome.passed else 'failed'}", asdict(outcome))
        return outcome

    for outcome in [check(name) for name in checks.ALWAYS]:
        if not outcome.passed:
            UNDO[outcome.name](doing, outcome, context.factory_paths)
            undone = context.generated if outcome.name == "generated_inside" else context.changed
            doing.emit("guard", f"undone: {outcome.note}", {"check": outcome.name, "files": sorted(undone)})
            if result.passed:
                result = StepResult(False, "guard", outcome)
    question = engine.question_in(doing.step, envelope)
    if result.passed and question:      # it asked instead of finishing
        outcome = CheckResult(False, question, name="measure" if engine.asks_to_measure(envelope) else "question")
        done.append(outcome)
        doing.emit("check", f"{outcome.name}: asked", asdict(outcome))
        result = StepResult(False, "question", outcome)
    if ran is not None:                 # the codebase's generator ran, or could not be contained (FR-171)
        done.append(ran)
        doing.emit("check", f"{ran.name}: {'passed' if ran.passed else 'failed'}", asdict(ran))
    if result.passed and ran is not None and not ran.passed:
        if ran.contained is None:       # it never ran: it could not be contained
            result = StepResult(False, "error", ran, message=ran.note)
        else:
            result = engine.failed(ran.name, ran, doing.timeout)
    if result.passed:
        try:
            for name in engine.checks_for(doing.step):
                outcome = check(name)
                if not outcome.passed:
                    result = engine.failed(name, outcome, doing.timeout)
                    break
        except sandbox.Unavailable as refused:      # not run at all, rather than run uncontained
            result = StepResult(False, "error", message=str(refused))
    if result.passed:       # a smell is measured on work that passed, and reported; it never fails the step (FR-107)
        for name in doing.step.smells:
            outcome = replace(checks.get(name)(context), smell=True)
            done.append(outcome)
            doing.emit("smell", f"{name}: {'none' if outcome.passed else 'found'}", asdict(outcome))
    if doing.step.routes and isinstance(envelope, dict):
        result.verdict = envelope.get("verdict")
        result.named = tuple(map(str, envelope.get(engine.DEFECTIVE_TESTS) or ()))
    return result, done, context.changed | context.generated


# How a guard's failure is put right: the step's change undone, or the factory's files put back.

def _undo_change(doing, outcome, paths):
    doing.checkout.undo()


def _restore_factory(doing, outcome, paths):
    """Put the factory's files back, keeping the changed versions in case the operator made them."""
    kept = doing.store.files.displaced_dir(doing.run.id)
    own_files.snapshot(paths, kept)
    own_files.restore(paths, doing.store.files.snapshot_dir(doing.run.id))
    outcome.note += f"; they were put back, and the changed versions are kept in {kept}"


UNDO = {"changes_allowed": _undo_change, "deletions_inside": _undo_change, "generated_inside": _undo_change,
        "factory_untouched": _restore_factory}


def produced(reply, done) -> dict:
    """What a step produced, for its record: the agent's envelope, or what its command printed."""
    if reply is not None:
        if reply.envelope is not None:
            return reply.envelope
        return {"text": reply.text[:2000], **({"error": reply.error} if reply.error else {})}
    ran = next((outcome for outcome in reversed(done) if outcome.contained is not None), None)
    return {"output": ran.output or ran.note, "contained": ran.contained} if ran else {}


# ---- a workflow is checked before a run uses it ----

def validate(workflow, personas_dir=None, prompts_dir=None) -> None:
    """Refuse a workflow that names a step, check, input, persona or prompt that does not exist."""
    personas_dir = pathlib.Path(personas_dir or config.PERSONAS_DIR)
    prompts_dir = pathlib.Path(prompts_dir or config.PROMPTS_DIR)
    names = {step.name for step in workflow}
    problems = []
    for step in [*workflow, workflows.LEAD, workflows.MERGE]:
        leads = [step.on_pass, step.on_approve, step.on_moved, step.revise_from, step.on_fail, *step.routes.values()]
        for target in leads:
            target = getattr(target, "step", target)
            if isinstance(target, str) and target and target not in (engine.WAIT, engine.END_ACCEPTED,
                                                                     engine.END_AS_FOUND) \
                    and target not in names:
                problems.append(f"{step.name} leads to {target}, which is not in the workflow")
        problems += [f"{step.name} uses the check {name}, which is not registered"
                     for name in [*engine.checks_for(step), *step.smells] if name not in checks.REGISTRY]
        if step.kind != "agent":
            continue
        problems += [f"{step.name} uses the input {name}, which is not defined"
                     for name in step.inputs if name not in inputs.INPUTS]
        if not (personas_dir / f"{step.persona}.md").is_file():
            problems.append(f"{step.name}'s persona {step.persona} has no file in {personas_dir}")
        prompt_file = prompts_dir / f"{step.name}.md"
        if not prompt_file.is_file():
            problems.append(f"{step.name} has no prompt file {prompt_file}")
            continue
        text = prompt_file.read_text()
        problems += [f"{step.name}'s prompt uses {{{{{name}}}}}, which its entry does not list"
                     for name in inputs.PLACEHOLDER.findall(text) if name not in step.inputs]
        problems += [f"{step.name}'s prompt does not say what `{key}` in its reply holds"
                     for key in step.envelope if f"`{key}`" not in text]
    if problems:
        raise ValueError("the workflow is not sound: " + "; ".join(problems))


# ---- the run's state, outside any one step ----

def wait_for_operator(store, run, step, envelope) -> None:
    """Store what the operator must decide on, mark the run as waiting, and say so.

    A step that only checks a plan writes no plan of its own: the operator is shown the latest
    plan, with that step's findings beneath it (FR-095).
    """
    planned = envelope
    if not (envelope.get("plan") or envelope.get("summary")):
        earlier = [s.produced for s in store.query("steps", {"run_id": run.id})
                   if isinstance(s.produced, dict) and s.produced.get("plan")]
        planned = earlier[-1] if earlier else envelope
    text = planned.get("plan") or planned.get("summary") or json.dumps(planned)
    if "findings" in envelope:
        found = envelope["findings"] or ["nothing found"]
        text += "\n\n## Findings from the plan check\n\n" + "\n".join(f"- {item}" for item in found)
    records.add_plan(store, run.id, text, planned.get("ideals_addressed") or [], planned.get("conflicts") or [])
    records.await_operator(store, run.id)
    tell(store, run.id, f"Run {run.id}: {step.name} ready — waiting for you", " ".join(run.request.split()[:12]))


def set_aside(store, run, checkout) -> None:
    """Keep what this run built on a side branch, and put its checkout back to what was last approved. A plan
    re-checked and found stale has had nothing built on it, so there is nothing to keep (FR-125)."""
    approvals = store.query("events", {"run_id": run.id, "kind": "approved"})
    back_to = approvals[-1].payload["commit"] if approvals else run.base_commit
    if checkout.head() == back_to and not checkout.dirty():
        return
    aside = checkout.set_aside(back_to)
    records.event(store, run.id, "set_aside", f"the build so far is kept on {aside}",
                  {"branch": aside, "back_to": back_to})


def end_run(store, run_id, outcome, reason):
    """The one way a run ends: outcome and reason set, nothing left running, the operator told."""
    run = store.get("runs", run_id)
    if run.state == "ended":
        return run
    proc.stop_group(run.child_pgid)
    ended = records.end(store, run_id, outcome, reason)
    run_record.record_change_size(store, ended)         # what its cost is divided by (FR-165)
    tell(store, run_id, f"Run {run_id}: {outcome}", reason)
    if pathlib.Path(ended.workspace).is_dir():          # the record travels with the work, whatever the outcome
        try:
            run_record.write(store, ended, Workspace.of(ended), run_record.ended_message(store, ended))
        except Exception as problem:                    # the run has ended either way; say what went wrong
            records.event(store, run_id, "error", f"the run's record could not be written: {problem}")
    return ended


def tell(store, run_id, title, body) -> None:
    sent = notify.send(title, body)
    records.event(store, run_id, "notify", title, {"sent": sent, "body": body})


def drive(store, run_id) -> None:
    """What the detached driver process runs: take over the run, and carry it forward."""
    deadline = time.monotonic() + 10
    while store.get("runs", run_id).driver_pid != os.getpid():     # wait to be handed the run
        if time.monotonic() > deadline:
            raise RuntimeError(f"run {run_id} was never handed to this driver")
        time.sleep(0.02)

    def stop(signum, frame):
        raise Stopped()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    advance(store, run_id)
