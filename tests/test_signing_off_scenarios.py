"""Glue of features/signing-off-scenarios.feature (run 291); markers in tests/scenario_requirements.py's SCENARIOS."""
import datetime
import json

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from factory import cli, operations, records
from factory.operations import Refused
from factory.store import open_store
from factory.workspace import Workspace
from tests.conftest import aligned_round, blob_of, commit_files, git, script
from tests.test_dialogue import not_driven, start
from tests.test_sign_offs import CHANGED, F, GREET, RECORD, codebase, signed, written

FEATURE = "signing-off-scenarios.feature"
scenarios(FEATURE)


@given("a codebase with a feature file of two scenarios, one with examples")
def _two_scenarios(ctx, tmp_path):
    ctx["target"] = codebase(tmp_path, {F: GREET})


@when("the orchestrator asks the factory for the feature as Markdown")
def _asks(ctx, capsys):
    assert cli.main(["scenarios", F, "--target", str(ctx["target"])]) == 0
    ctx["shown"] = capsys.readouterr().out.splitlines()


@then("each scenario is a numbered bold title with its Given, When and Then lines as bullets")
def _numbered(ctx):
    shown = ctx["shown"]
    for line in ("**1. Hello**", "- Given a visitor", "- When they arrive", "- Then they are greeted",
                 "**2. Named**", "- Given a visitor called `<name>`", "- Then they see `<greeting>`"):
        assert line in shown, shown
    assert shown.index("**1. Hello**") < shown.index("- Then they are greeted") < shown.index("**2. Named**")


@then("the examples are shown as a list")
def _examples(ctx):
    assert "- name: Ann; greeting: Hello Ann" in ctx["shown"] and "- name: Bo; greeting: Hi Bo" in ctx["shown"]


@given("a feature shown to the operator as Markdown")
def _shown(ctx, tmp_path):
    from factory import feature_markdown
    ctx["target"] = written(codebase(tmp_path), {F: GREET})        # written, not yet committed
    ctx["fingerprint"] = operations.scenarios(F, ctx["target"])["fingerprint"]
    ctx["markdown"] = feature_markdown.markdown(GREET)


@when("the orchestrator records the operator's sign-off, in the operator's words")
def _records(ctx):
    ctx["signed"] = operations.sign_off(F, ctx["target"], "Yes, build it", ctx["fingerprint"])


@then("the codebase holds a record of the feature's exact text, the Markdown shown, the operator's words and when")
def _held(ctx):
    [entry] = json.loads((ctx["target"] / RECORD).read_text())
    assert (entry["blob"], entry["words"], entry["shown"]) == (blob_of(GREET), "Yes, build it",
                                                               ctx["markdown"].splitlines())
    assert "T" in entry["signed_off"] and datetime.datetime.fromisoformat(entry["signed_off"])


@then("the record is committed with the feature")
def _committed(ctx):
    target = ctx["target"]
    assert ctx["signed"]["commit"] == git(target, "rev-parse", "HEAD")
    assert set(git(target, "show", "--name-only", "--format=", "HEAD").split()) == {F, RECORD}
    assert git(target, "log", "-1", "--format=%an") == "tomfactory"
    assert git(target, "status", "--porcelain") == ""          # nothing of either left uncommitted


@given(parsers.re(r"a codebase with a feature (?P<state>that was never signed off|changed since it was signed off)"))
def _a_feature(ctx, state):
    ctx["state"] = state


@when(parsers.re(r"a run is (?P<moment>requested|approved)"))
def _a_run(ctx, home, fake_notify, tmp_path, monkeypatch, moment):     # home first, so the run and the Then share it
    changed = ctx["state"].startswith("changed")
    target = codebase(tmp_path, {F: GREET, RECORD: signed} if changed else {},
                      **({"cycle": "sprint"} if moment == "approved" else {}))
    if moment == "approved":            # a dialogue's plan agreed, then main moves before approval
        run, _ = start(target, aligned_round())
        operations.agree(run.id)
        ctx["run"], ctx["checkout"] = run, Workspace.of(run).head()
    else:
        monkeypatch.setattr(operations, "launch", not_driven)
    commit_files(target, {F: CHANGED if changed else GREET})
    with pytest.raises(Refused) as refused:     # the refusal itself, not only that the run still waits (run 290)
        operations.approve(ctx["run"].id) if moment == "approved" else operations.request("Add a greeting", target)
    ctx["refused"], ctx["moment"] = str(refused.value), moment


@then("it is refused, naming the feature and why")
def _refused(ctx, home):
    assert f"{F}: {ctx['state'].removeprefix('that was ')}" in ctx["refused"], ctx["refused"]
    store = open_store(home)
    if ctx["moment"] == "requested":
        assert store.query("runs") == []                # a refused request records nothing
        return
    run = store.get("runs", ctx["run"].id)              # still waiting, undecided, on its base and checkout
    assert (run.state, run.base_commit) == ("awaiting_approval", ctx["run"].base_commit)
    assert records.current_plan(store, run.id).decision == "agreed"
    assert Workspace.of(run).head() == ctx["checkout"]


@given("a codebase whose every feature is signed off as it stands")
def _all_signed(ctx, tmp_path):
    target = ctx["target"] = written(codebase(tmp_path), {F: GREET, "features/part.feature": CHANGED})
    for name in (F, "features/part.feature"):
        operations.sign_off(name, target, "Yes", operations.scenarios(name, target)["fingerprint"])


@when("a run is requested and approved")
def _requested_and_approved(ctx, cycle):
    ctx["run"] = cycle(script(), target=ctx["target"])[0]


@then("it builds")
def _builds(ctx):
    assert ctx["run"].outcome == "accepted", ctx["run"].reason
