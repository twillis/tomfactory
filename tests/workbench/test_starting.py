import pytest
from types import SimpleNamespace


@pytest.mark.fr("WB-2")
def test_the_token_is_the_one_given_or_else_fresh_at_each_start(tmp_path):
    from workbench.cli import prepare

    argv = ["serve", "--factory", str(tmp_path / "factory"), "--home", str(tmp_path / "home")]
    first, second = prepare(argv).token, prepare(argv).token
    assert first and second and first != second
    given = prepare([*argv, "--token", "s3cret"])
    assert given.token == "s3cret"
    assert given.app.answer("/api/nothing?token=s3cret").status == 404


@pytest.mark.fr("WB-1")
def test_starting_prints_the_address_with_the_bound_port_and_the_token(tmp_path, monkeypatch, capsys):
    from tests.drivers.workbench.launching import serve_args
    from workbench import cli, web

    addresses = []

    def make_server(app, address):  # stands in for binding: no socket is opened and serving returns at once
        addresses.append(address)
        return SimpleNamespace(server_address=("127.0.0.1", 54321), serve_forever=lambda *args, **kwargs: None)

    monkeypatch.setattr(web, "make_server", make_server)
    monkeypatch.setattr(cli, "make_server", make_server, raising=False)
    cli.main(serve_args(tmp_path))
    assert addresses == [("127.0.0.1", 0)]
    assert capsys.readouterr().out == "The workbench is at http://127.0.0.1:54321/?token=s3cret\n"


@pytest.mark.fr("WB-23")
def test_an_opener_that_fails_still_stops_the_workbench_and_the_address_was_printed(tmp_path, monkeypatch, capsys):
    from tests.drivers.workbench.launching import PAGE, start_workbench
    from workbench import cli

    stopped = []
    monkeypatch.setattr(cli.App, "stop", lambda self: stopped.append(self))

    def opener(page):
        raise OSError("no browser")

    with pytest.raises(OSError, match="no browser"):
        start_workbench({"events": []}, tmp_path, monkeypatch, "--open", opener=opener)
    assert len(stopped) == 1
    assert capsys.readouterr().out == f"The workbench is at {PAGE}\n"
