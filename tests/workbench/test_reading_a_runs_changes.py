import json
from urllib.parse import quote

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

scenarios("reading-a-runs-changes.feature")


@pytest.fixture
def ctx():
    return {}


def ask(ctx, target):
    ctx["reply"] = ctx["app"].answer(target)
    return ctx["reply"]


def answered(ctx):
    return json.loads(ctx["reply"].body)


def snapshot(root):
    return {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}


def shown_paths(folder):
    paths = [file["path"] for file in folder["files"]]
    return paths + [path for inner in folder["folders"] for path in shown_paths(inner)]


@given('a codebase whose factory run 7 changed "app/greet.py", added "app/farewell.py" and deleted "app/old.py"')
def _a_codebase(codebase, factory):
    assert [run["id"] for run in factory.runs] == [7]


@given(parsers.parse('the workbench is started for that factory with the token "{token}"'))
def _started(ctx, start, token):
    ctx["app"] = start(token)


@given("the factory also has run 6, which ended accepted")
def _run_6(factory, tmp_path):
    factory.runs.insert(0, {"id": 6, "target": str(tmp_path / "other"), "branch": "factory/6-older",
                            "base_commit": "0" * 40, "state": "done", "outcome": "accepted",
                            "request": "An older change.", "created_at": "2026-12-16T09:00:00Z"})


@given("run 7's branch has been deleted from the codebase")
def _branch_deleted(codebase):
    codebase.git("branch", "-D", codebase.branch)


@when(parsers.parse('the operator opens the workbench with the token "{token}"'))
def _opens(ctx, token):
    page = ask(ctx, f"/?token={token}")
    assert (page.status, page.content_type) == (200, "text/html; charset=utf-8")
    ask(ctx, f"/api/runs?token={token}")


@when("the operator chooses run 7")
def _chooses_run_7(ctx):
    ask(ctx, "/api/runs/7/files?token=s3cret")


@when(parsers.parse('the operator chooses run 7 and the file "{path}"'))
def _chooses_a_file(ctx, path):
    ctx["path"] = path
    ask(ctx, f"/api/runs/7/file?path={quote(path)}&token=s3cret")


@when(parsers.re(r"the page is asked for (?P<what>the run list|run 7's files) (?P<how>.+)"))
def _asked_without_the_token(ctx, what, how):
    path = {"the run list": "/api/runs", "run 7's files": "/api/runs/7/files"}[what]
    ask(ctx, path + {"without a token": "", 'with the token "guess"': "?token=guess"}[how])


@when("the workbench is started")
def _launched(ctx, tmp_path):
    from workbench.cli import prepare

    argv = ["serve", "--factory", str(tmp_path / "factory"), "--token", "s3cret", "--home", str(tmp_path / "home")]
    ctx["launch"] = prepare(argv)


@when("the operator opens the workbench, chooses run 7 and every file it changed")
def _reviews_everything(ctx, codebase, tmp_path):
    records = tmp_path / "factory" / "home"
    records.mkdir(parents=True)
    (records / "factory.db").write_bytes(b"the factory's records")
    ctx["snapshot"] = snapshot(codebase.path)
    ctx["factory_snapshot"] = snapshot(tmp_path / "factory")
    targets = ["/?token=s3cret", "/api/runs?token=s3cret", "/api/runs/7/files?token=s3cret"]
    targets += [f"/api/runs/7/file?path={quote(path)}&token=s3cret" for path in sorted(codebase.after)]
    ctx["statuses"] = [ask(ctx, target).status for target in targets]


@then("the runs are listed newest first: run 7, then run 6")
def _newest_first(ctx):
    assert [run["id"] for run in answered(ctx)["runs"]] == [7, 6]


@then("each run shows its number, its codebase, its state and its outcome")
def _each_run_shown(ctx, codebase, tmp_path):
    shown = [(run["id"], run["codebase"], run["state"], run["outcome"]) for run in answered(ctx)["runs"]]
    assert shown == [(7, str(codebase.path), "done", "accepted"), (6, str(tmp_path / "other"), "done", "accepted")]


@then('the files are shown under the folder "app": "farewell.py" added, "greet.py" changed and "old.py" deleted')
def _the_tree(ctx):
    assert ctx["reply"].status == 200
    [app] = answered(ctx)["tree"]["folders"]
    assert app == {"name": "app", "folders": [], "files": [
        {"name": "farewell.py", "path": "app/farewell.py", "change": "added"},
        {"name": "greet.py", "path": "app/greet.py", "change": "changed"},
        {"name": "old.py", "path": "app/old.py", "change": "deleted"},
    ]}


@then("the files are those the run's branch changed since the commit the run started from")
def _not_main_s_changes(ctx):  # main changed README.md after the run started; it must not be shown
    assert sorted(shown_paths(answered(ctx)["tree"])) == ["app/farewell.py", "app/greet.py", "app/old.py"]


@then(parsers.parse('the page shows "{path}" as it was at the commit the run started from'))
def _before(ctx, codebase, path):
    assert (ctx["reply"].status, answered(ctx)["path"], answered(ctx)["before"]) == (200, path, codebase.before[path])


@then(parsers.parse('beside it "{path}" as it is at the tip of the run\'s branch'))
def _after(ctx, codebase, path):
    assert answered(ctx)["after"] == codebase.after[path]


@then(parsers.parse("the side {side} is empty"))
def _empty_side(ctx, codebase, side):
    path = ctx["path"]
    assert answered(ctx)[side] == ""
    assert answered(ctx) == {"path": path, "before": codebase.before[path], "after": codebase.after[path]}


@then(parsers.parse("the page says {message}"))
def _says(ctx, message):
    assert (ctx["reply"].status, answered(ctx)) == (404, {"error": message})


@then("no files are shown")
def _no_files(ctx):
    assert "tree" not in answered(ctx)


@then("it is refused, and nothing about the factory's runs is in the reply")
def _refused(ctx, factory):
    assert (ctx["reply"].status, answered(ctx)) == (403, {"error": "refused"})
    assert factory.calls == []


@then("it listens on 127.0.0.1, never on every address")
def _listens_here(ctx):
    assert ctx["launch"].address == ("127.0.0.1", 0)


@then("the codebase's branches, commits and working files are as they were")
def _codebase_unchanged(ctx, codebase):
    assert ctx["statuses"] == [200] * 6
    assert snapshot(codebase.path) == ctx["snapshot"]


@then("the factory's records are as they were")
def _factory_only_read(ctx, factory, tmp_path):
    clone = str(tmp_path / "factory")
    uv_run = ["uv", "run", "--project", clone, "python", "-m", "factory"]
    reads = [[*uv_run, "status", "--json", "--read-only"], [*uv_run, "show", "7", "--json", "--read-only"]]
    assert factory.calls and all(call in reads for call in factory.calls)
    assert snapshot(tmp_path / "factory") == ctx["factory_snapshot"]
