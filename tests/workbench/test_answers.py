import json
from urllib.parse import quote

import pytest

from tests.drivers.workbench.story_records import run_record, step_record

REFUSED = {"error": "refused"}
NO_RUN_99 = {"error": "the factory holds no run 99"}
NO_SUCH_PAGE = {"error": "no such page"}
NO_CODEBASE = 'no codebase "{}" among the factory\'s runs'
NOT_COMMITTED = '"{}" is not among the codebase\'s files'
FILES, FILE = "/api/codebases/files?codebase=", "/api/codebases/file?codebase="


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
    ("/api/runs/99/story?token=s3cret", 404, NO_RUN_99),  # the fake's show refuses 99 as the factory does: WB-6's 404
    ("/api/runs/seven/story?token=s3cret", 404, NO_SUCH_PAGE),
    ("/api/runs/7/story/plans?token=s3cret", 404, NO_SUCH_PAGE),
    ("/api/costs", 403, REFUSED),
    ("/api/costs?token=S3CRET", 403, REFUSED),
    ("/api/costs?token=s3cret&token=s3cret", 403, REFUSED),
    ("/api/costs/9?token=s3cret", 404, NO_SUCH_PAGE),
])
@pytest.mark.fr("WB-6")
@pytest.mark.fr("WB-16")
def test_a_request_that_cannot_be_answered_is_refused_or_not_found(start, factory, codebase, target, status, body):
    target = target.format(codebase=quote(str(codebase.path)))
    body = {key: value.format(codebase=codebase.path) for key, value in body.items()}
    reply = start("s3cret").answer(target)
    assert (reply.status, json.loads(reply.body)) == (status, body)
    if status == 403:
        assert factory.calls == []


@pytest.mark.fr("WB-2")
@pytest.mark.parametrize(("kept", "fetch_site", "status"), [
    ("s3cret", "same-origin", 200),  # the page's own requests, and a reload
    ("s3cret", "none", 200),  # an address typed, or a new tab
    ("s3cret", "same-site", 403),  # another port on 127.0.0.1
    ("s3cret", "cross-site", 403),
    ("s3cret", None, 403),  # a browser that does not say
    ("S3CRET", "same-origin", 403),
    ("", "same-origin", 403),
    (None, "same-origin", 403),
])
def test_the_kept_token_lets_in_only_the_workbench_s_own_requests(start, factory, kept, fetch_site, status):
    reply = start("s3cret").answer("/api/runs", kept=kept, fetch_site=fetch_site)
    assert reply.status == status
    if status == 403:
        assert (json.loads(reply.body), factory.calls) == (REFUSED, [])


@pytest.mark.fr("WB-2")
@pytest.mark.parametrize(("target", "kept", "fetch_site", "keep"), [
    ("/?token=s3cret", None, None, "s3cret"),
    ("/", "s3cret", "same-origin", None),  # opened again on the cookie: nothing new to keep
    ("/api/runs?token=s3cret", None, None, None),
])
def test_only_the_page_opened_with_the_query_token_gives_the_browser_the_token_to_keep(
        start, target, kept, fetch_site, keep):
    reply = start("s3cret").answer(target, kept=kept, fetch_site=fetch_site)
    assert (reply.status, reply.keep) == (200, keep)


NO_RUN_ON = 'the factory holds no run on the codebase "{}"'
CODEBASE_RUNS = "/api/codebases/runs?token=s3cret&codebase="


@pytest.mark.parametrize(("target", "status", "body", "asked"), [
    ("/api/codebases/runs?codebase=/work/app", 403, REFUSED, False),  # the token is checked first
    ("/api/codebases/runs?token=s3cret", 404, {"error": NO_RUN_ON.format("")}, False),
    (CODEBASE_RUNS, 404, {"error": NO_RUN_ON.format("")}, False),
    (CODEBASE_RUNS + "work/app", 404, {"error": NO_RUN_ON.format("work/app")}, False),  # not an absolute path
    (CODEBASE_RUNS + "--limit", 404, {"error": NO_RUN_ON.format("--limit")}, False),  # never passed on as an option
    (CODEBASE_RUNS + "/nowhere", 404, {"error": NO_RUN_ON.format("/nowhere")}, True),
])
@pytest.mark.fr("WB-31")
@pytest.mark.fr("WB-2")
def test_a_codebase_s_runs_are_refused_without_the_token_and_not_found_without_an_absolute_held_path(
        start, factory, target, status, body, asked):
    reply = start("s3cret").answer(target)
    assert (reply.status, json.loads(reply.body)) == (status, body)
    assert bool(factory.calls) == asked


