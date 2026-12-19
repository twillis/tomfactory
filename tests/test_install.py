"""`./install.sh` installs the factory one step at a time, asking first, or every step with -y (FR-196).

It is run against stand-ins: uv, git, claude and bubblewrap are small scripts that write down how they were called,
so what is tested is the installer's own behaviour (what it asks, what it does, what it refuses), never uv's.
"""
import subprocess

import pytest

from factory import config

CLONE = config.PACKAGE_DIR.parent
TOOLS = ("sh", "cp", "mkdir", "dirname", "uname", "sed", "cat")      # what the scripts themselves use


@pytest.fixture
def install(tmp_path):
    """Run the installer with `args` and `answers` typed in; `absent` leaves those programs out of the PATH.
    Returns (exit code, what it printed, the stand-ins' calls, the home it installed into)."""
    def run(args=(), answers="", absent=(), operator=None):
        bin_dir, home = tmp_path / "bin", tmp_path / "home"
        bin_dir.mkdir(exist_ok=True)
        home.mkdir(exist_ok=True)
        log = tmp_path / "calls.txt"
        for tool in TOOLS:
            found = subprocess.run(["sh", "-c", f"command -v {tool}"], capture_output=True, text=True).stdout.strip()
            (bin_dir / tool).symlink_to(found)
        for program in ("uv", "git", "claude", "bwrap"):
            if program not in absent:
                stand_in = bin_dir / program
                said = f'[ "$*" = "tool dir --bin" ] && echo {bin_dir} && exit 0\n' if program == "uv" else ""
                stand_in.write_text(f'#!/bin/sh\n{said}echo "{program} $*" >> {log}\n')
                stand_in.chmod(0o755)
        if operator is not None:
            (home / ".tomfactory").mkdir()
            (home / ".tomfactory" / "operator.md").write_text(operator)
        done = subprocess.run([str(CLONE / "install.sh"), *args], input=answers, capture_output=True, text=True,
                              env={"PATH": str(bin_dir), "HOME": str(home)}, timeout=60)
        calls = log.read_text().splitlines() if log.exists() else []
        return done.returncode, done.stdout + done.stderr, calls, home
    return run


INSTALLED = "uv tool install --quiet --editable --force ."
CHECKED = "uv run --quiet python -m factory doctor"


@pytest.mark.fr("FR-196")
@pytest.mark.parametrize("args", [["-y"], ["--yes"]])
def test_yes_does_every_step_without_asking(install, args):
    code, said, calls, home = install(args)
    assert code == 0 and "Go ahead?" not in said
    assert INSTALLED in calls and CHECKED in calls
    assert (home / ".claude" / "commands" / "factory.md").is_file()
    assert (home / ".tomfactory" / "operator.md").read_text().startswith("# My own rules for the coordinator")


@pytest.mark.fr("FR-196")
def test_each_step_says_what_and_why_and_asks_and_a_skipped_one_is_named_at_the_end(install):
    code, said, calls, _ = install(answers="n\ny\ny\ny\n")
    assert code == 0 and said.count("Go ahead?") == 4 and said.count("  Why: ") == 5
    assert INSTALLED not in calls and CHECKED in calls        # the commands skipped, the check done
    assert "Skipped, and what that means:\n  - the commands: run the factory as: uv run --project" in said


@pytest.mark.fr("FR-196")
def test_all_of_them_stops_asking(install):
    code, said, calls, _ = install(answers="a\n")
    assert code == 0 and said.count("Go ahead?") == 1 and INSTALLED in calls and CHECKED in calls


@pytest.mark.fr("FR-196")
def test_no_answer_does_nothing_more_and_says_how_to_do_it_all(install):
    code, said, calls, _ = install(answers="")
    assert code == 1 and "./install.sh -y" in said and calls == []


@pytest.mark.fr("FR-196")
@pytest.mark.parametrize("absent, says", [(("bwrap",), "sudo apt install bubblewrap"),
                                          (("uv", "claude"), "https://astral.sh/uv/install.sh")])
def test_what_it_cannot_install_is_named_with_its_command_and_nothing_is_done(install, absent, says):
    code, said, calls, home = install(["-y"], absent=absent)
    assert code == 1 and says in said and calls == [] and not (home / ".tomfactory").exists()


@pytest.mark.fr("FR-196")
def test_your_own_rules_file_is_never_overwritten(install):
    code, said, _, home = install(["-y"], operator="mine\n")
    assert code == 0 and (home / ".tomfactory" / "operator.md").read_text() == "mine\n" and "left as it is" in said


@pytest.mark.fr("FR-196")
def test_anything_but_yes_is_refused_as_usage(install):
    code, said, calls, _ = install(["--please"])
    assert code == 2 and "usage" in said and calls == []
