"""Control: operations. What the operator can do to a run, and when it is refused.

The Run is the resource. Each function below is one operation on it and reads top to
bottom the same way: find the run, check its state, do the work through the store's repos.
Every operation returns plain data — rows as mappings; turning that into text is the command line's job.
When an operation cannot go ahead it raises `Refused` with a reason the operator can read.
"""
import datetime
import os
import pathlib
import re
import shlex
import shutil
import sys
from collections import Counter
from dataclasses import dataclass, field, replace

from factory import (agent, config, dialogue, driver, feature_markdown, known_good, own_files, proc, records,
                     run_record, sandbox, sign_offs, speckit, workflows, engine, workspace)
from factory.store import not_null, open_store
from factory.workspace import Workspace


class Refused(Exception):
    """The operation was not carried out; the message says why."""


@dataclass
class RunView:
    """A run with what belongs to it, for showing."""
    run: dict
    plans: list
    steps: list
    events: list
    questions: list = field(default_factory=list)      # every question asked in the run, and its answer
    waiting: dict | None = None                        # what a dialogue waiting for the asker waits for (FR-128)
    stages: list = field(default_factory=list)         # the run's stages, left to right (FR-145)


@dataclass
class Stage:
    """One stage of a run, for a reader to draw what is done and what is left (FR-145)."""
    name: str           # a step's name, or one of the operator's waits (engine.WAITS, engine.DIALOGUE_WAITS)
    by: str             # the step's persona, "code", or "operator" for a wait
    group: str          # one of engine.GROUPS
    state: str          # one of engine.STAGE_STATES
    tries: int          # how many times the step has run; 0 for a wait


@dataclass
class Batch:
    """A dialogue's questions waiting for the asker, and the text the asker writes the answers into (FR-121)."""
    run: dict
    questions: list
    text: str


@dataclass
class Health:
    """One thing the factory needs, and whether it is there."""
    name: str
    ok: bool
    detail: str


def _open(read_only=False):
    """The home's store, as it is; read-only, it changes nothing (FR-146). Every operation that may change
    something calls `_catch_up` on it next."""
    try:
        return open_store(config.home(create=not read_only), read_only)
    except RuntimeError as problem:     # a home this version cannot read, or read-only, cannot read as it is
        raise Refused(str(problem)) from None


def _catch_up(store):
    """Bring the runs up to date before an operation: end a run whose driver has died, then start the next queued
    run if nothing holds the line. There is no daemon: the queue moves whenever any command runs."""
    reconcile(store)
    start_next(store)


def _reading(read_only):
    """The home's store, for a command that reads: caught up first, unless read-only (FR-146)."""
    store = _open(read_only)
    if not read_only:
        _catch_up(store)
    return store


def reconcile(store) -> None:
    """Notice a run whose driver has died, and end it. Called at the start of every operation.

    A run is only ever "planning" or "working" while a driver process carries it. If that
    process is gone — killed, crashed, the machine restarted — the run is ended as needs-me,
    "interrupted", and anything the driver left running is stopped.
    """
    run = records.open_run(store)
    if (run and run.state in ("planning", "working") and run.driver_pid
            and not proc.is_alive(run.driver_pid, run.driver_started)):
        driver.end_run(store, run.id, "needs-me", "interrupted")


def _find_run(store, run_id) -> dict:
    """The run with this id, or the most recent run when no id is given."""
    if run_id is None:
        latest = store.query("runs", order="-id", limit=1)
        if not latest:
            raise Refused("there are no runs yet")
        return latest[0]
    try:
        return store.get("runs", run_id)
    except LookupError:
        raise Refused(f"there is no run {run_id}") from None


def _run_awaiting_decision(store, run_id, with_question=False) -> dict:
    """The run, if it is waiting for the operator's decision; refused otherwise."""
    run = _find_run(store, run_id)
    if run.state != "awaiting_approval":
        raise Refused(f"run {run.id} is not waiting for a decision; it is {records.described(run)}")
    asked = records.pending_question(store, run.id)
    if asked and not with_question:     # a run is not approved past a question that is still waiting
        raise Refused(f"run {run.id} is waiting for the answer to a question, not for approval: "
                      f"{asked.question}  Answer it with:  factory answer \"...\"")
    return run


def launch(store, run, state, step) -> None:
    """Hand a run to a detached driver process, which carries it on after this command returns."""
    with store.files.driver_log(run.id) as log:
        pid = proc.spawn_detached([sys.executable, "-m", "factory", "_drive", str(run.id)],
                                  cwd=config.PACKAGE_DIR.parent, log=log, env=os.environ.copy())
    # State, step and process are written together, so the run is never "working" with no driver.
    records.set_state(store, run.id, state, current_step=step, driver_pid=pid,
                         driver_started=proc.started_at(pid))


def _state_at(run, step) -> str:
    """The state a run is in at `step`: planning up to its workflow's last wait for the operator, then working."""
    return "planning" if engine.is_planning(step, driver.workflow_of(run)) else "working"


def _launch_at(store, run, step) -> dict:
    """Hand the run to a driver at this step, in the state the step implies."""
    launch(store, run, _state_at(run, step), step)
    return store.get("runs", run.id)


def run_kinds() -> list[str]:
    """The kinds of run a request can be."""
    return list(workflows.RUN_KINDS)


def get_run(run_id=None) -> dict:
    store = _open()
    _catch_up(store)
    return _find_run(store, run_id)


def init_target(path, spec_kit=False) -> pathlib.Path:
    """Create a new target codebase: a git repository with the default settings committed, on the sprint cycle.

    With `spec_kit`, spec kit is set up in it too, and the planner will write spec kit's
    own specification and plan documents there.
    """
    path = pathlib.Path(path)
    if path.exists() and any(path.iterdir()):
        raise Refused(f"{path} already has content; init-target only creates a new codebase")
    path.mkdir(parents=True, exist_ok=True)

    def git(*command):
        code, _, err = proc.capture(["git", *command], cwd=path)
        if code != 0:
            raise Refused(f"git {command[0]} failed in {path}: {err.strip()}")

    git("init", "-q", "-b", "main")
    if spec_kit:
        try:
            speckit.install(path)
        except speckit.SpecKitError as problem:
            raise Refused(str(problem)) from None
    # A new codebase talks its requests through (the sprint cycle), unless spec kit was set up for it.
    chosen = {"hand_built": config.NEW_CODEBASE_HAND_BUILT} | ({} if spec_kit else {"cycle": config.NEW_CODEBASE_CYCLE})
    (path / ".factory.toml").write_text(config.factory_toml(**chosen))
    (path / ".gitignore").write_text(config.DEFAULT_GITIGNORE)
    (path / "README.md").write_text(f"# {path.name}\n\nBuilt by the factory, one request at a time.\n")
    git("add", "-A")
    git(*workspace.AUTHOR, "commit", "-q", "-m", "factory: new target codebase")
    return path


