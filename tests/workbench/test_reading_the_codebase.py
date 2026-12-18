import json
from urllib.parse import quote

import pytest
from conftest import Repo
from pytest_bdd import given, parsers, scenarios, then, when
from talking import send
from test_reading_a_runs_changes import answered, ask, shown_paths, snapshot

scenarios("reading-the-codebase.feature")

GREET = "import sys\n\n\ndef greet(name):\n    return f'hello, {name}'\n"
COMMITTED = {"README.md": "# Greeter\n", "app/greet.py": GREET, "app/util/text.py": "SPACE = ' '\n"}


@pytest.fixture
def codebase(tmp_path):  # overrides conftest's: one commit, on the branch the codebase is on
    repo = Repo(tmp_path / "codebase")
    repo.path.mkdir()
    repo.git("init", "-q", "-b", "main")
    repo.commit(COMMITTED, "base")
    repo.base_commit = repo.git("rev-parse", "HEAD")
    return repo


@pytest.fixture
def ctx():
    return {}


def files_of(ctx, codebase):
    return ask(ctx, f"/api/codebases/files?codebase={quote(str(codebase.path))}&token=s3cret")


def file_of(ctx, codebase, path):
    return ask(ctx, f"/api/codebases/file?codebase={quote(str(codebase.path))}&path={quote(path)}&token=s3cret")


def shown(path):
    return {"name": path.rsplit("/", 1)[-1], "path": path, "change": None}


@given('a codebase whose last commit holds "README.md", "app/greet.py" and "app/util/text.py"')  # the fixture above
@given("the factory's runs include run 7 on that codebase")
def _run_7(factory, codebase):
    assert [(run["id"], run["target"]) for run in factory.runs] == [(7, str(codebase.path))]


@given('the workbench is started for that factory with the token "s3cret"')
def _started(ctx, start):
    ctx["app"] = start("s3cret")


@given("the factory's runs also include run 6 on another codebase, and run 5 on the first one again")
def _more_runs(factory, codebase, tmp_path):
    run_7 = factory.runs[0]
    factory.runs += [run_7 | {"id": 6, "target": str(tmp_path / "other")}, run_7 | {"id": 5}]


@given('the codebase has a file "draft.py" that has not been committed')
def _draft(codebase):
    (codebase.path / "draft.py").write_text("print('draft')\n")


@given('"app/greet.py" has been changed since its last commit, and not committed')
def _changed(codebase):
    (codebase.path / "app" / "greet.py").write_text("print('not yet committed')\n")


@given('the operator is reading lines 3 to 5 of "app/greet.py"')
def _reading_lines(ctx, codebase):
    ctx["on_screen"] = {"codebase": str(codebase.path), "path": "app/greet.py", "lines": {"first": 3, "last": 5}}


@when('the operator opens the workbench with the token "s3cret"')
def _opens(ctx):
    ctx["page"] = ask(ctx, "/?token=s3cret")
    ask(ctx, "/api/codebases?token=s3cret")


@when("the operator chooses the codebase")
def _chooses(ctx, codebase):
    files_of(ctx, codebase)


@when(parsers.parse('the operator chooses the codebase and the file "{path}"'))
def _chooses_a_file(ctx, codebase, path):
    assert files_of(ctx, codebase).status == 200
    file_of(ctx, codebase, path)


@when('the page is asked for the codebase\'s file "../secrets.txt"')
def _asks_outside(ctx, codebase, tmp_path):
    (tmp_path / "secrets.txt").write_text("the secret")
    file_of(ctx, codebase, "../secrets.txt")


@when(parsers.re(r'the operator sends "(?P<text>[^"]+)"'))
def _sends(ctx, text):
    ctx["posted"], _ = send(ctx["app"], text, ctx["on_screen"])


@when('the operator sends "what\'s next?" with no file chosen')
def _sends_with_nothing_on_screen(ctx):
    ctx["posted"], _ = send(ctx["app"], "what's next?")


@when("the operator chooses the codebase and every file in it")
def _reads_everything(ctx, codebase):
    ctx["snapshot"] = snapshot(codebase.path)
    replies = [ask(ctx, "/api/codebases?token=s3cret"), files_of(ctx, codebase)]
    replies += [file_of(ctx, codebase, path) for path in COMMITTED]
    ctx["statuses"] = [reply.status for reply in replies]


@then("two codebases are offered to read, each once")
def _two_codebases(ctx, codebase, tmp_path):
    assert (ctx["reply"].status, answered(ctx)) == (200, {"codebases": [str(codebase.path), str(tmp_path / "other")]})


