import json
import os
import uuid

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from tests.drivers.workbench.launching import launched
from tests.drivers.workbench.talking import COMMAND_ARGS, DENIED, TOOL_USE, piece, post, result, send, tool_result

scenarios("talking-to-the-coordinator.feature")


def operator(text):
    return {"kind": "operator", "text": text}


def reply(text="Run 246.", cost=0.01):
    return {"kind": "reply", "text": text, "cost_usd": cost}


@pytest.fixture
def ctx():
    ctx = {"launches": []}
    yield ctx
    for launch in ctx["launches"]:
        launch.app.stop()


def launch(ctx, tmp_path):
    ctx["launch"] = launched(tmp_path)
    ctx["launches"].append(ctx["launch"])


def conversation(ctx):
    shown = ctx["launch"].app.answer("/api/conversation?token=s3cret")
    assert shown.status == 200
    return json.loads(shown.body)


def sends(ctx, text):
    ctx["posted"], ctx["events"] = send(ctx["launch"].app, text)


@given('the workbench is started for a factory with the token "s3cret"')
def _started(ctx, clone, claude, tmp_path, monkeypatch):
    (tmp_path / "started-here").mkdir()
    monkeypatch.chdir(tmp_path / "started-here")
    launch(ctx, tmp_path)


@given('the operator has sent "what\'s next?" and had its reply')
@given('the operator has sent "what\'s next?" and had the reply "Run 246."')
def _had_a_reply(ctx):
    sends(ctx, "what's next?")
    assert ctx["posted"].status == 202


@given('the coordinator is still replying to "what\'s next?"')
def _still_replying(ctx, claude):
    claude.reply_with([piece("Run ")])
    assert post(ctx["launch"].app, "what's next?").status == 202


@given("the workbench has been stopped and started again")
def _restarted(ctx, tmp_path):
    ctx["launch"].app.stop()
    launch(ctx, tmp_path)


@when(parsers.re(r'the operator sends "(?P<text>[^"]+)"'))
def _sends(ctx, text):
    sends(ctx, text)


@when('the operator sends "what\'s next?" and the coordinator replies in two pieces, "Run " and "246."')
def _sends_for_two_pieces(ctx, claude):
    claude.reply_with([piece("Run "), piece("246."), result("Run 246.", 0.01)])
    sends(ctx, "what's next?")


@when('the operator sends "what\'s next?" and the coordinator\'s reply ends having cost $0.04')
def _sends_for_a_cost(ctx, claude):
    claude.reply_with([result("Run 246.", 0.04)])
    sends(ctx, "what's next?")


@when('the operator sends "push it" and the coordinator was refused a command')
def _sends_for_a_refusal(ctx, claude):
    assistant = {"type": "assistant", "message": {"content": [TOOL_USE]}}
    claude.reply_with([assistant, tool_result(True, DENIED), result("Not pushed.", 0.02)])
    sends(ctx, "push it")


@when("the operator opens the workbench again")
def _opens_again(ctx):
    assert ctx["launch"].app.answer("/?token=s3cret").status == 200
    ctx["shown"] = conversation(ctx)


@when("the workbench is stopped")
def _stopped(ctx):
    ctx["launch"].app.stop()


@when(parsers.re(r"the conversation is asked to (?P<what>take a message|show the conversation) (?P<how>.+)"))
def _asked(ctx, what, how):
    query = {"without a token": "", 'with the token "guess"': "?token=guess"}[how]
    app = ctx["launch"].app
    if what == "take a message":
        ctx["reply"] = app.answer("/api/conversation/messages" + query, "POST", b'{"text": "what\'s next?"}')
    else:
        ctx["reply"] = app.answer("/api/conversation" + query)


@then("one coordinator is started, in the folder the workbench was started from")
def _one_started(claude, tmp_path):
    [started] = claude.starts()
    assert os.path.realpath(started["cwd"]) == os.path.realpath(tmp_path / "started-here")
    assert started["args"][:-2] == COMMAND_ARGS and started["args"][-2] == "--session-id"
    uuid.UUID(started["args"][-1])


@then('its first prompt is the factory\'s coordinator command with "what\'s next?" as the words typed')
def _first_prompt(claude, clone):
    prompt = f"Coordinate {clone.resolve()} for: what's next?\n"
    assert claude.received()[0]["message"] == {"type": "user", "message": {"role": "user", "content": prompt}}