def resolved_workflow(target, commit, run_kind="change") -> list:
    """The steps a run of `run_kind` on `target` at `commit` would go through, with the project's overrides
    (FR-112), checked as a run checks its workflow. Refused, saying why, if they are not sound."""
    try:
        settings = config.read_target_config(target, commit)
        workflow = workflows.workflow_for(speckit.available_at(target, commit), run_kind, settings.cycle)
        workflow = workflows.overridden(workflow, settings.steps)
        driver.validate(workflow)
    except (config.ConfigError, ValueError) as problem:
        raise Refused(str(problem)) from None
    return workflow


def workflow(target, run_kind="change") -> list:
    """The workflow a run on `target` would use now (`factory workflow`), each agent step showing the effort it starts at."""
    target = config.target_key(target)
    try:
        commit = workspace.head_of(target)
    except workspace.WorkspaceError as problem:
        raise Refused(str(problem)) from None
    return [replace(step, effort=step.effort or engine.EFFORT) if step.kind == "agent" else step
            for step in resolved_workflow(target, commit, run_kind)]

REF = re.compile(r"[a-z0-9][a-z0-9-]{0,47}")     # what a run's ref may be (FR-160): safe in a branch and a file name


def request(text, target, attempts=3, run_kind="change", ref=None) -> dict:
    """Hand the factory a request. A plan is written in the background; then the run waits. `ref` names the run
    (FR-160): its branch, its record and its retro; a card's id, say. Without one, the request's first line names it.
    Refused, recording nothing, while a feature of the codebase is not signed off as it stands (FR-204)."""
    store = _open()
    _catch_up(store)
    if not text.strip():
        raise Refused("the request is empty; say what you want changed")
    if attempts < 1:
        raise Refused("the attempt limit must be at least 1")
    if ref is not None and not REF.fullmatch(ref):
        raise Refused(f"a ref is a short slug: lower-case letters, digits and hyphens, 1 to 48 of them, starting"
                      f" with a letter or digit (as sc-123 or 10a-sign-in); not {ref!r}")
    target = config.target_key(target)
    try:
        base = workspace.head_of(target)
        settings = config.read_target_config(target, base)
    except (workspace.WorkspaceError, config.ConfigError) as problem:
        raise Refused(str(problem)) from None
    if run_kind not in workflows.RUN_KINDS:
        raise Refused(f"a run is one of: {', '.join(workflows.RUN_KINDS)}; not {run_kind!r}")
    if run_kind == workflows.SPIKE:
        _can_spike(settings)
    resolved_workflow(target, base, run_kind)          # a project's overrides are checked before anything is paid for
    _signed_off(target, base, settings.hand_built)

    waits = held_by(store) or records.queued(store)     # one run at a time; the rest wait their turn (FR-033, FR-161)
    run = records.new_run(store, text.strip(), target, base, ideals=config.ideals_for(target, base),
                          attempt_limit=attempts, run_kind=run_kind, ref=ref, queued=bool(waits))
    if waits:
        return run
    return _begin(store, run)


def _begin(store, run) -> dict:
    """Make the run's checkout and hand it to a driver at its first step."""
    try:
        Workspace.create(run.target, run.workspace, run.branch, run.base_commit)
        own_files.snapshot(config.factory_paths(), store.files.snapshot_dir(run.id))
    except Exception as problem:
        driver.end_run(store, run.id, "needs-me", f"the run's checkout could not be created: {problem}")
        raise Refused(f"the run's checkout could not be created: {problem}") from None
    return _launch_at(store, run, driver.workflow_of(run)[0].name)    # the workflow of its own checkout


def held_by(store) -> str:
    """What keeps the next request from starting, said in a few words; "" when one may start (FR-161). A run that has
    not ended holds the line; so does an accepted run not yet merged into its codebase, since the next would plan on
    code without it; and a run that ended needing the operator, until it is resumed or abandoned."""
    return _holding(store)[1]


def _holding(store) -> tuple[dict | None, str]:
    """The run that holds the line, and the few words saying why; (None, "") when nothing holds it (FR-161)."""
    open_run = records.open_run(store)
    if open_run:
        return open_run, f"run {open_run.id} has not ended ({records.described(open_run)})"
    last = records.last_ended(store)
    if last and last.outcome == "needs-me":
        return last, f"run {last.id} ended needing you; resume it, or abandon it"
    if last and last.outcome == "accepted" and not workspace.is_merged(last.target, last.branch):
        return last, f"run {last.id} is accepted but not yet merged into {last.target}"
    return None, ""


def watched(run_id=None) -> dict:
    """The run `factory watch` follows: the run given; else the run that holds the line; else the most recent. A
    queued run is followed only when named, so a watch with no run never waits on one that has not started (FR-173)."""
    store = _open()
    _catch_up(store)
    if run_id is not None:
        return _find_run(store, run_id)
    holder, _ = _holding(store)
    return holder or _find_run(store, None)


def place_in_queue(run_id) -> tuple[int, str]:
    """Where a queued request stands (1 is next), and what holds the line, for `factory request` to say (FR-161)."""
    store = _open(read_only=True)
    line = [run.id for run in records.queued(store)]
    return line.index(run_id) + 1, held_by(store) or "the run before it is starting"


def start_next(store) -> dict | None:
    """Start the first queued request, if nothing holds the line (FR-161). Called at the start of every operation and
    when a driver finishes, so the next starts by itself once the one before is merged or ended. A queued request
    that can no longer start (its codebase's settings changed, say, or a feature there is not signed off as it stands,
    FR-204) ends needing the operator, and holds the line."""
    waiting = records.queued(store)
    if not waiting or held_by(store):
        return None
    run = waiting[0]
    try:
        base = workspace.head_of(run.target)
        settings = config.read_target_config(run.target, base)
        resolved_workflow(run.target, base, run.run_kind)
        _signed_off(run.target, base, settings.hand_built, then="; abandon it and request again")
    except (workspace.WorkspaceError, config.ConfigError, Refused) as problem:
        driver.end_run(store, run.id, "needs-me", f"the queued request could not start: {problem}")
        return None
    return _begin(store, records.start_queued(store, run.id, base))


