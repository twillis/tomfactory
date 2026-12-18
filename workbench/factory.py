"""The factory, as seen through its read-only status (WB-3, WB-31), show (WB-24), codebases (WB-17) and costs (WB-28)
commands and its coordinator command (WB-11)."""

import json
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from workbench.costs import ChangeSize, Part, RunCost
from workbench.errors import NotFound
from workbench.story import Check, PlanVersion, Question, Stage, Step, StepDetail, Story, Waiting


@dataclass(frozen=True)
class Run:
    id: int
    codebase: Path
    branch: str
    base_commit: str
    state: str
    outcome: str | None
    asked: str                      # the run's request
    started_at: datetime | None     # its created_at
    waiting: Waiting | None         # what it waits for (FR-128), None if nothing

    @property
    def stands(self) -> str:
        """How the run stands, in its badge's words (WB-3). A `for` the factory adds later shows as
        'waiting for <it>' rather than failing."""
        if self.waiting is not None:
            if self.waiting.waits_for == "paused":
                return "paused"
            return f"waiting for {self.waiting.waits_for}"
        if self.outcome is not None:
            return self.outcome
        return self.state


def run_command(args: list[str]) -> str:
    """Run a command and return what it printed."""
    return subprocess.run(args, capture_output=True, text=True, check=True).stdout


class Factory:
    def __init__(self, clone: Path, run_command=run_command):
        self.clone = clone
        self.run_command = run_command

    def _uv_run(self) -> list[str]:
        return ["uv", "run", "--project", str(self.clone)]

    def status_command(self, target: str | None = None) -> list[str]:
        """The status command: the newest 10 runs (WB-3), or every run on `target` (WB-31)."""
        if target is None:
            return [*self._uv_run(), "python", "-m", "factory", "status", "--json", "--read-only"]
        return [*self._uv_run(), "python", "-m", "factory", "status", "--target", target, "--json", "--read-only"]

    def show_command(self, run_id: int) -> list[str]:
        return [*self._uv_run(), "python", "-m", "factory", "show", str(run_id), "--json", "--read-only"]

    def codebases_command(self) -> list[str]:
        return [*self._uv_run(), "python", "-m", "factory", "codebases", "--json", "--read-only"]

    def recent_runs(self) -> list[Run]:
        """The factory's recent runs, newest (highest id) first."""
        return _runs_from(self._listing(self.status_command()))

    def codebase_runs(self, codebase: str) -> list[Run]:
        """Every run the factory holds on one codebase, newest (highest id) first (WB-31)."""
        return _runs_from(self._listing(self.status_command(codebase)))

    def codebases(self) -> list[Path]:
        """Every codebase the factory holds a run on, in the order of each one's newest run (WB-17)."""
        paths = self._listing(self.codebases_command())
        return [Path(path) for path in paths]

    def run(self, run_id: int) -> Run:
        """Any run the factory holds, by its id; NotFound if it holds none (WB-6)."""
        record = self._show(run_id)
        return _run_from(record["run"], record["waiting"])

    def _listing(self, command: list[str]) -> list:
        """What a listing command printed. A factory with no database yet lists nothing (WB-32, FR-146); any other
        failure is raised as it was."""
        try:
            return json.loads(self.run_command(command))
        except subprocess.CalledProcessError as failure:
            if _is_no_database(_refusal(failure)):
                return []
            raise

    def costs_command(self) -> list[str]:
        return [*self._uv_run(), "python", "-m", "factory", "costs", "--json", "--read-only"]

    def run_costs(self) -> list[RunCost]:
        """What each run with any recorded cost cost, from the factory's costs command (WB-28)."""
        entries = json.loads(self.run_command(self.costs_command()))
        return [_run_cost_from(entry) for entry in entries]

    def run_story(self, run_id: int) -> Story:
        """One run's story from the factory's own record; its steps' prompts and replies are left behind here."""
        return _story_from(self._show(run_id))

    def step_details(self, run_id: int) -> tuple[StepDetail, ...]:
        """Every step of one run, each with what its agent was asked and what it produced."""
        record = self._show(run_id)
        return tuple(_step_detail_from(step) for step in record["steps"])

    def _show(self, run_id: int) -> dict:
        """The factory's whole record of one run. Only show's own refusal of this run is NotFound (WB-6, FR-146); any
        other failure is raised as it was."""
        try:
            return json.loads(self.run_command(self.show_command(run_id)))
        except subprocess.CalledProcessError as failure:
            if _refusal(failure) == f"factory: there is no run {run_id}":
                raise NotFound(f"the factory holds no run {run_id}") from None
            raise

    def coordinator_prompt(self, words: str) -> str:
        """The factory's coordinator command with the operator's words (WB-11), read from the clone."""
        command = (self.clone / "orchestrator" / "factory.md").read_text(encoding="utf-8")
        body = _without_front_matter(command)
        with_clone = body.replace("@TOMFACTORY@", str(self.clone.resolve()))
        return with_clone.replace("$ARGUMENTS", words)


def _without_front_matter(text: str) -> str:
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return text
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return "".join(lines[index + 1:])
    return text


