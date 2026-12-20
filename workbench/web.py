"""The web layer: the token and the cookie that keeps it, the routes, the JSON replies and the events stream,
adapted to http.server (WB-2, WB-16)."""

import importlib.resources
import json
import queue
import secrets
from dataclasses import dataclass
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlsplit

from workbench.conversation import Conversation, Refused
from workbench.costs import ChangeSize, CodebaseCosts, Costs, RunCost, Trend, Window
from workbench.errors import NotFound
from workbench.factory import Run
from workbench.on_screen import Lines, OnScreen
from workbench.reading import Reading
from workbench.review import Review
from workbench.story import Check, PlanVersion, Question, Stage, Step, StepDetail, Stories, Story, Waiting
from workbench.tree import Folder, TreeFile

HOST = "127.0.0.1"
KEEPALIVE_SECONDS = 15
KEEPALIVE = b": keepalive\n\n"


@dataclass(frozen=True)
class Reply:
    status: int
    content_type: str
    body: bytes
    keep: str | None = None  # the token the browser is to keep (WB-2), or None


@dataclass
class Stream:
    """The conversation's events as server-sent events (WB-14), for as long as the client listens."""

    events: queue.Queue
    conversation: Conversation

    def next_chunk(self, timeout: float) -> bytes:
        try:
            kind, data = self.events.get(timeout=timeout)
        except queue.Empty:
            return KEEPALIVE
        return f"event: {kind}\ndata: {json.dumps(data)}\n\n".encode()

    def close(self) -> None:
        self.conversation.stop_listening(self.events)


def _json_reply(status: int, data: dict) -> Reply:
    return Reply(status, "application/json", json.dumps(data).encode())


REFUSED = _json_reply(403, {"error": "refused"})
NO_SUCH_PAGE = _json_reply(404, {"error": "no such page"})
BAD_MESSAGE = _json_reply(400, {"error": 'a message is a JSON object with its text, as {"text": "..."}'})
BAD_ON_SCREEN = _json_reply(400, {"error": 'what is on screen is {"codebase": "...", "path": "..."}, '
                                           'with "lines": {"first": n, "last": n} if lines are chosen'})


