"""Control: carrying. Compiles a run's workflow into a LangGraph graph and carries the run through it, from where the
records say it is, until it waits or ends. Decides nothing: engine.py chooses every edge, and where the run stands is
always on the record.

The graph's state is one value, `at`: the node to run next. There is a node for each step of the workflow, one for
the lead, who answers a step's question if it can, and one for every wait, which does nothing but wait. LangGraph's
checkpoint is a cache: where it is missing, or disagrees with the records, it is rebuilt from them (FR-178).
"""
import functools
import os
import pathlib
import signal
import time
from contextlib import closing
from dataclasses import dataclass
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from factory import agent, config, dialogue, driver, engine, records, workflows
from factory.engine import Ask, End, Replan, Wait
from factory.workspace import Workspace

WAIT = "operator"           # the one wait node: the records, not the node, say what is waited for

# LangGraph's default of 25 nodes would end a long sprint; the engine's attempt limits are what bound a run.
RECURSION_LIMIT = 10_000


class Stopped(BaseException):
    """Raised inside the driver when it is told to stop."""


class Carrying(TypedDict):
    at: str         # the node to run next


@dataclass
class Carried:
    """What every node of one run's graph works with."""
    store: object
    run_id: int
    steps: list
    checkout: Workspace
    settings: object
    adapter: object
    personas_dir: pathlib.Path
    prompts_dir: pathlib.Path

    def run_step(self, run, step, *, building, climbs_since):
        return driver.run_step(self.store, run, step, self.checkout, self.settings, self.adapter,
                               self.personas_dir, self.prompts_dir, building=building, climbs_since=climbs_since)


# ---- what a driver runs ----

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


def advance(store, run_id, adapter=None, personas_dir=None, prompts_dir=None) -> None:
    """Carry a run forward from where the records say it is until it waits or ends."""
    adapter = adapter or agent.get_adapter()
    personas_dir = pathlib.Path(personas_dir or config.PERSONAS_DIR)
    prompts_dir = pathlib.Path(prompts_dir or config.PROMPTS_DIR)
    try:
        steps = driver.workflow_of(store.get("runs", run_id))
        driver.validate(steps, personas_dir, prompts_dir)      # a wrong name is found now, before any paid step
        carry(store, run_id, adapter, personas_dir, prompts_dir)
    except Stopped:
        driver.end_run(store, run_id, "needs-me", "stopped by operator")
    except Exception as problem:            # a bug in the factory itself: record it, then let it show
        records.event(store, run_id, "error", f"{type(problem).__name__}: {problem}")
        driver.end_run(store, run_id, "needs-me", f"the factory itself failed: {type(problem).__name__}: {problem}")
        raise


def carry(store, run_id, adapter, personas_dir, prompts_dir) -> None:
    """Carry the run through its workflow's graph, entering where the records say, until it waits or ends."""
    run = store.get("runs", run_id)
    steps = driver.workflow_of(run)
    at = _next_node(store, run, steps)
    if at is None:
        return
    settings = config.read_target_config(run.target, run.base_commit)
    carried = Carried(store, run_id, steps, Workspace.of(run), settings, adapter, personas_dir, prompts_dir)
    thread = {"configurable": {"thread_id": _thread(run.id, run.base_commit)}, "recursion_limit": RECURSION_LIMIT}
    with closing(store.files.checkpoints()) as connection:
        checkpointer = SqliteSaver(connection)
        for moved in store.query("events", {"run_id": run.id, "kind": "restarted_from"}):
            checkpointer.delete_thread(_thread(run.id, moved.payload["from"]))     # a thread at a base left behind
        graph = _compiled(carried, checkpointer)
        graph.invoke(_entering(graph, thread, at), thread)
        if store.get("runs", run_id).state == "ended":     # its graph reached END: its thread is needed no more
            checkpointer.delete_thread(thread["configurable"]["thread_id"])


def _thread(run_id, base_commit) -> str:
    """A run's checkpoint thread. Keyed by base commit, as the workflow is (FR-111): a run restarted on a moved
    codebase gets a fresh thread."""
    return f"{run_id}@{base_commit}"