MESSAGES = "/api/conversation/messages?token=s3cret"
BAD_MESSAGE = {"error": 'a message is a JSON object with its text, as {"text": "..."}'}
GOOD = b'{"text": "what\'s next?"}'
BAD_ON_SCREEN = {"error": 'what is on screen is {"codebase": "...", "path": "..."}, '
                          'with "lines": {"first": n, "last": n} if lines are chosen'}
SCREEN = {"codebase": "/c", "path": "a.py"}


def why(on_screen, text="why?"):
    return json.dumps({"text": text, "on_screen": on_screen}).encode()


@pytest.mark.parametrize(("target", "body", "status", "answer"), [
    (MESSAGES, why("x"), 400, BAD_ON_SCREEN),
    (MESSAGES, why({}), 400, BAD_ON_SCREEN),
    (MESSAGES, why({"codebase": "/c"}), 400, BAD_ON_SCREEN),
    (MESSAGES, why({"codebase": 7, "path": "a.py"}), 400, BAD_ON_SCREEN),
    (MESSAGES, why({"codebase": "/c", "path": ""}), 400, BAD_ON_SCREEN),
    (MESSAGES, why(SCREEN | {"lines": {"first": 5, "last": 3}}), 400, BAD_ON_SCREEN),
    (MESSAGES, why(SCREEN | {"lines": {"first": 0, "last": 2}}), 400, BAD_ON_SCREEN),
    (MESSAGES, why(SCREEN | {"lines": {"first": 3}}), 400, BAD_ON_SCREEN),
    (MESSAGES, why(SCREEN | {"lines": {"first": "3", "last": 5}}), 400, BAD_ON_SCREEN),
    (MESSAGES, why(SCREEN | {"lines": [3, 5]}), 400, BAD_ON_SCREEN),
    (MESSAGES, why(SCREEN, text=" "), 400, BAD_MESSAGE),  # the text is checked first
    ("/api/codebases?token=s3cret", GOOD, 404, NO_SUCH_PAGE),
    (MESSAGES, b"not json", 400, BAD_MESSAGE),
    (MESSAGES, b"\xff", 400, BAD_MESSAGE),
    (MESSAGES, b'["hi"]', 400, BAD_MESSAGE),
    (MESSAGES, b"{}", 400, BAD_MESSAGE),
    (MESSAGES, b'{"text": 7}', 400, BAD_MESSAGE),
    (MESSAGES, b'{"text": "  "}', 400, BAD_MESSAGE),
    ("/api/runs?token=s3cret", GOOD, 404, NO_SUCH_PAGE),
    ("/api/conversation/events?token=s3cret", GOOD, 404, NO_SUCH_PAGE),
    ("/?token=s3cret", GOOD, 404, NO_SUCH_PAGE),
    ("/api/runs/7/story?token=s3cret", GOOD, 404, NO_SUCH_PAGE),
    ("/api/costs?token=s3cret", GOOD, 404, NO_SUCH_PAGE),
])
@pytest.mark.fr("WB-13")
@pytest.mark.fr("WB-20")
def test_a_post_that_cannot_be_taken_is_refused(start, claude, tmp_path, target, body, status, answer):
    app = start("s3cret")
    reply = app.answer(target, "POST", body)
    app.stop()  # so a coordinator wrongly started has recorded its start
    assert (reply.status, json.loads(reply.body)) == (status, answer)
    assert claude.starts() == []
    assert not (tmp_path / "home" / "conversation.json").exists()


