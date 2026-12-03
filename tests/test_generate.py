"""A codebase's own generate command (FR-171): named in its committed settings, run by the factory, contained, after an
agent step whose own change touched one of its inputs; what it writes is judged by FR-170's guard and committed with
the step's work; and every step that can write is told of it.

Whole runs through the fake agent, on a scratch codebase whose generator reads spec.txt and writes out/spec.sql.
"""
import sys

import pytest

from factory import checks, config, driver, records, sandbox
from tests.conftest import BUILD, CODE, git, names, record, script

GEN = ("import pathlib, sys\n"
       "spec = pathlib.Path('spec.txt').read_text().strip()\n"
       "if spec == 'bad':\n"
       "    print('bad spec')\n"
       "    sys.exit(1)\n"
       "pathlib.Path('out').mkdir(exist_ok=True)\n"
       "pathlib.Path('out/spec.sql').write_text(f'-- {spec}\\n')\n")
STRAY = GEN + "pathlib.Path('stray.txt').write_text('stray\\n')\n"     # also writes outside its outputs

# The default settings, with every generate_ line left out, so a test's own are the only ones.
PLAIN = "".join(line + "\n" for line in config.DEFAULT_FACTORY_TOML.splitlines() if not line.startswith("generate_"))
NAMED = 'generate_command = "python gen.py"\ngenerate_inputs = ["spec.txt"]\ngenerate_outputs = ["out/"]\n'


def codebase(gen=GEN, settings=NAMED):
    """The scratch codebase's committed files: its generator, its input, and its settings."""
    return {"gen.py": gen, "spec.txt": "first\n", ".factory.toml": PLAIN + settings}


def build(edits):
    """The happy build, also making these edits."""
    return dict(BUILD, files={"hello.py": CODE, **edits})


def events(store, run, kind):
    return [e for e in records.events_after(store, run.id, limit=5000) if e.kind == kind]


def on_branch(target, run):
    return git(target, "ls-tree", "-r", "--name-only", run.branch).split()


# ---- the settings ----

@pytest.mark.fr("FR-171")
@pytest.mark.parametrize("lines, refused", [
    ('generate_command = "python gen.py"\ngenerate_outputs = ["out/"]\n', "generate_inputs"),
    ('generate_command = "python gen.py"\ngenerate_inputs = ["spec.txt"]\n', "generate_outputs"),
    (NAMED, None),
    ("", None),                                                         # none set: no generator
])
def test_a_generate_command_needs_its_inputs_and_its_outputs(target, lines, refused):
    (target / ".factory.toml").write_text(lines)
    git(target, "commit", "-q", "-am", "settings")
    commit = git(target, "rev-parse", "HEAD")
    if refused:
        with pytest.raises(config.ConfigError, match=f"needs {refused}"):
            config.read_target_config(target, commit)
        return
    settings = config.read_target_config(target, commit)
    read = (settings.generate_command, settings.generate_inputs, settings.generate_outputs)
    assert read == (("python gen.py", ("spec.txt",), ("out/",)) if lines else ("", (), ()))
    if lines:
        assert config.generate_argv(settings) == [sys.executable, "gen.py"]


# ---- when it runs, and what becomes of what it writes ----