def _refusal(failure: subprocess.CalledProcessError) -> str | None:
    """The factory's refusal: on exit 1, the last non-blank stderr line, as `uv run` may write a warning and build
    lines before it (WB-6). None for any other failure."""
    if failure.returncode != 1:
        return None
    said = [line for line in (failure.stderr or "").splitlines() if line.strip()]
    return said[-1] if said else None


def _is_no_database(refusal: str | None) -> bool:
    """Whether a refusal is the factory's of a missing database (FR-146). Its frame is matched, not the home path in
    it; the text is the contract, so it is written here, not imported from the factory (FR-188)."""
    if refusal is None:
        return False
    return refusal.startswith("factory: there is no factory database in ") and refusal.endswith(" to read")


def _runs_from(entries: list[dict]) -> list[Run]:
    """The runs in status's entries, newest (highest id) first."""
    runs = [_run_from(entry["run"], entry["waiting"]) for entry in entries]
    return sorted(runs, key=lambda run: run.id, reverse=True)


def _run_from(run: dict, waiting: dict | None) -> Run:
    return Run(
        id=run["id"],
        codebase=Path(run["target"]),
        branch=run["branch"],
        base_commit=run["base_commit"],
        state=run["state"],
        outcome=run["outcome"],
        asked=run["request"],
        started_at=_moment(run["created_at"]),
        waiting=_waiting_from(waiting),
    )


def _run_cost_from(entry: dict) -> RunCost:
    phases = entry["phases"]
    return RunCost(
        id=entry["id"],
        codebase=Path(entry["target"]),
        kind=entry["kind"],
        state=entry["state"],
        outcome=entry["outcome"],
        created_at=_moment(entry["created_at"]),
        design=phases["design"],
        tests_and_build=phases["tests_and_build"],
        review_and_docs=phases["review_and_docs"],
        total=entry["total"],
        change_size=_change_size_from(entry["change_size"]),
        operator_answers=entry["operator_answers"],
    )


def _change_size_from(change_size: dict | None) -> ChangeSize | None:
    if change_size is None:
        return None
    return ChangeSize(code=_part_from(change_size["code"]), tests=_part_from(change_size["tests"]),
                      docs=_part_from(change_size["docs"]))


def _part_from(part: dict) -> Part:
    return Part(added=part["added"], removed=part["removed"])


def _story_from(record: dict) -> Story:
    run = record["run"]
    oldest_first = [_plan_from(plan) for plan in record["plans"]]
    newest_first = sorted(oldest_first, key=lambda plan: plan.version, reverse=True)
    return Story(
        run_id=run["id"],
        asked=run["request"],
        state=run["state"],
        outcome=run["outcome"],
        reason=run["reason"],
        target=run["target"],
        branch=run["branch"],
        kind=run["run_kind"],
        attempt_limit=run["attempt_limit"],
        started_at=_moment(run["created_at"]),
        ended_at=_moment(run["ended_at"]),
        waiting=_waiting_from(record["waiting"]),
        plans=tuple(newest_first),
        questions=tuple(_question_from(question) for question in record["questions"]),
        stages=tuple(_stage_from(stage) for stage in record["stages"]),
        steps=tuple(_step_from(step) for step in record["steps"]),
    )


def _plan_from(plan: dict) -> PlanVersion:
    return PlanVersion(version=plan["version"], text=plan["text"], decision=plan["decision"], comment=plan["comment"])


def _question_from(question: dict) -> Question:
    return Question(question=question["question"], answer=question["answer"], answered_by=question["answered_by"])


def _stage_from(stage: dict) -> Stage:
    return Stage(name=stage["name"], by=stage["by"], group=stage["group"], state=stage["state"], tries=stage["tries"])


def _step_from(step: dict) -> Step:
    checks = step.get("checks") or []
    return Step(
        id=step["id"],
        name=step["name"],
        persona=step["persona"],
        attempt=step["attempt"],
        passed=bool(step["passed"]),
        failure=step["failure"],
        started_at=_moment(step["started_at"]),
        ended_at=_moment(step["ended_at"]),
        cost_usd=step["cost_estimate"],
        checks=tuple(_check_from(check) for check in checks),
    )


def _check_from(check: dict) -> Check:
    """A check as the factory recorded it. Runs from before smells were marked (runs 1 to 78) hold no `smell`: those
    checks were never smells."""
    return Check(name=check["name"], passed=bool(check["passed"]), smell=bool(check.get("smell", False)),
                 note=check["note"])


def _step_detail_from(step: dict) -> StepDetail:
    return StepDetail(step=_step_from(step), asked=step["asked"], produced=step["produced"])


def _waiting_from(waiting: dict | None) -> Waiting | None:
    """What a run waits for, in the factory's own words where it gives them: its sentence, else its short form, else
    its key."""
    if waiting is None:
        return None
    words = waiting.get("says") or waiting.get("short") or waiting["for"]
    return Waiting(waits_for=waiting["for"], says=words)


def _moment(text: str | None) -> datetime | None:
    if text is None:
        return None
    return datetime.fromisoformat(text)  # Python 3.11+ reads the trailing "Z"
