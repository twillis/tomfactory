"""Control: execution. One execution of one step, and the run's state outside any one step.

The driver is general. It names no step and no persona, and decides nothing: it runs
whatever step it is handed, in the way that step's entry says. A verdict's text, where a route offers one, lives in
prompts/fragments/verdicts/<verdict>.md, and is attached to each step with that route. carrier.py carries a run
from step to step, and engine.py says what each result means and what happens next.

One execution of a step has the stages below. The first, set up, runs only for a run's first dialogue step:

  set up    its codebase's setup command, run once before planning, so planners read what is installed (FR-179)
  prompt    for an agent step: the persona, the prompt with its inputs filled in, and how to ask
  execute   the agent program runs it, if it is an agent step
  verify    first, for an agent step that changed one of the codebase's generate inputs, its generator (FR-171);
            then the always-applied checks, undoing a change the step was not allowed to make;
            then whether it asked a question; then the generator's outcome; then the step's own checks

and then the step is committed if its entry says so, and its record completed.
"""
import json
import pathlib
from contextlib import contextmanager
from dataclasses import asdict, dataclass, replace

from factory import (checks, config, dialogue, engine, inputs, notify, own_files, proc, records, run_record,
                     sandbox, speckit, workflows, workspace)
from factory.engine import CheckResult, StepResult
from factory.workspace import Workspace

# What a dialogue's speakers read from the codebase's main line as it is now, not as at the run's start (FR-134).
STANDING = ("requirements", config.IDEALS_FILE, speckit.CONSTITUTION_FILE)


def workflow_of(run) -> list:
    """The steps a run goes through. Decided here only: by its kind, and by its codebase as of its starting commit
    (FR-111), so nothing a step writes can change which workflow it is on."""
    settings = config.read_target_config(run.target, run.base_commit)
    workflow = workflows.workflow_for(speckit.available_at(run.target, run.base_commit), run.run_kind, settings.cycle)
    return workflows.overridden(workflow, settings.steps)         # the project's [steps.<name>] (FR-112)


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
    building: object = None        # in a run built one scenario at a time, where it stands (records.Building, FR-205)
    climbs_since: str = ""         # when this step's grade and effort climb from (records.counting_starts, FR-109)
    outcome: tuple | None = None   # (reply, done, result), set by went() for recorded() to finish with

    def emit(self, kind, summary, payload=None):
        records.event(self.store, self.run.id, kind, summary, payload, step_id=self.record.id)

    def went(self, reply, done, result):
        self.outcome = (reply, done, result)

    def on_child(self, group):
        records.move(self.store, self.run.id, child_pgid=group)


def run_step(store, run, step, checkout, settings, adapter, personas_dir, prompts_dir, *, building, climbs_since):
    """Run one step once. Returns (how it went, the agent's envelope if there was one). `building` is the scenario
    it works on, None in a run that builds once (FR-205); `climbs_since`, when its grade and effort climb from."""
    paths = config.factory_paths()
    doing = Doing(store, run, step, checkout, settings, step.timeout or settings.step_timeout_seconds,
                  building=building, climbs_since=climbs_since)
    set_up_before_planning(doing)
    mirror_documents(doing)
    # Counted after setup: what it installs is its work, as before each test check, not the step's change.
    before, (head, dirty_before) = own_files.fingerprint(paths), counted_from(store, run, step, checkout)
    choose_model(doing)
    asked = prompt(doing, prompts_dir) if step.kind == "agent" else ""

    with recorded(doing, asked, head, dirty_before):
        reply = execute(doing, asked, adapter, personas_dir) if step.kind == "agent" else None
        refused = delete_asked(doing, reply, paths)
        context = context_for(doing, reply, before, dirty_before, paths, refused)
        went = engine.reply_failure(reply, doing.checkout.path, doing.timeout) if reply else StepResult(True)
        result, done, changed = verify(doing, context, went)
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
                                         "head": head, STARTED_FROM: dirty_before, "model": doing.grade,
                                         "effort": doing.effort})
    with store.files.stderr_file(run.id, doing.record.id) as errors:
        doing.errors = errors
        yield doing
    reply, done, result = doing.outcome
    records.finish_step(store, doing.record.id, produced(reply, done), [asdict(outcome) for outcome in done],
                        result.passed, result.failure, reply.tokens if reply else None,
                        reply.cost_estimate if reply else None)
    envelope = reply.envelope if reply is not None and isinstance(reply.envelope, dict) else {}
    account = envelope.get("summary")
    ended = {"passed": result.passed, "failure": result.failure}
    if result.passed and isinstance(account, str) and account.strip():
        ended[ACCOUNT] = account     # what the step said it did, shown with it while the run goes on (2026-12-24)
    doing.emit("step_end", f"{step.name}: {'passed' if result.passed else result.failure}", ended)


