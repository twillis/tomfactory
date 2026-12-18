"""The command line: tomfactory-workbench (or python -m workbench) serve --factory <clone> [--token T] [--home <folder>]
[--open] (WB-1, WB-9, WB-23)."""

import argparse
import secrets
import webbrowser
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from workbench.conversation import Conversation
from workbench.costs import Costs
from workbench.factory import Factory
from workbench.home import Home
from workbench.reading import Reading
from workbench.review import Review
from workbench.story import Stories
from workbench.web import HOST, App, make_server


@dataclass(frozen=True)
class Launch:
    address: tuple[str, int]
    token: str
    app: App
    opens_browser: bool


def prepare(argv: list[str]) -> Launch:
    """Read the arguments and build what serving needs, without opening a socket, a browser or a coordinator."""
    parser = argparse.ArgumentParser(prog="workbench")
    commands = parser.add_subparsers(dest="command", required=True)
    serve = commands.add_parser("serve", help="serve the workbench page on this machine")
    serve.add_argument("--factory", type=Path, required=True, help="the path to a tomfactory clone")
    serve.add_argument("--token", default=None, help="the page's token (fresh if not given)")
    serve.add_argument("--home", type=Path, default=Path.home() / ".tomfactory" / "workbench",
                       help="where the workbench keeps the conversation")
    serve.add_argument("--open", action="store_true", help="open the page in the browser once it is listening")
    args = parser.parse_args(argv)

    token = args.token or secrets.token_urlsafe(16)
    factory = Factory(args.factory)
    conversation = Conversation(factory, Home(args.home), workdir=Path.cwd())
    app = App(Review(factory), Reading(factory), Stories(factory), Costs(factory), conversation, token)
    return Launch(address=(HOST, 0), token=token, app=app, opens_browser=args.open)


def main(argv: list[str] | None = None, open_in_browser: Callable[[str], object] = webbrowser.open) -> None:
    launch = prepare(argv)
    server = make_server(launch.app, launch.address)  # bound and listening once this returns
    port = server.server_address[1]
    page = f"http://{HOST}:{port}/?token={launch.token}"
    print(f"The workbench is at {page}", flush=True)
    try:
        if launch.opens_browser:
            open_in_browser(page)  # what it returns (whether a browser was found) is ignored: the address is printed
        server.serve_forever()
    finally:
        launch.app.stop()
