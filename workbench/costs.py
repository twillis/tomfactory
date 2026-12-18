"""What the factory's runs cost, by codebase, with each codebase's trend (WB-28 to WB-30). No HTTP, no JSON."""

from dataclasses import dataclass
from datetime import datetime
from operator import attrgetter
from pathlib import Path
from statistics import median

TREND_WINDOW = 10  # accepted runs in each window of a trend


@dataclass(frozen=True)
class Part:
    """One part of a change (its code, its tests or its docs): the lines added and removed."""
    added: int
    removed: int

    @property
    def changed(self) -> int:
        return self.added + self.removed


@dataclass(frozen=True)
class ChangeSize:
    code: Part
    tests: Part
    docs: Part


@dataclass(frozen=True)
class RunCost:
    id: int
    codebase: Path
    kind: str
    state: str
    outcome: str | None
    created_at: datetime
    design: float
    tests_and_build: float
    review_and_docs: float
    total: float
    change_size: ChangeSize | None  # None when the factory recorded none
    operator_answers: int

    @property
    def outcome_or_state(self) -> str:
        """Its outcome once it has one; until then, its state."""
        if self.outcome is None:
            return self.state
        return self.outcome

    @property
    def per_100_lines(self) -> float | None:
        """What each 100 lines of code changed cost; None with no change size or no code lines changed."""
        if self.change_size is None:
            return None
        code_lines = self.change_size.code.changed
        if code_lines == 0:
            return None
        return self.total * 100 / code_lines


@dataclass(frozen=True)
class Window:
    runs: int  # accepted runs in the window
    valued: int  # how many of them had a value
    median: float | None  # the median of those values; None if none had one


@dataclass(frozen=True)
class Trend:
    recent: Window  # the newest TREND_WINDOW accepted runs
    earlier: Window  # the TREND_WINDOW accepted runs before them


@dataclass(frozen=True)
class CodebaseCosts:
    codebase: Path
    per_run: Trend
    per_100_lines: Trend
    runs: tuple[RunCost, ...]  # newest first


class Costs:
    def __init__(self, factory):
        self.factory = factory

    def by_codebase(self) -> list[CodebaseCosts]:
        """Each codebase's costs, in the order of its newest run; runs newest (highest id) first."""
        newest_first = sorted(self.factory.run_costs(), key=attrgetter("id"), reverse=True)
        # dict.fromkeys keeps the first appearance of each codebase, in order.
        codebases = list(dict.fromkeys(run.codebase for run in newest_first))
        return [_codebase_costs(codebase, newest_first) for codebase in codebases]


def _codebase_costs(codebase: Path, newest_first: list[RunCost]) -> CodebaseCosts:
    runs = [run for run in newest_first if run.codebase == codebase]
    accepted = [run for run in runs if run.outcome == "accepted"]
    recent = accepted[:TREND_WINDOW]
    earlier = accepted[TREND_WINDOW:2 * TREND_WINDOW]
    return CodebaseCosts(
        codebase=codebase,
        per_run=_trend(recent, earlier, attrgetter("total")),
        per_100_lines=_trend(recent, earlier, attrgetter("per_100_lines")),
        runs=tuple(runs),
    )


def _trend(recent: list[RunCost], earlier: list[RunCost], value) -> Trend:
    return Trend(recent=_window([value(run) for run in recent]), earlier=_window([value(run) for run in earlier]))


def _window(values: list[float | None]) -> Window:
    known = [value for value in values if value is not None]
    middle = median(known) if known else None
    return Window(runs=len(values), valued=len(known), median=middle)