def _can_spike(settings) -> None:
    """A spike is refused, naming the setting, on a codebase that could not run its probe or keep its findings
    (FR-113)."""
    if not settings.probe_command:
        raise Refused("a spike's probe is run by the codebase's `probe_command`, which its committed .factory.toml"
                      " does not set; add one, with {path} where the probe's file goes")
    if "{path}" not in settings.probe_command:
        raise Refused(f"this codebase's `probe_command` ({settings.probe_command}) has no {{path}}, so the probe's"
                      " file could not be given to it")
    if not config.under("docs/spikes/", settings.docs_paths):
        raise Refused("a spike's findings are written to docs/spikes/, which is not in this codebase's `docs_paths`"
                      f" ({', '.join(settings.docs_paths)})")


def plan(run_id=None) -> dict:
    """The current version of a run's plan. A dialogue's plan that was replied to, or found stale, is not shown as
    the current one, nor is there one while the agents' questions wait (FR-128)."""
    store = _open()
    _catch_up(store)
    run = _find_run(store, run_id)
    current = records.current_plan(store, run.id)
    why = dialogue.not_current(store, run)
    if why:
        raise Refused(why)
    if current is None:
        raise Refused(f"run {run.id} has no plan yet")
    return current


def waiting(run_id=None) -> dict | None:
    """What a dialogue run waits for: answers, agreement or approval; None if it is not waiting on its dialogue."""
    store = _open()
    _catch_up(store)
    return dialogue.waiting(store, _find_run(store, run_id))


def _carry_on(store, run, decision, moved=False) -> dict:
    """After a decision at a wait: launch a driver at whatever step that decision leads to."""
    then = engine.after_wait(decision, engine.get(run.current_step, driver.workflow_of(run)), moved=moved)
    return _launch_at(store, run, then.step)


def approve(run_id=None) -> dict:
    """Approve what is waiting. The run carries on to its next wait, or to its end, unattended. A dialogue's plan is
    approved only once agreed; approved after the codebase moved, it is re-checked against it first (FR-122, FR-125),
    and refused, the run still waiting, while a feature at the new head is not signed off as it stands (FR-204)."""
    store = _open()
    _catch_up(store)
    run = _run_awaiting_decision(store, run_id)
    step = engine.get(run.current_step, driver.workflow_of(run))
    moved = False
    if step.dialogue:
        current = records.current_plan(store, run.id)
        if not current or current.decision != "agreed":
            raise Refused(f"run {run.id}'s plan is not agreed, and agreement is not approval: read it with"
                          " factory plan, agree with factory agree, then approve")
        moved = _restart_if_moved(store, run, {step.name, engine.after_wait("approve", step, moved=True).step})
        run = store.get("runs", run.id)
    records.decide(store, run.id, "approved")
    checkout = Workspace.of(run)
    if not step.speckit:     # spec kit commits its own documents
        run_record.write(store, run, checkout, run_record.approved_message(store, run), driver.workflow_of(run))
    records.event(store, run.id, "approved", f"approved at {run.current_step}", {"commit": checkout.head()})
    return _carry_on(store, run, "approve", moved)


def _built(run) -> set[str]:
    """What the run has built: every file committed, changed or newly added since its base, but its record."""
    return Workspace.of(run).touched_since_base() - {run_record.name(run)}


def _restart_if_moved(store, run, needed) -> bool:
    """Where the codebase has moved since the dialogue read it, start the run's checkout again from its head, so the
    plan is re-checked against it and built on it (FR-125). Refused if anything was built, or the new head's
    settings would give a run of this kind a workflow without every step `needed`, or a feature there is not signed
    off as it stands (FR-204); refused, the checkout and the base stay as they were."""
    head = workspace.head_of(run.target)
    if head == run.base_commit:
        return False
    checkout = Workspace.of(run)
    built = _built(run)
    names = {entry.name for entry in resolved_workflow(run.target, head, run.run_kind)}
    if built or not needed <= names:
        raise Refused(f"the codebase has moved since run {run.id}'s dialogue read it, and the run cannot start again"
                      " from its head" + (f": {', '.join(sorted(built))} were built" if built else
                                          ": its settings there give this kind of run another workflow")
                      + "; abandon it and request again")
    _signed_off(run.target, head, config.read_target_config(run.target, head).hand_built)
    checkout.move_to(head)
    records.restart_from(store, run.id, head)
    return True


def _moved_since_approval(store, run, steps) -> str | None:
    """Where a run whose dialogue's plan was approved has built nothing, and the codebase has moved since its base,
    start it again from the head (FR-125, FR-173). Returns the step that re-checks the plan if it did, else None."""
    dialogue_step = next((entry for entry in steps if entry.on_moved), None)
    if dialogue_step is None:
        return None
    current = records.current_plan(store, run.id)
    if not current or current.decision != "approved" or _built(run):
        return None
    then = engine.after_wait("approve", dialogue_step, moved=True).step
    restarted = _restart_if_moved(store, run, {run.current_step, then})
    return then if restarted else None


def agree(run_id=None, take=()) -> dict:
    """Agree to the plan the agents proposed aligned, or a paused dialogue's draft. Agreement is not approval: the run
    waits for that (FR-122). Notes raised on the plan may be taken into it by their numbers (`take`): the plan is
    agreed as a new version holding them, and the version read is superseded by it, never sent back. No planning
    round runs (2026-12-24)."""
    store = _open()
    _catch_up(store)
    run = _run_awaiting_decision(store, run_id)
    current = records.current_plan(store, run.id)
    pending = current is not None and current.decision == "pending"
    drafted = None if pending or not dialogue.paused(store, run.id) else dialogue.latest_draft(store, run.id)
    if not dialogue.rounds(store, run.id) or not (pending or drafted):
        raise Refused(f"run {run.id} has no plan proposed for agreement"
                      + (f"; plan version {current.version} is {current.decision}" if current else ""))
    notes = dialogue.round_notes(store, run.id, None if drafted else current.version)
    taken = _taken(run, notes, take)
    with store.transaction():
        if drafted:         # the draft of a dialogue paused at its budget (FR-124)
            records.add_plan(store, run.id, dialogue.proposal(store, run, drafted, notes, taken),
                             drafted.get("ideals_addressed") or [], drafted.get("conflicts") or [])
        elif taken:         # the version read gives way to one that holds the notes taken
            said = dialogue.proposed_in(store, run.id, current.version)
            records.decide(store, run.id, "superseded")
            records.add_plan(store, run.id, dialogue.proposal(store, run, said, notes, taken),
                             current.ideals_addressed, current.conflicts)
        agreed = records.decide(store, run.id, "agreed")
        took = {"took": taken} if taken else {}
        records.event(store, run.id, "agreed", f"plan version {agreed.version} agreed",
                      {"version": agreed.version, **took})
    return store.get("runs", run.id)


