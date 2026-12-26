"""Shared fixtures, and the rule that every test names the requirement it covers (constitution S8). The scripted run's
names (the scratch codebases, the speakers' and steps' replies, driving a run) live in tests/drivers/runs.py."""
import pathlib
import re
import shutil

collect_ignore_glob = ["fixtures/*"]     # files copied into target codebases, not the factory's tests

import pytest

from factory import config, own_files, sandbox
from factory.store import open_store
from tests import scenario_requirements
from tests.drivers.runs import commit_files, git, make_target, to_the_end, use_monkeypatch
from tests.fake_agent import FakeAgent


@pytest.fixture(autouse=True)
def _keep_monkeypatch(monkeypatch, tmp_path_factory):
    """Also gives every test a factory home of its own, so no test reads or writes the operator's (`home` sets
    its own over it); contained, the operator's home is read-only, and 221 tests failed run 180's baseline."""
    use_monkeypatch(monkeypatch)
    monkeypatch.setenv("TOMFACTORY_HOME", str(tmp_path_factory.mktemp("factory-home")))
    if sandbox.already_contained():     # contained, git has no identity of the operator's; the lowest-ranked config
        identity = tmp_path_factory.mktemp("git") / "config"
        identity.write_text("[user]\n\tname = Test Operator\n\temail = operator@example.invalid\n")
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(identity))


@pytest.fixture(autouse=True)
def _no_plugins_in_the_fake_codebases_pytest(monkeypatch):
    """A fake codebase's test command is pytest, on the factory's own Python, and every test that drives a run starts
    it, contained, several times. Pytest loads every plugin installed beside it, and LangGraph's dependencies install
    two (langsmith's, anyio's): 0.62 s to start an empty pytest, against 0.13 s without them, which doubled the suite
    (2026-12-10). The fake codebases use no plugin, so their pytest loads none. Contained already (the suite run by a
    factory run), the command is not wrapped again and inherits this environment, so the setting is put there; not
    contained, the sandbox clears the environment, so it is added to what the sandbox passes in. A real codebase's
    runs are untouched."""
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")
    wrap = sandbox._wrap

    def without_plugins(*args, **kwargs):
        wrapped = wrap(*args, **kwargs)
        cut = wrapped.index("--")
        return [*wrapped[:cut], "--setenv", "PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1", *wrapped[cut:]]

    monkeypatch.setattr(sandbox, "_wrap", without_plugins)


ROOT =pathlib.Path(__file__).resolve().parent.parent


def requirements() -> set[str]:
    """Every functional requirement, across every feature's specification, which share one numbering (FR-nnn); and
    the workbench's, in its own (WB-n, specs/workbench/specification.md, since it joined on 2026-12-18)."""
    found = set()
    for spec in (ROOT / "specs").glob("*/spec.md"):
        found |= set(re.findall(r"^- \*\*(FR-\d{3})\*\*:", spec.read_text(), re.M))
    workbench = (ROOT / "specs" / "workbench" / "specification.md").read_text()
    return found | set(re.findall(r"^- \*\*(WB-\d+)\.", workbench, re.M))


@pytest.hookimpl(tryfirst=True)         # before -m and -k deselect anything
def pytest_collection_modifyitems(config, items):
    """The gate for constitution S8, over the tests pytest actually collected.

    Every test names the requirement it covers; and, when the whole suite is collected,
    every requirement is named by at least one test. Each scenario's glue is marked first, from its table
    (tests/scenario_requirements.py), so a glue file run alone is marked as in the whole suite.
    """
    scenario_requirements.place(items)
    unmarked = [item.nodeid for item in items if item.get_closest_marker("fr") is None]
    if unmarked:
        raise pytest.UsageError(
            "every test must carry @pytest.mark.fr(\"FR-nnn\") (or \"WB-n\"); unmarked:\n  " + "\n  ".join(unmarked))
    whole = all(pathlib.Path(arg).resolve() in (ROOT, ROOT / "tests") for arg in config.args)
    named = {marker.args[0] for item in items for marker in item.iter_markers("fr")}
    missing = sorted(requirements() - named)
    if whole and missing:
        raise pytest.UsageError("these requirements are named by no test: " + ", ".join(missing))


def merged(target, run):
    """Merge an accepted run's branch into its codebase, as the operator does; the next queued request waits for it
    (FR-161)."""
    git(target, "merge", "-q", "--no-ff", "-m", f"merge run {run.id}", run.branch)


@pytest.fixture
def home(tmp_path, monkeypatch):
    """A temporary factory home directory, set as TOMFACTORY_HOME."""
    path = tmp_path / "home"
    path.mkdir()
    monkeypatch.setenv("TOMFACTORY_HOME", str(path))
    return path


def on_the_plain_cycle(target):
    """A codebase init-target made, moved from the sprint cycle it starts on to the plain one, for a test of the
    plain cycle. Returns the target."""
    return commit_files(target, {".factory.toml": config.DEFAULT_FACTORY_TOML})


def tree(path):
    """Every file under a directory with its bytes, ignoring git's own folder."""
    return {str(f.relative_to(path)): f.read_bytes()
            for f in sorted(path.rglob("*")) if f.is_file() and ".git" not in f.relative_to(path).parts}


@pytest.fixture
def target(tmp_path):
    """A temporary target codebase: a git repository with a committed .factory.toml."""
    return make_target(tmp_path / "target")


GUIDE = "# Building an app\n\nCall make_app(settings).\n"    # the framework's guide


@pytest.fixture
def framework(tmp_path):
    """The codebase the target is built on, beside it: docs, a README and source."""
    other = tmp_path / "framework"
    other.mkdir()
    git(other, "init", "-q", "-b", "main")
    return commit_files(other, {"docs/guide.md": GUIDE, "README.md": "# framework\n", "framework/core.py": "x = 1\n"})


@pytest.fixture
def fake_notify(monkeypatch):
    """Replace the desktop notification with a recorder; returns the list of (title, body)."""
    sent = []

    def record(title, body):
        sent.append((title, body))
        return True

    monkeypatch.setattr("factory.notify.send", record, raising=False)
    return sent


@pytest.fixture
def cycle(home, tmp_path, fake_notify, monkeypatch):
    """Run a request to its end and return (run, fake, store, target). Checks FR-019 and FR-030 every time."""
    personas = tmp_path / "personas"
    shutil.copytree(config.PERSONAS_DIR, personas)      # so a test may tamper with them safely
    monkeypatch.setattr(config, "PERSONAS_DIR", personas)

    def go(entries, target=None, files=None, attempts=3, request="Add a greeting", run_kind="change"):
        if target is None:
            target = commit_files(make_target(tmp_path / "target"), files)      # the plain cycle: the defaults
        before, fingerprint = tree(target), own_files.fingerprint(config.factory_paths())
        fake = FakeAgent(entries)
        run, _ = to_the_end(target, fake, request, attempts=attempts, run_kind=run_kind)
        assert run.state == "ended", f"the run did not end: {run.state} at {run.current_step}"
        assert tree(target) == before, "the operator's working copy changed"                      # FR-019
        assert own_files.fingerprint(config.factory_paths()) == fingerprint, "the factory changed"  # FR-030
        assert (run.driver_pid, run.child_pgid) == (None, None)
        return run, fake, open_store(home), target

    go.notify = fake_notify
    return go


@pytest.fixture
def ctx():
    """What a scenario's steps hand one another."""
    return {}
