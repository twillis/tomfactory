"""Data: where things are, the target codebase's settings, and the operator's ideals."""
import hashlib
import json
import os
import pathlib
import shlex
import sys
import tomllib
import typing
from dataclasses import dataclass, field, fields

from factory import workspace

PACKAGE_DIR = pathlib.Path(__file__).resolve().parent
CLONE = PACKAGE_DIR.parent                 # the tomfactory clone: what @TOMFACTORY@ names
PERSONAS_DIR = PACKAGE_DIR.parent / "personas"
PROMPTS_DIR = PACKAGE_DIR.parent / "prompts"
ORCHESTRATOR_DIR = PACKAGE_DIR.parent / "orchestrator"

DEFAULT_GITIGNORE = "__pycache__/\n.pytest_cache/\n*.pyc\n.venv/\n"
PATHS = "{paths}"          # in a red command, where the run's test files go (FR-152)
GLUE_WARN, GLUE_REFUSE = "warn", "refuse"     # glue_check's two values (FR-206)


def under(name, paths) -> bool:
    """Is a file one of these paths, or inside one of these folders?"""
    return any(name == p.rstrip("/") or name.startswith(p.rstrip("/") + "/") for p in paths)


class ConfigError(Exception):
    """Something about the target or the home directory is not usable; the message says what."""


def _setting(default, says):
    return field(default=default, metadata={"says": says})