def _taken(run, notes, take) -> list[int]:
    """The numbers of the notes to take into a plan as it is agreed, each once, in order. Refused, with nothing
    recorded, where the plan has no such note."""
    taken = sorted(set(take))
    if taken and not notes:
        raise Refused(f"run {run.id}'s plan has no notes to take")
    missing = [number for number in taken if not 1 <= number <= len(notes)]
    if missing:
        raise Refused(f"run {run.id}'s plan has notes numbered 1 to {len(notes)}; there is no note {missing[0]}")
    return taken


def revise(run_id=None, comment="") -> dict:
    """Send what is waiting back with a comment. Its stage is done again, in the background."""
    store = _open()
    _catch_up(store)
    run = _run_awaiting_decision(store, run_id)
    if not comment.strip():
        raise Refused("say what to change: a plan is sent back with a comment")
    if records.current_plan(store, run.id) is None:
        raise Refused(f"run {run.id} has no plan to send back; it is waiting for {dialogue.waiting(store, run)['says']}"
                      if dialogue.waiting(store, run) else f"run {run.id} has no plan to send back")
    records.decide(store, run.id, "revised", comment=comment.strip())
    return _carry_on(store, run, "revise")


def abandon(run_id=None) -> dict:
    """Give up on a request whose plan is waiting, or one still queued, or a run that ended needing you so the queue
    can go on (FR-161). Nothing in the target was changed."""
    store = _open()
    _catch_up(store)
    run = _find_run(store, run_id)
    if run.state == "queued":
        ended = driver.end_run(store, run.id, "rejected", "abandoned before it started")
        start_next(store)
        return ended
    if run.state == "ended" and run.outcome == "needs-me":
        records.set_aside(store, run.id)
        start_next(store)
        return store.get("runs", run.id)
    run = _run_awaiting_decision(store, run_id, with_question=True)
    if records.current_plan(store, run.id):
        records.decide(store, run.id, "abandoned")
    steps = driver.workflow_of(run)
    then = engine.after_wait("abandon", engine.get(run.current_step, steps), steps)
    return _end_unbuilt(store, run, then.outcome, then.reason)


def _end_unbuilt(store, run, outcome, reason) -> dict:
    """End a run that built nothing, and return it ended: its checkout removed first, so no run record is
    committed for it, then ended with `outcome` and `reason`. A run already ended needing the operator is set aside
    with that reason instead, as driver.end_run leaves an ended run as it is, and the operator told. The queue then
    goes on."""
    Workspace.of(run).remove()
    if store.get("runs", run.id).state != "ended":
        driver.end_run(store, run.id, outcome, reason)
    else:
        records.set_aside(store, run.id, reason)
        driver.tell(store, run.id, "rejected", reason)
    start_next(store)
    return store.get("runs", run.id)


def stop(run_id=None) -> dict:
    """Stop a run that is being worked. Nothing it started is left running; its record is kept."""
    store = _open()
    _catch_up(store)
    run = _find_run(store, run_id)
    if run.state not in ("planning", "working"):
        raise Refused(f"run {run.id} is not running; it is {records.described(run)}")
    proc.terminate(run.driver_pid, run.driver_started)     # the driver stops its step and ends the run
    proc.stop_group(store.get("runs", run.id).child_pgid)      # in case the driver could not
    return driver.end_run(store, run.id, "needs-me", "stopped by operator")


def resume(run_id=None) -> dict:
    """Carry on a run that stopped as needs-me, from the step it stopped at. Earlier work is kept. An approved run that
    has built nothing starts again from the codebase's head if the head has moved, and its plan is re-checked first
    (FR-125, FR-173); refused, still needs-me on its base, while a feature at that head is not signed off as it
    stands (FR-204). A stopped agent's half-done work is discarded either way."""
    store = _open()
    _catch_up(store)
    run = _find_run(store, run_id)
    _resumable(store, run)
    reopened, at = _reopened(store, run)
    return _launch_at(store, reopened, at)


def _resumable(store, run) -> None:
    """Refuse a run that cannot be carried on, recording nothing (FR-180)."""
    if run.outcome != "needs-me":
        raise Refused(f"run {run.id} cannot be resumed: only a run that ended as needs-me can be, "
                      f"and it is {records.described(run)}")
    if not pathlib.Path(run.workspace).is_dir():
        raise Refused(f"run {run.id}'s checkout no longer exists, so there is nothing to carry on from")
    other = records.open_run(store)
    if other:
        raise Refused(f"run {other.id} has not ended; let it finish, or stop or abandon it, before resuming another")


def _reopened(store, run) -> tuple:
    """Reopen a run that ended as needs-me, at the step it stopped at, or where a moved codebase restarts it
    (FR-125, FR-173, FR-180). Returns the reopened run and that step; it launches nothing."""
    steps = driver.workflow_of(run)
    stopped_at = next(entry for entry in steps if entry.name == run.current_step)
    if stopped_at.kind == "agent":
        Workspace.of(run).undo()        # whatever the stopped agent left half-done
    # A code step writes nothing of its own: what is uncommitted when one stops is the work it was
    # checking (the build's, when the tests failed), and the step that carries on checks it again.
    restarted_at = _moved_since_approval(store, run, steps)
    at = restarted_at or run.current_step
    own_files.snapshot(config.factory_paths(), store.files.snapshot_dir(run.id))   # the factory as it is now
    run = store.get("runs", run.id)     # a restart moved its base, and so its workflow
    reopened = records.reopen(store, run.id, _state_at(run, at), at)
    run_record.write(store, reopened, Workspace.of(reopened), run_record.resumed_message(reopened, at),    # FR-094
                     driver.workflow_of(reopened))
    return reopened, at