@pytest.mark.fr("FR-171")
@pytest.mark.parametrize("edits, generated", [
    # An input changed; the builder also edits a file under the outputs by hand: ruling "a", 2026-12-02.
    ({"spec.txt": "second\n", "out/hand.sql": "-- by hand\n"}, ["out/spec.sql"]),
    ({}, None),                                                         # no input changed: it does not run
])
def test_the_generator_runs_after_a_step_that_changed_an_input_and_only_then(cycle, edits, generated):
    run, _, store, target = cycle(script(build=build(edits)), files=codebase())
    assert run.outcome == "accepted", run.reason
    settings = config.read_target_config(target, run.base_commit)
    assert settings.generate_command == "python gen.py"                 # named, whether it ran or not
    ran = [c for c in record(store, run, "build").checks if c["name"] == "generate"]
    said = events(store, run, "generated")
    if generated is None:
        assert ran == [] and said == []
        assert not any(name.startswith("out/") for name in on_branch(target, run))
        return
    assert [c["passed"] for c in ran] == [True]
    assert [(e.payload["exit_code"], sorted(e.payload["files"])) for e in said] == [(0, generated)]  # its own only
    built = git(target, "log", "--format=", "--name-only", "--grep=^Build: ", f"{run.base_commit}..{run.branch}")
    assert {"out/spec.sql", "hello.py", "out/hand.sql", "spec.txt"} <= set(built.split())
    assert git(target, "show", f"{run.branch}:out/spec.sql") == "-- second"
    assert git(target, "show", f"{run.branch}:out/hand.sql") == "-- by hand"     # the hand edit stands


# ---- refusals ----

@pytest.mark.fr("FR-171")
def test_a_generator_that_writes_outside_its_outputs_has_the_step_undone(cycle):
    run, _, store, _ = cycle(script(build=build({"spec.txt": "second\n"})), files=codebase(STRAY))
    assert run.outcome == "needs-me" and record(store, run, "build").failure == "guard"
    assert "stray.txt" in run.reason and "may change its generate_outputs only" in run.reason
    assert "stray.txt" in events(store, run, "guard")[0].payload["files"]
    assert git(run.workspace, "status", "--porcelain") == ""             # back at its last commit


@pytest.mark.fr("FR-171")
def test_a_generator_that_fails_sends_the_step_back_told_what_it_printed(cycle):
    attempts = [build({"spec.txt": "bad\n"}), build({"spec.txt": "good\n"})]
    run, fake, store, target = cycle(script(build=attempts), files=codebase())
    assert run.outcome == "accepted", run.reason
    assert names(store, run)[4:7] == ["build", "build", "test"]
    assert record(store, run, "build", 0).failure == "check"
    assert [e.payload["exit_code"] for e in events(store, run, "generated")] == [1, 0]
    assert "bad spec" not in fake.calls[2]["prompt"] and "bad spec" in fake.calls[3]["prompt"]
    assert git(target, "show", f"{run.branch}:out/spec.sql") == "-- good"


@pytest.mark.fr("FR-171")
def test_a_generator_that_cannot_be_contained_is_not_run_and_the_step_fails(cycle, monkeypatch):
    def uncontained(ctx):
        raise sandbox.Unavailable("no sandbox on this machine")
    monkeypatch.setattr(checks, "run_generator", uncontained)
    run, _, store, target = cycle(script(build=build({"spec.txt": "second\n"})), files=codebase())
    built = record(store, run, "build")
    assert run.outcome == "needs-me" and built.failure == "error"
    assert "contained" in run.reason                                   # the driver's words, not the exception's
    assert "changes_allowed" in [c["name"] for c in built.checks]       # the step's own change was still judged
    assert not any(name.startswith("out/") for name in on_branch(target, run))
    assert git(run.workspace, "ls-files", "--others", "--", "out") == ""       # nothing generated, even uncommitted


# ---- the agents are told ----

@pytest.mark.fr("FR-171")
@pytest.mark.parametrize("settings", [NAMED, ""])
def test_every_step_that_can_write_is_told_of_the_generator_where_there_is_one(cycle, settings):
    run, fake, _, _ = cycle(script(), files=codebase(settings=settings))
    writers = [call["prompt"] for call in fake.calls if call["capabilities"] == "read+edit"]
    assert len(writers) == 5                    # the planner, test writer, builder, architect and documenter
    fragment = (config.PROMPTS_DIR / "fragments" / "generating.md").read_text()
    own = max(driver.PLACEHOLDER.split(fragment)[::2], key=len).strip()      # the fragment's own words
    for prompt in writers:
        told = [said in prompt for said in ("python gen.py", "spec.txt", "out/", "by hand", own)]
        assert told == [bool(settings)] * 5, prompt[-1500:]
