"""The workbench's steps over HTTP: its app asked in process, as the page asks it. Brought into glue by a star import,
which alone carries a pytest-bdd step."""

from pytest_bdd import given, parsers


@given(parsers.parse('the workbench is started for a factory with the token "{token}"'))
@given(parsers.parse('the workbench is started for that factory with the token "{token}"'))
def _started(ctx, start, token):
    ctx["app"] = start(token)
