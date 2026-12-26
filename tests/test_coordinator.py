"""`tomfactory` opens Claude Code as the coordinator; the operator's own rules live in `operator.md` (FR-186).
`tomfactory --web` opens the operator's workbench for this clone instead (FR-188).

No test starts Claude Code or the workbench: `shutil.which` and `os.execvp` are patched on the launcher, and the
command line it would run is recorded instead.
"""
import os
import re
import sys
import tomllib

import pytest

from factory import config
from tests.drivers.runs import section

CLONE = config.PACKAGE_DIR.parent


def read(path):
    return (CLONE / path).read_text()


def flat(text):
    """`text` with every run of whitespace made one space, so a check does not depend on where lines wrap."""
    return " ".join(text.split())


@pytest.fixture
def launched(monkeypatch):
    from factory import coordinator
    calls = []
    monkeypatch.setattr(coordinator.shutil, "which", lambda program: f"/usr/bin/{program}")
    monkeypatch.setattr(coordinator.os, "execvp", lambda *args: calls.append(args))
    return coordinator, calls


# ---- the launcher ----

@pytest.mark.fr("FR-186")
@pytest.mark.parametrize("words, last_line", [
    ([], "What I want: "),
    (["status"], "What I want: status"),
    (["the", "next", "capability"], "What I want: the next capability"),
])
def test_the_first_prompt_is_the_factory_command_filled_in_with_the_clone_and_the_words(words, last_line):
    from factory.coordinator import first_prompt
    prompt = first_prompt(words)
    assert prompt.splitlines()[-1] == last_line
    assert prompt.startswith("Act as tomfactory's orchestrator")       # no front matter, read as an option
    assert str(CLONE) in prompt
    for left in ("@TOMFACTORY@", "$ARGUMENTS", "argument-hint:"):
        assert left not in prompt, left


@pytest.mark.fr("FR-186")
@pytest.mark.parametrize("argv, command_line", [(["status"], None), (None, ["tomfactory", "status"])])
def test_it_hands_the_terminal_to_claude_code_with_the_prompt_after_a_double_dash(launched, monkeypatch, argv,
                                                                                  command_line):
    coordinator, calls = launched
    if command_line:
        monkeypatch.setattr(sys, "argv", command_line)                   # the installed script calls main()
    here = os.getcwd()
    coordinator.main(argv)
    assert calls == [("claude", ["claude", "--", coordinator.first_prompt(["status"])])]
    assert os.getcwd() == here                                           # Claude Code starts where it was run


@pytest.mark.fr("FR-186")
@pytest.mark.parametrize("broken, named", [
    ("no claude", ("claude", "PATH")),
    ("no command file", ("orchestrator/factory.md",)),
])
def test_it_refuses_naming_why_and_starts_nothing(launched, monkeypatch, tmp_path, capsys, broken, named):
    coordinator, calls = launched
    if broken == "no claude":
        monkeypatch.setattr(coordinator.shutil, "which", lambda program: None)
    else:
        monkeypatch.setattr(coordinator, "COMMAND_FILE", tmp_path / "gone.md")
    assert coordinator.main(["status"]) == 1
    err = capsys.readouterr().err
    assert err.startswith("tomfactory: "), err
    for word in named:
        assert word in err, word
    assert calls == []


@pytest.mark.fr("FR-186")
def test_the_tomfactory_command_is_installed_from_the_project():
    project = tomllib.loads((CLONE / "pyproject.toml").read_text())
    assert project["project"].get("scripts", {}).get("tomfactory") == "factory.coordinator:main"


# ---- the workbench ----

def missing(program):
    """A `which` that finds every program but `program`."""
    return lambda name: None if name == program else f"/usr/bin/{name}"