def set_up_before_planning(doing) -> None:
    """Before a run's first dialogue step, run its codebase's setup command once, contained with the network, so the
    planners can read what is already installed (FR-179). Its outcome is recorded, never raised: a failure, or
    containment being unavailable, leaves the dialogue to go on with nothing installed. Never run uncontained."""
    store, run, settings = doing.store, doing.run, doing.settings
    if not doing.step.dialogue or not settings.setup_command or records.happened(store, run.id, "set_up"):
        return
    try:
        _, _, note = checks.set_up(doing.checkout, settings, doing.timeout, doing.on_child)
    except (sandbox.Unavailable, OSError) as refused:      # OSError: a program not on PATH, inside a run
        note = f"the setup command was not run: {refused}"
    passed = note == ""
    summary = "set up before planning" if passed else f"setup before planning failed: {note.splitlines()[0]}"
    records.event(store, run.id, "set_up", summary, {"passed": passed, "note": note})
    if passed:      # what setup wrote (a lock file) is committed as its own work, never as the next step's
        doing.checkout.commit("Set up before planning: what the setup command wrote (FR-179)")


def mirror_documents(doing) -> None:
    """Copy into the checkout what the step reads from outside it."""
    step, settings, checkout = doing.step, doing.settings, doing.checkout
    if step.dialogue:       # the standing documents as on main now: rulings made mid-dialogue reach it (FR-134)
        doing.standing = checkout.mirror_main(STANDING)
    if step.kind == "agent" and settings.readable_docs:     # the docs of what it is built on, never its source
        doing.built_on = checkout.mirror_built_on(settings.readable_docs)


def choose_model(doing) -> None:
    """The grade (FR-109) and effort (FR-158) an agent step's attempt runs on, climbing with its attempts since its
    count last started afresh (FR-109, FR-205)."""
    store, run, step, settings = doing.store, doing.run, doing.step, doing.settings
    agent = step.kind == "agent"
    climbed = records.attempts_climbed(store, run.id, step.name, after=doing.climbs_since) if agent else 0
    doing.grade = engine.grade_for(step, climbed, settings.climbs_to) if agent else None
    doing.effort = engine.effort_for(step, climbed, settings.effort_climbs_to) if agent else None


def keep_or_discard(doing, reply, result, changed) -> None:
    """A failed advisory step's change is discarded; a passed step is committed if its entry says so."""
    store, run, step, checkout = doing.store, doing.run, doing.step, doing.checkout
    if step.advisory and result.failure not in (None, "guard"):
        checkout.discard(changed)       # a failed advisory step leaves nothing behind for the next to commit
    if result.passed and step.commit_after:
        envelope = reply.envelope if reply else None
        commit = checkout.commit(run_record.step_message(store, run, step, envelope, doing.building))
        if commit:
            doing.emit("commit", f"{step.name}: {commit[:10]}", {"commit": commit})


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