class App:
    def __init__(self, review: Review, reading: Reading, stories: Stories, costs: Costs, conversation: Conversation,
                 token: str):
        self.review = review
        self.reading = reading
        self.stories = stories
        self.costs = costs
        self.conversation = conversation
        self.token = token

    def answer(self, target: str, method: str = "GET", body: bytes = b"",
               kept: str | None = None, fetch_site: str | None = None) -> Reply | Stream:
        """Answer one request. `kept` is this workbench's cookie as the browser sent it, decoded, and `fetch_site`
        the request's Sec-Fetch-Site header; either may be None (WB-2)."""
        url = urlsplit(target)
        query = parse_qs(url.query)
        if not self._has_token(query, kept, fetch_site):
            return REFUSED
        try:
            return self._route(method, url.path, query, body)
        except NotFound as error:
            return _json_reply(404, {"error": str(error)})

    def stop(self) -> None:
        self.conversation.stop()

    def _has_token(self, query: dict[str, list[str]], kept: str | None, fetch_site: str | None) -> bool:
        """The one check every request passes (WB-2). A subclass may tighten it: super() and more conditions."""
        return self._token_in_query(query) or self._token_in_cookie(kept, fetch_site)

    def _token_in_query(self, query: dict[str, list[str]]) -> bool:
        given = query.get("token", [])
        return len(given) == 1 and self._is_token(given[0])

    def _token_in_cookie(self, kept: str | None, fetch_site: str | None) -> bool:
        """The kept token counts only from the workbench's own page or the operator's own reload, typed address or new
        tab: on 127.0.0.1 the browser sends it to every port, and another port's requests come marked same-site."""
        return kept is not None and fetch_site in ("same-origin", "none") and self._is_token(kept)

    def _is_token(self, given: str) -> bool:
        return secrets.compare_digest(given.encode(), self.token.encode())

    def _route(self, method: str, path: str, query: dict[str, list[str]], body: bytes) -> Reply | Stream:
        match (method, path.split("/")):
            case ("GET", ["", ""]):
                return self._page(query)
            case ("GET", ["", "api", "runs"]):
                return self._runs()
            case ("GET", ["", "api", "runs", run_id, "files"]) if run_id.isdigit():
                return self._files(int(run_id))
            case ("GET", ["", "api", "runs", run_id, "file"]) if run_id.isdigit():
                return self._sides(int(run_id), query.get("path", [""])[0])
            case ("GET", ["", "api", "runs", run_id, "story"]) if run_id.isdigit():
                return self._story(int(run_id))
            case ("GET", ["", "api", "runs", run_id, "steps", step_id]) if run_id.isdigit() and step_id.isdigit():
                return self._step(int(run_id), int(step_id))
            case ("GET", ["", "api", "codebases"]):
                return self._codebases()
            case ("GET", ["", "api", "codebases", "files"]):
                return self._codebase_files(query.get("codebase", [""])[0])
            case ("GET", ["", "api", "codebases", "file"]):
                return self._codebase_file(query.get("codebase", [""])[0], query.get("path", [""])[0])
            case ("GET", ["", "api", "codebases", "runs"]):
                return self._codebase_runs(query.get("codebase", [""])[0])
            case ("GET", ["", "api", "costs"]):
                return self._costs()
            case ("GET", ["", "api", "conversation"]):
                return _json_reply(200, self.conversation.state())
            case ("POST", ["", "api", "conversation", "messages"]):
                return self._take_message(body)
            case ("GET", ["", "api", "conversation", "events"]):
                return Stream(self.conversation.listen(), self.conversation)
            case _:
                return NO_SUCH_PAGE

    def _page(self, query: dict[str, list[str]]) -> Reply:
        """The page; opened with the query token, the browser is given the token to keep (WB-2)."""
        page = importlib.resources.files("workbench").joinpath("page.html").read_bytes()
        keep = None
        if self._token_in_query(query):
            keep = self.token
        return Reply(200, "text/html; charset=utf-8", page, keep)

    def _runs(self) -> Reply:
        runs = [_run_json(run) for run in self.review.runs()]
        return _json_reply(200, {"runs": runs})

    def _files(self, run_id: int) -> Reply:
        folder = self.review.files(run_id)
        return _json_reply(200, {"tree": _folder_json(folder)})

    def _sides(self, run_id: int, path: str) -> Reply:
        sides = self.review.sides(run_id, path)
        return _json_reply(200, {"path": sides.path, "before": sides.before, "after": sides.after})

    def _story(self, run_id: int) -> Reply:
        return _json_reply(200, _story_json(self.stories.story(run_id)))

    def _step(self, run_id: int, step_id: int) -> Reply:
        return _json_reply(200, _step_detail_json(self.stories.step(run_id, step_id)))

    def _codebases(self) -> Reply:
        return _json_reply(200, {"codebases": [str(path) for path in self.reading.codebases()]})

    def _codebase_files(self, codebase: str) -> Reply:
        return _json_reply(200, {"tree": _folder_json(self.reading.files(codebase))})

    def _codebase_file(self, codebase: str, path: str) -> Reply:
        found = self.reading.text(codebase, path)
        return _json_reply(200, {"path": found.path, "text": found.text})

    def _codebase_runs(self, codebase: str) -> Reply:
        """Every run the factory holds on one codebase (WB-31), each with what it was asked and the day it began."""
        found = self.review.codebase_runs(codebase)
        runs = [{**_run_json(run), "asked": run.asked, "date": _day_json(run.started_at)} for run in found]
        return _json_reply(200, {"codebase": codebase, "runs": runs})

    def _costs(self) -> Reply:
        codebases =[_codebase_costs_json(costs) for costs in self.costs.by_codebase()]
        return _json_reply(200, {"codebases": codebases})

    def _take_message(self, body: bytes) -> Reply:
        message = _json_object(body)
        text = _message_text(message)
        if text is None:
            return BAD_MESSAGE
        on_screen = None
        given = message.get("on_screen")
        if given is not None:
            on_screen = _on_screen(given)
            if on_screen is None:
                return BAD_ON_SCREEN
        try:
            entry = self.conversation.send(text, on_screen)
        except Refused as refusal:
            return _json_reply(409, {"error": str(refusal)})
        return _json_reply(202, {"entry": entry})