def answer(run_id=None, text="", by="operator") -> dict:
    """Answer what a run is waiting on. A dialogue's batch is answered as one (FR-121): `text` is the batch with each
    answer under its question, or plain words where one question waits; the next round then begins. Any other
    question: the step that asked runs again with the answer. `by` is who answered: the operator, or the
    orchestrator driving the factory for him; in a batch, one answer may say otherwise (FR-139)."""
    if by not in engine.ANSWERERS:
        raise Refused(f"{by} cannot answer here: an answer given here is the operator's or the orchestrator's")
    store = _open()
    _catch_up(store)
    run = _find_run(store, run_id)
    waiting = dialogue.batch(store, run.id)
    asked = None if waiting else records.pending_question(store, run.id)
    paused = not waiting and asked is None and dialogue.paused(store, run.id)
    if not (waiting or asked or paused):
        now = dialogue.waiting(store, run)
        raise Refused(f"run {run.id} has no questions waiting for an answer"
                      + (f"; it is waiting for {now['says']}: {now['next']}" if now else ""))
    ended = run.state == "ended"
    if ended:
        _resumable(store, run)      # resume's refusals, before any path records an answer (FR-180)
    if waiting:
        return _answer_batch(store, run, waiting, text, by, ended)
    if paused:
        return _resume_paused(store, run, text, by, ended)
    if not text.strip():
        raise Refused(f"give an answer to: {asked.question}")
    records.answer(store, asked.id, text.strip(), by)
    if ended:
        reopened, at = _reopened(store, run)
        return _launch_at(store, reopened, at)
    return _launch_at(store, run, run.current_step)


def _answer_batch(store, run, waiting, text, by, ended) -> dict:
    answers = _batch_answers(waiting, text, by)
    budget = [q for q in waiting if q.step == dialogue.BUDGET]
    more = [engine.spend_more(answers[q.id].text) for q in budget]
    if None in more:
        raise Refused("the budget question takes yes or no: whether to spend more on the dialogue")
    chosen = _kind_chosen(waiting, answers)
    merged = dialogue.merged_into(store, run.id)
    with store.transaction():
        for q in waiting:
            records.answer(store, q.id, answers[q.id].text, answers[q.id].by)
        for duplicate, kept in merged.items():       # the same answer, by the same answerer, to each that asked it
            if kept in answers and store.get("questions", duplicate).answer is None:      # (FR-132, FR-139)
                records.answer(store, duplicate, answers[kept].text, answers[kept].by)
        records.event(store, run.id, "answered", f"round {waiting[0].round}: {len(waiting)} answered",
                      {"round": waiting[0].round})
        if False in more:      # paused at its budget: the run waits, everything kept, to go on later (FR-124)
            records.event(store, run.id, "paused", f"paused at its budget, after round {waiting[0].round}",
                          {"round": waiting[0].round})
    if chosen and chosen[0] != "change":    # a tidy ends the run, never reopened, to be requested as one (Q856)
        return _end_unbuilt(store, run, "rejected", _send_again(run, *chosen))
    if False in more:
        run_record.write(store, run, Workspace.of(run), run_record.paused_message(store, run), driver.workflow_of(run))
        return store.get("runs", run.id)
    if ended:
        run, _ = _reopened(store, run)    # a needs-me run is reopened before it carries on (FR-180)
    return _carry_on(store, run, "revise")


def _batch_answers(waiting, text, by) -> dict:
    """The answers to a dialogue's waiting batch, by question: the batch with each answer under its question, or
    plain words where one question waits (FR-121)."""
    if any(dialogue.MARK.match(line) for line in text.splitlines()):
        try:
            return dialogue.parse_batch(text, waiting, by)
        except ValueError as problem:
            raise Refused(str(problem)) from None
    if len(waiting) == 1 and text.strip():
        return {waiting[0].id: dialogue.Answer(text.strip(), by)}
    raise Refused(f"{len(waiting)} questions are waiting: answer them with factory answer, which opens them in"
                  " your editor, or with factory answer --file, from the batch factory questions shows")


def _kind_chosen(waiting, answers) -> tuple[str, str] | None:
    """The kind of run chosen in answer to the run-kind question in this batch, and who chose it; None where it is
    not in the batch. Refused, before anything is recorded, where the answer names no kind."""
    asked = next((q for q in waiting if q.step == dialogue.KIND), None)
    if asked is None:
        return None
    kind = engine.kind_chosen(answers[asked.id].text)
    if kind is None:
        raise Refused("the run-kind question takes a, b or c: a tidy of the code, a tidy of the tests, or a change"
                      " after all")
    return kind, answers[asked.id].by


def _send_again(run, kind, by) -> str:
    """Why a run asked to be a tidy ends: what to do first, and who answered (the operator's b to Q856, FR-139)."""
    again = f"factory request --kind {kind} --target {shlex.quote(run.target)} {shlex.quote(run.request)}"
    return f"send it again as a {kind}, as the {by} answered: {again}; nothing was built"


def note(run_id=None, text="", by="the operator") -> dict:
    """Add a ruling or a fact to a run while it plans in a dialogue (FR-133). Every speaker is given it, with who
    added it and when, from its next round on; it is in the dialogue's transcript, and so in the run's record."""
    store = _open()
    _catch_up(store)
    run = _find_run(store, run_id)
    if not text.strip():
        raise Refused("say what the note is: a ruling or a fact for the dialogue's agents")
    if run.state == "ended":
        raise Refused(f"run {run.id} has ended; a note reaches only a run that is planning")
    steps = driver.workflow_of(run)
    if not steps[0].dialogue or not engine.is_planning(run.current_step, steps):
        raise Refused(f"run {run.id} is not planning in a dialogue, so no agent would read a note;"
                      " a run planned without one is sent back with factory revise")
    records.event(store, run.id, "note", f"note from {by}: {text.strip()}", {"text": text.strip(), "by": by})
    return store.get("runs", run.id)