@then("the reply is shown in the conversation")
def _reply_shown(ctx):
    assert conversation(ctx) == {"entries": [operator("what's next?"), reply()], "replying": False}


@then("no second coordinator is started")
def _no_second(ctx, claude):
    ctx["launch"].app.stop()  # so a second coordinator, had one been started, has recorded its start
    assert len(claude.starts()) == 1


@then('"approve it" goes to the coordinator already running')
def _same_coordinator(claude):
    [started] = claude.starts()
    message = {"type": "user", "message": {"role": "user", "content": "approve it"}}
    assert claude.received()[1] == {"pid": started["pid"], "message": message}


@then('the page is given "Run " and then "246." before the reply ends')
def _pieces(ctx):
    assert ctx["events"][0] == ("conversation", {"entries": [], "replying": False})
    assert ctx["events"][1:] == [("entry", operator("what's next?")), ("piece", {"text": "Run "}),
                                 ("piece", {"text": "246."}), ("entry", reply())]


@then('the conversation shows "Run 246." once the reply has ended')
def _whole_reply(ctx):
    assert conversation(ctx)["entries"][-1] == reply()


@then("the reply is shown with its cost, $0.04")
def _cost(ctx):
    assert conversation(ctx)["entries"][-1] == reply(cost=0.04)


@then('"and then?" is refused with "the coordinator is still replying"')
def _refused_while_replying(ctx):
    still_replying = {"error": "the coordinator is still replying"}
    assert (ctx["posted"].status, json.loads(ctx["posted"].body)) == (409, still_replying)


@then("nothing more is sent to the coordinator")
def _nothing_more(ctx, claude):
    ctx["launch"].app.stop()  # so the coordinator has recorded everything it was sent
    assert len(claude.received()) == 1


@then('the conversation shows "what\'s next?" and then "Run 246."')
def _shown_again(ctx):
    assert ctx["shown"]["entries"] == [operator("what's next?"), reply()]


@then("the coordinator started carries on the session the conversation began in")
def _carries_on(claude):
    first, second = claude.starts()
    assert second["args"] == [*COMMAND_ARGS, "--resume", first["args"][-1]]
    [carried] = [received for received in claude.received() if received["pid"] == second["pid"]]
    assert carried["message"]["message"]["content"] == "and then?"


@then("the conversation shows that the coordinator was refused that command")
def _refusal_shown(ctx):
    tool = {"kind": "tool", "name": "Bash", "input": {"command": "git push"}}
    entries = [operator("push it"), tool, {"kind": "tool_error", "text": DENIED}, reply("Not pushed.", 0.02)]
    assert conversation(ctx)["entries"] == entries


@then("no coordinator it started is left running")
def _none_left(claude):
    assert claude.starts()
    for started in claude.starts():
        with pytest.raises(ProcessLookupError):
            os.kill(started["pid"], 0)


@then("it is refused, and nothing about the conversation is in the reply")
def _refused(ctx):
    assert (ctx["reply"].status, json.loads(ctx["reply"].body)) == (403, {"error": "refused"})


@then("nothing is sent to the coordinator")
def _nothing_sent(ctx, claude):
    ctx["launch"].app.stop()  # so a coordinator wrongly started has recorded its start
    assert (claude.starts(), claude.received()) == ([], [])


@pytest.mark.fr("WB-12")
def test_a_line_from_the_coordinator_that_is_not_json_is_skipped_and_the_reply_still_ends(start, claude):
    claude.reply_with(["not json", "", piece("Run 246."), result("Run 246.", 0.01)])
    _, events = send(start("s3cret"), "what's next?")
    assert events[-2:] == [("piece", {"text": "Run 246."}), ("entry", reply())]


@pytest.mark.fr("WB-12")
@pytest.mark.fr("WB-15")
def test_each_reply_shows_its_own_cost_though_the_coordinator_reports_its_running_total(ctx, clone, claude, tmp_path):
    claude.reply_with([result("one", 0.04)], [result("two", 0.10)])
    launch(ctx, tmp_path)
    sends(ctx, "first")
    sends(ctx, "second")
    costs = [entry["cost_usd"] for entry in conversation(ctx)["entries"] if entry["kind"] == "reply"]
    assert costs == pytest.approx([0.04, 0.06])