def _run_json(run: Run) -> dict:
    return {"id": run.id, "codebase": str(run.codebase), "branch": run.branch, "state": run.state,
            "outcome": run.outcome, "waiting": _waiting_json(run.waiting), "stands": run.stands}


def _folder_json(folder: Folder) -> dict:
    return {
        "name": folder.name,
        "folders": [_folder_json(subfolder) for subfolder in folder.folders],
        "files": [_file_json(file) for file in folder.files],
    }


def _file_json(file: TreeFile) -> dict:
    change = None
    if file.change is not None:
        change = str(file.change)
    return {"name": file.name, "path": file.path, "change": change}


def _story_json(story: Story) -> dict:
    """The workbench's own JSON of a run's story (WB-25), never the factory's passed through."""
    return {
        "run": {"id": story.run_id, "asked": story.asked, "state": story.state,
                "outcome": story.outcome, "reason": story.reason,
                "target": story.target, "branch": story.branch, "kind": story.kind,
                "attempt_limit": story.attempt_limit,
                "started": _moment_json(story.started_at), "ended": _moment_json(story.ended_at),
                "cost_usd": story.cost_usd},
        "waiting": _waiting_json(story.waiting),
        "plans": [_plan_json(plan) for plan in story.plans],
        "questions": [_question_json(question) for question in story.questions],
        "stages": [_stage_json(stage) for stage in story.stages],
        "steps": [_step_json(step) for step in story.steps],
    }


def _moment_json(moment: datetime | None) -> str | None:
    if moment is None:
        return None
    return moment.isoformat()


def _day_json(moment: datetime | None) -> str | None:
    """A run's day: the UTC day of its moment, as YYYY-MM-DD (WB-29, WB-31)."""
    if moment is None:
        return None
    return moment.astimezone(timezone.utc).date().isoformat()


def _stage_json(stage: Stage) -> dict:
    return {"name": stage.name, "by": stage.by, "group": stage.group, "state": stage.state, "tries": stage.tries}


def _waiting_json(waiting: Waiting | None) -> dict | None:
    if waiting is None:
        return None
    return {"for": waiting.waits_for, "says": waiting.says}


def _plan_json(plan: PlanVersion) -> dict:
    return {"version": plan.version, "settled": plan.settled, "comment": plan.comment, "text": plan.text}


def _question_json(question: Question) -> dict:
    return {"question": question.question, "answer": question.answer, "answered_by": question.answered_by}


def _step_json(step: Step) -> dict:
    return {
        "id": step.id,
        "name": step.name,
        "persona": step.persona,
        "attempt": step.attempt,
        "result": step.result,
        "failure": step.failure,
        "seconds": step.seconds,
        "cost_usd": step.cost_usd,
        "checks": [_check_json(check) for check in step.checks],
        "smells": [_smell_json(check) for check in step.smells],
    }


def _check_json(check: Check) -> dict:
    """A check as the workbench shows it; the factory's output and any other key are left out."""
    return {"name": check.name, "passed": check.passed, "smell": check.smell, "note": check.note}


def _smell_json(check: Check) -> dict:
    return {"name": check.name, "note": check.note}


def _step_detail_json(detail: StepDetail) -> dict:
    """One step in detail (WB-27): its facts, what its agent was asked and what it produced."""
    step = detail.step
    return {
        "id": step.id,
        "name": step.name,
        "persona": step.persona,
        "attempt": step.attempt,
        "result": step.result,
        "seconds": step.seconds,
        "cost_usd": step.cost_usd,
        "failure": step.failure,
        "checks": [_check_json(check) for check in step.checks],
        "asked": detail.asked,
        "produced": detail.produced,
    }


def _codebase_costs_json(costs: CodebaseCosts) -> dict:
    """One codebase's costs (WB-29), built by the workbench and never the factory's JSON passed through."""
    return {
        "codebase": str(costs.codebase),
        "trend": {"per_run": _trend_json(costs.per_run), "per_100_lines": _trend_json(costs.per_100_lines)},
        "runs": [_run_cost_json(run) for run in costs.runs],
    }


def _trend_json(trend: Trend) -> dict:
    return {"recent": _window_json(trend.recent), "earlier": _window_json(trend.earlier)}


def _window_json(window: Window) -> dict:
    return {"runs": window.runs, "valued": window.valued, "median": window.median}


