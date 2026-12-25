import tomllib
from pathlib import Path

import pytest
from pytest_bdd import scenarios, then, when

from tests.drivers.workbench.launching import PAGE, main_calls_as_python_m, start_workbench

scenarios("starting-the-workbench.feature")

PYPROJECT = Path(__file__).parents[2] / "pyproject.toml"     # the codebase's, two folders up


@pytest.fixture
def ctx():
    return {"events": []}


@when("the workbench is installed")
def _installed(ctx):
    with PYPROJECT.open("rb") as file:
        ctx["scripts"] = tomllib.load(file)["project"].get("scripts")


@then('it gives the command "tomfactory-workbench", which starts it as "python -m workbench" does')
def _gives_the_command(ctx, monkeypatch):
    assert ctx["scripts"]["tomfactory-workbench"] == "workbench.cli:main"     # beside tomfactory's own command
    assert main_calls_as_python_m(monkeypatch) == [((), {})]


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