def _next_node(store, run, steps) -> str | None:
    """Where a driver enters, from the records alone: the step the run is at, or the lead when that step's own
    question is open and is neither a measurement (FR-100) nor a dialogue's, which waits for its batch. None for a
    run that has ended."""
    if run.state == "ended":
        return None
    if run.state not in ("planning", "working") or run.current_step not in {step.name for step in steps}:
        raise RuntimeError(f"run {run.id} cannot be carried: it is {run.state} at {run.current_step}")
    asked = records.pending_question(store, run.id)
    if asked and asked.step == run.current_step and not asked.measure and asked.round is None:
        return workflows.LEAD.name
    return run.current_step


def _entering(graph, thread, at):
    """What the graph is invoked with to run `at` next: a waiting checkpoint is resumed with it, one about to run it
    carries on, and any other (missing, behind the records, or unreadable) is rebuilt as if the run had just left a
    wait."""
    try:
        now = graph.get_state(thread)
    except Exception:       # written by another LangGraph, or damaged: the cache is dropped, the records stand
        graph.checkpointer.delete_thread(thread["configurable"]["thread_id"])
        graph.update_state(thread, {"at": at}, as_node=WAIT)
        return None
    interrupted = any(task.interrupts for task in now.tasks)
    if now.next == (WAIT,) and interrupted:
        return Command(resume=at)
    if now.next == (at,) and not interrupted:
        return None
    graph.update_state(thread, {"at": at}, as_node=WAIT)
    return None


# ---- the graph ----

def _compiled(carried, checkpointer):
    """The run's workflow as a graph. Every edge goes where the node before it said, and the node asked the engine."""
    names = [step.name for step in carried.steps]
    if WAIT in names:
        raise ValueError(f"a step may not be named {WAIT!r}: it is the name of the wait")
    graph = StateGraph(Carrying)
    for step in carried.steps:
        graph.add_node(step.name, functools.partial(_step, carried, step))
    graph.add_node(workflows.LEAD.name, functools.partial(_lead, carried))
    graph.add_node(WAIT, _wait)
    nodes = [*names, workflows.LEAD.name, WAIT]
    for source in [START, *nodes]:
        graph.add_conditional_edges(source, _where, [*nodes, END])
    return graph.compile(checkpointer=checkpointer)


def _where(state: Carrying) -> str:
    return state["at"]


def _wait(state: Carrying) -> dict:
    """The run waits for the operator. The resume value is the node the records say to run next."""
    return {"at": interrupt("waiting for the operator")}


def _step(carried, step, state: Carrying) -> dict:
    """One execution of one step, and every record of where the run goes next, written before it returns."""
    store, run_id = carried.store, carried.run_id
    run = store.get("runs", run_id)
    if run.state == "ended":        # ended from outside while we were working
        return {"at": END}
    spent, done = records.so_far(store, run_id)
    boxed = engine.over_budget(carried.steps, step, spent, carried.settings.spike_budget_dollars, done)
    if boxed:                       # a spike at its budget (FR-117)
        driver.end_run(store, run_id, boxed.outcome, boxed.reason)
        return {"at": END}
    # The scenario is read once, here, and handed to the step (FR-205). Where its count starts is read twice: here,
    # before the step, for its grade and effort to climb from; and again after it, in _engine_inputs, for its
    # attempts, since this reply may itself send new work. Merging the two would lose that send.
    building = records.building(store, run_id, carried.steps)
    climbs_since = records.counting_starts(store, run_id, carried.steps).get(step.name, "")
    result, envelope = carried.run_step(run, step, building=building, climbs_since=climbs_since)
    if result.failure == "question":    # on record the moment it is asked, whatever happens next
        records.ask(store, run_id, step.name, step.persona, result.failed_check.note,
                    measure=result.failed_check.name == "measure")
    # the scenarios still to build once this step is recorded: read before the step, since the engine reads it only
    # after a passing test of scenario `now`, when exactly `later` remain
    scenarios_left = len(building.later) if building else 0
    then = engine.next_step(step, result, **_engine_inputs(carried, run, step), scenarios_left=scenarios_left)
    return {"at": _following(carried, run, step, result, envelope, then)}


