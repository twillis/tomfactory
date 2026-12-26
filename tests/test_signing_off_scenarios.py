"""Glue of features/signing-off-scenarios.feature (run 291); markers in tests/scenario_requirements.py's SCENARIOS."""
import datetime
import json

from pytest_bdd import given, parsers, scenarios, then, when

from tests.drivers.runs import (agree, aligned_round, approve, blob_of, checkout_head, command, commit_files,
                                current_decision, git, hand_to_no_driver, refusal, request, run_ended, run_standing,
                                runs_recorded, script, start)
from tests.drivers.sign_offs import (CHANGED, F, GREET, RECORD, codebase, fingerprint, markdown, sign_off, signed,
                                     written)

FEATURE = "signing-off-scenarios.feature"
scenarios(FEATURE)


@given("a codebase with a feature file of two scenarios, one with examples")
def _two_scenarios(ctx, tmp_path):
    ctx["target"] = codebase(tmp_path, {F: GREET})


@when("the orchestrator asks the factory for the feature as Markdown")
def _asks(ctx, capsys):
    code, out = command(["scenarios", F, "--target", str(ctx["target"])], capsys)
    assert code == 0
    ctx["shown"] = out.splitlines()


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
    ctx["target"] = written(codebase(tmp_path), {F: GREET})        # written, not yet committed
    ctx["fingerprint"] = fingerprint(F, ctx["target"])
    ctx["markdown"] = markdown(GREET)


@when("the orchestrator records the operator's sign-off, in the operator's words")
def _records(ctx):
    ctx["signed"] = sign_off(F, ctx["target"], "Yes, build it", ctx["fingerprint"])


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
        agree(run.id)
        ctx["run"], ctx["checkout"], ctx["base"] = run, checkout_head(home, run.id), run_standing(home, run.id)[1]
    else:
        hand_to_no_driver(monkeypatch)
    commit_files(target, {F: CHANGED if changed else GREET})
    # the refusal itself, not only that the run still waits (run 290)
    ctx["refused"] = refusal(lambda: approve(ctx["run"].id) if moment == "approved"
                             else request("Add a greeting", target))
    ctx["moment"] = moment


@then("it is refused, naming the feature and why")
def _refused(ctx, home):
    assert f"{F}: {ctx['state'].removeprefix('that was ')}" in ctx["refused"], ctx["refused"]
    if ctx["moment"] == "requested":
        assert runs_recorded(home) == 0                 # a refused request records nothing
        return
    run_id = ctx["run"].id                              # still waiting, undecided, on its base and checkout
    assert run_standing(home, run_id) == ("awaiting_approval", ctx["base"])
    assert current_decision(home, run_id) == "agreed"
    assert checkout_head(home, run_id) == ctx["checkout"]


@given("a codebase whose every feature is signed off as it stands")
def _all_signed(ctx, tmp_path):
    target = ctx["target"] = written(codebase(tmp_path), {F: GREET, "features/part.feature": CHANGED})
    for name in (F, "features/part.feature"):
        sign_off(name, target, "Yes", fingerprint(name, target))


@when("a run is requested and approved")
def _requested_and_approved(ctx, cycle):
    ctx["run"] = cycle(script(), target=ctx["target"])[0]


@then("it builds")
def _builds(ctx, home):
    ended = run_ended(home, ctx["run"].id)
    assert ended.outcome == "accepted", ended.reason
