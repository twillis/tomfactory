import runpy
import tomllib
from pathlib import Path
from types import SimpleNamespace

import pytest
from pytest_bdd import scenarios, then, when

from workbench import cli

scenarios("starting-the-workbench.feature")

PAGE = "http://127.0.0.1:54321/?token=s3cret"
PYPROJECT = Path(__file__).parents[2] / "pyproject.toml"     # the codebase's, two folders up


@pytest.fixture
def ctx():
    return {"events": []}


def start_workbench(ctx, tmp_path, monkeypatch, *extra, opener=None):
    def make_server(app, address):  # stands in for binding: no socket is opened and serving returns at once
        ctx["events"].append("listening")
        return SimpleNamespace(server_address=("127.0.0.1", 54321), serve_forever=lambda *args, **kwargs: None)

    monkeypatch.setattr(cli, "make_server", make_server)
    argv = ["serve", "--factory", str(tmp_path / "factory"), "--token", "s3cret", "--home", str(tmp_path / "home")]
    cli.main([*argv, *extra], open_in_browser=opener or (lambda page: ctx["events"].append(("opened", page))))


@when("the workbench is installed")
def _installed(ctx):
    with PYPROJECT.open("rb") as file:
        ctx["scripts"] = tomllib.load(file)["project"].get("scripts")


@then('it gives the command "tomfactory-workbench", which starts it as "python -m workbench" does')
def _gives_the_command(ctx, monkeypatch):
    assert ctx["scripts"]["tomfactory-workbench"] == "workbench.cli:main"     # beside tomfactory's own command
    calls = []
    monkeypatch.setattr(cli, "main", lambda *args, **kwargs: calls.append((args, kwargs)))
    runpy.run_module("workbench", run_name="__main__")  # only the harness: what is checked is workbench/__main__.py
    assert calls == [((), {})]


@when('the workbench is started with "--open"')
def _started_with_open(ctx, tmp_path, monkeypatch, capsys):  # capsys is requested here so it captures what main prints
    start_workbench(ctx, tmp_path, monkeypatch, "--open")


@when('the workbench is started without "--open"')
def _started_without_open(ctx, tmp_path, monkeypatch, capsys):  # as above: capsys must be active before main prints
    start_workbench(ctx, tmp_path, monkeypatch)


@then("the browser is asked to open the page's address, with its token, once the workbench is listening")
def _browser_asked(ctx, capsys):
    assert ctx["events"] == ["listening", ("opened", PAGE)]  # the order is "once listening"; one entry is "once"
    assert capsys.readouterr().out == f"The workbench is at {PAGE}\n"  # printed with --open too (WB-23)


@then("the browser is not asked to open anything")
def _browser_not_asked(ctx):
    assert ctx["events"] == ["listening"]


@then("the page's address, with its token, is printed as before")
def _printed(capsys):
    assert capsys.readouterr().out == f"The workbench is at {PAGE}\n"


@pytest.mark.fr("WB-23")
def test_an_opener_that_fails_still_stops_the_workbench_and_the_address_was_printed(tmp_path, monkeypatch, capsys):
    stopped = []
    monkeypatch.setattr(cli.App, "stop", lambda self: stopped.append(self))

    def opener(page):
        raise OSError("no browser")

    with pytest.raises(OSError, match="no browser"):
        start_workbench({"events": []}, tmp_path, monkeypatch, "--open", opener=opener)
    assert len(stopped) == 1
    assert capsys.readouterr().out == f"The workbench is at {PAGE}\n"