def generate(doing, went, context) -> CheckResult | None:
    """Called by verify, first, so that the guards judge what it wrote: run the codebase's generator after an agent
    step whose own change touched one of its generate inputs, unless the step failed or asked a question (FR-171).
    What it changes goes in `context.generated`, for FR-170's guard to judge. If it fails, what it wrote is put back,
    the step's own edits as the agent left them. Returns its outcome, for verify to judge; None if it was not called
    for. Raises sandbox.Unavailable, running nothing, if it cannot be contained."""
    if not _generator_called_for(doing, went, context):
        return None
    checkout = doing.checkout
    after_agent = checkout.dirty()
    kept = checkout.contents(after_agent)       # every file the agent left, so it can be put back as it left it
    ran = checks.run_generator(context)
    after_generator = checkout.dirty()
    context.generated = workspace.changed(after_agent, after_generator)
    left = {name: after_generator.get(name) for name in context.generated}
    if not ran.passed:
        checkout.put_back(context.generated, kept)
        left = {}
    files = sorted(context.generated)
    doing.emit(GENERATED, f"{ran.note}; it wrote: {', '.join(files) or 'nothing'}",
               {"exit_code": ran.exit_code, "files": files, GENERATOR_LEFT: left})
    return ran


def _generator_called_for(doing, went, context) -> bool:
    """An agent step that went well, did not ask a question, and changed one of the generator's inputs."""
    settings, step = doing.settings, doing.step
    if step.kind != "agent" or not settings.generate_command or not went.passed:
        return False
    if engine.question_in(step, context.envelope) is not None:
        return False
    return any(config.under(name, settings.generate_inputs) for name in context.changed)


def merge_questions(store, run, checkout, settings, adapter, personas_dir, prompts_dir) -> None:
    """Before the asker sees a round's questions, those from different agents that ask the same thing are merged,
    by the facilitator, so each is answered once (FR-132, FR-151). If it fails, or its merge does not hold, the batches go
    to the asker as they were asked."""
    waiting = dialogue.to_merge(store, run.id)
    if waiting:
        result, said = run_step(store, run, workflows.MERGE, checkout, settings, adapter, personas_dir, prompts_dir,
                                building=None, climbs_since="")
        dialogue.merge(store, run.id, said if result.passed else None, waiting)


STARTED_FROM = "dirty_before"   # step_start's key: the files as they stood when the step's row began (FR-108)
ACCOUNT = "account"             # step_end's key: what a passed step said it did, its reply's summary (2026-12-24)
GENERATED = "generated"         # the event the codebase's generator's run is recorded as (FR-171)
GENERATOR_LEFT = "left"         # GENERATED's key: each file as the generator left it, None where clean (FR-171)


def counted_from(store, run, step, checkout):
    """The checkout's head, and its files as they stood when the run came to this step (FR-108).

    A step's change is everything it changed over all its attempts in a row: work an attempt left before it asked
    a question, or before a check sent it back, is still the step's own when the next attempt keeps it as it is.
    A file the codebase's generator left on the earlier attempt is the step's only where it differs from how the
    generator left it (FR-171). Read afresh when the run comes to the step from another one, or when the head has
    moved since (a resume, or the operator's commit). The lead answering between two attempts does not break the row.
    """
    head = checkout.head()
    earlier = [s for s in store.query("steps", {"run_id": run.id}) if s.name != workflows.LEAD.name]
    if earlier and earlier[-1].name == step.name and not earlier[-1].passed:
        started = store.query("events", {"run_id": run.id, "step_id": earlier[-1].id, "kind": "step_start"})
        payload = started[0].payload if started else {}
        if payload.get("head") == head and STARTED_FROM in payload:
            return head, {**payload[STARTED_FROM], **_generator_left(store, run, earlier[-1])}
    return head, checkout.dirty()


def _generator_left(store, run, attempt) -> dict:
    """Each file as the codebase's generator left it on this attempt; {} if it did not run, or failed."""
    generated = store.query("events", {"run_id": run.id, "step_id": attempt.id, "kind": GENERATED})
    if not generated:
        return {}
    return generated[0].payload.get(GENERATOR_LEFT) or {}


