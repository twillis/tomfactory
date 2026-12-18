# Run 250: accepted

*A change run, started 2026-12-17 12:25 UTC, took 15m 13s, an estimated $4.73 of agent time.*

## The request

Ask (from the operator, through the orchestrator): reading a run's story. Bring `features/reading-a-runs-story.feature` to life: beside a run's changes, the page shows what the factory made of the run (what was asked, the plan and how it was settled, the questions and answers, each step, and how it ended), read from the factory's own record.

This is "a place to go see the artifacts", in the operator's words of 2026-12-16, and the part of his ruling that "the viewer's run pages move in later as a module". Read `requirements/rulings.md` ("How it is tested"; the product's purpose) and `requirements/specification.md` (FR-1 to FR-23; FR-16 is the whole API table). The feature file is hand-built; write its glue under `tests/`. Number new requirements on from FR-23.

Measured on 2026-12-17, for the plan to rely on. The factory's read-only view of one run is `uv run --project <clone> python -m factory show <id> --json --read-only`, a JSON object (about 750 KB for a sprint run, mostly the prompts each step was given):
- `run`: `id`, `request`, `state`, `outcome`, `reason`, `branch`, `base_commit`, `target`, `created_at`, `ended_at`, `run_kind`, among others.
- `plans`: each version, oldest first: `version`, `text` (markdown), `decision` (`"revised"` when sent back, else the decision; read the factory's values from its own data rather than assuming the set), `comment` (the operator's when sent back), `created_at`.
- `questions`: `question`, `answer`, `answered_by`, `asked_by`, `asked_at`, `answered_at`, `round`, `step`.
- `steps`, in order: `name`, `attempt`, `passed`, `failure`, `started_at`, `ended_at`, `cost_estimate` (dollars, or null where none was recorded), `checks` (each with `name`, `passed`, `smell`, `note`; a smell found is one with `smell` true and `passed` false). Ignore `asked`, `produced` and `tokens`: they are the step's prompt and reply, not for this page.
- `waiting`: null, or what a run in its dialogue waits for: `{"for": "answers" | "agreement" | "paused" | ..., "short": ..., "says": ...}`; `says` is a sentence for the operator. `stages` also lists stages in the group `"waiting"`. A run waiting for approval has `run.state` naming it. Show what it waits for in the factory's own words where it gives them.
- The workbench reads it the way it reads FR-3's runs: as a command, never the factory's code or database.