def _resume_paused(store, run, text, by, ended) -> dict:
    """A dialogue paused at its budget goes on when the asker says yes: the next round, with a fresh allowance."""
    if engine.spend_more(text) is not True:
        raise Refused(f"run {run.id}'s dialogue is paused at its budget: answer yes to spend more, agree to its"
                      " draft plan with factory agree, or abandon it")
    number = dialogue.rounds(store, run.id)[-1].payload["round"]
    with store.transaction():
        asked = records.ask(store, run.id, dialogue.BUDGET, "factory", "Spend more, after the pause at the budget?"
                            " yes / no", number)
        records.answer(store, asked.id, "yes", by)
        records.event(store, run.id, "answered", f"round {number}: spend more, after the pause", {"round": number})
    if ended:
        run, _ = _reopened(store, run)    # a needs-me run is reopened before it carries on (FR-180)
    return _carry_on(store, run, "revise")


def questions(run_id=None) -> Batch:
    """The dialogue's questions waiting for the asker, as the text the answers are written into (FR-121)."""
    store = _open()
    _catch_up(store)
    run = _find_run(store, run_id)
    waiting = dialogue.batch(store, run.id)
    if not waiting and dialogue.paused(store, run.id):       # what it has so far, kept (FR-124)
        return Batch(run, [], dialogue.so_far(store, run))
    if not waiting:
        raise Refused(f"run {run.id} has no questions waiting for the asker")
    return Batch(run, waiting, dialogue.render_batch(run, waiting, dialogue.rulings_checked(store, run.id)))


def answer_in_editor(run_id=None, by="operator") -> dict:
    """Open the waiting batch in the asker's editor, each question with a place for its answer; saving sends them
    all at once (FR-121). Answers refused are kept in the draft, which opens again next time."""
    store = _open()
    _catch_up(store)
    if not dialogue.batch(store, _find_run(store, run_id).id):
        return answer(run_id, "", by)               # refused, saying what is waiting instead
    batch = questions(run_id)
    draft = store.files.answers_draft(batch.run.id)
    asked = {f"[Q{q.id}]" for q in batch.questions}
    if not draft.exists() or {line.split(" ")[0] for line in draft.read_text().splitlines()
                              if dialogue.MARK.match(line)} != asked:
        draft.write_text(batch.text)
    if proc.interactive([*shlex.split(os.environ.get("EDITOR") or "nano"), str(draft)]) != 0:
        raise Refused(f"the editor did not finish; your answers are kept in {draft}")
    try:
        run = answer(batch.run.id, draft.read_text(), by)
    except Refused as problem:
        raise Refused(f"{problem}; your answers are kept in {draft}, and open again with factory answer") from None
    draft.unlink()
    return run


def is_dialogue(run) -> bool:
    """Does this run plan in a dialogue (FR-119)?"""
    return driver.workflow_of(run)[0].dialogue


@dataclass
class Brief:
    """A run as a board reads it (FR-147): no step's prompt or what it produced, so it stays small."""
    id: int
    state: str
    outcome: str | None
    request_words: str          # the first BRIEF_WORDS words of the request, with … where there were more
    current_step: str | None
    stages: list


BRIEF_WORDS = 20
RECENT_RUNS = 10    # how many runs status gives when asked for neither a limit nor a codebase


def _runs(store, limit, target):
    """The runs newest first: the newest `limit`; with no limit, every one on `target`, or the newest RECENT_RUNS
    when there is no target either (FR-190). Those on `target` are chosen in the query."""
    if limit is None and target is None:
        limit = RECENT_RUNS
    where = None if target is None else {"target": str(config.target_key(target))}
    return store.query("runs", where, order="-id", limit=limit)


def brief(limit=None, read_only=False, target=None) -> list[Brief]:
    """The runs newest first (the most recent `limit`, or every one on `target`), each with what a board needs
    (`factory status --brief`)."""
    store = _reading(read_only)
    return [Brief(run.id, run.state, run.outcome, _first_words(run.request), run.current_step, stages(store, run))
            for run in _runs(store, limit, target)]


def _first_words(text) -> str:
    words = text.split()
    return " ".join(words[:BRIEF_WORDS]) + (" …" if len(words) > BRIEF_WORDS else "")


def status(limit=None, read_only=False, target=None) -> list[RunView]:
    """The runs newest first (the most recent `limit`, or every one on `target`), each with its steps so far and its
    stages."""
    store = _reading(read_only)
    return [RunView(run, [], store.query("steps", {"run_id": run.id}), [],
                    store.query("questions", {"run_id": run.id}), dialogue.waiting(store, run), stages(store, run))
            for run in _runs(store, limit, target)]


def codebases(read_only=False) -> list[str]:
    """Every codebase the factory holds a run on, once each, in the order of its newest run (`factory codebases`,
    FR-191)."""
    store = _reading(read_only)
    newest_first = store.query("runs", order="-id", columns=["target"])
    targets = [run.target for run in newest_first]
    return list(dict.fromkeys(targets))    # the first appearance of each, so the order of its newest run


def show(run_id=None, step=None, read_only=False) -> RunView:
    """A whole run, with its stages; or, given a step record's id, that one step with everything that happened in it."""
    store = _reading(read_only)
    run = _find_run(store, run_id)
    steps = store.query("steps", {"run_id": run.id})
    questions = store.query("questions", {"run_id": run.id})
    if step is None:
        return RunView(run, store.query("plans", {"run_id": run.id}), steps, [], questions,
                       stages=stages(store, run))
    chosen = [record for record in steps if record.id == step]
    if not chosen:
        raise Refused(f"run {run.id} has no step {step}")
    return RunView(run, [], chosen, store.query("events", {"step_id": step}), questions)


# ---- what every run cost, for other programs to read (FR-189) ----

# The phase each stage group's cost is counted in. None is a step no stage group places (the operator, Q714).
# A stage group added to workflows.STAGE_GROUPS without a line here raises a KeyError in `costs`, loudly, by design.
PHASE_OF_GROUP = {"planning": "design", "building": "tests_and_build", "reviewing": "review_and_docs",
                  None: "review_and_docs"}


@dataclass
class Cost:
    """What one run cost, by phase and in total, with its newest change size and the operator's answers (FR-189)."""
    id: int
    target: str
    kind: str
    state: str
    outcome: str | None
    created_at: str
    ended_at: str | None
    phases: dict                # each of PHASE_OF_GROUP's phases: the sum of its steps' cost estimates
    total: float
    change_size: dict | None    # the payload of the run's newest change_size event (FR-165)
    operator_answers: int