@dataclass(frozen=True)
class TargetConfig:
    """How the factory works on one codebase. Each default and its meaning is written here once."""
    test_command: str = _setting("python -m pytest -q -p no:cacheprovider", "how to run its tests")
    no_tests_exit_code: int = _setting(5, "the test command's exit code for \"no tests found\"")
    test_paths: tuple = _setting(("tests/",), "where tests live; only the test writer may change these")
    docs_paths: tuple = _setting(("docs/", "CHANGELOG.md", "README.md"), "where the documenter may write")
    generate_command: str = _setting("", "run, contained, after an agent step that changed a generate input;"
                                     " \"\" for none (FR-171)")
    generate_inputs: tuple = _setting((), "the files or folders whose change calls for the generator (FR-171)")
    generate_outputs: tuple = _setting((), "the only files or folders its generator may change; a step may still"
                                       " edit them after it (FR-170)")
    hand_built: tuple = _setting((), "files or folders no run may change: its gates and guards, kept for the operator"
                                 " (FR-166)")
    backlog_file: str = _setting("docs/backlog.md", "the architect's backlog; only the architect may change it")
    backlog_done_file: str = _setting("docs/backlog-done.md", "the backlog's closed entries; only the architect"
                                      " may change it")
    step_timeout_seconds: int = _setting(900, "the time limit for any one step")
    test_budget_lines: int = _setting(300, "the most lines of tests one run may add; 0 means no limit")
    test_network: bool = _setting(False, "true lets its tests reach the network; they are contained either way")
    setup_command: str = _setting("", "run before its tests, contained, with the network: installs what it needs")
    tools: tuple = _setting((), "programs on your PATH its commands may use, by name")
    readable: tuple = _setting((), "other codebases its commands may read, never change: paths, from this one or whole")
    readable_docs: tuple = _setting((), "another codebase's docs its agents read, never its source:"
                                    " \"<codebase path>:<file or folder>\"")
    reference_docs: tuple = _setting((), "its own files or folders documenting its dependencies, for its agents"
                                     " (FR-179)")
    installed_path: str = _setting("", "where its setup command installs its dependencies, from its root;"
                                   " \"\" for none (FR-179)")
    cycle: str = _setting("auto", "auto: spec kit where set up, else plain; sprint: a dialogue, then build to the end")
    tests_readable_command: str = _setting("python -m compileall -q tests",
                                           "fails if new tests cannot even be read as code; \"\" for none")
    red_command: str = _setting("", "how to run only the run's test files, {paths} where they go, writing test_report;"
                                " \"\" runs the whole suite")
    test_files: tuple = _setting((), "the names of the files under test_paths that hold tests, as patterns"
                                 " (\"test_*.py\"); only these go to {paths}; () for every file (FR-187)")
    line_length: int = _setting(0, "the longest line a step may add to code or tests; 0 means no limit")
    coverage_report: str = _setting("", "the coverage.py JSON report its test command writes; \"\" if not measured")
    test_report: str = _setting("", "the JUnit XML report its test command writes (pytest: --junitxml=<path>);"
                                " \"\" if none")
    scenario_report: str = _setting("", "the Cucumber JSON report its test and red commands write, naming each"
                                    " scenario run (pytest-bdd: --cucumberjson=<path>); \"\" if none (FR-192)")
    readability_command: str = _setting("", "run, contained, after each step that writes code; writes readability_report;"
                                        " \"\" if not measured")
    readability_report: str = _setting("", "the complexipy JSON report readability_command writes:"
                                       " each function's cognitive complexity")
    readability_limit: int = _setting(15, "a smell when a function a step changed scores over this")
    shape_command: str = _setting("", "run, contained, after each step that writes code; writes shape_report; \"\" if"
                                  " shapes are not checked (FR-174)")
    shape_report: str = _setting("", "the JSON shape_command writes: each finding's path, name, line_start,"
                                 " line_end and note")
    coverage_floor: float = _setting(0.0, "a smell when coverage after a run is below this percent; 0 for none")
    coverage_drop: float = _setting(0.0, "a smell when a run lowers coverage by more than this many points; 0 for none")
    probe_command: str = _setting("", "how a spike's probe is run, contained, {path} its file; \"\" means no spikes")
    probe_cannot_run_exit_codes: tuple = _setting((), "a probe exiting with one of these never ran;"
                                                  " [] means no_tests_exit_code alone")
    spike_budget_dollars: float = _setting(5.0, "a spike ends inconclusive once it has cost this much; 0 for no cap")
    dialogue_budget_dollars: float = _setting(10.0, "a dialogue asks whether to spend more each time it has cost"
                                              " this much; 0 for never")
    climbs_to: str = _setting("standard", "the highest grade a retried step climbs to (FR-109)")
    effort_climbs_to: str = _setting("high", "the highest effort a retried step climbs to (FR-158)")
    step_vocabulary: tuple = _setting((), "its shared scenario steps: committed files or folders under test_paths"
                                      " (FR-206)")
    drivers: tuple = _setting((), "its code that reaches the system for its scenarios: committed files or folders"
                              " under test_paths (FR-206)")
    glue_check: str = _setting("warn", "scenario glue using its own code past the two above: warn records it,"
                               " refuse sends it back; unchecked where neither is named (FR-206)")
    # [steps.<name>] tables: per-step overrides (FR-112). Not written into a new codebase's file: none are needed.
    steps: dict = field(default_factory=dict, metadata={"says": "", "unlisted": True})

    @property
    def glue_mode(self) -> str:
        """How glue reaching past the vocabulary and drivers is met: warn, else refuse (fail-safe, FR-206)."""
        return GLUE_WARN if self.glue_check == GLUE_WARN else GLUE_REFUSE

    @property
    def readability_measured(self) -> bool:
        """Is cognitive complexity measured here: a command to run, and the report it writes (FR-148)?"""
        return bool(self.readability_command and self.readability_report)


# settings TOML reads as lists, kept as tuples; `tuple[str, ...]` is found as well as a bare `tuple`
TUPLES = tuple(s.name for s in fields(TargetConfig) if (typing.get_origin(s.type) or s.type) is tuple)
# every setting a .factory.toml may hold, for the docs check (FR-201)
SETTINGS = tuple(s.name for s in fields(TargetConfig))


def _toml(value) -> str:
    return json.dumps(list(value) if isinstance(value, tuple) else value)       # TOML reads these as JSON writes them


def factory_toml(**chosen) -> str:
    """The settings file of a codebase, from the defaults, with each of `chosen` in place of its default."""
    return ("# How the factory works on this codebase. Read from the commit a run starts at,\n"
            "# never from a run's checkout, so an agent cannot change what \"passing\" means.\n"
            + "".join(f"{f'{s.name} = {_toml(chosen.get(s.name, s.default))}':<31} # {s.metadata['says']}\n"
                      for s in fields(TargetConfig) if not s.metadata.get("unlisted")))