@then('"README.md" is shown at the top, and "greet.py" under "app", and "text.py" under "app/util"')
@then("the files are those of the codebase's last commit")  # the whole tree, so no other file is shown
def _the_tree(ctx):
    util = {"name": "util", "folders": [], "files": [shown("app/util/text.py")]}
    app = {"name": "app", "folders": [util], "files": [shown("app/greet.py")]}
    tree = {"name": "", "folders": [app], "files": [shown("README.md")]}
    assert (ctx["reply"].status, answered(ctx)) == (200, {"tree": tree})


@then('"draft.py" is not among the files shown')
def _no_draft(ctx):
    assert ctx["reply"].status == 200
    assert "draft.py" not in shown_paths(answered(ctx)["tree"])


@then('the page shows "app/greet.py" as it is in the codebase\'s last commit')
def _as_committed(ctx):
    assert (ctx["reply"].status, answered(ctx)) == (200, {"path": "app/greet.py", "text": GREET})


@then("it is not found, and the reply holds nothing outside the codebase")
def _outside(ctx):
    not_found = {"error": '"../secrets.txt" is not among the codebase\'s files'}
    assert (ctx["reply"].status, answered(ctx)) == (404, not_found)
    assert b"the secret" not in ctx["reply"].body


@then('the coordinator is sent "why is this here?" with the codebase, "app/greet.py" and lines 3 to 5 named')
def _sent_named(claude, clone, codebase):
    naming = f"I am reading lines 3 to 5 of app/greet.py, as last committed in the codebase {codebase.path}."
    [received] = claude.received()
    prompt = f"Coordinate {clone.resolve()} for: {naming}\n\nwhy is this here?\n"
    assert received["message"]["message"]["content"] == prompt


@then('the conversation shows "why is this here?" with "app/greet.py, lines 3 to 5" beside it')
def _shown_beside(ctx):
    entries = json.loads(ask(ctx, "/api/conversation?token=s3cret").body)["entries"]
    assert entries[0] == {"kind": "operator", "text": "why is this here?", "on_screen": ctx["on_screen"]}


@then('the coordinator is sent "what\'s next?" alone')
def _sent_alone(ctx, claude, clone):
    [received] = claude.received()
    assert received["message"]["message"]["content"] == f"Coordinate {clone.resolve()} for: what's next?\n"
    assert json.loads(ctx["posted"].body) == {"entry": {"kind": "operator", "text": "what's next?"}}


@then("the one page offers the runs, the codebases and the conversation together")
def _one_page(ctx):
    assert ctx["page"].status == 200
    for pane in (b'id="runs"', b'id="codebases"', b'id="conversation"'):
        assert pane in ctx["page"].body


@then("the codebase's branches, commits and working files are as they were")
def _unchanged(ctx, codebase):
    assert ctx["statuses"] == [200] * (2 + len(COMMITTED))
    assert snapshot(codebase.path) == ctx["snapshot"]


@pytest.mark.fr("WB-17")
def test_a_codebase_whose_only_run_is_older_than_the_newest_10_is_listed_from_the_factory_s_codebases(
        start, factory, codebase, tmp_path):
    run_7 = factory.runs[0]
    factory.runs[:] = [run_7 | {"id": 1, "target": "/work/old"}] + [run_7 | {"id": n} for n in range(2, 13)]
    reply = start("s3cret").answer("/api/codebases?token=s3cret")
    assert (reply.status, json.loads(reply.body)) == (200, {"codebases": [str(codebase.path), "/work/old"]})
    uv_run = ["uv", "run", "--project", str(tmp_path / "factory"), "python", "-m", "factory"]
    assert factory.calls == [[*uv_run, "codebases", "--json", "--read-only"]]


NOTHING = "nothing on screen"


@pytest.mark.fr("WB-20")
@pytest.mark.parametrize(("lines", "naming"), [
    (NOTHING, ""),
    ((3, 5), "I am reading lines 3 to 5 of app/greet.py, as last committed in the codebase /c.\n\n"),
    ((4, 4), "I am reading line 4 of app/greet.py, as last committed in the codebase /c.\n\n"),
    (None, "I am reading app/greet.py, as last committed in the codebase /c.\n\n"),
])
def test_the_coordinator_is_told_what_is_on_screen_in_plain_words(lines, naming):
    from workbench.on_screen import Lines, OnScreen, told

    on_screen = None if lines == NOTHING else OnScreen("/c", "app/greet.py", lines and Lines(*lines))
    assert told("why?\n", on_screen) == naming + "why?\n"