The shape, for the dialogue to settle in detail:
- `GET /api/runs/<id>/story` gives the story as JSON the workbench builds itself (FR-16's table gains the route), never the factory's JSON passed through. Leave out every prompt and reply.
- The page: choosing a run shows its story beside its files; the plan's markdown may be shown as text.
- Tests stand in for the factory with canned JSON in the shape above, and check what the workbench shows, leaves out and refuses.

The workbench's main is at the commit that adds this feature file. The backlog's "reruns the factory's status command on every request" may come due: `show` for one run is large, so read it once per choice of a run, not once per request.

## The approved plan (version 1)

### Plan: reading a run's story

This is a change run. The tests come first: the glue for `features/reading-a-runs-story.feature` is written under `tests/`, and the tests must fail before the build. Spec kit is not used here (there is no `.specify/`). The feature file is hand-built and stays as it is.

#### Rulings and measurements applied

- **"How it is tested"** (operator, 2026-12-16, `requirements/rulings.md`): never test the libraries the workbench depends on. Applied in full:
  - The factory is replaced by canned `show` JSON in the shape measured on 2026-12-17.
  - The tests check what the workbench builds from that JSON, what it leaves out and what it refuses.
  - `datetime.fromisoformat` and `json` are not tested themselves. Only the seconds and words the workbench derives from them are.
- **The product** (operator, 2026-12-16): this slice is "a place to go see the artifacts". It is part of the viewer's run pages that move in later as a module.
- **Measured 2026-12-17** (orchestrator's answer in this run), relied on here:
  - Timestamps are ISO strings with `Z`.
  - `run.ended_at` and a step's `ended_at` may be null. A step with a null `ended_at` is still going, not failed.
  - The decisions are `pending`, `agreed`, `approved`, `revised`, `stale` and `abandoned`. Any other value is shown as given.
  - `answered_by` is `operator`, `orchestrator` or null.
  - `cost_estimate` is a float or null.
- **Read once per choice.** The page asks for `/story` once each time a run is chosen, and that request runs `show` once. So `show` is read once per choice of a run, as the request requires. The status command still runs once per request, as it does for every route. The backlog entry "reruns the factory's `uv run` status command and the whole diff on every request" is **not** closed by this run (see Architect).
- **Unknown run.** A run not among the factory's recent runs (FR-3) gets FR-6's 404, and `show` is not run. This is how `/files` and `/file` already behave. It also means the plan needs no answer about how `show` fails for an id it does not hold.

#### What the build changes

##### 1. New `workbench/story.py` (builder)

Module docstring: `A run's story: what the factory made of a run, read from its own record (FR-24 to FR-26). No HTTP, no JSON.`

This is a layer like `review.py` and `reading.py`. It holds the story's types and one service:

```python
from dataclasses import dataclass
from datetime import datetime

from workbench.errors import NotFound

# How the factory settled a plan version, in plain words (FR-25).
SETTLED_IN_WORDS = {
    "pending": "proposed, not yet settled",
    "agreed": "agreed",
    "approved": "approved",
    "revised": "sent back",
    "stale": "replanned, as the codebase had moved on",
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
        """How this version was settled, in plain words; a decision the workbench does not know, as the factory gave it."""
        return SETTLED_IN_WORDS.get(self.decision, self.decision)


@dataclass(frozen=True)
class Question:
    question: str
    answer: str | None
    answered_by: str | None


@dataclass(frozen=True)
class Smell:
    name: str
    note: str | None


@dataclass(frozen=True)
class Step:
    name: str
    attempt: int
    passed: bool
    failure: str | None
    started_at: datetime | None
    ended_at: datetime | None
    cost_usd: float | None
    smells: tuple[Smell, ...]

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
class Waiting:
    waits_for: str   # the factory's own key: "answers", "agreement", "paused", ...
    says: str        # what it waits for, in the factory's own words


@dataclass(frozen=True)
class Story:
    run_id: int
    asked: str
    state: str
    outcome: str | None
    reason: str | None
    waiting: Waiting | None
    plans: tuple[PlanVersion, ...]      # newest first
    questions: tuple[Question, ...]     # in the factory's order
    steps: tuple[Step, ...]             # in the factory's order


class Stories:
    def __init__(self, factory):
        self.factory = factory

    def story(self, run_id: int) -> Story:
        recent_ids = [run.id for run in self.factory.recent_runs()]
        if run_id not in recent_ids:
            raise NotFound(f"no run {run_id} among the factory's recent runs")
        return self.factory.run_story(run_id)
```

##### 2. `workbench/factory.py` (builder)

- **Docstring:** `The factory, as seen through its read-only status (FR-3) and show (FR-24) commands and its coordinator command (FR-11).`
- **Shared prefix:** add `def _uv_run(self) -> list[str]` returning `["uv", "run", "--project", str(self.clone)]`. `status_command` uses it; its output is unchanged.
- **`show_command`:**

```python
def show_command(self, run_id: int) -> list[str]:
    return [*self._uv_run(), "python", "-m", "factory", "show", str(run_id), "--json", "--read-only"]
```

- **`run_story`:**

```python
def run_story(self, run_id: int) -> Story:
    """One run's story from the factory's own record; the prompts and replies its steps hold are left behind here."""
    record = json.loads(self.run_command(self.show_command(run_id)))
    return _story_from(record)
```

- **Module-level helpers**, next to `_run_from`. This module is the only place that knows the factory's JSON shape:

```python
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
        waiting=_waiting_from(record["waiting"]),
        plans=tuple(newest_first),
        questions=tuple(_question_from(question) for question in record["questions"]),
        steps=tuple(_step_from(step) for step in record["steps"]),
    )


def _plan_from(plan: dict) -> PlanVersion:
    return PlanVersion(version=plan["version"], text=plan["text"], decision=plan["decision"], comment=plan["comment"])


def _question_from(question: dict) -> Question:
    return Question(question=question["question"], answer=question["answer"], answered_by=question["answered_by"])


def _step_from(step: dict) -> Step:
    return Step(
        name=step["name"],
        attempt=step["attempt"],
        passed=bool(step["passed"]),
        failure=step["failure"],
        started_at=_moment(step["started_at"]),
        ended_at=_moment(step["ended_at"]),
        cost_usd=step["cost_estimate"],
        smells=_smells_found(step.get("checks") or []),
    )


def _smells_found(checks: list[dict]) -> tuple[Smell, ...]:
    """A smell found is a check marked as a smell that did not pass."""
    found = [check for check in checks if check["smell"] and not check["passed"]]
    return tuple(Smell(name=check["name"], note=check["note"]) for check in found)


def _waiting_from(waiting: dict | None) -> Waiting | None:
    """What a run waits for, in the factory's own words where it gives them: its sentence, else its short form, else its key."""
    if waiting is None:
        return None
    words = waiting.get("says") or waiting.get("short") or waiting["for"]
    return Waiting(waits_for=waiting["for"], says=words)


def _moment(text: str | None) -> datetime | None:
    if text is None:
        return None
    return datetime.fromisoformat(text)   # Python 3.11+ reads the trailing "Z"
```

`asked`, `produced`, `tokens`, `stages` and every key not named above are never read, so they cannot reach the reply.

**Where it differs from the factory's record it carries over:**
- **Plans are newest first.** The factory lists them oldest first. The feature wants the plan the run settled on shown first.
- **Decisions become plain words** (`settled`), with `revised` shown as "sent back". An unknown value is kept as given.
- **Steps get `seconds` and `result`.** A step's start and end times become how long it took. Its `passed` and `ended_at` become "passed", "failed" or "going", so a running step is never shown as failed.
- **Checks shrink to the smells found.**
- **`request` is named `asked`.**
- **`waiting` keeps only its key and its words.**
- **The run's other fields are left out.** They are `branch`, `base_commit`, `target` and the timestamps; the run list and `/files` already show what the page needs of them.

##### 3. `workbench/web.py` (builder)

- **`App.__init__`:** `(self, review: Review, reading: Reading, stories: Stories, conversation: Conversation, token: str)`, storing `self.stories`.
- **Route,** after the `file` case:

```python
case ("GET", ["", "api", "runs", run_id, "story"]) if run_id.isdigit():
    return self._story(int(run_id))
```

- **`_story(self, run_id)`:** returns `_json_reply(200, _story_json(self.stories.story(run_id)))`. A `NotFound` raised by `Stories` is answered as a 404 by the existing `answer`.
- **Module functions** that build the workbench's own JSON (FR-25), one per type: `_story_json`, `_waiting_json`, `_plan_json`, `_question_json`, `_step_json` and `_smell_json`.
  - `_story_json` gives:

```python
{"run": {"id": story.run_id, "asked": story.asked, "state": story.state,
         "outcome": story.outcome, "reason": story.reason},
 "waiting": _waiting_json(story.waiting),
 "plans": [_plan_json(plan) for plan in story.plans],
 "questions": [_question_json(question) for question in story.questions],
 "steps": [_step_json(step) for step in story.steps]}
```

  - The other functions give:
    - waiting: `None`, or `{"for", "says"}`
    - plan: `{"version", "settled", "comment", "text"}`
    - question: `{"question", "answer", "answered_by"}`
    - step: `{"name", "attempt", "result", "failure", "seconds", "cost_usd", "smells": [{"name", "note"}]}`
- **Import:** `from workbench.story import PlanVersion, Question, Smell, Step, Stories, Story, Waiting`, for the annotations.

##### 4. `workbench/cli.py` (builder)

In `prepare`, build `Stories(factory)`, import it from `workbench.story`, and pass it: `App(Review(factory), Reading(factory), Stories(factory), conversation, token)`. Nothing else changes.

##### 5. `workbench/page.html` (builder)

- **Markup:** inside `#view`, add `<div id="story" hidden></div>` beside `#diff` and `#code`.
- **Style:**
  - `#story { height: 100vh; overflow: auto; padding: 0.5rem; box-sizing: border-box; }`
  - `#story pre { white-space: pre-wrap; }`
- **`showOnly(id)`:** also sets `story.hidden = id !== "story"`.
- **Choosing a run:** the run item's click calls `showFiles(run.id)` and then `showStory(run.id)`. That is one `/story` request per choice.
- **`async function showStory(runId)`:**
  - Asks `/api/runs/${runId}/story`, sets `onScreen = null`, calls `showOnScreen()` and `showOnly("story")`.
  - On `answer.error`, it shows that error as a `.error` paragraph.
  - Otherwise it draws, using `element()` and `textContent` only (never `innerHTML`, so a plan's markdown and every word from the factory are shown as text):
    - **Heading:** `Run #<id>`, then `Asked:` and the request in a `<pre>`.
    - **How it stands:**
      - With `waiting`: `Waiting: <says>`.
      - Else with an outcome: `Ended <outcome>: <reason>`, without `: …` when the reason is null.
      - Else: `State: <state>`.
    - **Plans:** heading `Plan`. For each version in the given order: `Version <n>, <settled>`, then `Sent back with: <comment>` when there is a comment, then the text in a `<pre>`.
    - **Questions:** heading `Questions`. For each: the question, then `Answered by the <answered_by>: <answer>`, or `Not yet answered`.
    - **Steps:** heading `Steps`. For each: `<name>, try <attempt>: <result>`, then a time and a cost:
      - time: `, <seconds.toFixed(1)> s` when `seconds` is a number, or `, still going` when the result is going
      - cost: `, $<cost_usd.toFixed(2)>` when `cost_usd` is a number
      - Then the failure, if any, as `.error`, and each smell as `Smell: <note ?? name>`.
- **Choosing a codebase:** `showCodebaseFiles` clears `#story` (`replaceChildren()`), so a run's story is never shown beside a codebase's files.
- **Choosing a file:** works as before. `showOnly("diff")` or `showOnly("code")` hides the story. Choosing the run again shows its story again.

##### 6. `requirements/specification.md` (builder)

- **New section** at the end, `## Reading a run's story (features/reading-a-runs-story.feature)`:
  - **FR-24. A run's story is read.**
    - It is read by running exactly `uv run --project <clone> python -m factory show <id> --json --read-only`, once for each `GET /api/runs/<id>/story`.
    - The page asks once each time a run is chosen.
    - A run id not among the factory's recent runs (FR-3) gets FR-6's 404, and `show` is not run.
  - **FR-25. What the story holds.**
    - `{"run": {"id","asked","state","outcome","reason"}, "waiting": null | {"for","says"}, "plans": [{"version","settled","comment","text"}], "questions": [{"question","answer","answered_by"}], "steps": [{"name","attempt","result","failure","seconds","cost_usd","smells":[{"name","note"}]}]}`, built by the workbench and never the factory's JSON passed through.
    - No step's prompt, reply or tokens are in it.
    - Plans are newest first. `settled` is the factory's decision in plain words: pending is proposed, not yet settled; agreed; approved; revised is sent back; stale is replanned, as the codebase had moved on; abandoned. Any other value is given as is.
    - Questions and steps are in the factory's order.
    - A step's `result` is `going` while its end is not recorded, otherwise `passed` or `failed`.
    - `seconds` runs from its start to its end, or is null.
    - `cost_usd` is the factory's estimate, or null.
    - `smells` are its checks marked as smells that did not pass.
    - `waiting.says` is the factory's sentence, else its short form, else its key.
  - **FR-26. The page shows the story.**
    - Choosing a run shows its story where the Monaco area is, beside its files, until one of its files is chosen.
    - Everything is shown as text, the plan's markdown included.
    - Choosing a codebase clears it.
- **FR-7:** in the first bullet, change "FR-3 to FR-5, FR-18 and FR-19" to "FR-3 to FR-5, FR-18, FR-19 and FR-24".
- **FR-16:** add the row `| GET \`/api/runs/<id>/story\` | FR-25 |` after the `/file` row.
- **FR-21:** add to the list: `the story of the run last chosen (FR-26), in the Monaco area's place until one of its files is chosen`.

##### 7. `README.md` (builder)

- Add this sentence after the left-pane paragraph: `Choosing a run also shows its story: what was asked, the plan and how it was settled, the questions and answers, each step, and how it ended.`
- Change "FR-1 to FR-23" to "FR-1 to FR-26".

#### Tests (test writer)

##### `tests/conftest.py`

- **`FakeFactory`** gains canned `show` records, and every call is still recorded:

```python
class FakeFactory:  # the factory's status and show commands: canned JSON, every call recorded
    def __init__(self, runs: list[dict], records: dict[int, dict] | None = None):
        self.runs, self.records, self.calls = runs, records or {}, []

    def __call__(self, args: list[str]) -> str:
        self.calls.append(list(args))
        if "show" in args:
            run_id = int(args[args.index("show") + 1])
            return json.dumps(self.records[run_id])
        return json.dumps([{"run": run} for run in self.runs])
```

- **`start`:** import `Stories` from `workbench.story`, and build `App(Review(...), reading, Stories(Factory(clone, run_command=factory)), conversation, token)`.

##### New `tests/story_records.py`

A helper module beside `tests/talking.py`, so the scenario glue and the unit tests share it without importing from each other:

- `PROMPT = "THE STEP'S OWN PROMPT AND REPLY"`.
- `run_record(run_id, **run_fields)` returns a full `show` object:
  - `run`: `id`, `request`, `state` "done", `outcome` "accepted", `reason`, `branch`, `base_commit`, `target`, `created_at`, `ended_at` and `run_kind`, overridable by `run_fields`. Also a `title` of `PROMPT`, to show that unnamed keys are left out.
  - `plans`, `questions` and `steps` as `[]`, `waiting` as None, and `stages: [{"name": PROMPT}]`.
- `step_record(name, attempt, passed, started_at, ended_at, cost_estimate, checks=())` returns a step with `asked`, `produced` and `tokens` all set to `PROMPT`, plus `failure` ("the build broke" when it did not pass, else None).
- `check_record(name, passed, smell, note)`.

##### New `tests/test_reading_a_runs_story.py`

The glue: `scenarios("reading-a-runs-story.feature")`, a `ctx` fixture, and local `ask` and `answered` helpers like those in `test_reading_a_runs_changes.py`. The steps:

- **Background:**
  - `Given the factory's run 7 was asked "{request}"`: `factory.records[7] = run_record(7, request=request)`.
  - `it was planned twice: …`: plans oldest first. Version 1 has decision `revised`, comment "Name the route /bye." and text "# Plan 1\n". Version 2 has decision `agreed`, comment None and text "# Plan 2\n".
  - `it asked "Which route?" and was answered "a, /bye" by the operator`: one question with `answered_by` "operator" and `asked_by` "planner".
  - `its steps were "build", …`, in this order:
    - build try 1, failed, 10:00:00.000Z to 10:00:12.500Z, cost 0.25
    - build try 2, passed, 10:00:13.000Z to 10:00:43.000Z, cost 0.5
    - test try 1, passed, 10:00:44.000Z to 10:00:48.000Z, cost None
    - All times are on 2026-12-17.
  - `it ended accepted, "{reason}"`: sets `outcome` and `reason`.
  - `the workbench is started for that factory with the token "s3cret"`: `ctx["app"] = start(token)`.
- **`When the operator chooses run {n:d}'s story`:** ask `/api/runs/{n}/story?token=s3cret` and assert 200.
- **`When the page is asked for run 99's story`**, and the same **`without a token`** (no query).
- **Then:**
  - asked: `story["run"]["asked"] == "Add a farewell page."`.
  - ended: `(outcome, reason) == ("accepted", reason)`.
  - plan shown first: `plans[0] == {"version": 2, "settled": "agreed", "comment": None, "text": "# Plan 2\n"}`.
  - version 1: `plans[1] == {"version": 1, "settled": "sent back", "comment": "Name the route /bye.", "text": "# Plan 1\n"}`.
  - question: `questions == [{"question": "Which route?", "answer": "a, /bye", "answered_by": "operator"}]`.
  - steps in order: `[(name, attempt, result)] == [("build", 1, "failed"), ("build", 2, "passed"), ("test", 1, "passed")]`.
  - how long and cost: `[(seconds, cost_usd)] == [(12.5, 0.25), (30.0, 0.5), (4.0, None)]`.
  - smell:
    - The Given adds three checks to the test step: one with smell true and passed false (the note), one with smell true and passed true, and one with smell false and passed false.
    - The Then asserts the test step's `smells == [{"name": "test size", "note": "the tests added 320 lines; the budget is 300"}]` and that the build steps have none.
  - run 8:
    - The Given inserts into `factory.runs` the run 7 entry with `id` 8, `state` "planning" and `outcome` None.
    - It sets `factory.records[8] = run_record(8, state="planning", outcome=None, reason=None, ended_at=None)`, with `waiting = {"for": "agreement", "short": "agreement", "says": "Waiting for the operator's agreement to its plan."}`.
    - The Then asserts `story["waiting"] == {"for": "agreement", "says": "Waiting for the operator's agreement to its plan."}`.
  - not found: `(404, {"error": "no run 99 among the factory's recent runs"})`, and no call in `factory.calls` contains `"show"`.
  - refused: `(403, {"error": "refused"})` and `factory.calls == []`.

##### New `tests/test_story.py`

All tests here go through `start("s3cret").answer("/api/runs/7/story?token=s3cret")`, with `factory.records[7]` built from `story_records`. Each rule is one parametrised test:

1. **Decision to `settled`:**
   - pending → "proposed, not yet settled"
   - agreed → "agreed"
   - approved → "approved"
   - revised → "sent back"
   - stale → "replanned, as the codebase had moved on"
   - abandoned → "abandoned"
   - "put aside" → "put aside"
2. **Step to `(result, seconds)`:**
   - (passed, start, end 3 s later) → ("passed", 3.0)
   - (failed, start, end) → ("failed", 3.0)
   - (not passed, start, no end) → ("going", None)
   - (not passed, no start, no end) → ("going", None)
3. **Check `(smell, passed)` to shown as a smell:** (True, False) is shown; (True, True), (False, False) and (False, True) are not.
4. **Waiting to `waiting`:**
   - None → None
   - with `says` → says
   - `says` null with `short` → short
   - no `says` and no `short` → `for`
5. **A question not yet answered** is given with `answer` and `answered_by` null.
6. **Plans given out of order** (versions 2, 3, 1) come back as 3, 2, 1.
7. **Left out:**
   - The reply body does not contain `PROMPT`.
   - The top-level keys are exactly `{"run", "waiting", "plans", "questions", "steps"}`.
   - `run`'s keys are exactly `{"id", "asked", "state", "outcome", "reason"}`.
   - Each step's keys are exactly the FR-25 set.
8. **Read once, exactly:** after one story request, `factory.calls == [status_command, show_command]`, with both lists spelled out:
   - `["uv", "run", "--project", clone, "python", "-m", "factory", "status", "--json", "--read-only"]`
   - `["uv", "run", "--project", clone, "python", "-m", "factory", "show", "7", "--json", "--read-only"]`

##### Refusals (`tests/test_answers.py`)

- **New rows in the first parametrised table:**
  - `("/api/runs/7/story", 403, REFUSED)`
  - `("/api/runs/7/story?token=S3CRET", 403, REFUSED)`
  - `("/api/runs/7/story?token=s3cret&token=s3cret", 403, REFUSED)`
  - `("/api/runs/99/story?token=s3cret", 404, NO_RUN_99)`
  - `("/api/runs/seven/story?token=s3cret", 404, NO_SUCH_PAGE)`
  - `("/api/runs/7/story/plans?token=s3cret", 404, NO_SUCH_PAGE)`
- **New row in the POST table:** `("/api/runs/7/story?token=s3cret", GOOD, 404, NO_SUCH_PAGE)`.
- The 403 rows already assert `factory.calls == []`.
- In the 99 row, a `show` call would raise in `FakeFactory`, since it holds no record 99, so the row also shows `show` is not run.

These are every refusal the build makes:
- no token or a wrong one
- an unknown run
- a malformed id
- a deeper path
- the wrong method

#### Architect (`docs/backlog.md`)

- **Closes nothing.** The entry "Suggestion: `workbench/review.py` reruns the factory's `uv run` status command and the whole diff on every request, file clicks included; read them once per run choice (or cache briefly) when latency shows." stays open. The story reads `show` once per choice, but the status command and the diff are still run on every request.
- **Adds these tidies:**
  - "A step whose `ended_at` is null in a run that has ended is shown as still going; say that it never finished."
  - "`workbench/story.py` `Stories.story` repeats `Review._run`'s lookup among the recent runs; give `Factory` one `recent_run(id)` that both use."
  - "A `factory show` record missing a key measured on 2026-12-17 gives a server error (see 'A clear reply when the factory command or git fails')."
  - "Rendering a plan's markdown as markdown, safely, rather than as text."
  - "Showing when a run and each step started and ended."

#### Documenter (`CHANGELOG.md`)

Under Unreleased, add: `Reading a run's story: choosing a run shows, beside its files, what was asked, each plan version and how it was settled, the questions and answers, each step's tries with time, cost and smells, and how it ended or what it waits for, read from the factory's own record without its prompts (FR-24 to FR-26).`

#### Left for the operator at merge

Nothing: every document this makes out of date is in a step's scope above.

## How it follows the ideals

- Layers: the factory's JSON shape is read only in `factory.py`; the story's types and plain-word rules live in a new HTTP-free `story.py`; `web.py` alone builds the workbench's JSON; the page only draws what the API gives.
- Readable code: each translation is a small named function (`_plan_from`, `_step_from`, `_smells_found`, `_waiting_from`) with named intermediate values (`oldest_first`, `newest_first`, `found`, `words`), and the derived values are documented properties (`settled`, `result`, `seconds`).
- Python's strengths: frozen dataclasses with properties, `match` routing as already used, `dict.get` for the plain-word table, and `datetime.fromisoformat` rather than hand parsing.
- Parametrised tests: the decision words, step results, smell rule, waiting words and every refusal are each one test with a table of cases.

## How it went

| Step | Attempt | Result |
|------|---------|--------|
| plan | 1 | question |
| plan | 2 | passed |
| baseline | 1 | passed |
| write_tests | 1 | passed |
| red | 1 | passed |
| build | 1 | passed |
| test | 1 | passed |
| propose_breaks | 1 | passed |
| try_breaks | 1 | passed |
| architecture_review | 1 | passed |
| document | 1 | passed |
| review | 1 | passed |
| finish | 1 | passed |

**Outcome: accepted.** the tests pass and the review found the result matches the request, the plan and the ideals

## The review: accept

- The change does what the request asked: GET /api/runs/<id>/story returns the workbench's own JSON of the run's story. It holds what was asked, how the run ended or what it waits for, the plans newest first with how each was settled, the questions with who answered them, and each step's try, result, seconds, cost and smells. It leaves out every prompt, reply, token and unnamed field.
- The factory's show command is run exactly once per story request and the page asks once per choice of a run, as the request required. A test spells out the exact status and show commands.
- The build follows the approved plan file by file: story.py, factory.py, web.py, cli.py and page.html, plus FR-24 to FR-26, the FR-7, FR-16 and FR-21 edits, the README, the CHANGELOG and the backlog entries. The one departure is that the scenario glue imports ask and answered from test_reading_a_runs_changes.py instead of defining them locally. tests/test_reading_the_codebase.py already does this, so it is not held against the change.
- Each of the 11 Then steps in features/reading-a-runs-story.feature asserts what its sentence claims. The 404 and 403 steps check the exact reply body and that the factory's show (or any command) was not run.
- The page draws every word with textContent and never innerHTML, so a plan's markdown and the factory's words are shown as text, as the plan said.
- All 148 tests pass and all 19 breaks were caught, so no test is a smell under FR-185.
- At merge, know this risk, which the architect recorded as a warning in docs/backlog.md: if the slow show reply lands after you have chosen a file, a codebase or another run, the old story is drawn over it. That goes against FR-26's 'until one of its files is chosen'. Fix it soon by drawing the story only if its run is still the one last chosen.

## What changed

Reading a run's story (FR-24 to FR-26) is in place. Choosing a run now shows its story beside its files: what was asked, each plan version newest first with how it was settled, the questions and answers, each step's tries with result, time, cost and any smells, and how the run ended or what it waits for. The workbench reads the factory's show record once per choice of a run, and the story is shown as text only. Runs outside the factory's recent runs get a 404 without running show. The status command and the diff still run on every request, as before; that backlog entry stays open. To see it, start the workbench with `python -m workbench serve --factory <clone>`, choose a run in the left pane, and its story appears where the diff is; choosing one of its files hides it again. The CHANGELOG entry was already present, so this run changed no file. README.md and requirements/specification.md already contain the story text, but they are outside the documentation paths, so I did not edit or check them line by line against the plan. Test facts from the factory: 148 passed in 3.73s (test, attempt 1); 298 test lines added against a budget of 300; 4 lines removed or rewritten; no test file deleted. The factory recorded two lines over 120 characters in the plan's code at attempt 2 (plan_lines_within_length); I could not confirm whether they remain in the built code. Coverage was not measured.

## Smells

Measured by the factory and reported, never a reason a step went back: tidy them at merge or in a later tidy.

- plan (attempt 2), plan_lines_within_length: 2 lines of the plan's code are longer than this codebase's 120, counting indentation (length: start): 123: """How this version was settled, in plain words; a decision ; 128: """What a run waits for, in the factory's own words where it

## What the factory measured

- The tests after the build, as the factory ran them (test, attempt 1): passed. The test command's last line: `148 passed in 3.73s`
- Lines of tests this run added: 298; the codebase's budget for one run: 300, so within it.
- Lines of tests this run removed or rewrote: 4; test files deleted: none. A test cut removes lines: none were cut only if this is 0.
- Smells found: plan (attempt 2), plan_lines_within_length: 2 lines of the plan's code are longer than this codebase's 120, counting indentation (length: start): 123: """How this version was settled, in plain words; a decision ; 128: """What a run waits for, in the factory's own words where it
- Coverage: not measured on this codebase.

## The tests before and after the build

### Before the build

```text
FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF [ 81%]
FFFFFFFFFFFFFFFF                                                         [100%]
=================================== FAILURES ===================================
_ test_a_request_that_cannot_be_answered_is_refused_or_not_found[/-403-body0] __

start = <function start.<locals>.start at 0x7ee21257d640>
factory = <conftest.FakeFactory object at 0x7ee212661400>
codebase = Repo(path=PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_request_that_cannot_be_0/codebase'), branch='factory/7-gre...py': ''}, after={'app/greet.py': "print('hello, world')\n", 'app/farewell.py': "print('goodbye')\n", 'app/old.py': ''})
target = '/', status = 403, body = {'error': 'refused'}

    @pytest.mark.parametrize(("target", "status", "body"), [
        ("/", 403, REFUSED),
        ("/api/runs/7/file?path=app/greet.py", 403, REFUSED),
        ("/api/runs?token=", 403, REFUSED),
        ("/api/runs?token=s3cret&token=s3cret", 403, REFUSED),
        ("/api/runs?token=S3CRET", 403, REFUSED),
        ("/api/runs/99/files?token=s3cret", 404, NO_RUN_99),
        ("/api/runs/99/file?path=app/greet.py&token=s3cret", 404, NO_RUN_99),
        ("/api/runs/seven/files?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/nothing?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/runs/7/file?path=README.md&token=s3cret", 404, {"error": '"README.md" is not among run 7\'s changes'}),
        ("/api/runs/7/file?token=s3cret", 404, {"error": '"" is not among run 7\'s changes'}),
        ("/api/conversation/events", 403, REFUSED),
        ("/api/conversation?token=S3CRET", 403, REFUSED),
        ("/api/conversation/messages?token=s3cret", 404, NO_SUCH_PAGE),  # a GET to the route that takes a POST
        ("/api/codebases", 403, REFUSED),
        (FILE + "{codebase}&path=README.md&token=S3CRET", 403, REFUSED),
        (FILES + "/nowhere&token=s3cret", 404, {"error": NO_CODEBASE.format("/nowhere")}),
        ("/api/codebases/files?token=s3cret", 404, {"error": NO_CODEBASE.format("")}),
        (FILES + "{codebase}/&token=s3cret", 404, {"error": NO_CODEBASE.format("{codebase}/")}),  # not the listed name
        (FILE + "{codebase}&path=app&token=s3cret", 404, {"error": NOT_COMMITTED.format("app")}),  # a folder, not a file
        (FILE + "{codebase}&token=s3cret", 404, {"error": NOT_COMMITTED.format("")}),
        (FILE + "/nowhere&path=README.md&token=s3cret", 404, {"error": NO_CODEBASE.format("/nowhere")}),
        ("/api/runs/7/story", 403, REFUSED),
        ("/api/runs/7/story?token=S3CRET", 403, REFUSED),
        ("/api/runs/7/story?token=s3cret&token=s3cret", 403, REFUSED),
        ("/api/runs/99/story?token=s3cret", 404, NO_RUN_99),  # FakeFactory holds no record 99: running show would raise
        ("/api/runs/seven/story?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/runs/7/story/plans?token=s3cret", 404, NO_SUCH_PAGE),
    ])
    def test_a_request_that_cannot_be_answered_is_refused_or_not_found(start, factory, codebase, target, status, body):
        target = target.format(codebase=quote(str(codebase.path)))
        body = {key: value.format(codebase=codebase.path) for key, value in body.items()}
>       reply = start("s3cret").answer(target)
                ^^^^^^^^^^^^^^^

tests/test_answers.py:47: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

token = 's3cret'

    def start(token: str):
        from workbench.conversation import Conversation
        from workbench.factory import Factory
        from workbench.home import Home
        from workbench.reading import Reading
        from workbench.review import Review
>       from workbench.story import Stories
E       ModuleNotFoundError: No module named 'workbench.story'

tests/conftest.py:120: ModuleNotFoundError
_ test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/7/file?path=app/greet.py-403-body1] _

start = <function start.<locals>.start at 0x7ee2125b9bc0>
factory = <conftest.FakeFactory object at 0x7ee2125d4690>
codebase = Repo(path=PosixPath('/tmp/pytest-of-twillis/pytest-0/test_a_request_that_cannot_be_1/codebase'), branch='factory/7-gre...py': ''}, after={'app/greet.py': "print('hello, world')\n", 'app/farewell.py': "print('goodbye')\n", 'app/old.py': ''})
target = '/api/runs/7/file?path=app/greet.py', status = 403
body = {'error': 'refused'}

    @pytest.mark.parametrize(("target", "status", "body"), [
        ("/", 403, REFUSED),
        ("/api/runs/7/file?path=app/greet.py", 403, REFUSED),
        ("/api/runs?token=", 403, REFUSED),
        ("/api/runs?token=s3cret&token=s3cret", 403, REFUSED),
        ("/api/runs?token=S3CRET", 403, REFUSED),
        ("/api/runs/99/files?token=s3cret", 404, NO_RUN_99),
        ("/api/runs/99/file?path=app/greet.py&token=s3cret", 404, NO_RUN_99),
        ("/api/runs/seven/files?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/nothing?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/runs/7/file?path=README.md&token=s3cret", 404, {"error": '"README.md" is not among run 7\'s changes'}),
        ("/api/runs/7/file?token=s3cret", 404, {"error": '"" is not among run 7\'s changes'}),
        ("/api/conversation/events", 403, REFUSED),
        ("/api/conversation?token=S3CRET", 403, REFUSED),
        ("/api/conversation/messages?token=s3cret", 404, NO_SUCH_PAGE),  # a GET to the route that takes a POST
        ("/api/codebases", 403, REFUSED),
        (FILE + "{codebase}&path=README.md&token=S3CRET", 403, REFUSED),
        (FILES + "/nowhere&token=s3cret", 404, {"error": NO_CODEBASE.format("/nowhere")}),
        ("/api/codebases/files?token=s3cret", 404, {"error": NO_CODEBASE.format("")}),
        (FILES + "{codebase}/&token=s3cret", 404, {"error": NO_CODEBASE.format("{codebase}/")}),  # not the listed name
        (FILE + "{codebase}&path=app&token=s3cret", 404, {"error": NOT_COMMITTED.format("app")}),  # a folder, not a file
        (FILE + "{codebase}&token=s3cret", 404, {"error": NOT_COMMITTED.format("")}),
        (FILE + "/nowhere&path=README.md&token=s3cret", 404, {"error": NO_CODEBASE.format("/nowhere")}),
        ("/api/runs/7/story", 403, REFUSED),
        ("/api/runs/7/story?token=S3CRET", 403, REFUSED),
        ("/api/runs/7/story?token=s3cret&token=s3cret", 403, REFUSED),
        ("/api/runs/99/story?token=s3cret", 404, NO_RUN_99),  # FakeFactory holds no record 99: running show would raise
        ("/api/runs/seven/story?token=s3cret", 404, NO_SUCH_PAGE),
        ("/api/runs/7/story/plans?token=s3cret", 404, NO_SUCH_PAGE),
    ])
    def test_a_request_that_cannot_be_answered_is_refused_or_not_found(start, factory, codebase, target, st
… 4000 lines left out …
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

token = 's3cret'

    def start(token: str):
        from workbench.conversation import Conversation
        from workbench.factory import Factory
        from workbench.home import Home
        from workbench.reading import Reading
        from workbench.review import Review
>       from workbench.story import Stories
E       ModuleNotFoundError: No module named 'workbench.story'

tests/conftest.py:120: ModuleNotFoundError
_ test_the_page_has_a_place_for_the_story_asks_for_it_and_draws_nothing_as_html _

start = <function start.<locals>.start at 0x7ee21224cbf0>

    def test_the_page_has_a_place_for_the_story_asks_for_it_and_draws_nothing_as_html(start):
>       page = start("s3cret").answer("/?token=s3cret").body
               ^^^^^^^^^^^^^^^

tests/test_story.py:102: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 

token = 's3cret'

    def start(token: str):
        from workbench.conversation import Conversation
        from workbench.factory import Factory
        from workbench.home import Home
        from workbench.reading import Reading
        from workbench.review import Review
>       from workbench.story import Stories
E       ModuleNotFoundError: No module named 'workbench.story'

tests/conftest.py:120: ModuleNotFoundError
=========================== short test summary info ============================
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/-403-body0]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/7/file?path=app/greet.py-403-body1]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs?token=-403-body2]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs?token=s3cret&token=s3cret-403-body3]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs?token=S3CRET-403-body4]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/99/files?token=s3cret-404-body5]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/99/file?path=app/greet.py&token=s3cret-404-body6]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/seven/files?token=s3cret-404-body7]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/nothing?token=s3cret-404-body8]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/7/file?path=README.md&token=s3cret-404-body9]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/7/file?token=s3cret-404-body10]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/conversation/events-403-body11]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/conversation?token=S3CRET-403-body12]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/conversation/messages?token=s3cret-404-body13]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/codebases-403-body14]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/codebases/file?codebase={codebase}&path=README.md&token=S3CRET-403-body15]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/codebases/files?codebase=/nowhere&token=s3cret-404-body16]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/codebases/files?token=s3cret-404-body17]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/codebases/files?codebase={codebase}/&token=s3cret-404-body18]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/codebases/file?codebase={codebase}&path=app&token=s3cret-404-body19]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/codebases/file?codebase={codebase}&token=s3cret-404-body20]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/codebases/file?codebase=/nowhere&path=README.md&token=s3cret-404-body21]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/7/story-403-body22]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/7/story?token=S3CRET-403-body23]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/7/story?token=s3cret&token=s3cret-403-body24]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/99/story?token=s3cret-404-body25]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/seven/story?token=s3cret-404-body26]
FAILED tests/test_answers.py::test_a_request_that_cannot_be_answered_is_refused_or_not_found[/api/runs/7/story/plans?token=s3cret-404-body27]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-{"text": "why?", "on_screen": "x"}-400-answer0]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-{"text": "why?", "on_screen": {}}-400-answer1]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-{"text": "why?", "on_screen": {"codebase": "/c"}}-400-answer2]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-{"text": "why?", "on_screen": {"codebase": 7, "path": "a.py"}}-400-answer3]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-{"text": "why?", "on_screen": {"codebase": "/c", "path": ""}}-400-answer4]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-{"text": "why?", "on_screen": {"codebase": "/c", "path": "a.py", "lines": {"first": 5, "last": 3}}}-400-answer5]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-{"text": "why?", "on_screen": {"codebase": "/c", "path": "a.py", "lines": {"first": 0, "last": 2}}}-400-answer6]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-{"text": "why?", "on_screen": {"codebase": "/c", "path": "a.py", "lines": {"first": 3}}}-400-answer7]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-body8-400-answer8]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-{"text": "why?", "on_screen": {"codebase": "/c", "path": "a.py", "lines": [3, 5]}}-400-answer9]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-{"text": " ", "on_screen": {"codebase": "/c", "path": "a.py"}}-400-answer10]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/codebases?token=s3cret-{"text": "what's next?"}-404-answer11]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-not json-400-answer12]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-\xff-400-answer13]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-["hi"]-400-answer14]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-{}-400-answer15]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-{"text": 7}-400-answer16]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/messages?token=s3cret-{"text": "  "}-400-answer17]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/runs?token=s3cret-{"text": "what's next?"}-404-answer18]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/conversation/events?token=s3cret-{"text": "what's next?"}-404-answer19]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/?token=s3cret-{"text": "what's next?"}-404-answer20]
FAILED tests/test_answers.py::test_a_post_that_cannot_be_taken_is_refused[/api/runs/7/story?token=s3cret-{"text": "what's next?"}-404-answer21]
FAILED tests/test_answers.py::test_a_post_that_is_taken_with_nothing_or_no_lines_on_screen[None-entry0]
FAILED tests/test_answers.py::test_a_post_that_is_taken_with_nothing_or_no_lines_on_screen[on_screen1-entry1]
FAILED tests/test_answers.py::test_a_post_that_is_taken_with_nothing_or_no_lines_on_screen[on_screen2-entry2]
FAILED tests/test_answers.py::test_a_second_workbench_on_the_same_home_is_refused
FAILED tests/test_answers.py::test_the_page_loads_the_pinned_monaco_and_passes_its_address_to_no_other_site
FAILED tests/test_answers.py::test_a_file_that_is_not_utf8_is_shown_with_its_bad_bytes_replaced
FAILED tests/test_reading_a_runs_story.py::test_choosing_a_run_shows_how_it_ended_beside_what_it_was_asked
FAILED tests/test_reading_a_runs_story.py::test_the_plan_is_shown_as_it_was_agreed_and_each_version_before_it_with_how_it_was_settled
FAILED tests/test_reading_a_runs_story.py::test_each_question_is_shown_with_its_answer_and_who_answered_it
FAILED tests/test_reading_a_runs_story.py::test_each_step_is_shown_in_order_with_every_try_whether_it_passed_how_long_it_took_and_what_it_cost
FAILED tests/test_reading_a_runs_story.py::test_a_smell_found_by_a_step_is_shown_with_that_step
FAILED tests/test_reading_a_runs_story.py::test_a_run_still_waiting_says_what_it_waits_for
FAILED tests/test_reading_a_runs_story.py::test_a_run_the_factory_does_not_hold_is_not_found
FAILED tests/test_reading_a_runs_story.py::test_only_the_operators_own_browser_with_the_token_is_answered
FAILED tests/test_story.py::test_each_plan_version_says_how_it_was_settled_in_plain_words[pending-proposed, not yet settled]
FAILED tests/test_story.py::test_each_plan_version_says_how_it_was_settled_in_plain_words[agreed-agreed]
FAILED tests/test_story.py::test_each_plan_version_says_how_it_was_settled_in_plain_words[approved-approved]
FAILED tests/test_story.py::test_each_plan_version_says_how_it_was_settled_in_plain_words[revised-sent back]
FAILED tests/test_story.py::test_each_plan_version_says_how_it_was_settled_in_plain_words[stale-replanned, as the codebase had moved on]
FAILED tests/test_story.py::test_each_plan_version_says_how_it_was_settled_in_plain_words[abandoned-abandoned]
FAILED tests/test_story.py::test_each_plan_version_says_how_it_was_settled_in_plain_words[put aside-put aside]
FAILED tests/test_story.py::test_plans_are_shown_newest_first_whatever_order_the_factory_gives
FAILED tests/test_story.py::test_a_step_says_whether_it_passed_failed_or_is_going_and_how_long_it_took[True-2026-12-17T10:00:00Z-2026-12-17T10:00:03Z-passed-3.0]
FAILED tests/test_story.py::test_a_step_says_whether_it_passed_failed_or_is_going_and_how_long_it_took[False-2026-12-17T10:00:00Z-2026-12-17T10:00:03Z-failed-3.0]
FAILED tests/test_story.py::test_a_step_says_whether_it_passed_failed_or_is_going_and_how_long_it_took[False-2026-12-17T10:00:00Z-None-going-None]
FAILED tests/test_story.py::test_a_step_says_whether_it_passed_failed_or_is_going_and_how_long_it_took[False-None-None-going-None]
FAILED tests/test_story.py::test_only_a_check_marked_as_a_smell_that_did_not_pass_is_shown_as_a_smell[True-False-True]
FAILED tests/test_story.py::test_only_a_check_marked_as_a_smell_that_did_not_pass_is_shown_as_a_smell[True-True-False]
FAILED tests/test_story.py::test_only_a_check_marked_as_a_smell_that_did_not_pass_is_shown_as_a_smell[False-False-False]
FAILED tests/test_story.py::test_only_a_check_marked_as_a_smell_that_did_not_pass_is_shown_as_a_smell[False-True-False]
FAILED tests/test_story.py::test_what_a_run_waits_for_is_in_the_factory_s_own_words_where_it_gives_them[None-None]
FAILED tests/test_story.py::test_what_a_run_waits_for_is_in_the_factory_s_own_words_where_it_gives_them[waiting1-shown1]
FAILED tests/test_story.py::test_what_a_run_waits_for_is_in_the_factory_s_own_words_where_it_gives_them[waiting2-shown2]
FAILED tests/test_story.py::test_what_a_run_waits_for_is_in_the_factory_s_own_words_where_it_gives_them[waiting3-shown3]
FAILED tests/test_story.py::test_a_question_not_yet_answered_is_shown_without_an_answer
FAILED tests/test_story.py::test_no_prompt_reply_or_field_the_workbench_does_not_name_reaches_the_reply
FAILED tests/test_story.py::test_a_story_reads_the_status_command_and_the_show_command_once_each
FAILED tests/test_story.py::test_the_page_has_a_place_for_the_story_asks_for_it_and_draws_nothing_as_html
88 failed in 3.01s
```

### After the build

```text
........................................................................ [ 48%]
........................................................................ [ 97%]
....                                                                     [100%]
148 passed in 3.73s
```

## Time and cost

| Step | Attempt | Model | Outcome | Minutes | Cost |
|------|---------|-------|---------|---------|------|
| plan | 1 | standard | question | 1.0 | $0.55 |
| plan | 2 | standard | passed | 4.1 | $1.14 |
| baseline | 1 | - | passed | 0.1 | $0.00 |
| write_tests | 1 | standard | passed | 2.2 | $0.89 |
| red | 1 | - | passed | 0.1 | $0.00 |
| build | 1 | standard | passed | 1.6 | $0.86 |
| test | 1 | - | passed | 0.1 | $0.00 |
| propose_breaks | 1 | standard | passed | 1.0 | $0.43 |
| try_breaks | 1 | - | passed | 1.0 | $0.00 |
| architecture_review | 1 | standard | passed | 0.7 | $0.51 |
| document | 1 | light | passed | 0.3 | $0.01 |
| review | 1 | standard | passed | 0.5 | $0.35 |
| finish | 1 | - | passed | 0.0 | $0.00 |

Total: 12.6 minutes of steps, $4.73.
Waiting for the operator, and between steps: 2.6 minutes.

## Commits on the run's branch

- `321b662 Plan: reading a run's story`
- `d5eb598 Tests: The tests check the story the workbench builds at GET…`
- `bf74bba Build: Built the run story slice per the plan. New workbench/story.py…`
- `8d8e306 Backlog: A cleanly layered slice: the factory's show JSON is read only…`