STEP_70 = "/api/runs/7/steps/70?token=s3cret"


@pytest.mark.fr("WB-27")
@pytest.mark.parametrize(("method", "target", "status", "body"), [
    ("GET", "/api/runs/7/steps/70", 403, REFUSED),
    ("GET", "/api/runs/7/steps/70?token=S3CRET", 403, REFUSED),
    ("GET", "/api/runs/7/steps/70?token=s3cret&token=s3cret", 403, REFUSED),
    ("GET", "/api/runs/99/steps/70?token=s3cret", 404, NO_RUN_99),  # the fake's show refuses 99 as the factory does
    ("GET", "/api/runs/seven/steps/70?token=s3cret", 404, NO_SUCH_PAGE),
    ("GET", "/api/runs/7/steps/seventy?token=s3cret", 404, NO_SUCH_PAGE),
    ("GET", "/api/runs/7/steps?token=s3cret", 404, NO_SUCH_PAGE),
    ("GET", "/api/runs/7/steps/70/asked?token=s3cret", 404, NO_SUCH_PAGE),
    ("POST", STEP_70, 404, NO_SUCH_PAGE),
])
def test_the_step_route_answers_step_70_and_refuses_or_does_not_find_every_other_ask(
        start, factory, method, target, status, body):
    factory.records[7] = run_record(7)
    factory.records[7]["steps"] = [step_record("build", 1, True, None, None, None, step_id=70)]
    app = start("s3cret")
    reply = app.answer(target, method, GOOD if method == "POST" else b"")
    assert (reply.status, json.loads(reply.body)) == (status, body)
    if status == 403:
        assert factory.calls == []
    assert app.answer(STEP_70).status == 200  # the route is there: the same workbench answers step 70 with the token


@pytest.mark.fr("WB-20")
@pytest.mark.parametrize(("on_screen", "entry"), [
    (None, {"kind": "operator", "text": "why?"}),
    (SCREEN | {"lines": None}, {"kind": "operator", "text": "why?", "on_screen": SCREEN | {"lines": None}}),
    (SCREEN, {"kind": "operator", "text": "why?", "on_screen": SCREEN | {"lines": None}}),
])
def test_a_post_that_is_taken_with_nothing_or_no_lines_on_screen(start, claude, on_screen, entry):
    reply = start("s3cret").answer(MESSAGES, "POST", why(on_screen))
    assert (reply.status, json.loads(reply.body)) == (202, {"entry": entry})


@pytest.mark.fr("WB-9")
def test_a_second_workbench_on_the_same_home_is_refused(start, claude):
    first, second = start("s3cret"), start("s3cret")
    taken = first.answer(MESSAGES, "POST", GOOD)
    refused = second.answer(MESSAGES, "POST", b'{"text": "and then?"}')
    first.stop()
    second.stop()
    assert taken.status == 202
    another = {"error": "another workbench is talking to the coordinator"}
    assert (refused.status, json.loads(refused.body)) == (409, another)
    assert len(claude.starts()) == 1


@pytest.mark.fr("WB-8")
def test_the_page_loads_the_pinned_monaco_and_passes_its_address_to_no_other_site(start):
    page = start("s3cret").answer("/?token=s3cret")
    assert page.status == 200
    assert b"https://cdn.jsdelivr.net/npm/monaco-editor@0.52.2/min/vs" in page.body
    assert b'<meta name="referrer" content="no-referrer">' in page.body


@pytest.mark.fr("WB-5")
@pytest.mark.fr("WB-19")
def test_a_file_that_is_not_utf8_is_shown_with_its_bad_bytes_replaced(start, codebase):
    codebase.git("checkout", "-q", codebase.branch)
    codebase.commit({"app/logo.bin": b"\xffok"}, "a binary file")
    codebase.git("checkout", "-q", "main")
    reply = start("s3cret").answer("/api/runs/7/file?path=app/logo.bin&token=s3cret")
    assert (reply.status, json.loads(reply.body)) == (200, {"path": "app/logo.bin", "before": "", "after": "\ufffdok"})