def costs(read_only=False) -> list[Cost]:
    """Every run with at least one priced step, newest first, with what it cost (`factory costs`). Its total sums
    only priced steps, the rule `workbench.story.Story.cost_usd` shares; a change to one needs the other."""
    store = _reading(read_only)
    with store.snapshot():
        priced = store.query("steps", [not_null("cost_estimate")], columns=["run_id", "name", "cost_estimate"])
        sizes = store.query("events", {"kind": "change_size"}, order="id", columns=["run_id", "payload"])
        answered = store.query("questions", {"answered_by": "operator"}, columns=["run_id"])
        runs = store.query("runs", order="-id", columns=["id", "target", "run_kind", "state", "outcome",
                                                          "created_at", "ended_at"])
    phases = _phases_by_run(priced)
    newest_size = {event.run_id: event.payload for event in sizes}       # in id order, so the newest is kept
    answers = Counter(question.run_id for question in answered)
    return [Cost(run.id, run.target, run.run_kind, run.state, run.outcome, run.created_at, run.ended_at,
                 phases[run.id], sum(phases[run.id].values()), newest_size.get(run.id), answers[run.id])
            for run in runs if run.id in phases]


def _phases_by_run(priced) -> dict:
    """Each run's priced steps, summed into the phase of each step's stage group."""
    phases = {}
    for step in priced:
        sums = phases.setdefault(step.run_id, dict.fromkeys(PHASE_OF_GROUP.values(), 0.0))     # each phase once
        sums[PHASE_OF_GROUP[workflows.group_of(step.name, default=None)]] += step.cost_estimate
    return phases


# ---- a run's stages: what is done and what is left, from its own workflow (FR-145) ----

def stages(store, run) -> list[Stage]:
    """The run's stages, left to right, each with its state from the steps the run took. A run whose workflow can no
    longer be read at its starting commit (its codebase gone), or that took a step its workflow does not have (it ran
    before the workflow changed), has none."""
    try:
        workflow = driver.workflow_of(run)
    except (config.ConfigError, workspace.WorkspaceError, ValueError, OSError):
        return []
    if run.current_step is None:            # queued, or ended before it started (FR-161): every stage still ahead
        shown = _pipeline(workflow, set())
        for stage in shown:
            stage.state, stage.tries = ("to-come" if run.state == "queued" else "skipped"), 0
        return shown
    taken = store.query("steps", {"run_id": run.id})
    if {s.name for s in taken} - {entry.name for entry in (*workflow, workflows.LEAD, workflows.MERGE)}:
        return []
    tries = Counter(s.name for s in taken)
    latest = {s.name: s.passed for s in taken}          # how each step's latest attempt went
    shown = _pipeline(workflow, {*tries, run.current_step})
    at = [stage.name for stage in shown].index(_at(store, run))
    ended = run.state == "ended"
    if ended and latest.get(run.current_step):          # it ended after this step, before the next one began
        at += 1
    asked = any(q.round is not None and q.answer for q in store.query("questions", {"run_id": run.id}))
    for i, stage in enumerate(shown):
        if i == at:
            stage.state = "failed" if ended else "current"
        elif i > at:
            stage.state = "skipped" if ended else "to-come"
        elif stage.by == "operator":            # a wait the run got past; a dialogue's answers, if it asked
            stage.state = "done" if stage.name != "answers" or asked else "skipped"
        elif stage.name not in latest:
            stage.state = "skipped"
        elif latest[stage.name] is False and engine.get(stage.name, workflow).advisory:
            stage.state = "failed"              # advice that failed, and was carried past
        else:
            stage.state = "done"                # the run went on past it
        stage.tries = 0 if stage.by == "operator" else tries[stage.name]
    return shown


def _pipeline(workflow, taken) -> list[Stage]:
    """The workflow's main path, with the operator's waits after the step that waits, and each step off the path the
    run took before the step it leads to. States are filled in by `stages`."""
    path = engine.main_path(workflow)
    on_path = {entry.name for entry in path}
    off = [entry for entry in workflow if entry.name in taken and entry.name not in on_path]
    shown = []
    for entry in path:
        shown += [_stage(other) for other in off if other.on_pass == entry.name]
        shown.append(_stage(entry))
        if entry.on_pass == engine.WAIT:
            waits = engine.DIALOGUE_WAITS if entry.dialogue else engine.WAITS
            shown += [Stage(name, "operator", "waiting", "", 0) for name in waits]
    return shown


def _stage(entry) -> Stage:
    return Stage(entry.name, entry.persona or "code", workflows.group_of(entry.name), "", 0)


def _at(store, run) -> str:
    """The stage a run is at: the wait it waits at for the operator, or else the step it is on."""
    if run.state != "awaiting_approval":
        return run.current_step
    now = dialogue.waiting(store, run)
    if now:                                     # a dialogue paused at its budget waits for an answer, yes or no
        return "answers" if now["for"] == "paused" else now["for"]
    if records.pending_question(store, run.id):
        return run.current_step
    return "approval"


def follow(run_id=None, after=0) -> list:
    """The events of a run recorded after the one with this id."""
    store = _open()
    _catch_up(store)
    return records.events_after(store, _find_run(store, run_id).id, after)


def ideals() -> tuple[pathlib.Path, str]:
    """Where the operator's ideals are kept, and what they say."""
    return config.ideals_path(), config.read_ideals()


def edit_ideals() -> pathlib.Path:
    """Open the ideals in the operator's editor."""
    path = config.ideals_path()
    path.touch()
    if proc.interactive([os.environ.get("EDITOR", "nano"), str(path)]) != 0:
        raise Refused(f"the editor did not open; edit {path} by hand")
    return path


def doctor() -> list[Health]:
    """Check that everything the factory needs is present and working."""
    found = []
    try:
        code, out, _ = proc.capture(["git", "--version"], cwd="/")
        found.append(Health("git", code == 0, out.strip()))
    except OSError as problem:
        found.append(Health("git", False, str(problem)))
    with open(os.devnull, "w") as nowhere:
        reply = agent.get_adapter()(
            persona="You answer in one word.", prompt="Reply with the single word: ready",
            cwd=config.home(), capabilities="read", timeout=120, on_event=lambda *event: None,
            raw_sink=lambda line: None, stderr_file=nowhere)
    found.append(Health("agent", reply.ok, "answered on your subscription" if reply.ok else str(reply.error)))
    notifier = shutil.which("notify-send")
    found.append(Health("notification", bool(notifier), notifier or "notify-send is not installed"))
    home = config.home()
    found.append(Health("home", os.access(home, os.W_OK), str(home)))
    contained, reason = sandbox.available()
    found.append(Health("containment", contained, reason))
    return found