@pytest.mark.fr("FR-188")
@pytest.mark.parametrize("after, broken", [
    ([], False),
    (["--token", "T"], False),
    (["--home", "/x", "--token", "T"], False),
    ([], True),
], ids=["alone", "token", "order-kept", "without-claude-or-factory-md"])
def test_web_hands_the_terminal_to_the_workbench_for_this_clone_with_the_words_after_it(launched, monkeypatch,
                                                                                         tmp_path, after, broken):
    coordinator, calls = launched
    if broken:                                     # the workbench needs neither Claude Code nor the command file
        monkeypatch.setattr(coordinator.shutil, "which", missing("claude"))
        monkeypatch.setattr(coordinator, "COMMAND_FILE", tmp_path / "gone.md")
    coordinator.main(["--web", *after])
    assert calls == [("tomfactory-workbench",
                      ["tomfactory-workbench", "serve", "--factory", str(CLONE), "--open", *after])]


@pytest.mark.fr("FR-188")
@pytest.mark.parametrize("words", [["status", "--web"], ["the", "--web", "page"]])
def test_web_anywhere_but_first_is_a_word_for_the_coordinator(launched, words):
    coordinator, calls = launched
    coordinator.main(words)
    assert calls == [("claude", ["claude", "--", coordinator.first_prompt(words)])]


@pytest.mark.fr("FR-188")
def test_web_refuses_when_the_workbench_is_not_installed_and_starts_nothing(launched, monkeypatch, capsys):
    coordinator, calls = launched
    monkeypatch.setattr(coordinator.shutil, "which", missing("tomfactory-workbench"))
    assert coordinator.main(["--web"]) == 1
    err = capsys.readouterr().err
    assert err.startswith("tomfactory: "), err
    for word in ("tomfactory-workbench", "installed with tomfactory", "uv tool install --editable ."):
        assert word in err, word
    assert calls == []


@pytest.mark.fr("FR-188")
@pytest.mark.parametrize("says", ["tomfactory --web", "tomfactory-workbench", "installed with tomfactory"])
def test_the_readme_says_how_to_open_the_workbench_and_that_it_is_installed_with_tomfactory(says):
    assert says in flat(section(read("README.md"), "## Start"))


# ---- the playbook and the README ----

@pytest.mark.fr("FR-186")
def test_the_playbook_starts_a_session_by_reading_operator_md_which_wins():
    start = flat(section(read("orchestrator/playbook.md"), "## Start of a session"))
    first = start[start.index("1. "):start.index("2. ")]
    assert "operator.md" in first and "wins" in first, first


@pytest.mark.fr("FR-186")
def test_the_playbook_points_to_operator_md_for_how_to_talk_to_the_operator_and_keeps_no_rules_of_its_own():
    playbook = read("orchestrator/playbook.md")
    assert "## How to talk to him" not in playbook
    assert "present them one at a time" not in flat(playbook)
    pointer = section(playbook, "## How to talk to the operator")
    assert "operator.md" in pointer, pointer


@pytest.mark.fr("FR-186")
def test_the_playbook_speaks_of_the_operator_not_he_him_or_his():
    said = re.findall(r"\b(?:he|him|his)\b", (CLONE / "orchestrator" / "playbook.md").read_text(), re.IGNORECASE)
    assert said == []


@pytest.mark.fr("FR-186")
@pytest.mark.parametrize("says", ["uv tool install --editable .", "tomfactory status", "operator.md"])
def test_the_manual_says_how_to_get_the_command_and_where_the_operators_rules_live(says):
    assert says in flat(section(read("docs/manual.md"), "## Driving it from Claude Code"))


@pytest.mark.fr("FR-186")
def test_the_command_has_the_coordinator_ask_the_cli_for_its_commands_not_read_the_manual_whole():
    """The manual is long (the operator's concern, 2026-12-19): the commands come from `factory --help`, which the code
    writes and so cannot go stale; the manual is searched when a question needs it."""
    command = flat(read("orchestrator/factory.md"))
    assert "factory --help" in command and "never read it whole" in command
