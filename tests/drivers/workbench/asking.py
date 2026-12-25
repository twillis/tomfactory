"""Asking the workbench's app as the page does, and reading its JSON answer."""

import json


def ask(ctx, target):
    ctx["reply"] = ctx["app"].answer(target)
    return ctx["reply"]


def answered(ctx):
    return json.loads(ctx["reply"].body)


def shown_paths(folder):
    paths = [file["path"] for file in folder["files"]]
    return paths + [path for inner in folder["folders"] for path in shown_paths(inner)]