def _engine_inputs(carried, run, step) -> dict:
    """What engine.next_step reads from the records, besides the step and its result."""
    store, run_id = carried.store, carried.run_id
    starts = records.counting_starts(store, run_id, carried.steps)
    return {
        "attempts": {entry.name: records.attempts_counted(store, run_id, entry.name, after=starts.get(entry.name, ""))
                     for entry in carried.steps},
        "asked": {entry.name: records.questions_counted(store, run_id, entry.name) for entry in carried.steps},
        "limit": run.attempt_limit,
        "found": records.found(store, run_id),
        "reports": records.defect_reports(store, run_id)[:-1],     # the last is this reply's own, if it is one
        # `sent` is read only when this reply's verdict route is followed; the driver has then recorded this reply,
        # with its failure, before next_step runs (driver.recorded), so it is the last entry `routed` gives
        "sent": [verdict for verdict, _ in records.routed(store, run_id, step.name)][:-1],
        "left": records.left_for_merge(store, run_id),
    }


def _following(carried, run, step, result, envelope, then) -> str:
    """Write down what the engine decided after `step`, and return the node that follows."""
    store, run_id = carried.store, carried.run_id
    if isinstance(then, End):
        driver.end_run(store, run_id, then.outcome, then.reason)
        return END
    if isinstance(then, Wait) and step.dialogue:      # a round has ended (FR-120)
        then = dialogue.close_round(store, run, carried.steps, carried.settings)
        if isinstance(then, Wait):
            return _waiting_for_answers(carried, run)
    if isinstance(then, Wait):
        driver.record_plan(store, run, envelope or {})
        return _put_to_operator(store, run_id, f"{step.name} ready — waiting for you",
                                " ".join(run.request.split()[:12]))
    if isinstance(then, Replan):        # the requirement changed: back to planning, build set aside
        driver.set_aside(store, run, carried.checkout)
        records.set_plan_aside(store, run_id, result.failed_check.note if result.failed_check else "")
        records.set_state(store, run_id, "planning", current_step=then.step)
        return then.step
    if isinstance(then, Ask) and then.measure:      # the lead reads documents; it cannot measure (FR-100)
        return _put_to_operator(store, run_id, "a measurement is asked for", then.question)
    if isinstance(then, Ask):
        # No move: the question just put on record at this step is the record of this move, and _next_node reads it.
        return workflows.LEAD.name
    if isinstance(then, engine.Run) and then.left:      # the engine's decision, recorded: never re-derived here
        records.leave(store, run_id, then.left)
    records.move(store, run_id, current_step=then.step)
    return then.step


def _waiting_for_answers(carried, run) -> str:
    """A dialogue's round has ended with questions: merged, then put to the operator as one batch."""
    store, run_id = carried.store, carried.run_id
    driver.merge_questions(store, run, carried.checkout, carried.settings, carried.adapter,
                           carried.personas_dir, carried.prompts_dir)
    waiting = records.await_operator(store, run_id)
    says = dialogue.waiting(store, waiting)["says"]      # what a dialogue waits for is known only once the run waits
    driver.tell(store, run_id, says, " ".join(run.request.split()[:12]))
    return WAIT


def _put_to_operator(store, run_id, about, body) -> str:
    """The run waits for the operator, then the operator is told what it waits for. Returns the wait node."""
    records.await_operator(store, run_id)
    driver.tell(store, run_id, about, body)
    return WAIT


def _lead(carried, state: Carrying) -> dict:
    """The lead answers the open question if it can, and the step that asked runs again; otherwise the operator is
    asked."""
    store, run_id = carried.store, carried.run_id
    asked = records.pending_question(store, run_id)
    run = store.get("runs", run_id)
    answered, said = carried.run_step(run, workflows.LEAD, building=None, climbs_since="")
    if engine.lead_answered(answered, said):
        records.answer(store, asked.id, said["answer"], "lead")
        return {"at": run.current_step}
    return {"at": _put_to_operator(store, run_id, "a question for you", asked.question)}
