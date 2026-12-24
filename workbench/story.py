"""A run's story: what the factory made of a run, read from its own record (WB-24 to WB-27). No HTTP, no JSON."""

from dataclasses import dataclass
from datetime import datetime

from workbench.errors import NotFound

# How the factory settled a plan version, in plain words (WB-25).
SETTLED_IN_WORDS = {
    "pending": "proposed, not yet settled",
    "agreed": "agreed",
    "approved": "approved",
    "revised": "sent back",
    "stale": "replanned, as the codebase had moved on",
    "superseded": "agreed, with notes taken into the next version",
    "abandoned": "abandoned",
}


@dataclass(frozen=True)
class PlanVersion:
    version: int
    text: str
    decision: str
    comment: str | None

    @property
    def settled(self) -> str:
        """How this version was settled, in plain words; a decision not known here, as the factory gave it."""
        return SETTLED_IN_WORDS.get(self.decision, self.decision)


@dataclass(frozen=True)
class Question:
    question: str
    answer: str | None
    answered_by: str | None


@dataclass(frozen=True)
class Check:
    name: str
    passed: bool
    smell: bool
    note: str | None


@dataclass(frozen=True)
class Stage:
    name: str
    by: str
    group: str  # the factory's own group: "planning", "waiting", "building", "reviewing", ...
    state: str  # one of the factory's "done", "current", "to-come", "failed", "skipped"
    tries: int


@dataclass(frozen=True)
class Step:
    id: int
    name: str
    persona: str | None  # None for a step the factory ran itself
    attempt: int
    passed: bool
    failure: str | None
    started_at: datetime | None
    ended_at: datetime | None
    cost_usd: float | None
    checks: tuple[Check, ...]  # in the factory's order

    @property
    def smells(self) -> tuple[Check, ...]:
        """The smells found: its checks marked as smells that did not pass (WB-25)."""
        return tuple(check for check in self.checks if check.smell and not check.passed)

    @property
    def result(self) -> str:
        """"going" while the step has not ended, else "passed" or "failed"."""
        if self.ended_at is None:
            return "going"
        if self.passed:
            return "passed"
        return "failed"

    @property
    def seconds(self) -> float | None:
        """How long the step took; None while it is going or if the factory recorded no start."""
        if self.started_at is None or self.ended_at is None:
            return None
        return (self.ended_at - self.started_at).total_seconds()


@dataclass(frozen=True)
class StepDetail:
    """One step with what its agent was asked and what it produced (WB-27)."""
    step: Step
    asked: str  # the whole prompt as markdown; "" for a step the factory ran itself
    produced: dict  # the factory's object, as given


@dataclass(frozen=True)
class Waiting:
    waits_for: str  # the factory's own key: "answers", "agreement", "paused", ...
    says: str  # what it waits for, in the factory's own words


@dataclass(frozen=True)
class Story:
    run_id: int
    asked: str
    state: str
    outcome: str | None
    reason: str | None
    target: str
    branch: str
    kind: str
    attempt_limit: int
    started_at: datetime | None
    ended_at: datetime | None  # None while the run is going
    waiting: Waiting | None
    plans: tuple[PlanVersion, ...]  # newest first
    questions: tuple[Question, ...]  # in the factory's order
    stages: tuple[Stage, ...]  # in the factory's order
    steps: tuple[Step, ...]  # in the factory's order

    @property
    def cost_usd(self) -> float | None:
        """What the run has cost so far: the same rule as the factory's `costs` total in factory/operations.py (sum
        only priced steps); a change to one needs the other (WB-38). None when no step is priced, never 0.0. It is
        not rounded: the page rounds it once. A caller with another rule subclasses Story."""
        priced = [step.cost_usd for step in self.steps if step.cost_usd is not None]
        if not priced:
            return None
        return sum(priced)


class Stories:
    def __init__(self, factory):
        self.factory = factory

    def story(self, run_id: int) -> Story:
        return self.factory.run_story(run_id)

    def step(self, run_id: int, step_id: int) -> StepDetail:
        for detail in self.factory.step_details(run_id):
            if detail.step.id == step_id:
                return detail
        raise NotFound(f"no step {step_id} among run {run_id}'s steps")