def prompt(doing, prompts_dir) -> str:
    """An agent step's prompt: its own file, then the shared parts that apply to it.

    The shared parts are keeping the documentation true (for a step that may change the docs but the backlog), the
    operator's acceptance scenarios and the docs the change made untrue (for a final review), the text of each of its
    routes' verdicts that has one, the rules in order of precedence (for a step given the constitution and the
    ideals), spec kit's instructions (for a step that follows a spec kit command, where the codebase uses spec kit),
    how to ask a question, and the shape of the reply.
    """
    step, run = doing.step, doing.run
    sources = inputs.Sources(doing.store, run, doing.checkout, doing.settings, prompts_dir, doing.standing,
                             doing.built_on, scenario=doing.building)
    given = {name: inputs.INPUTS[name](sources) for name in step.inputs}
    parts = [inputs.fill((prompts_dir / f"{step.name}.md").read_text(), given)]
    parts += [inputs.fill(_fragment(prompts_dir, name), given) for name in _declared_fragments(step, prompts_dir)]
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
    if step.capabilities == "read+edit":
        parts.append(_fragment(prompts_dir, "deleting"))    # it cannot delete a file; the factory does (FR-135)
        settings = doing.settings
        if settings.generate_command:                       # what the factory generates (FR-171)
            parts.append(inputs.fill(_fragment(prompts_dir, "generating"), {
                "generate_command": settings.generate_command,
                "generate_inputs": ", ".join(settings.generate_inputs),
                "generate_outputs": ", ".join(settings.generate_outputs)}))
    parts.append(inputs.fill(_fragment(prompts_dir, "reply"), {"shape": reply_shape(step)}))
    return "\n".join(part.rstrip() + "\n" for part in parts)


def _declared_fragments(step, prompts_dir) -> list[str]:
    """The fragments a step's entry calls for by what it declares, never by its name or its persona's."""
    names = []
    if step.may_change == "docs_but_backlog":       # the documenter's steps: the docs left true (FR-198)
        names.append("true_docs")
    if _is_final_review(step):                      # the operator's scenarios (FR-175), and untrue docs (FR-200)
        names += ["scenarios", "untrue_docs"]
    names += [f"verdicts/{verdict}" for verdict in step.routes
              if (prompts_dir / "fragments" / "verdicts" / f"{verdict}.md").is_file()]
    return names