def drive(run_id) -> None:
    """What a detached driver process runs. Not something the operator calls. The carrier, and LangGraph with it,
    is imported here, so the operator's commands do not pay for loading it (about half a second)."""
    from factory import carrier
    store = open_store(config.home())
    carrier.drive(store, run_id)
    start_next(store)       # the next queued request, if this run's end lets it start (FR-161)


# ---- the operator signs off a codebase's scenarios before they are built (FR-202 to FR-204) ----
# The sign-off operations touch only the codebase: they open no store, call no _catch_up and start no queued run
# (the orchestrator, Q864, 2026-12-24).

SIGN_OFF_REMEDY = ("show each with factory scenarios and record the operator's answer with factory sign-off (or, for"
                   " a feature agreed before records were kept, factory sign-off --before-records)")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _signed_off(target, commit, hand_built, then="") -> None:
    """Refused while a feature at `commit` has no sign-off matching its text there, naming each (FR-204)."""
    left = sign_offs.unsigned(target, commit, hand_built)
    if left:
        raise Refused("; ".join(left) + "; " + SIGN_OFF_REMEDY + then)


def scenarios(feature, target) -> dict:
    """A feature file, for the operator to read: its text and its fingerprint, the object id of its exact bytes in
    the working tree (FR-202). Data, not a medium. Touches only the codebase."""
    target = config.target_key(target)
    path = target / feature
    if not feature.endswith(".feature") or not path.is_file():
        raise Refused(f"{feature} is not a feature file in {target}")
    return {"feature": feature, "fingerprint": _working_blob(target, feature), "text": path.read_text()}


def as_shown(text) -> str:
    """The Markdown a feature's text is shown to the operator as (FR-202): what `factory scenarios` prints and what a
    sign-off records as shown, from one renderer. The command line reaches it here, as it reaches nothing but
    operations (FR-038)."""
    return feature_markdown.markdown(text)


def sign_off(feature, target, words, fingerprint) -> dict:
    """Record the operator's sign-off of a feature as it was shown (`fingerprint`, from `scenarios`), in their words,
    with the Markdown shown and the time, beside it; both committed together, as tomfactory (FR-203). Touches only
    the codebase."""
    target = config.target_key(target)
    _operators_feature(feature, target)
    if not (target / feature).is_file():
        raise Refused(f"{feature} is not a file in {target}")
    if not words.strip():
        raise Refused("give the operator's words: a sign-off records them")
    if _working_blob(target, feature) != fingerprint:
        raise Refused(f"{feature} changed since it was shown; show it again with factory scenarios")
    shown = as_shown((target / feature).read_text()).splitlines()
    signed = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    entry = {"blob": fingerprint, "signed_off": signed, "words": words, "shown": shown}
    record = sign_offs.record_path(feature)
    path = target / record
    try:
        text = sign_offs.with_entry(path.read_text() if path.exists() else None, entry)
    except ValueError:
        raise Refused(f"{record} cannot be read; mend it by hand, keeping its entries") from None
    commit = workspace.commit_only(target, [feature, record], f"Signed off: {feature}", writing={record: text})
    return {"feature": feature, "record": record, "commit": commit}


def sign_off_earlier(feature, target, on, ruling=None) -> dict:
    """Record, once, a feature the operator signed off on `on` (YYYY-MM-DD) before records were kept, quoting their
    ruling if given; nothing is claimed shown (FR-203). Only the record is committed. Touches only the codebase."""
    target = config.target_key(target)
    _operators_feature(feature, target)
    if not _is_date(on):
        raise Refused(f"the day it was signed off is a date, YYYY-MM-DD; not {on!r}")
    record = sign_offs.record_path(feature)
    if (target / record).exists() or workspace.committed(target, "HEAD", record) is not None:
        raise Refused(f"{feature} already has a sign-off record, {record}: earlier sign-offs are recorded once")
    blob = workspace.blob_id(target, "HEAD", feature)
    if blob is None or not (target / feature).is_file() or blob != _working_blob(target, feature):
        raise Refused(f"{feature} is not committed exactly as in the working tree; commit it first")
    entry = {"blob": blob, "signed_off": on, "before_records": True, "words": ruling, "shown": None}
    commit = workspace.commit_only(target, [record], f"Signed off before records were kept: {feature}",
                                   writing={record: sign_offs.with_entry(None, entry)})
    return {"feature": feature, "record": record, "commit": commit}


def _operators_feature(feature, target) -> None:
    """Refused unless `feature` is one of the operator's features by the codebase's settings at its head."""
    try:
        hand_built = config.read_target_config(target, workspace.head_of(target)).hand_built
    except (workspace.WorkspaceError, config.ConfigError) as problem:
        raise Refused(str(problem)) from None
    if not sign_offs.is_operators(feature, hand_built):
        raise Refused(f"{feature} is not one of the operator's features: a .feature file under the codebase's"
                      f" hand_built ({', '.join(hand_built) or 'none'})")


def _is_date(text) -> bool:
    """Is this a day written YYYY-MM-DD, and a real one?"""
    try:
        return bool(DATE.fullmatch(text)) and bool(datetime.date.fromisoformat(text))
    except ValueError:
        return False


def _working_blob(target, feature) -> str:
    try:
        return workspace.working_blob_id(target, feature)
    except workspace.WorkspaceError as problem:
        raise Refused(str(problem)) from None


# ---- the factory maintains itself (spec 007): the known-good copy and the canary ----

def install_known_good() -> str:
    """The known-good copy, cloned from this factory's checkout (FR-168). Returns the commit it holds."""
    try:
        return known_good.install(config.PACKAGE_DIR.parent)
    except known_good.Refused as reason:
        raise Refused(str(reason)) from None


def known_good_folder() -> pathlib.Path:
    return known_good.where()


def canary(checkout) -> str:
    """One tiny run of the merged factory at `checkout`, judged by the known-good copy (FR-169)."""
    try:
        return known_good.canary(checkout)
    except known_good.Refused as reason:
        raise Refused(str(reason)) from None
