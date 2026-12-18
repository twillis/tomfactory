import json

import pytest
from pytest_bdd import given, scenarios, then, when
from talking import COMMAND_ARGS, piece, send

scenarios("a-coordinator-that-ends.feature")

ENDS = {"fake": "exit"}  # the fake claude ends at once, as a coordinator that crashed or was killed
OPERATOR = {"kind": "operator", "text": "what's next?"}
ENDED = {"kind": "ended"}


@pytest.fixture
def ctx():
    return {}


def conversation(ctx):
    return json.loads(ctx["app"].answer("/api/conversation?token=s3cret").body)


def sends_and_the_coordinator_ends(ctx, claude):
    claude.reply_with([piece("Run "), ENDS])
    ctx["posted"], ctx["events"] = send(ctx["app"], "what's next?")  # returns once the reply is answered or ended


@given('the workbench is started for a factory with the token "s3cret"')
def _started(ctx, start):
    ctx["app"] = start("s3cret")


@given('the operator has sent "what\'s next?"')
def _has_sent(ctx, claude):
    sends_and_the_coordinator_ends(ctx, claude)


@when("the coordinator ends before its reply is finished")
def _ends(ctx):  # it ended in the step before, after writing "Run "
    assert ctx["posted"].status == 202


@given('the operator has sent "what\'s next?" and the coordinator ended before its reply was finished')
def _has_sent_and_ended(ctx, claude):
    sends_and_the_coordinator_ends(ctx, claude)
    assert ctx["events"][-1] == ("entry", ENDED)


@when('the operator sends "try again"')
def _sends_again(ctx):
    ctx["posted"], ctx["events"] = send(ctx["app"], "try again")


@then("the conversation shows that the coordinator ended before it finished replying")
def _ended_shown(ctx):
    assert ctx["events"][1:] == [("entry", OPERATOR), ("piece", {"text": "Run "}), ("entry", ENDED)]
    assert conversation(ctx)["entries"] == [OPERATOR, ENDED]


@then("the conversation is no longer replying")
def _not_replying(ctx):
    assert conversation(ctx) == {"entries": [OPERATOR, ENDED], "replying": False}


@then("a coordinator is started again, carrying on the session the conversation began in")
def _started_again(ctx, claude):
    assert ctx["posted"].status == 202  # a lock still held would refuse it with 409
    assert ctx["events"][-1][1]["kind"] == "reply"
    first, second = claude.starts()
    assert first["args"][-2] == "--session-id"
    assert second["args"] == [*COMMAND_ARGS, "--resume", first["args"][-1]]


@then('"try again" is sent to it')
def _sent_to_it(claude):
    second = claude.starts()[-1]
    [carried] = [received for received in claude.received() if received["pid"] == second["pid"]]
    assert carried["message"]["message"]["content"] == "try again"