def _is_final_review(step) -> bool:
    """The final reviews are the steps given the hand-built list: where the operator's scenarios are (FR-175)."""
    return "hand_built" in step.inputs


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
    (FR-135). In a run built one scenario at a time, the scenarios built before this one and those still to come
    (FR-205)."""
    building = doing.building
    return checks.CheckContext(
        run=doing.run, step=doing.step, checkout=doing.checkout, target_config=doing.settings,
        changed=workspace.changed(dirty_before, doing.checkout.dirty()), envelope=reply.envelope if reply else None,
        before=before, factory_paths=paths, stderr_file=doing.errors, on_child=doing.on_child, timeout=doing.timeout,
        store=doing.store, refused=list(refused), built=building.built if building else (),
        later=building.later if building else ())


def verify(doing, context, went):
    """Apply the checks to what `context` holds, `went` being how the agent program's reply went, one stage after
    another. Returns (how the step went, every check's result, the files it and the generator changed)."""
    done = []
    ran = _generator(doing, went, context)          # first: the guards judge what it wrote
    guarded = _guards(doing, context, done)         # always: a change that may not stay is undone
    agent_failed = None if went.passed else went
    result = agent_failed or guarded or _question(doing, context, done)
    generated = _generated(doing, ran, done)        # recorded whenever it ran
    result = result or generated or _own_checks(doing, context, done) or StepResult(True)
    if result.passed:
        _smells(doing, context, done)
    envelope = context.envelope
    if doing.step.routes and isinstance(envelope, dict):
        result.verdict = envelope.get("verdict")
        result.named = tuple(map(str, envelope.get(engine.DEFECTIVE_TESTS) or ()))
    return result, done, context.changed | context.generated


def _check(doing, context, done, name) -> CheckResult:
    """Run one check, and record its outcome."""
    outcome = checks.get(name)(context)
    done.append(outcome)
    doing.emit("check", f"{name}: {'passed' if outcome.passed else 'failed'}", asdict(outcome))
    return outcome


def _not_run(what, refused) -> str:
    """The one sentence for something that was not run at all, rather than run uncontained."""
    return f"{what} could not be contained, so it was not run: {refused}"


def _uncontained(what, refused) -> StepResult:
    """A check or the generator that was not run at all, rather than run uncontained."""
    return StepResult(False, "uncontained", message=_not_run(what, refused))


def _generator(doing, went, context) -> CheckResult | StepResult | None:
    """The codebase's generator's outcome (FR-171); None if it was not called for."""
    try:
        return generate(doing, went, context)
    except sandbox.Unavailable as refused:
        return _uncontained("the codebase's generator", refused)


def _guards(doing, context, done) -> StepResult | None:
    """The always-applied checks, each failure's change undone; the first failure, if any."""
    first = None
    for outcome in [_check(doing, context, done, name) for name in checks.ALWAYS]:
        if outcome.passed:
            continue
        UNDO[outcome.name](doing, outcome, context.factory_paths)
        undone = checks.generated_outside(context) if outcome.name == "generated_inside" else sorted(context.changed)
        doing.emit("guard", f"undone: {outcome.note}", {"check": outcome.name, "files": undone})
        first = first or StepResult(False, "guard", outcome)
    return first


def _question(doing, context, done) -> StepResult | None:
    """The question the step asked instead of finishing, if it did."""
    envelope = context.envelope
    question = engine.question_in(doing.step, envelope)
    if not question:
        return None
    outcome = CheckResult(False, question, name="measure" if engine.asks_to_measure(envelope) else "question")
    done.append(outcome)
    doing.emit("check", f"{outcome.name}: asked", asdict(outcome))
    return StepResult(False, "question", outcome)


def _generated(doing, ran, done) -> StepResult | None:
    """The generator's outcome recorded, if it ran, and the step's failure if it failed or could not be contained."""
    if not isinstance(ran, CheckResult):
        return ran
    done.append(ran)
    doing.emit("check", f"{ran.name}: {'passed' if ran.passed else 'failed'}", asdict(ran))
    return None if ran.passed else engine.failed(ran.name, ran)


def _own_checks(doing, context, done) -> StepResult | None:
    """The step's own checks, in order, up to the first that fails."""
    for name in engine.checks_for(doing.step):
        try:
            outcome = _check(doing, context, done, name)
        except sandbox.Unavailable as refused:
            return _uncontained(f"the {name} check", refused)
        if not outcome.passed:
            return engine.failed(name, outcome)
    return None


def _smells(doing, context, done) -> None:
    """A smell is measured on work that passed, and reported; it never fails the step (FR-107); one that cannot be
    contained is reported as not run, and the rest still run."""
    for name in doing.step.smells:
        try:
            outcome = replace(checks.get(name)(context), smell=True)
        except sandbox.Unavailable as refused:
            outcome = CheckResult(False, _not_run(f"the {name} smell", refused), name=name, smell=True)
        done.append(outcome)
        doing.emit("smell", f"{name}: {'none' if outcome.passed else 'found'}", asdict(outcome))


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

def record_plan(store, run, envelope) -> None:
    """Store the plan the operator must decide on (FR-095).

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


def set_aside(store, run, checkout) -> None:
    """Keep what this run built since it last started, on a side branch, and put its checkout back there: the
    commit it was approved at, or the head it was restarted on, whichever came later (FR-125, FR-173). A run that
    has built nothing since, its own record aside, has nothing to keep."""
    marks = [e for e in store.query("events", {"run_id": run.id}) if e.kind in ("approved", "restarted_from")]
    latest = marks[-1]                  # a run sent back to planning has always been approved
    back_to = latest.payload["commit"] if latest.kind == "approved" else latest.payload["to"]
    if checkout.touched_since(back_to) <= {run_record.name(run)}:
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
    tell(store, run_id, outcome, reason)
    if pathlib.Path(ended.workspace).is_dir():          # the record travels with the work, whatever the outcome
        try:
            run_record.write(store, ended, Workspace.of(ended), run_record.ended_message(store, ended),
                             workflow_of(ended))
        except Exception as problem:                    # the run has ended either way; say what went wrong
            records.event(store, run_id, "error", f"the run's record could not be written: {problem}")
    return ended


def tell(store, run_id, about, body) -> None:
    """Tell the operator what a run is about now: the title names the run, and the event keeps what was sent."""
    title = f"Run {run_id}: {about}"
    sent = notify.send(title, body)
    records.event(store, run_id, "notify", title, {"sent": sent, "body": body})