def _run_cost_json(run: RunCost) -> dict:
    return {
        "id": run.id,
        "date": _day_json(run.created_at),
        "kind": run.kind,
        "outcome": run.outcome_or_state,
        "total": run.total,
        "design": run.design,
        "tests_and_build": run.tests_and_build,
        "review_and_docs": run.review_and_docs,
        "lines": _lines_json(run.change_size),
        "per_100_lines": run.per_100_lines,
        "operator_answers": run.operator_answers,
    }


def _lines_json(change_size: ChangeSize | None) -> dict | None:
    """The lines changed (added plus removed) in the code, the tests and the docs; None with no change size."""
    if change_size is None:
        return None
    return {"code": change_size.code.changed, "tests": change_size.tests.changed, "docs": change_size.docs.changed}


def _json_object(body: bytes) -> dict | None:
    """The body as a JSON object, or None if it is not one."""
    try:
        parsed = json.loads(body)
    except ValueError:
        return None
    if not isinstance(parsed, dict):
        return None
    return parsed


def _message_text(message: dict | None) -> str | None:
    """The text of a message, or None if the message is not `{"text": <non-blank string>}`."""
    match message:
        case {"text": str() as text} if text.strip():
            return text
        case _:
            return None


def _on_screen(given) -> OnScreen | None:
    """What a message says is on screen (WB-20), or None if it is not in that shape."""
    match given:
        case {"codebase": str() as codebase, "path": str() as path,
              "lines": {"first": int() as first, "last": int() as last}} if codebase and path and 1 <= first <= last:
            return OnScreen(codebase, path, Lines(first, last))
        case {"codebase": str() as codebase, "path": str() as path} if (
                codebase and path and given.get("lines") is None):
            return OnScreen(codebase, path, None)
        case _:
            return None


def _cookie(header: str | None, name: str) -> str | None:
    """The named cookie's value from a Cookie header, percent-decoded; None if it is not there.

    Read by hand, not with SimpleCookie, which drops every cookie when any other in the header is bare or malformed,
    and cookies from every local program arrive in this header."""
    if header is None:
        return None
    for part in header.split(";"):
        found, _, value = part.strip().partition("=")
        if found == name:
            return unquote(value)
    return None


class WorkbenchServer(ThreadingHTTPServer):
    def __init__(self, app: App, address: tuple[str, int]):
        self.app = app
        super().__init__(address, Handler)
        # The port in the name keeps two workbenches in one browser apart (WB-2).
        self.cookie_name = f"workbench-{self.server_address[1]}"


class Handler(BaseHTTPRequestHandler):
    server: WorkbenchServer

    def do_GET(self) -> None:
        self._send(self._answer("GET"))

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(length)
        self._send(self._answer("POST", body))

    def _answer(self, method: str, body: bytes = b"") -> Reply | Stream:
        """Ask the app, with the request's proofs of access: its kept cookie and its Sec-Fetch-Site (WB-2)."""
        kept = _cookie(self.headers.get("Cookie"), self.server.cookie_name)
        fetch_site = self.headers.get("Sec-Fetch-Site")
        return self.server.app.answer(self.path, method, body, kept=kept, fetch_site=fetch_site)

    def _send(self, reply: Reply | Stream) -> None:
        if isinstance(reply, Stream):
            self._send_stream(reply)
            return
        self.send_response(reply.status)
        self.send_header("Content-Type", reply.content_type)
        self.send_header("Content-Length", str(len(reply.body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        if reply.keep is not None:
            value = quote(reply.keep, safe="")
            self.send_header("Set-Cookie", f"{self.server.cookie_name}={value}; HttpOnly; SameSite=Strict; Path=/")
        self.end_headers()
        self.wfile.write(reply.body)

    def _send_stream(self, stream: Stream) -> None:
        """Send events until the client goes; the keepalive is how a closed browser tab gets noticed."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        try:
            while True:
                self.wfile.write(stream.next_chunk(KEEPALIVE_SECONDS))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            stream.close()

    def log_message(self, format: str, *args) -> None:
        """Log nothing, so the token in the address the page is first opened with is never printed."""


def make_server(app: App, address: tuple[str, int]) -> WorkbenchServer:
    return WorkbenchServer(app, address)
