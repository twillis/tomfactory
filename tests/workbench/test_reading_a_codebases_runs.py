import json
from urllib.parse import quote

import pytest
from cost_records import cost_record
from pytest_bdd import given, parsers, scenarios, then, when
from story_records import run_record
from test_reading_a_runs_changes import answered, ask, shown_paths

scenarios("reading-a-codebases-runs.feature")

RUN_KEYS = {"id", "codebase", "branch", "state", "outcome", "waiting", "stands", "asked", "date"}


def held_run(n, target):
    return {"id": n, "target": target, "branch": f"factory/{n}-change", "base_commit": "0" * 40, "title": f"run {n}",
            "state": "done", "outcome": "accepted", "request": f"Change {n}.\nIn more words.",
            "created_at": f"2026-12-{n:02d}T09:00:00Z"}


def hold_runs(factory, codebase):  # "/work/app" is the codebase; run 1 is the fixture's run, with its whole record
    app = str(codebase.path)
    factory.runs[:] = [held_run(n, app) for n in range(1, 13)] + [held_run(13, "/work/lib")]
    factory.runs[0] |= {"branch": codebase.branch, "base_commit": codebase.base_commit}
    factory.runs[11] |= {"state": "working", "outcome": None}
    factory.records[1] = run_record(1, target=app, base_commit=codebase.base_commit)


def runs_of(ctx, codebase, path, token="&token=s3cret"):
    where = str(codebase.path) if path == "/work/app" else path
    return ask(ctx, f"/api/codebases/runs?codebase={quote(where)}{token}")


@pytest.fixture
def ctx():
    return {}


@given('the factory holds 12 runs on "/work/app", runs 1 to 12, and run 13 on "/work/lib"')
def _held(factory, codebase):
    hold_runs(factory, codebase)


@given(parsers.parse('the workbench is started for that factory with the token "{token}"'))
def _started(ctx, start, token):
    ctx["app"] = start(token)


@when("the operator opens the page")
def _opens(ctx):
    assert ask(ctx, "/?token=s3cret").status == 200
    ask(ctx, "/api/runs?token=s3cret")


@when(parsers.parse('the operator chooses the runs of "{path}"'))
@when(parsers.parse('the operator asks for the runs of "{path}"'))
def _chooses_runs(ctx, codebase, path):
    runs_of(ctx, codebase, path)


@when(parsers.parse('the operator chooses run {n:d} from the runs of "{path}"'))
def _chooses_an_older_run(ctx, codebase, n, path):
    assert runs_of(ctx, codebase, path).status == 200
    assert n in [run["id"] for run in answered(ctx)["runs"]]
    for name, target in [("story", "story?"), ("files", "files?"), ("sides", "file?path=app/greet.py&")]:
        ctx[name] = ask(ctx, f"/api/runs/{n}/{target}token=s3cret")


@when(parsers.parse('the page is asked for the runs of "{path}" without a token'))
def _without_a_token(ctx, codebase, path):
    runs_of(ctx, codebase, path, token="")


@then("the run list shows the newest 10 runs, run 13 first")
def _newest_10(ctx):
    assert [run["id"] for run in answered(ctx)["runs"]] == list(range(13, 3, -1))


@then("it lists all 12 of its runs, run 12 first and run 1 last")
def _all_12(ctx):
    assert ctx["reply"].status == 200
    assert [run["id"] for run in answered(ctx)["runs"]] == list(range(12, 0, -1))


@then("each shows its number, the start of what it was asked, how it ended or how it stands, and the day it began")
def _each_shown(ctx):
    shown = [(run["id"], run["asked"], run["state"], run["outcome"], run["date"]) for run in answered(ctx)["runs"]]
    ended = [(n, f"Change {n}.\nIn more words.", "done", "accepted", f"2026-12-{n:02d}") for n in range(11, 0, -1)]
    assert shown == [(12, "Change 12.\nIn more words.", "working", None, "2026-12-12"), *ended]


@then('run 13, on "/work/lib", is not among them')
def _not_lib(ctx, codebase):
    assert {run["codebase"] for run in answered(ctx)["runs"]} == {str(codebase.path)}


@then("its story is shown, and the files it changed")
def _opened(ctx, codebase):
    assert [ctx[name].status for name in ("story", "files", "sides")] == [200, 200, 200]
    assert json.loads(ctx["story"].body)["run"]["id"] == 1
    assert sorted(shown_paths(json.loads(ctx["files"].body)["tree"])) == ["app/farewell.py", "app/greet.py",
                                                                          "app/old.py"]
    sides = json.loads(ctx["sides"].body)
    assert (sides["before"], sides["after"]) == (codebase.before["app/greet.py"], codebase.after["app/greet.py"])


@then("it is not found, and the reply says no run of the factory's is on that codebase")
def _not_found(ctx):
    nothing = {"error": 'the factory holds no run on the codebase "/work/nothing"'}
    assert (ctx["reply"].status, answered(ctx)) == (404, nothing)


@then("it is refused, and nothing about the factory's runs is in the reply")
def _refused(ctx, factory):
    assert (ctx["reply"].status, answered(ctx)) == (403, {"error": "refused"})
    assert factory.calls == []


@pytest.mark.fr("WB-31")
@pytest.mark.fr("WB-7")
def test_a_codebase_s_runs_are_read_with_status_for_that_codebase_once_and_hold_only_their_named_keys(
        start, factory, codebase, tmp_path):
    hold_runs(factory, codebase)
    reply = start("s3cret").answer(f"/api/codebases/runs?codebase={quote(str(codebase.path))}&token=s3cret")
    uv_run = ["uv", "run", "--project", str(tmp_path / "factory"), "python", "-m", "factory"]
    assert factory.calls == [[*uv_run, "status", "--target", str(codebase.path), "--json", "--read-only"]]
    shown = json.loads(reply.body)
    assert (reply.status, set(shown), shown["codebase"]) == (200, {"codebase", "runs"}, str(codebase.path))
    assert [set(run) for run in shown["runs"]] == [RUN_KEYS] * 12


@pytest.mark.fr("WB-31")
@pytest.mark.fr("WB-29")
@pytest.mark.parametrize(("route", "created_at", "day"), [
    ("/api/codebases/runs", "2026-12-17T23:30:00Z", "2026-12-17"),
    ("/api/codebases/runs", "2026-12-18T01:00:00+05:00", "2026-12-17"),
    ("/api/costs", "2026-12-18T01:00:00+05:00", "2026-12-17"),
])
def test_a_run_s_date_is_the_utc_day_it_began(start, factory, route, created_at, day):
    factory.runs[0]["created_at"] = created_at
    factory.costs = [cost_record(7, "/work/app", 1.0, created_at=created_at)]
    reply = start("s3cret").answer(f"{route}?codebase={quote(factory.runs[0]['target'])}&token=s3cret")
    assert reply.status == 200
    shown = json.loads(reply.body)
    [run] = shown["runs"] if "runs" in shown else shown["codebases"][0]["runs"]
    assert run["date"] == day


@pytest.mark.fr("WB-31")
def test_the_page_has_a_pane_for_a_codebase_s_runs_asks_for_them_and_draws_nothing_as_html(start):
    page = start("s3cret").answer("/?token=s3cret").body.decode()
    assert 'id="codebase-runs"' in page
    [panes] = [line for line in page.splitlines() if "const PANES" in line]
    assert '"codebase-runs"' in panes
    assert "/api/codebases/runs" in page
    assert "innerHTML" not in page