DEFAULT_FACTORY_TOML = factory_toml()
NEW_CODEBASE_CYCLE = "sprint"       # what init-target chooses for a new codebase (the operator's "A", 2026-12-18)
NEW_CODEBASE_HAND_BUILT = ("features/",)    # its Gherkin scenarios: the operator's, no run's (2026-12-18)


def home(create=True) -> pathlib.Path:
    """The factory's home directory, created on first use unless `create` is false."""
    path = pathlib.Path(os.environ.get("TOMFACTORY_HOME") or pathlib.Path.home() / ".tomfactory")
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return path


def read_target_config(target, commit) -> TargetConfig:
    """The target's settings as committed at `commit`; missing keys take the defaults."""
    out = workspace.committed(target, commit, ".factory.toml")
    if out is None:
        raise ConfigError(f"{target} has no committed .factory.toml; create one with"
                          " `factory init-target` or commit one by hand")
    try:
        values = tomllib.loads(out)
    except tomllib.TOMLDecodeError as error:
        raise ConfigError(f"{target}/.factory.toml is not valid TOML: {error}") from error
    known = {name: values[name] for name in TargetConfig.__dataclass_fields__ if name in values}
    for name in TUPLES:
        if name in known:
            known[name] = tuple(known[name])
    _check_generate(target, known)
    _check_climbs(target, known)
    _check_glue(target, commit, known)
    _check_readable_docs(target, known)
    _check_reference_paths(target, commit, known)
    if known.get("red_command"):
        _check_red_command(target, known["red_command"], known.get("test_report"))
    return TargetConfig(**known)


def _check_generate(target, settings) -> None:
    """A generator needs something to call for it and somewhere to write (FR-171)."""
    if settings.get("generate_command"):
        for name in ("generate_inputs", "generate_outputs"):
            if not settings.get(name):
                raise ConfigError(f"{target}/.factory.toml: generate_command needs {name}: the generator runs only"
                                  " when one of its inputs changed, and may change only its outputs")


def _check_climbs(target, settings) -> None:
    """The highest grade (climbs_to) and effort (effort_climbs_to) a retried step may climb to (FR-109, FR-158)."""
    if settings.get("climbs_to", "standard") not in ("light", "middle", "standard", "strongest"):
        raise ConfigError(f"{target}/.factory.toml: climbs_to must be light, middle, standard or strongest")
    if settings.get("effort_climbs_to", "high") not in ("low", "medium", "high", "xhigh", "max"):
        raise ConfigError(f"{target}/.factory.toml: effort_climbs_to must be low, medium, high, xhigh or max")


def _check_glue(target, commit, settings) -> None:
    """glue_check is warn or refuse; the step vocabulary and drivers are committed files or folders under test_paths,
    never a whole test path, which would exempt every test file from the check (FR-206)."""
    if settings.get("glue_check", GLUE_WARN) not in (GLUE_WARN, GLUE_REFUSE):
        raise ConfigError(f"{target}/.factory.toml: glue_check must be {GLUE_WARN} or {GLUE_REFUSE}")
    test_paths = settings.get("test_paths", TargetConfig.test_paths)
    for setting in ("step_vocabulary", "drivers"):
        for entry in settings.get(setting, ()):
            said = f"{target}/.factory.toml: {setting} names {entry}"
            if not under(entry, test_paths):
                raise ConfigError(f"{said}, outside test_paths: the test writer adds to it, so it lives under them")
            if any(under(test_path, (entry,)) for test_path in test_paths):
                raise ConfigError(f"{said}, a whole test path: name the files or folder that hold it")
            if workspace.committed(target, commit, entry.rstrip("/")) is None:
                raise ConfigError(f"{said}, which is not committed: commit it, or take it out of {setting}")


def _check_readable_docs(target, settings) -> None:
    """Each readable_docs entry is "<codebase path>:<file or folder>"."""
    for entry in settings.get("readable_docs", ()):
        if ":" not in entry:
            raise ConfigError(f"{target}/.factory.toml: readable_docs takes \"<codebase path>:<file or folder>\";"
                              f" got {entry!r}")


