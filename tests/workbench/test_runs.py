import json
from subprocess import CalledProcessError

import pytest

from tests.drivers.workbench.app import UV_SAYS, FakeFactory
from tests.drivers.workbench.story_records import held_run
from workbench.factory import Factory

NO_DATABASE = "factory: there is no factory database in /tmp/home to read\n"


@pytest.mark.fr("WB-32")
@pytest.mark.fr("WB-6")
@pytest.mark.parametrize(("returncode", "stderr", "lists_none"), [
    (1, NO_DATABASE, True),
    (1, UV_SAYS + NO_DATABASE + "\n", True),              # after uv's lines, with a blank line after it
    (2, NO_DATABASE, False),                              # the words, but not the refusal's exit code
    (1, "factory: the database is locked\n", False),
    (1, "factory: there is no run 3\n", False),           # show's refusal, not status's
    (1, "", False),
])
def test_only_the_refusal_of_a_missing_database_lists_no_runs_and_any_other_failure_is_raised_as_it_was(
        tmp_path, returncode, stderr, lists_none):
    def failing(args):
        raise CalledProcessError(returncode, args, output="", stderr=stderr)

    factory = Factory(tmp_path, run_command=failing)
    if lists_none:
        assert factory.recent_runs() == []
        return
    with pytest.raises(CalledProcessError) as caught:
        factory.recent_runs()
    assert caught.value.returncode == returncode


@pytest.mark.fr("WB-32")
@pytest.mark.parametrize(("route", "error"), [
    ("/api/codebases/runs?codebase=/work/a", 'the factory holds no run on the codebase "/work/a"'),
    ("/api/codebases/file?codebase=/work/a&path=x", 'no codebase "/work/a" among the factory\'s runs'),
])
def test_an_empty_factory_s_codebase_pages_are_not_found(start, factory, route, error):
    factory.runs.clear()
    factory.no_database = True
    reply = start("s3cret").answer(f"{route}&token=s3cret")
    assert (reply.status, json.loads(reply.body)) == (404, {"error": error})


@pytest.mark.fr("WB-3")
@pytest.mark.parametrize(("state", "outcome", "waits_for", "stands"), [
    ("awaiting_approval", None, "paused", "paused"),
    ("working", None, "answers", "waiting for answers"),
    ("planning", None, "agreement", "waiting for agreement"),
    ("awaiting_approval", None, "approval", "waiting for approval"),
    ("working", None, "review", "waiting for review"),     # a `for` the factory adds later, not a failure
    ("ended", "accepted", None, "accepted"),
    ("ended", "rejected", None, "rejected"),
    ("working", None, None, "working"),
    ("queued", None, None, "queued"),
])
def test_a_run_stands_as_what_it_waits_for_else_its_outcome_else_its_state(tmp_path, state, outcome, waits_for,
                                                                         stands):
    waiting = {} if waits_for is None else {4: {"for": waits_for, "says": f"Waiting for {waits_for}."}}
    held = FakeFactory([held_run(4, "/work/a") | {"state": state, "outcome": outcome}], waiting=waiting)
    [run] = Factory(tmp_path, run_command=held).recent_runs()
    assert run.stands == stands
