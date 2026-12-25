"""Starting the workbench as its command does (`workbench.cli`)."""

import runpy
from types import SimpleNamespace

from workbench import cli

PAGE = "http://127.0.0.1:54321/?token=s3cret"


def serve_args(tmp_path, token="s3cret") -> list[str]:
    """The command line serving the factory clone at `tmp_path`/factory, with its home at `tmp_path`/home."""
    return ["serve", "--factory", str(tmp_path / "factory"), "--token", token, "--home", str(tmp_path / "home")]


def launched(tmp_path):
    """The workbench prepared from `serve_args(tmp_path)`, as its command prepares it, not yet listening."""
    return cli.prepare(serve_args(tmp_path))


def start_workbench(ctx, tmp_path, monkeypatch, *extra, opener=None):
    def make_server(app, address):  # stands in for binding: no socket is opened and serving returns at once
        ctx["events"].append("listening")
        return SimpleNamespace(server_address=("127.0.0.1", 54321), serve_forever=lambda *args, **kwargs: None)

    monkeypatch.setattr(cli, "make_server", make_server)
    opened = opener or (lambda page: ctx["events"].append(("opened", page)))
    cli.main([*serve_args(tmp_path), *extra], open_in_browser=opened)


def main_calls_as_python_m(monkeypatch) -> list:
    """The calls `cli.main` gets when the workbench is run as `python -m workbench`, each as (args, kwargs)."""
    calls = []
    monkeypatch.setattr(cli, "main", lambda *args, **kwargs: calls.append((args, kwargs)))
    runpy.run_module("workbench", run_name="__main__")  # only the harness: what is checked is workbench/__main__.py
    return calls