def _check_reference_paths(target, commit, settings) -> None:
    """A codebase's dependency docs and installed packages are its own paths, from its root; its docs are committed,
    so every run reads them as they were at its start (FR-179). Where setup installs is made by setup, never
    committed, so it is not looked for."""
    named = [("reference_docs", entry) for entry in settings.get("reference_docs", ())]
    if settings.get("installed_path"):
        named.append(("installed_path", settings["installed_path"]))
    for setting, entry in named:
        path = pathlib.PurePosixPath(entry)
        if path.is_absolute() or ".." in path.parts:
            raise ConfigError(f"{target}/.factory.toml: {setting} names {entry!r}, outside the codebase:"
                              " give a path inside the codebase, from its root")
    for entry in settings.get("reference_docs", ()):
        if workspace.committed(target, commit, entry) is None:
            raise ConfigError(f"{target}/.factory.toml: reference_docs names {entry!r}, which is not committed:"
                              " commit it, or take it out of reference_docs")


def _check_red_command(target, command, test_report) -> None:
    """A red command is given the run's test files as the word {paths}, and settles red only on a test its report
    names as failing (FR-152): without either it could not do its job."""
    if PATHS not in shlex.split(command):
        raise ConfigError(f"{target}/.factory.toml: red_command must have {PATHS}, as a word of its own,"
                          " where the run's test files go")
    if not test_report:
        raise ConfigError(f"{target}/.factory.toml: red_command needs test_report, the JUnit XML report it writes:"
                          " red is settled by a test the report names as failing")


def _argv(command) -> list[str]:
    """A command as a list of words. No shell is involved.

    A leading `python` means the Python that is running the factory.
    """
    words = shlex.split(command)
    if words and words[0] == "python":
        words[0] = sys.executable
    return words


def test_argv(settings: TargetConfig) -> list[str]:
    return _argv(settings.test_command)


def setup_argv(settings: TargetConfig) -> list[str]:
    return _argv(settings.setup_command)


def tests_readable_argv(settings: TargetConfig) -> list[str]:
    return _argv(settings.tests_readable_command)


def readability_argv(settings: TargetConfig) -> list[str]:
    return _argv(settings.readability_command)


def shape_argv(settings: TargetConfig) -> list[str]:
    return _argv(settings.shape_command)


def generate_argv(settings: TargetConfig) -> list[str]:
    return _argv(settings.generate_command)


def red_argv(settings: TargetConfig, paths) -> list[str]:
    """The red command, with the word {paths} replaced by the run's test files, one word each (FR-152)."""
    return [word for given in _argv(settings.red_command) for word in (paths if given == PATHS else [given])]


def cannot_run_codes(settings: TargetConfig) -> tuple:
    """The exit codes that mean a spike's probe never ran (FR-114): the codebase's list, else its "no tests" code."""
    return settings.probe_cannot_run_exit_codes or (settings.no_tests_exit_code,)


def probe_argv(settings: TargetConfig, path) -> list[str]:
    """A spike's probe command, with {path} its file (FR-114). Replaced word by word, so a path stays one word."""
    return [word.replace("{path}", str(path)) for word in _argv(settings.probe_command)]


def target_key(target) -> pathlib.Path:
    """A codebase path as the factory keys it: absolute, links resolved (FR-190)."""
    return pathlib.Path(target).resolve()


def codebase_home(target) -> pathlib.Path:
    """The folder the factory keeps for one codebase: what its setup command fetched, and nothing of the operator's.

    It stands in for a home directory, so an installer's cache lands in it whatever the language.
    """
    target = target_key(target)
    path = home() / "codebases" / f"{target.name}-{hashlib.sha256(str(target).encode()).hexdigest()[:8]}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def ideals_path() -> pathlib.Path:
    return home() / "ideals.md"


IDEALS_FILE = "IDEALS.md"       # a codebase's own ideals, committed in it; they replace the operator's


def ideals_for(target, commit) -> str:
    """The ideals a run on this codebase is held to: its own if it states any, else the operator's."""
    shared = workspace.committed(target, commit, IDEALS_FILE)
    return shared if shared and shared.strip() else read_ideals()


def read_ideals() -> str:
    """The operator's ideals as written, or an empty string if none have been stated."""
    path = ideals_path()
    return path.read_text() if path.exists() else ""


def factory_paths() -> list[pathlib.Path]:
    """What a run must never change: the factory's code, personas, prompts and the ideals."""
    return [PACKAGE_DIR, PERSONAS_DIR, PROMPTS_DIR, ideals_path()]
