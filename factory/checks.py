"""Control: verification. The named checks applied to a step's result.

A check is a plain function, registered by name, that looks at what a step did and says
whether it passed and why not. Checks are how code, not an agent, decides whether work is
acceptable. A new check is a function with `@register("name")` above it; the registry
stamps the name on what it returns. Which checks a step gets is a rule: engine.checks_for.
"""
import ast
import fnmatch
import functools
import hashlib
import os
import pathlib
import json
import re
import subprocess
import xml.etree.ElementTree as ElementTree
import textwrap
import time
from dataclasses import dataclass, field, replace

from factory import config, glue, own_files, proc, run_record, sandbox, speckit, workspace
from factory.config import under
from factory.engine import (ACCEPT, ALREADY_TRUE_FROM, BREAKS_FROM, GENERATE_TIMEOUT_SECONDS, GENERATOR, GREEN_FROM,
                            KNOWN_TESTS_FROM, CheckResult, comparable_name, verdicts)

REGISTRY: dict = {}

# Applied by the driver to every step, whatever its entry says. A step cannot leave these out.
ALWAYS = ("factory_untouched", "changes_allowed", "deletions_inside", "generated_inside")


@dataclass
class CheckContext:
    """What a check is given to look at."""
    run: object                 # the run record
    step: object                # the workflow Step
    checkout: object            # the run's Workspace
    target_config: object       # the target's settings at the run's starting commit
    changed: set                # files the step changed in the checkout, from git
    envelope: dict | None       # the agent's parsed envelope, if any
    before: str                 # the factory fingerprint taken before the step
    factory_paths: list = field(default_factory=config.factory_paths)
    stderr_file: object = None  # where a command the check runs sends its standard error
    on_child: object = None     # told the process group of a command the check runs
    timeout: float | None = None
    store: object = None        # the factory's records, for a smell that compares with an earlier step (FR-110)
    refused: list = field(default_factory=list)     # deletions the agent asked for that were not made (FR-135)
    generated: set = field(default_factory=set)     # files the codebase's generator changed after the step (FR-170)
    built: tuple = ()           # a run built one scenario at a time: the scenarios built before this one (FR-205)
    later: tuple = ()           # and those still to come, which red and test excuse (FR-205)


def register(name):
    """Make a check available to step entries under `name`."""
    def add(function):
        REGISTRY[name] = lambda ctx: replace(function(ctx), name=name)
        REGISTRY[name].__doc__ = function.__doc__
        return function
    return add


def get(name):
    if name not in REGISTRY:
        raise LookupError(f"there is no check named {name}; known checks: {', '.join(sorted(REGISTRY))}")
    return REGISTRY[name]


# ---- applied to every step ----

@register("factory_untouched")
def factory_untouched(ctx) -> CheckResult:
    """The factory's own code, personas, prompts and the ideals are as they were (FR-030)."""
    same = own_files.fingerprint(ctx.factory_paths) == ctx.before
    return CheckResult(same, "" if same else "the factory's own code, personas, prompts or ideals were changed")


@register("deletions_inside")
def deletions_inside(ctx) -> CheckResult:
    """Every file the agent asked the factory to delete is inside the run's checkout, and neither git's nor the
    factory's own (FR-135). A deletion inside is a change like any other, and changes_allowed judges it."""
    note = ("the factory deletes only files inside the run's checkout, never git's or its own; it was asked to"
            " delete: " + ", ".join(ctx.refused)) if ctx.refused else ""
    return CheckResult(not ctx.refused, note)


def generated_outside(ctx) -> list[str]:
    """The files the codebase's generator changed that it may not: outside its generate_outputs, or ones no step may
    change (FR-170)."""
    settings = ctx.target_config
    return sorted(name for name in ctx.generated
                  if not under(name, settings.generate_outputs) or untouchable(name, settings))


@register("generated_inside")
def generated_inside(ctx) -> CheckResult:
    """Every file the codebase's generator changed is under its `generate_outputs`, and none is one no step may
    change (FR-170). The step's own edits, inside the outputs or not, are judged by changes_allowed as ever."""
    outside = generated_outside(ctx)
    note = ("the codebase's generator may change its generate_outputs only; it changed: " + ", ".join(outside)
            if outside else "")
    return CheckResult(not outside, note)


def refused_deletions(names, checkout, factory_paths) -> list[str]:
    """Which of the paths an agent asked to delete the factory refuses: one outside the checkout, in git's own
    folder, among the factory's own files, or not a path at all (FR-135)."""
    root = checkout.resolve()
    refused = []
    for name in names:
        file = (root / name).resolve() if isinstance(name, str) and name.strip() else None
        if file is None or not file.is_relative_to(root) or ".git" in file.relative_to(root).parts \
                or any(file.is_relative_to(own.resolve()) for own in factory_paths):
            refused.append(str(name))
    return refused


@register("changes_allowed")
def changes_allowed(ctx) -> CheckResult:
    """Every file the step changed is within what its entry lets it change (FR-032): the note says, of each it
    refused, why (FR-184)."""
    scope = ctx.step.may_change
    refused = {}
    for name in sorted(ctx.changed):
        why = _refused(scope, name, ctx.target_config, ctx.checkout)
        if why:
            refused.setdefault(why, []).append(name)
    said = {"hand-built": "these files are hand-built, and no step may change them",
            "protected": "these files decide how a run is judged, and no step may change them",
            "scope": f"this step may change {scope.replace('_', ' ')} only; it changed"}
    note = "; ".join(f"{said[why]}: {', '.join(refused[why])}" for why in said if why in refused)
    return CheckResult(not refused, note)


# Files no step may change, whatever its scope: what decides how a run is judged (FR-082, FR-111).
PROTECTED = (".factory.toml", ".gitignore", config.IDEALS_FILE, speckit.CONSTITUTION_FILE)


def untouchable(name, settings) -> bool:
    """A file no step may change, whatever its scope: hand-built (FR-166) or protected (FR-082)."""
    return under(name, settings.hand_built) or name in PROTECTED


def _refused(scope, name, settings, checkout) -> str:
    """Why a step with this scope may not change this file: 'hand-built', 'protected' or 'scope'; '' if it may."""
    if untouchable(name, settings):     # whatever the scope (FR-082, FR-166)
        return "hand-built" if under(name, settings.hand_built) else "protected"
    return "" if _in_scope(scope, name, settings, checkout) else "scope"


def _in_scope(scope, name, settings, checkout) -> bool:
    if scope == "checkout":     # a spike's probe: the whole checkout (FR-113)
        return True
    if scope == "spec":     # spec kit's documents, and only where the target uses spec kit
        return speckit.available(checkout.path) and speckit.owns(name)
    if scope == "tests":
        return under(name, settings.test_paths)
    if scope == "not_tests":
        return not under(name, settings.test_paths)
    if scope == "docs":
        return under(name, settings.docs_paths)
    if scope == "docs_but_backlog":     # the backlog has one owner, the architect (FR-144)
        return under(name, settings.docs_paths) and name not in (settings.backlog_file, settings.backlog_done_file)
    return False    # "nothing"


@register("envelope_valid")
def envelope_valid(ctx) -> CheckResult:
    """An agent's reply ended with a JSON object that has every required key, rightly typed."""
    envelope = ctx.envelope
    if not isinstance(envelope, dict):
        return CheckResult(False, "the reply did not end with a JSON object")
    for key, kind in ctx.step.envelope.items():
        if key not in envelope:
            return CheckResult(False, f"the envelope has no `{key}`")
        value = envelope[key]
        if kind == "text" and not isinstance(value, str):
            return CheckResult(False, f"`{key}` must be text")
        if kind == "list" and not isinstance(value, list):
            return CheckResult(False, f"`{key}` must be a list")
        allowed = verdicts(ctx.step) if kind == "verdict" else kind if isinstance(kind, tuple) else None
        if allowed and value not in allowed:
            return CheckResult(False, f"`{key}` must be one of: {', '.join(allowed)}")
    return CheckResult(True)


# ---- a judging step's verdict ----

@register("verdict")
def verdict(ctx) -> CheckResult:
    """A judging step accepted the work, and its reply agrees with itself. Otherwise the note says why.

    Where a failed verdict leads is the step's routes; a reply that contradicts itself (accept,
    while naming broken ideals) is its on_fail.
    """
    envelope = ctx.envelope or {}
    broken = [str(item) for item in envelope.get("ideals_broken") or []]
    if envelope.get("verdict") == ACCEPT:
        if not ctx.step.ideals_stop:     # reported in the sprint review, decided by the operator at merge
            return CheckResult(True, "")
        return CheckResult(not broken, f"the verdict was accept, but these ideals were named as broken: "
                                       f"{', '.join(broken)}" if broken else "")
    said = [str(item) for key in ("requirement_changes", "unbuilt", "reasons", "ideals_broken", "findings")
            for item in envelope.get(key) or []]
    return CheckResult(False, "; ".join(said) or f"the verdict was {envelope.get('verdict')}, with no reason given")


# ---- a planning dialogue (FR-122) ----

@register("plan_edits_allowed")
def plan_edits_allowed(ctx) -> CheckResult:
    """No file the plan gives a later step is one no step may change (FR-184): a build given one is undone by its
    guard. An edit to a hand-built one is written in the plan as code, for the orchestrator to make on main before
    approval."""
    edits = (ctx.envelope or {}).get("edits") or []
    paths = [str(name).strip().strip("`").strip().removeprefix("./") for name in edits]    # as written in prose
    named = sorted(path for path in paths if untouchable(path, ctx.target_config))
    if not named:
        return CheckResult(True)
    return CheckResult(False, "the plan gives a later step these files, which no step may change (FR-166, FR-082):"
                              f" {', '.join(named)}; write each edit to them in the plan as code, for the"
                              " orchestrator to make on main before approval, and leave them out of `edits`")


@register("dialogue_moves")
def dialogue_moves(ctx) -> CheckResult:
    """The planner proposes aligned, with a plan and an estimate and nothing more to ask; or it asks the asker
    something, or for a measurement. A planner that did neither would leave a round with nothing to go on."""
    said = ctx.envelope or {}
    asks = bool(said.get("questions") or said.get("measure"))
    if said.get("aligned") != "yes":
        return CheckResult(asks, "" if asks else "not aligned, and asking nothing: ask the asker what only they can"
                                                 " say, ask for a measurement, or propose aligned with the plan")
    missing = [key for key in ("plan", "estimate") if not str(said.get(key) or "").strip()]
    if missing:
        return CheckResult(False, f"aligned, with no {' and no '.join(missing)}: give it, or ask what you need")
    return CheckResult(not asks, "aligned, and still asking: it is aligned when there is nothing left to ask" if asks
                       else "")


@register("rulings_checked")
def rulings_checked(ctx) -> CheckResult:
    """Every question a dialogue speaker asks goes with one item in `rulings_checked`, in the same order, saying why
    no ruling in the standing documents settles it (FR-156). A measurement asks a running system, not the rulings."""
    said = ctx.envelope or {}
    asked, why = said.get("questions") or [], said.get("rulings_checked") or []
    if len(asked) == len(why) and all(str(reason).strip() for reason in why):
        return CheckResult(True)
    return CheckResult(False, f"{len(asked)} question(s) and {len(why)} item(s) in `rulings_checked`, or a blank one:"
                              " give one item per question, in order, saying which rulings you read and why none"
                              " settles it; a point a ruling settles is not asked, it is applied and cited")


# ---- what the test writer produced ----

@register("tests_added")
def tests_added(ctx) -> CheckResult:
    """The step changed at least one file under the test paths, or the run has written one already: a test writer sent
    back by red to name a test in `already_true` rightly changes nothing else (target_c run 213)."""
    written = set(ctx.changed) | ctx.checkout.touched_since_base()
    added = any(under(name, ctx.target_config.test_paths) for name in written)
    return CheckResult(added, "" if added else
                       f"no test file was written under {', '.join(ctx.target_config.test_paths)}")


@register("no_runner_hooks")
def no_runner_hooks(ctx) -> CheckResult:
    """The run defines no test-runner hook of its own (FR-193): a hook can relabel a failing test as passing, or rewrite
    the reports the factory reads, so the suite and every check on it would agree with a lie (the operator's tamper
    test, 2026-12-18). A hook is a `def pytest_<name>(` or a `pytest_plugins` the run added, in any file it touched;
    one already on the codebase's main is its operator's. A run that needs a new one says so for the operator, who
    adds it by hand."""
    found = []
    for name in sorted(ctx.checkout.touched_since_base()):
        file = ctx.checkout.path / name
        if not file.is_file():
            continue
        before = ctx.checkout.at_base(name) or ""
        added = _hooks(file.read_text("utf-8", "replace")) - _hooks(before)
        found += [f"{name}: {hook}" for hook in sorted(added)]
    if found:
        return CheckResult(False, "the run defines test-runner hooks, which could make the tests and their reports say "
                           "what did not happen: " + "; ".join(found[:FAILING_KEPT]) + ". Take each out; if the "
                           "tests truly need one, say so in the summary, for the operator to add by hand")
    return CheckResult(True, "no test-runner hook added")


RUNNER_HOOK = re.compile(r"^\s*(?:async\s+)?def\s+(pytest_\w+)\s*\(|^\s*(pytest_plugins)\s*[:=]", re.M)


def _hooks(text) -> set[str]:
    """The test-runner hooks a file's text defines, by name."""
    return {defined or plugins for defined, plugins in RUNNER_HOOK.findall(text)}


@register("then_steps_check")
def then_steps_check(ctx) -> CheckResult:
    """Each Then step the run wrote or changed checks something (FR-195): its body, or a helper it calls from the
    codebase's tests, holds an `assert`, a `raise`, a `pytest.raises` or `pytest.fail`, or a mock's `assert_...`. A Then
    step that checks nothing passes whatever was built, and its scenario with it. Python's Then steps, as pytest-bdd
    and behave write them; a codebase in another language is not read yet."""
    helpers = _test_functions(ctx)
    empty = []
    for name in sorted(n for n in ctx.checkout.touched_since_base() if n.endswith(".py")):
        file = ctx.checkout.path / name
        tree = glue.parsed(file.read_text("utf-8", "replace")) if file.is_file() else None
        if tree is None:
            continue
        before = {ast.dump(node) for node in _then_steps(glue.parsed(ctx.checkout.at_base(name) or ""))}
        empty += [f"{name}: {node.name} (line {node.lineno})" for node in _then_steps(tree)
                  if ast.dump(node) not in before and not _checks_something(node, helpers, set())]
    if empty:
        return CheckResult(False, "these Then steps check nothing, so their scenarios pass whatever is built: "
                           + "; ".join(empty[:FAILING_KEPT]) + ". Make each assert what its sentence claims")
    return CheckResult(True, "each Then step the run wrote checks something")


def _then_steps(tree) -> list:
    """The functions a `then(...)` decorates: `@then(...)`, `@pytest_bdd.then(...)`, behave's `@then(...)`."""
    return [node for node in ast.walk(tree or ast.Module(body=[], type_ignores=[]))
            if glue.decorated_by(node, ("then",))]


def _test_functions(ctx) -> dict:
    """Each function defined in the codebase's tests, by name, for a Then step's helpers."""
    found = {}
    for entry in ctx.target_config.test_paths:
        for file in sorted((ctx.checkout.path / entry).rglob("*.py")):
            tree = glue.parsed(file.read_text("utf-8", "replace")) or ast.Module(body=[], type_ignores=[])
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    found.setdefault(node.name, []).append(node)
    return found


def _checks_something(function, helpers, seen) -> bool:
    """Whether a function, or a helper of the tests' it calls, asserts, raises or fails a test."""
    for node in ast.walk(function):
        if isinstance(node, (ast.Assert, ast.Raise)):
            return True
        if isinstance(node, ast.Call):
            called = getattr(node.func, "id", None) or getattr(node.func, "attr", None) or ""
            if called in ("raises", "fail") or called.startswith("assert"):
                return True
            if called in helpers and called not in seen:
                seen.add(called)
                if any(_checks_something(helper, helpers, seen) for helper in helpers[called]):
                    return True
    return False


# ---- scenario glue speaks through the codebase's step vocabulary and drivers (FR-206) ----

def _glue_reached(ctx, mode) -> list[str]:
    """What the run's scenario glue reached past the vocabulary and drivers, where the codebase's glue_check is `mode`,
    else nothing. Anything but warn refuses (config.TargetConfig.glue_mode)."""
    if ctx.target_config.glue_mode != mode:
        return []
    return glue.reaching_past(ctx.checkout, ctx.target_config)


def _glue_said(reached, settings) -> str:
    """What the glue reached, and where the codebase's step vocabulary and drivers are."""
    return (f"this scenario glue uses the codebase's own code directly, past its {glue.layers_named(settings)}: "
            + "; ".join(reached[:FAILING_KEPT]))


@register("glue_through_drivers")
def glue_through_drivers(ctx) -> CheckResult:
    """Where the codebase refuses it, the scenario glue the run wrote uses its own code only through its step
    vocabulary and drivers (FR-206). Where it warns, the smell glue_past_drivers records the same instead; a codebase
    that keeps neither is not checked (glue.reaching_past)."""
    reached = _glue_reached(ctx, config.GLUE_REFUSE)
    if reached:
        return CheckResult(False, _glue_said(reached, ctx.target_config) + ". Speak through the vocabulary's steps"
                                  " and the drivers: a missing step goes in the vocabulary and reaches the system only"
                                  " through a driver, and code that reaches the system goes in a driver")
    return CheckResult(True, "the scenario glue speaks through the step vocabulary and drivers, or is not held to them")


@register("glue_past_drivers")
def glue_past_drivers(ctx) -> CheckResult:
    """Where the codebase only warns, glue that reaches past its vocabulary and drivers is a smell: recorded for the
    operator, never sent back (FR-206)."""
    reached = _glue_reached(ctx, config.GLUE_WARN)
    return CheckResult(not reached, _glue_said(reached, ctx.target_config) if reached else
                       "no scenario glue reached past the step vocabulary and drivers")


@register("tests_within_budget")
def tests_within_budget(ctx) -> CheckResult:
    """The tests this run added are proportionate: no more lines than the codebase's budget (FR-065)."""
    budget = ctx.target_config.test_budget_lines
    added = ctx.checkout.lines_added([n for n in ctx.changed if under(n, ctx.target_config.test_paths)])
    if not budget or added <= budget:
        return CheckResult(True, f"{added} lines of tests added")
    return CheckResult(False, f"the tests added {added} lines; this codebase's budget for one run is {budget},"
                              " so they may not be proportionate")


@register("lines_within_length")
def lines_within_length(ctx) -> CheckResult:
    """No line the step added outside its docs is longer than the codebase allows (FR-101): code, tests and
    anything else, a specification included. What is under `docs_paths` is not measured: prose and tables run long."""
    limit = ctx.target_config.line_length
    if not limit:
        return CheckResult(True, "this codebase sets no line length")
    measured = [name for name in ctx.changed if not under(name, ctx.target_config.docs_paths)]
    long = ctx.checkout.long_lines_added(measured, limit)
    if not long:
        return CheckResult(True, f"no added line is over {limit}")
    return CheckResult(False, f"these added lines are longer than this codebase's {limit}, counting indentation: "
                              f"{', '.join(long)}")


FENCE = re.compile(r"^```.*?$(.*?)^```", re.M | re.S)


@register("plan_lines_within_length")
def plan_lines_within_length(ctx) -> CheckResult:
    """No line of code a plan gives is longer than the codebase allows (FR-104): the builder copies a plan's code,
    and a line over the limit would send the build back. Prose is not measured."""
    limit = ctx.target_config.line_length
    text = (ctx.envelope or {}).get("plan") if isinstance(ctx.envelope, dict) else None
    if not limit or not isinstance(text, str):
        return CheckResult(True, "no line length to hold the plan's code to")
    long = [line for block in FENCE.findall(text) for line in block.splitlines() if len(line) > limit]
    if not long:
        return CheckResult(True, f"no line of the plan's code is over {limit}")
    shown = "; ".join(f"{len(line)}: {line.strip()[:60]}" for line in long[:5])
    return CheckResult(False, f"{len(long)} lines of the plan's code are longer than this codebase's {limit}, "
                              f"counting indentation (length: start): {shown}")


@register("edge_cases_stated")
def edge_cases_stated(ctx) -> CheckResult:
    """The test writer listed at least one edge or failure case it covered (FR-045)."""
    cases = (ctx.envelope or {}).get("edge_cases")
    stated = isinstance(cases, list) and len(cases) > 0
    return CheckResult(stated, "" if stated else
                       "the tests must state the edge cases and failure cases they cover; none were listed")


# ---- running the target's tests ----

SETUP_LOG = f"{workspace.LOGS}/setup.log"     # a setup's whole output, uncut (FR-181): Glob and Grep skip it, so named


class SetupFailed(Exception):
    """The codebase's setup command did not finish cleanly, so its tests were not run. `note` is set_up's."""

    def __init__(self, note, output, timed_out, contained):
        super().__init__(note)
        self.note, self.output, self.timed_out, self.contained = note, output, timed_out, contained


def run_tests(ctx) -> tuple[int | None, str, dict]:
    """Run the target's test command in the checkout, contained. Returns (exit code, output, containment).

    A codebase that names a setup command has it run first, also contained: with the network,
    and able to write to the codebase's own home, which the tests that follow can only read.
    Raises SetupFailed, and runs no tests, if it fails.

    The commands, the tools they may use and whether the tests may reach the network are as
    committed in the target at the run's starting commit, never as in the checkout. The exit
    code is None if the test command hit the time limit. Raises sandbox.Unavailable, and runs
    nothing, if it cannot be contained.
    """
    return _set_up_then(ctx, config.test_argv(ctx.target_config))



def run_generator(ctx, limit=GENERATE_TIMEOUT_SECONDS) -> CheckResult:
    """Run the codebase's generator in the checkout (FR-171), contained as its tests are: its tools, never the network,
    its home read-only, within its own time limit, not the step's. The environment the run's baseline set up is
    already in the checkout. Returns its outcome, the check named GENERATOR; its note is the one sentence a person
    reads about how it went. Raises sandbox.Unavailable, running nothing, if it cannot be contained."""
    settings = ctx.target_config
    done, output = _contained(replace(ctx, timeout=limit), config.generate_argv(settings), False)
    command = f"the codebase's generator, `{settings.generate_command}`,"
    exit_code = None if done.timed_out else done.exit_code
    if done.timed_out:
        note = f"{command} was stopped at its time limit of {limit:g} seconds"
    elif exit_code != 0:
        note = _said(f"{command} exited {exit_code}", output)
    else:
        note = f"{command} exited 0"
    return CheckResult(exit_code == 0, note, output=output, timed_out=done.timed_out, contained={"network": False},
                       exit_code=exit_code, name=GENERATOR)

def set_up(checkout, settings, timeout=None, on_child=None):
    """The codebase's setup command alone, contained as before its tests: with the network, its home writable.
    Run before its tests, and once before a run's planning dialogue (FR-179). Its standard error joins its output,
    and every line is kept in SETUP_LOG (FR-181).
    Returns (how it ended, its output, a note a person reads: "" if it passed)."""
    ctx = CheckContext(run=None, step=None, checkout=checkout, target_config=settings, changed=set(),
                       envelope=None, before="", on_child=on_child, timeout=timeout)
    done, output = _contained(ctx, config.setup_argv(settings), True, home_writable=True, log=SETUP_LOG)
    if not done.timed_out and done.exit_code == 0:
        return done, output, ""
    how = _unfinished("setup command", timeout) if done.timed_out else f"the setup command exited {done.exit_code}"
    return done, output, _said(f"{how}; its whole output is in {SETUP_LOG} in the checkout", output)


def _set_up_then(ctx, argv) -> tuple[int | None, str, dict]:
    """The codebase's setup command, if it names one, then `argv`, both contained as its tests are."""
    settings, how = ctx.target_config, {"network": ctx.target_config.test_network}
    if settings.setup_command:
        how["setup"] = {"network": True}
        done, output, failed = set_up(ctx.checkout, settings, ctx.timeout, ctx.on_child)
        if failed:
            raise SetupFailed(failed, output, done.timed_out, how)
    done, output = _contained(ctx, argv, settings.test_network)
    return (None if done.timed_out else done.exit_code), output, how


def _contained(ctx, argv, network, home_writable=False, log=None):
    """Run one of the codebase's commands in the checkout, contained. Returns (how it ended, its output, cut).
    With `log`, a path in the checkout, its standard error joins its output, and every line is kept there, uncut,
    replacing the last (FR-181)."""
    settings, lines = ctx.target_config, []
    home = config.codebase_home(ctx.checkout.target) if settings.setup_command else None
    readable = [pathlib.Path(ctx.checkout.target) / path for path in settings.readable]    # a whole path stays whole
    wrapped = sandbox.command(argv, ctx.checkout.path, network, settings.tools, home, home_writable, readable)
    stderr = subprocess.STDOUT if log else ctx.stderr_file
    done = proc.run(wrapped, ctx.checkout.path, ctx.timeout, lines.append, stderr, on_child=ctx.on_child)
    if log:
        kept = ctx.checkout.path / log
        workspace.keep_out_of_git(kept.parent)
        kept.write_text("\n".join(lines) + "\n")
    return done, kept_output(lines)


def _unfinished(command, limit) -> str:
    """The note of a check whose command was stopped at its time limit, naming that limit (engine.failed)."""
    return f"the {command} did not finish within {limit:g} seconds"


def _said(note, output) -> str:
    """A reason a person reads, ending with what the command last said."""
    last = [line for line in output.splitlines() if line.strip()][-SUMMARY_LINES:]
    return note + (":\n" + "\n".join(last) if last else "")


OUTPUT_LIMIT = 20000    # how much of a test run's output is kept and passed on (FR-096)


def kept_output(lines) -> str:
    """A command's output, cut to OUTPUT_LIMIT by keeping its beginning and its end.

    The beginning says which tests ran and what failed first; the end carries the summary
    and the last error. Cutting only the front lost the first and kept a run of repeats.
    """
    text = "\n".join(lines)
    if len(text) <= OUTPUT_LIMIT:
        return text
    head, tail = text[:OUTPUT_LIMIT // 3], text[-(OUTPUT_LIMIT - OUTPUT_LIMIT // 3):]
    left_out = text.count("\n") - head.count("\n") - tail.count("\n")
    return f"{head}\n… {left_out} lines left out …\n{tail}"
SUMMARY_LINES = 5       # how many of its last lines a failure's note carries


def _coverage(ctx) -> dict | None:
    """What the test command's coverage report says (FR-110), or None where the codebase measures none or the
    report is not there. Coverage.py's JSON: the total, and each file's, in percent to one decimal."""
    report = ctx.target_config.coverage_report
    path = ctx.checkout.path / report if report else None
    if not path or not path.is_file():
        return None
    data = json.loads(path.read_text())
    files = {name: round(f["summary"]["percent_covered"], 1) for name, f in data.get("files", {}).items()}
    return {"coverage": round(data["totals"]["percent_covered"], 1), "files": files}


FAILING_KEPT = 20      # how many failing tests a test step keeps, each with its message (FR-141)
TEST_RUNS = ("baseline", "tests_fail_first", "tests_pass")     # the checks that run the codebase's tests
MESSAGE_LENGTH = 300   # how much of each failing test's message is kept


def _failing(ctx) -> dict | None:
    """The tests the codebase's JUnit XML test report names as failing or in error (FR-141), or None where it names
    no report, or the report is not there or cannot be read. JUnit XML is what nearly every test runner writes."""
    report = ctx.target_config.test_report
    path = ctx.checkout.path / report if report else None
    if not path or not path.is_file():
        return None
    try:
        cases = list(ElementTree.parse(path).getroot().iter("testcase"))
    except ElementTree.ParseError:
        return None
    found = []
    for case in cases:
        wrong = next((child for child in case if child.tag in ("failure", "error")), None)
        if wrong is not None:
            said = wrong.get("message") or (wrong.text or "").strip()
            test = "::".join(part for part in (case.get("classname"), case.get("name")) if part)
            found.append({"test": test, "message": " ".join(said.split())[:MESSAGE_LENGTH]})
    return {"count": len(found), "tests": found[:FAILING_KEPT]}


def _tests_judged(ctx, judge, argv=None) -> CheckResult:
    """Run the tests (or `argv`, run as they are), then let `judge(exit code)` say (passed, note). Output and
    containment are kept, and so is the coverage the run measured, if the codebase measures it (FR-110)."""
    settings = ctx.target_config
    for report in (settings.coverage_report, settings.test_report, settings.scenario_report):
        if report:      # a report left by an earlier run must not pass for this one's
            (ctx.checkout.path / report).unlink(missing_ok=True)
    try:
        code, output, contained = _set_up_then(ctx, argv or config.test_argv(ctx.target_config))
    except SetupFailed as failed:
        return CheckResult(False, f"the tests were not run, because {failed.note}", output=failed.output,
                           timed_out=failed.timed_out, contained=failed.contained)
    if code is None:
        return CheckResult(False, _unfinished("test command", ctx.timeout),
                           output=output, timed_out=True, contained=contained)
    passed, note = judge(code)
    return CheckResult(passed, note if passed else _said(note, output), output=output, contained=contained,
                       measured=_coverage(ctx), failing=_failing(ctx), exit_code=code)


def measured_before(store, run_id) -> dict | None:
    """The first coverage the run measured: the tests run before anything changed (FR-110)."""
    for step in store.query("steps", {"run_id": run_id}):
        found = next((c["measured"] for c in step.checks or [] if c.get("measured")), None)
        if found:
            return found
    return None


@register("coverage_holds")
def coverage_holds(ctx) -> CheckResult:
    """Coverage after the run is not below the codebase's floor, and the run did not lower it by more than the
    codebase allows (FR-110). A smell: reported, never a reason to send work back."""
    if ctx.later:       # a focused green runs part of the suite (FR-205)
        return CheckResult(True, "judged at the last scenario's green, over the whole suite")
    settings = ctx.target_config
    after = _coverage(ctx)
    if not after:
        return CheckResult(True, "coverage is not measured on this codebase")
    before = measured_before(ctx.store, ctx.run.id) if ctx.store else None
    said = f"coverage {after['coverage']}%"
    wrong = []
    if before:
        change = round(after["coverage"] - before["coverage"], 1)
        said = f"coverage {before['coverage']}% before, {after['coverage']}% after ({change:+.1f})"
        if settings.coverage_drop and -change > settings.coverage_drop:
            lower = sorted(((round(after['files'].get(f, 0) - p, 1), f) for f, p in before["files"].items()
                            if after["files"].get(f, 0) < p))[:5]
            wrong.append(f"it fell by more than {settings.coverage_drop:g} points; most: "
                         + ", ".join(f"{f} ({d:+.1f})" for d, f in lower))
    if settings.coverage_floor and after["coverage"] < settings.coverage_floor:
        wrong.append(f"it is below this codebase's floor of {settings.coverage_floor:g}%")
    return CheckResult(not wrong, "; ".join([said, *wrong]))


@register("baseline")
def baseline(ctx) -> CheckResult:
    """Before anything changes: the existing tests pass, or there are none. It keeps which tests there were, as its
    report names them, so red can judge only the run's new ones (FR-176); and, where the codebase has a scenario
    report, which of the operator's scenarios ran (FR-192) and which are left to build, in their files' order
    (FR-205)."""
    none = ctx.target_config.no_tests_exit_code
    judged = _tests_judged(ctx, lambda code: (True, "no prior tests") if code == none else
                           (True, "") if code == 0 else (False, "the existing tests were already failing"))
    if (ran := _scenarios_run(ctx)) is not None:
        judged = replace(judged, scenarios=sorted(ran),
                         to_build=[name for name in _operator_scenarios(ctx) if name not in ran])
    return _keeping_known(ctx, judged)


def _keeping_known(ctx, judged) -> CheckResult:
    """`judged`, keeping a short hash of each test its report names, so red can tell the run's new tests from the ones
    there before (FR-176, FR-205); as it was where there is no report."""
    cases = _cases(ctx)
    return replace(judged, known=sorted({_short(test) for test, _ in cases})) if cases is not None else judged


# ---- the operator's scenarios (FR-192) ----
# Each scenario in a hand-built feature file is the operator's, named "<feature file>: <title>". The codebase's
# Gherkin runner writes a Cucumber JSON report (every runner can: pytest-bdd, cucumber-js, cucumber-jvm, godog,
# behave), which names each scenario it ran, by its file and title, and how each step went. A scenario tagged @wip
# is written ahead of its run, and is left out until that run takes the tag off.

@register("scenarios_bound")
def scenarios_bound(ctx) -> CheckResult:
    """Every scenario of the operator's has a test that runs it (FR-192): the scenario report red's tests wrote, or
    the baseline's, names it. A scenario no test binds is never run, so it could never stop a run. In a run built one
    scenario at a time, the scenarios still to come are excused, and one bound before its turn is refused (FR-205)."""
    wanted, unread = _scenarios_wanted(ctx)
    if unread:
        return unread
    ran = (_scenarios_run(ctx) or {}).keys() | set(_scenarios_before(ctx) or ())
    early = [name for name in ctx.later if name in ran]
    if early:
        return CheckResult(False, "these scenarios are bound before their turn: " + "; ".join(early[:FAILING_KEPT])
                           + ". Bind only the scenario this step builds")
    missing = [name for name in wanted if name not in ran and name not in ctx.later]
    if missing:
        return CheckResult(False, "these scenarios of the operator's have no test that runs them: "
                           + "; ".join(missing[:FAILING_KEPT]) + ". Bind each with the codebase's Gherkin runner, "
                           "so its scenario report names it")
    return CheckResult(True, f"each of the operator's {len(wanted)} scenarios has a test")


@register("scenarios_pass")
def scenarios_pass(ctx) -> CheckResult:
    """Every scenario of the operator's ran with the whole suite and each of its steps passed (FR-192): the run is
    done only when they pass. A skipped or undefined step is not a pass. While scenarios are left to build, the
    focused green judges those built so far (FR-205)."""
    wanted, unread = _scenarios_wanted(ctx)
    if unread:
        return unread
    if ctx.later:       # a focused green names only the scenarios built so far (FR-205)
        built_so_far = [name for name in _bound_scenarios(ctx) if name not in ctx.later]
        return _judged(ctx, built_so_far, f"each of the {len(built_so_far)} scenarios built so far passes")
    return _judged(ctx, wanted, f"each of the operator's {len(wanted)} scenarios passes")


@register("scenarios_pass_since_baseline")
def scenarios_pass_since_baseline(ctx) -> CheckResult:
    """`scenarios_pass` for a step that binds no scenario: a tidy's `test`, whose workflow names this check in its
    place (FR-207). Each of the operator's scenarios the baseline's report ran must still pass; the rest are left,
    named, for the run that builds them. Where the baseline kept no list of those it ran, every scenario is held, as
    `scenarios_pass` holds them. A tidy that breaks a scenario is sent back first by `tests_pass`, which runs before
    this check and names it; in a real run this check refuses only where the tests pass but a scenario that ran
    before is no longer run or is skipped (a tidy that deletes glue, say)."""
    wanted, unread = _scenarios_wanted(ctx)
    if unread:
        return unread
    if _scenarios_before(ctx) is None:          # no list to go by: held to every scenario
        return _judged(ctx, wanted, f"each of the operator's {len(wanted)} scenarios passes")
    left = _bound_scenarios(ctx)                # those the baseline did not run (FR-194)
    held = [name for name in wanted if name not in left]
    if held:
        passing = f"each of the {len(held)} scenarios that ran before passes"
    else:
        passing = "no scenario of the operator's ran before, so none is held"
    if left:
        passing += "; left for the run that builds them: " + "; ".join(left)
    return replace(_judged(ctx, held, passing), left=left or None)


def _judged(ctx, names, passing) -> CheckResult:
    """`names` all pass, saying `passing`; or each that does not, named (FR-192)."""
    wrong = _scenarios_not_passing(ctx, names)
    if wrong:
        return CheckResult(False, "these scenarios of the operator's do not pass: " + "; ".join(wrong[:FAILING_KEPT]))
    return CheckResult(True, passing)


TAG_LATER = "@wip"      # a scenario written ahead of its run: left out until that run takes the tag off
SCENARIO = re.compile(r"^\s*(?:Scenario(?: Outline| Template)?|Example):\s*(.+?)\s*$")


def _scenarios_wanted(ctx) -> tuple[list[str], CheckResult | None]:
    """The operator's scenarios a run must run, and, where it cannot tell which ran, the result saying so."""
    wanted = _operator_scenarios(ctx)
    if not wanted:
        return wanted, CheckResult(True, "the codebase has no operator scenarios")
    if not ctx.target_config.scenario_report:
        return wanted, CheckResult(True, f"not checked: the codebase has {len(wanted)} operator scenarios and no"
                                   " scenario_report setting to read which ran")
    if _scenarios_run(ctx) is None:
        return wanted, CheckResult(False, f"the tests wrote no scenario report at {ctx.target_config.scenario_report},"
                                   " so which of the operator's scenarios ran cannot be read")
    return wanted, None


def _operator_scenarios(ctx) -> list[str]:
    """The scenarios in the codebase's hand-built feature files, but those tagged @wip, as "<file>: <title>"."""
    root = ctx.checkout.path
    return list(dict.fromkeys(name for file in _feature_files(ctx) for name in
                              _untagged(file, (root / file).read_text("utf-8", "replace"))))


def _feature_files(ctx) -> list[str]:
    """The codebase's hand-built feature files, from its root."""
    root = ctx.checkout.path
    return sorted({file.relative_to(root).as_posix() for entry in ctx.target_config.hand_built
                   for file in ([root / entry] if entry.endswith(".feature") else (root / entry).rglob("*.feature"))
                   if file.is_file()})


def _untagged(path, text):
    """Each scenario of one feature file not tagged @wip, itself or by its feature, as "<path>: <title>"."""
    tags, of_feature = [], []
    for line in text.splitlines():
        words = line.strip()
        if words.startswith("@"):
            tags += words.split("#")[0].split()
        elif words.startswith("Feature:"):
            of_feature, tags = tags, []
        elif match := SCENARIO.match(line):
            if TAG_LATER not in of_feature + tags:
                yield f"{path}: {match.group(1)}"
            tags = []
        elif words and not words.startswith("#"):
            tags = []


def _scenarios_run(ctx) -> dict[str, bool] | None:
    """Each scenario the scenario report names, as "<file>: <title>", and whether every step of it passed (an
    outline's examples each count); None where the codebase names no report, or it is missing or cannot be read."""
    report = ctx.target_config.scenario_report
    try:
        features = json.loads((ctx.checkout.path / report).read_text()) if report else None
    except (OSError, ValueError):
        return None
    if not isinstance(features, list):
        return None
    ran, files = {}, _feature_files(ctx)
    for feature in features:
        for element in feature.get("elements") or []:
            if element.get("type", "scenario") != "scenario":
                continue        # a Background is reported beside its scenarios
            name = f"{_feature_file(ctx, feature.get('uri'), files)}: {element.get('name', '')}"
            steps = element.get("steps") or []
            passed = bool(steps) and all((step.get("result") or {}).get("status") == "passed" for step in steps)
            ran[name] = ran.get(name, True) and passed
    return ran


def _feature_file(ctx, uri, files) -> str:
    """A report's feature file, as one of `files` names it from the codebase's root, as runners spell it differently:
    pytest-bdd from the test file (`tests/../features/x.feature`) or from its features folder (`x.feature`), others
    from the root or in full. A path no file ends with is kept as it is."""
    path = os.path.normpath(str(uri or "").removeprefix("file://"))
    path = pathlib.Path(os.path.relpath(path, ctx.checkout.path) if os.path.isabs(path) else path).as_posix()
    return next((file for file in files if file == path or file.endswith("/" + path)), path)


def _scenarios_not_passing(ctx, names) -> list[str]:
    """Each of `names` the scenario report shows not passing, or does not show at all, as "<name> (did not pass)" or
    "<name> (not run)" (FR-192, FR-205); none where the report cannot be read, which `scenarios_pass` has already
    said on its own (`_scenarios_wanted` returns first), so a missing report is not blamed on the build."""
    ran = _scenarios_run(ctx)
    if ran is None:
        return []
    return [f"{name} ({'not run' if name not in ran else 'did not pass'})" for name in names if not ran.get(name)]


def _scenarios_before(ctx) -> list | None:
    """The operator's scenarios the run's baseline report already ran, as `baseline` kept them; None where it kept
    none."""
    step = _latest_step(ctx, KNOWN_TESTS_FROM)
    return next((check["scenarios"] for check in (step.checks if step else None) or []
                 if check.get("scenarios") is not None), None)


def _bound_scenarios(ctx) -> list[str]:
    """The operator's scenarios the run bound: those the baseline's report had not already run (FR-194)."""
    before = set(_scenarios_before(ctx) or ())
    return [name for name in _operator_scenarios(ctx) if name not in before]


@register("tests_fail_first")
def tests_fail_first(ctx) -> CheckResult:
    """The new tests fail before the change is built. "No tests found" is not a failing test.

    Nor is a test file that cannot be read as code (FR-089): it fails whatever is built, and
    the builder, who may not touch tests, could never make it pass.

    Where the codebase names a `red_command`, the run's own test files are run alone first (FR-152). Red settles there
    when a test among them fails, as the test report names. It also settles there when none fails and the report names
    a new test that held. Either way, no new test among them may hold unless the test writer named it in
    `already_true` (FR-176). Anything else is settled by the whole suite, as before: they find nothing to run, exit
    failing with no failing test named, or hold with no new test the factory can tell (the baseline kept no names, or
    the report names none).
    """
    settings = ctx.target_config
    if settings.tests_readable_command:
        done, output = _contained(ctx, config.tests_readable_argv(settings), False)
        if done.timed_out:
            return CheckResult(False, _unfinished("tests_readable_command", ctx.timeout),
                               output=output, timed_out=True, contained={"network": False})
        if done.exit_code != 0:
            return CheckResult(False, _said("the new tests cannot be read as code, so they describe nothing", output),
                               output=output, contained={"network": False})
    judge = functools.partial(_judged_red, settings.no_tests_exit_code)
    alone = _run_alone(ctx, judge) if settings.red_command else None
    return alone or _tests_judged(ctx, judge)       # anything else is settled by the whole suite


def _judged_red(none, code) -> tuple[bool, str]:
    """How red judges a test command's exit code: failing, and not with the code for "no tests found"."""
    if code == 0:
        return False, "the new tests pass before anything was built, so they do not describe the change"
    if code == none:
        return False, "the test command found no tests to run; the new tests were not collected"
    return True, ""


def _run_alone(ctx, judge) -> CheckResult | None:
    """The run's own test files, run alone with the codebase's red command (FR-152): what they did, where it settles
    red; else None, for the whole suite. It settles red on a timeout; where a test among them fails, as the test
    report names; and where none fails and the report names a new test that held, so each can be judged as a guard
    (FR-176). The operator, 2026-12-25: focused tests for each scenario, the whole suite at review time."""
    argv = _focused_argv(ctx)
    if argv is None:
        return None
    paths = run_test_files(ctx.checkout, ctx.target_config)
    alone = _tests_judged(ctx, judge, argv)
    if alone.timed_out:
        return alone
    failing_count = (alone.failing or {}).get("count") or 0
    some_failed = alone.exit_code != 0 and failing_count > 0
    none_failed = alone.exit_code == 0
    if not (some_failed or none_failed):     # nothing collected, or failing with no failing test named
        return None
    holding = _holding(ctx)
    if none_failed and not holding:      # no new test the factory can tell: the whole suite, as before
        return None
    unnamed = _unnamed(holding, _already_true(ctx))
    if unnamed:      # FR-176: each new test fails, unless the test writer named it as a guard
        return replace(alone, passed=False, note=(
            "these new tests pass before anything was built, so they do not describe the change: "
            + ", ".join(unnamed[:FAILING_KEPT]) + ". Make each fail before the build, or, where the plan marks "
            "it as a guard on existing behaviour, list it in already_true with why"))
    said = "fail" if some_failed else "hold, each new test among them named as a guard on existing behaviour"
    return replace(alone, passed=True, note=f"the run's test files, run alone, {said}: " + ", ".join(paths))


def _focused_argv(ctx) -> list[str] | None:
    """The focused tests (FR-152, FR-205): the codebase's red command over the run's own test files; None where it
    names no red command or the run has no test files of its own."""
    settings = ctx.target_config
    paths = run_test_files(ctx.checkout, settings) if settings.red_command else []
    return config.red_argv(settings, paths) if paths else None


def _cases(ctx) -> list[tuple[str, bool]] | None:
    """Each test the test report names, as (its id, whether it held: neither failed, erred nor was skipped); None
    where there is no report or it cannot be read."""
    outcomes = _case_outcomes(ctx)
    return None if outcomes is None else [(test, how == "held") for test, how in outcomes]


def _case_outcomes(ctx) -> list[tuple[str, str]] | None:
    """Each test the test report names, as (its id, "held" | "failed" | "skipped"), an error counted as failed; None
    where there is no report or it cannot be read."""
    report = ctx.target_config.test_report
    try:
        cases = list(ElementTree.parse(ctx.checkout.path / report).getroot().iter("testcase")) if report else None
    except (OSError, ElementTree.ParseError):
        return None
    if cases is None:
        return None

    def how(case):
        tags = {child.tag for child in case}
        return "failed" if tags & {"failure", "error"} else "skipped" if "skipped" in tags else "held"
    return [("::".join(part for part in (case.get("classname"), case.get("name")) if part), how(case))
            for case in cases]


def _short(test) -> str:
    """A test's id, shortened to a hash for keeping: a codebase may have thousands (FR-176)."""
    return hashlib.sha1(test.encode()).hexdigest()[:12]


def _holding(ctx) -> list[str]:
    """The run's new tests that held, as red's report names them: new meaning not among the tests the baseline or the
    previous scenario's green named (FR-176, FR-205). Where the baseline kept no names (no report), none is judged,
    so red decides as before."""
    known = _known_at_red(ctx)
    if known is None:
        return []
    return [test for test, held in _cases(ctx) or [] if held and _short(test) not in known]


def _latest_step(ctx, name):
    """The latest step of this name in this run, or None."""
    if ctx.store is None or ctx.run is None:
        return None
    return next(iter(ctx.store.query("steps", {"run_id": ctx.run.id, "name": name}, order="-id", limit=1)), None)


def _known_before(ctx) -> set | None:
    """The tests the run's baseline named, as `baseline` kept them, or None where it kept none."""
    step = _latest_step(ctx, KNOWN_TESTS_FROM)
    checks = step.checks if step is not None else None
    found = next((check["known"] for check in checks or [] if check.get("known") is not None), None)
    return set(found) if found is not None else None


def _known_at_red(ctx) -> set | None:
    """The tests red takes as there before: the baseline's, and those the latest passing `test` since the baseline
    named, that is the previous scenario's green in a run built one at a time (FR-205); None where the baseline kept
    none."""
    known = _known_before(ctx)
    baseline = _latest_step(ctx, KNOWN_TESTS_FROM)
    if known is None or baseline is None:
        return known
    greens = ctx.store.query("steps", {"run_id": ctx.run.id, "name": GREEN_FROM}, order="-id")
    green = next((step for step in greens if step.passed and step.id > baseline.id), None)
    kept = next((check["known"] for check in (green.checks if green else None) or [] if check.get("known") is not None),
                [])
    return known | set(kept)


def _already_true(ctx) -> list[str]:
    """What the run's test writer named in `already_true`: new tests the plan marks as a guard on existing
    behaviour, and so pass before the build (FR-176). Each entry is a test's name, or a name and why. Every attempt's
    names count: a test writer sent back names only what red named last, not what it named before (target_c run 214)."""
    if ctx.store is None or ctx.run is None:
        return []
    attempts = ctx.store.query("steps", {"run_id": ctx.run.id, "name": ALREADY_TRUE_FROM})
    named = [entry for attempt in attempts for entry in (attempt.produced or {}).get("already_true") or []]
    return [str(entry.get("test", "")) if isinstance(entry, dict) else str(entry) for entry in named]


def _unnamed(holding, named) -> list[str]:
    """The holding tests no entry of `named` names: an entry names a test by its full id, as the report spells it or
    as pytest does (`tests/test_x.py::test_y`), its name, or its name without the parameters (so `test_x` names every
    `test_x[...]`). An entry with words after its name, "test_x[a], [b]" or "test_x (all 8 cases)", names it by its
    first word without the parameters, so every case of that test (target_c run 213). An entry that is the whole name
    or id names it first, as a runner that names tests in sentences spells them (Vitest's "suite > it does x")."""
    def names(test, entry):
        name = test.rsplit("::", 1)[-1]
        if entry.strip() in (test, name):
            return True
        entry, *words = entry.strip().split(maxsplit=1)
        entry = entry.rstrip(",;").replace(".py::", "::").replace("/", ".")
        if words:
            entry = entry.split("[", 1)[0]
        return entry in (test, test.split("[", 1)[0], name, name.split("[", 1)[0]) or test.endswith("::" + entry)
    return [test for test in holding if not any(entry and names(test, entry) for entry in named)]


def run_files(checkout) -> list[str]:
    """The files the run has added or changed, and not deleted, since it started."""
    return sorted(name for name in checkout.touched_since_base() if (checkout.path / name).is_file())


def run_test_files(checkout, settings) -> list[str]:
    """The files under the test paths the run has added or changed, and not deleted, since it started; where the
    codebase names its `test_files`, only those whose names match one (FR-187). A helper, such as a script a test
    starts, is no test file: a runner given it by name may run it, and fail before any test has run."""
    tests = [name for name in run_files(checkout) if under(name, settings.test_paths)]
    if not settings.test_files:
        return tests
    return [name for name in tests if _is_test_file(name, settings.test_files)]


def scenario_glue(ctx, every) -> list[str] | None:
    """The run test files (`every`) that bind the operator's scenarios the run bound (FR-194): each that names one of
    their feature files, as pytest-bdd's `scenarios("../features/x.feature")` or a constant `FEATURE = "x.feature"`
    does (Q786). [] when the run bound none, or the codebase names no scenario_report, so FR-194 is not checked. None
    when a bound scenario's feature file is named by no run test file (its glue binds a folder, or names no file): its
    glue cannot be told, so every run test file must run."""
    if not ctx.target_config.scenario_report:
        return []
    features = {name.partition(": ")[0] for name in _bound_scenarios(ctx)}
    texts = {path: (ctx.checkout.path / path).read_text("utf-8", "replace") for path in every}
    binding = {feature: [path for path in every if _names_feature(texts[path], feature)] for feature in features}
    if not all(binding.values()):
        return None
    return [path for path in every if any(path in paths for paths in binding.values())]


def break_test_files(every, glue, test) -> list[str]:
    """The run test files a break is judged by (FR-185): the one holding the break's own test, and the scenario glue,
    each once, in `every`'s order. Every run test file where no file holds the test (a bare name, a sentence) or the
    glue cannot be told (`glue` None): a break then loses speed, never FR-194's credit."""
    own = [path for path in every if _file_holds(path, test)]
    if not own or glue is None:
        return every
    return [path for path in every if path in own or path in glue]


def _file_holds(path, test) -> bool:
    """Whether the test file at `path` holds the test a break names: the name begins with the file's path, as pytest
    spells it (`tests/test_x.py::test_y`) or a JUnit report does (`tests.test_x::test_y`, `tests.test_x.TestY::test_y`),
    compared as `comparable_name` reads both. A bare name (`test_y`) or a sentence (`suite > does x`) is held by
    none."""
    file = comparable_name(path)[:-1]
    named = comparable_name(test)[:-1]
    return len(named) > len(file) and named[:len(file)] == file


def _names_feature(text, feature) -> bool:
    """Whether a test file's text names this feature file by its own name, quoted or after a folder: `x.feature` is
    named by `"x.feature"` and `"../features/x.feature"`, never by `"max.feature"`."""
    name = re.escape(pathlib.PurePosixPath(feature).name)
    return re.search(rf"[\"'/]{name}[\"']", text) is not None


def _is_test_file(name, patterns) -> bool:
    """Whether a file's own name, without its folders, matches one of the codebase's `test_files` patterns."""
    own_name = pathlib.PurePosixPath(name).name
    return any(fnmatch.fnmatchcase(own_name, pattern) for pattern in patterns)


@register("tests_pass")
def tests_pass(ctx) -> CheckResult:
    """Every test passes: the new ones and the ones that were already there. While scenarios are left to build after
    this one (FR-205), only the focused tests run: the red command over the run's own test files, which hold the
    glue of the scenarios built so far and the tests placed under them (the operator, 2026-12-25: "just focused test
    for each scenario for quickness and the whole suite at review time"); the whole suite runs after the last, and on
    a codebase with no red_command. A pass keeps the tests it named, for red to read (FR-176); a failure names each
    scenario that passed before this build which the scenario report shows not passing or does not show at all:
    those built before this one and, where the whole suite ran, those the baseline ran, so a tidy that breaks one is
    sent back naming it (FR-207)."""
    argv = _focused_argv(ctx) if ctx.later else None
    # The focused tests leave the baseline's scenarios out of the report, which would call each "not run" (the
    # operator, Q879): they are named only where the whole suite ran.
    ran_before = [] if argv else (_scenarios_before(ctx) or [])

    def judge(code):
        if code == 0:
            return True, ""
        broken = _scenarios_not_passing(ctx, [*ran_before, *ctx.built])
        return False, "the tests fail" + ("; this build broke scenarios that passed before it: "
                                          + "; ".join(broken[:FAILING_KEPT]) if broken else "")

    judged = _tests_judged(ctx, judge, argv)
    if argv:        # part of the suite: its coverage is not the run's (FR-110)
        judged = replace(judged, measured=None)
    return _keeping_known(ctx, judged) if judged.passed else judged


# ---- breaks: would each new test fail if what it claims were broken? (FR-185) ----

BREAKS_CHECK = "tests_caught_breaks"     # its note is what the final reviews are told (inputs.breaks_found)
BREAK_KEYS = ("file", "find", "replace", "test")    # what a break names; `why` is for the person who reads it
BREAK_SHOWN = 80                                    # how much of a break's text a note shows
A_SECOND = 1_000_000_000                           # in nanoseconds


@register(BREAKS_CHECK)
def tests_caught_breaks(ctx) -> CheckResult:
    """Each break the run's breaker proposed is made in turn, the test files it is judged by (the break's own test's
    file and the scenario glue, `break_test_files`) run alone with the codebase's red command, and the checkout put back
    at its last commit before the next (FR-185). A smell (FR-107): found when a test held under its break, a break
    proved nothing, a new test was given no break that did, or none was caught.
    What survived is kept as data, for `no_test_survived` to send back (the operator's "A", 2026-12-18)."""
    settings = ctx.target_config
    if not (settings.red_command and settings.test_report):
        return CheckResult(True, "breaks are not tried on this codebase: it names no red_command and test_report")
    if ctx.checkout.dirty():        # only a break left by a factory that stopped mid-way can be here: `test` committed
        ctx.checkout.undo()
        return CheckResult(False, "the breaks were not tried: the checkout held changes its last commit does not;"
                                  " they were put back")
    needing = _needing_breaks(ctx)      # read from the test step's report, before a break replaces it
    proposed = _proposed_breaks(ctx)
    if not proposed and needing == []:
        return CheckResult(True, "no break was proposed, and none was needed: the test writer named every new test"
                                 " in already_true")
    if not proposed:
        return CheckResult(False, "no break was proposed, so no new test was tried")
    code = [name for name in run_files(ctx.checkout) if not under(name, settings.test_paths)]
    since = time.time_ns()      # later than any break an earlier pass through `test` made (Q699, 2026-12-14)
    every = run_test_files(ctx.checkout, settings)
    glue = scenario_glue(ctx, every)        # once for the whole pass, not once for each break
    tried = [(entry, *_tried(ctx, entry, code, since, number, every, glue))  # the driver guards a smell's sandbox
             for number, entry in enumerate(proposed, start=1)]
    made = [entry["test"] for entry, how, *_ in tried if how != "unproven"]    # a break that proved nothing tried none
    unbroken = _unnamed(needing, made) if needing is not None else []
    fell = sorted({name for *_, failed in tried for name in failed})     # FR-194: the scenarios some break failed
    return replace(_breaks_said(tried, unbroken, needing), scenarios=fell)


def _needing_breaks(ctx) -> list[str] | None:
    """The new tests that should each be given a break: those the test step's report names and the baseline did not,
    less those the test writer named in already_true (FR-176). None where either report is missing."""
    known, cases = _known_before(ctx), _cases(ctx)
    if known is None or cases is None:
        return None
    new = [test for test, _ in cases if _short(test) not in known]
    return _unnamed(new, _already_true(ctx))


def _proposed_breaks(ctx) -> list:
    """What the latest reply of the run's breaker proposed in `breaks` (FR-185); [] where it proposed no list."""
    step = _latest_step(ctx, BREAKS_FROM)
    said = step.produced if step is not None and isinstance(step.produced, dict) else {}
    breaks = said.get("breaks")
    return breaks if isinstance(breaks, list) else []


def _tried(ctx, entry, code, since, number, every, glue) -> tuple[str, str, list]:
    """One break, made, judged and put back: ("caught" | "survived" | "unproven", why it proved nothing, the operator's
    scenarios the scenario report says did not pass under it (FR-194)).

    Each break gets a modification time of its own, later than `since` and than the file's own, and the file gets
    its original one back. So a language that caches compiled files by time and size (Python does, to the second)
    never runs an earlier break's code, from this pass through `test` or an earlier one."""
    unusable = _unusable(ctx, entry, code)
    if unusable:
        return "unproven", unusable, []
    file = ctx.checkout.path / entry["file"]
    before = file.stat()
    broken = file.read_bytes().replace(entry["find"].encode(), entry["replace"].encode())
    its_time = max(since, before.st_mtime_ns) + number * A_SECOND
    try:
        file.write_bytes(broken)
        os.utime(file, ns=(before.st_atime_ns, its_time))
        how, why = _judged_break(ctx, entry["test"], break_test_files(every, glue, entry["test"]))
        failed = [name for name, passed in (_scenarios_run(ctx) or {}).items() if not passed]
        return how, why, (failed if how != "unproven" else [])
    finally:
        ctx.checkout.undo()     # from the commit `test` made, not from memory: a factory that stops here loses nothing
        os.utime(file, ns=(before.st_atime_ns, before.st_mtime_ns))


def _unusable(ctx, entry, code) -> str:
    """Why a proposed break cannot be made as given; "" when it can (FR-185). `code`: the run's changed files outside
    its tests, as breaking a test file proves nothing about the code."""
    named = isinstance(entry, dict) and all(isinstance(entry.get(key), str) for key in BREAK_KEYS)
    if not named or not all(entry[key].strip() for key in ("file", "find", "test")):
        return "it does not name a file, the text to find, its replacement and a test"
    if entry["file"] not in code:
        return f"{entry['file']} is not a file the run changed outside its tests"
    found = (ctx.checkout.path / entry["file"]).read_bytes().count(entry["find"].encode())
    if found != 1:
        return f"the text to find is in {entry['file']} {found} times, not once"
    if entry["find"] == entry["replace"]:
        return "its replacement is the text it finds, so it breaks nothing"
    return ""


def _judged_break(ctx, test, paths) -> tuple[str, str]:
    """The test files the break is judged by (`break_test_files`), run alone with a break made, and how the test it
    names went: caught when a case the name covers failed or erred; survived when every one held. A skip proves nothing:
    the test did not run, so a break it was skipped under is unproven, not caught (FR-185).

    Each run deletes and replaces the test step's report, so after `try_breaks` the report on disk is the last
    break's, not `test`'s. Nothing after `test` reads it today; a step that does must not rely on it."""
    ran = _tests_judged(ctx, lambda code: (True, ""), config.red_argv(ctx.target_config, paths))
    if not ran.passed:      # its setup failed, or it did not finish in time
        return "unproven", ran.note.splitlines()[0]
    cases = _case_outcomes(ctx)
    if cases is None:
        return "unproven", "the tests wrote no report the factory can read"
    covered = [how for case, how in cases if not _unnamed([case], [test])]
    if not covered:
        return "unproven", ("the test report names no such test (if a helper among the run's test files fails when"
                            " run alone, name the test files in test_files)")
    if "failed" in covered:
        return "caught", ""
    if "skipped" in covered:
        return "unproven", "the test was skipped under its break, so it did not run"
    return "survived", ""


def _breaks_said(tried, unbroken, needing) -> CheckResult:
    """What a person reads of the breaks:
    - how many were caught;
    - each test that survived, with the break that left it standing;
    - each break that proved nothing, and why;
    - each new test given no break that proved anything.

    It passes when none survived, every break proved something, every new test was given one, and one was caught or
    none was needed (FR-185)."""
    def named(entry):
        return f"{entry.get('test')} in {entry.get('file')}" if isinstance(entry, dict) else repr(entry)[:BREAK_SHOWN]

    def broken(entry):
        return f"{entry['find'][:BREAK_SHOWN]!r} -> {entry['replace'][:BREAK_SHOWN]!r}"

    survivors = [{"test": named(entry), "break": broken(entry), "why": entry.get("why") or "no reason given"}
                 for entry, how, *_ in tried if how == "survived"]
    survived = [f"{each['test']}, broken by {each['break']} ({each['why']})" for each in survivors]
    unproven = [f"{named(entry)} ({why})" for entry, how, why, _ in tried if how == "unproven"]
    caught = sum(how == "caught" for _, how, *_ in tried)
    said = [f"{len(tried)} breaks tried: {caught} caught, {len(survived)} survived, {len(unproven)} proved nothing"]
    if survived:
        said.append("these tests still pass with what they claim broken: " + "; ".join(survived))
    if unproven:
        said.append("these breaks proved nothing: " + "; ".join(unproven))
    if unbroken:
        said.append("these new tests were given no break that proved anything: "
                    + ", ".join(unbroken[:FAILING_KEPT]))
    passed = not survived and not unproven and not unbroken and (caught > 0 or needing == [])
    return CheckResult(passed, ". ".join(said), survived=survivors)


SURVIVORS_FROM = "try_breaks"     # the step whose break check `no_test_survived` reads


@register("scenarios_caught_breaks")
def scenarios_caught_breaks(ctx) -> CheckResult:
    """Each scenario of the operator's the run bound failed under at least one break of the run's code (FR-194): proof
    that its steps check what they say, which a step that asserts nothing would never give. A scenario the baseline
    already ran is not asked again, nor one written ahead (@wip). It reads only what the break check recorded, as each
    break's report was read before the checkout was put back."""
    wanted = _operator_scenarios(ctx)
    if not wanted:
        return CheckResult(True, "the codebase has no operator scenarios")
    if not ctx.target_config.scenario_report:
        return CheckResult(True, f"not checked: the codebase has {len(wanted)} operator scenarios and no"
                           " scenario_report setting to read which ran")
    step = _latest_step(ctx, SURVIVORS_FROM)
    found = next((check for check in (step.checks if step is not None else None) or []
                  if check.get("name") == BREAKS_CHECK), None)
    if found is None or found.get("scenarios") is None:
        return CheckResult(True, "not checked: no breaks were tried on this codebase")
    fell = set(found["scenarios"])
    bound = _bound_scenarios(ctx)
    standing = [name for name in bound if name not in fell]
    if standing:
        return CheckResult(False, "no break of the run's code made these scenarios of the operator's fail, so nothing "
                           "shows their steps check what they say: " + "; ".join(standing[:FAILING_KEPT])
                           + ". Make each Then step assert what its sentence claims, so breaking that behaviour"
                           " fails it")
    return CheckResult(True, f"each of the {len(bound)} scenarios the run bound failed under a break of its code")


@register("no_test_survived")
def no_test_survived(ctx) -> CheckResult:
    """No test held under the break of what it claims, in the latest pass through the breaks (FR-185). Failed, it
    sends the run to strengthen_tests, once; the break check's other findings are its own smell and send nothing
    back, because a break that proved nothing is the breaker's miss, not the test's (the operator's "A", 2026-12-18).
    """
    step = _latest_step(ctx, SURVIVORS_FROM)
    found = next((check for check in (step.checks if step is not None else None) or []
                  if check.get("name") == BREAKS_CHECK), None)
    survivors = (found or {}).get("survived") or []
    if not survivors:
        return CheckResult(True, "no test held under its break")
    told = [f"- {each['test']}: still passes with {each['break']}, which should fail it because {each['why']}"
            for each in survivors]
    return CheckResult(False, "these tests still pass with what they claim broken:\n" + "\n".join(told))


# ---- readability: a flag on functions hard to follow (FR-148) ----

SCORE_KEYS = ("path", "function_name", "complexity", "line_start", "line_end")


def readability_scores(report) -> list[dict] | None:
    """Each function's cognitive complexity, as the readability report at `report` gives it: complexipy's JSON, a
    list of functions, each with its file's path, its name, its score and its first and last lines. None where the
    report is not there or is not that."""
    try:
        functions = json.loads(report.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(functions, list) or not all(isinstance(f, dict) and set(SCORE_KEYS) <= f.keys()
                                                  for f in functions):
        return None
    return [{key: function[key] for key in SCORE_KEYS} for function in functions]


def changed_over(scores, added, limit) -> list[dict]:
    """The functions scoring over `limit` that hold a line the step added: `added` maps a file to those lines."""
    return [score for score in scores if score["complexity"] > limit
            and any(score["line_start"] <= line <= score["line_end"] for line in added.get(score["path"], ()))]


def scored(score) -> str:
    return f"{score['path']}:{score['function_name']} ({score['complexity']})"


@register("readable")
def readable(ctx) -> CheckResult:
    """The functions the step added or changed whose cognitive complexity is over the codebase's limit (FR-148).
    The codebase's `readability_command`, run contained as its tests are, writes `readability_report`; the factory
    reads it and removes it, so it is never committed. A smell: a flag for the architect to judge, never a gate."""
    settings = ctx.target_config
    if not settings.readability_measured:
        return CheckResult(True, "readability is not measured on this codebase")
    report = ctx.checkout.path / settings.readability_report
    report.unlink(missing_ok=True)      # a report left by an earlier step must not pass for this one's
    done, output = _contained(ctx, config.readability_argv(settings), False)
    scores = None if done.timed_out else readability_scores(report)
    report.unlink(missing_ok=True)
    if scores is None:
        return CheckResult(False, _said("the readability command wrote no report the factory can read", output),
                           output=output, timed_out=done.timed_out, contained={"network": False})
    added = {name: ctx.checkout.added_lines(name) for name in ctx.changed}
    high = changed_over(scores, added, settings.readability_limit)
    if not high:
        return CheckResult(True, f"no function this step changed has a cognitive complexity over "
                                 f"{settings.readability_limit}")
    return CheckResult(False, f"cognitive complexity over this codebase's {settings.readability_limit} in functions"
                              " this step changed: " + ", ".join(scored(score) for score in high))


# ---- shapes: code that fits none of the codebase's accepted shapes (FR-174) ----

FINDING_KEYS = ("path", "name", "line_start", "line_end", "note")


def shape_findings(report) -> list[dict] | None:
    """The findings in the shape report at `report`: a JSON list, each with its file's path, the function's, class's
    or import's name, its first and last lines, and a note saying what it does not fit. None where the report is not
    there or is not that."""
    try:
        findings = json.loads(report.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(findings, list) or not all(isinstance(f, dict) and set(FINDING_KEYS) <= f.keys()
                                                 for f in findings):
        return None
    return [{key: finding[key] for key in FINDING_KEYS} for finding in findings]


@register("shapes")
def shapes(ctx) -> CheckResult:
    """The functions, classes and imports the step added or changed that fit none of the codebase's accepted shapes
    (FR-174). The codebase's `shape_command`, run contained as its tests are, writes `shape_report`; the factory
    knows no shapes, it reads the report and removes it. A smell: a flag for the architect, never a gate."""
    settings = ctx.target_config
    if not (settings.shape_command and settings.shape_report):
        return CheckResult(True, "shapes are not checked on this codebase")
    report = ctx.checkout.path / settings.shape_report
    report.unlink(missing_ok=True)      # a report left by an earlier step must not pass for this one's
    done, output = _contained(ctx, config.shape_argv(settings), False)
    findings = None if done.timed_out else shape_findings(report)
    report.unlink(missing_ok=True)
    if findings is None:
        return CheckResult(False, _said("the shape command wrote no report the factory can read", output),
                           output=output, timed_out=done.timed_out, contained={"network": False})
    added = {name: ctx.checkout.added_lines(name) for name in ctx.changed}
    changed = [f for f in findings
               if any(f["line_start"] <= line <= f["line_end"] for line in added.get(f["path"], ()))]
    if not changed:
        return CheckResult(True, "everything this step changed fits an accepted shape")
    return CheckResult(False, "fits no accepted shape, in what this step changed: "
                       + "; ".join(f"{f['path']}:{f['name']} ({f['note']})" for f in changed))


# ---- a spike: its probe, run by the factory, and its findings (FR-114, FR-115) ----

def probe_runs(store, run_id) -> list[dict]:
    """Every run of a spike's probe in this run, as its check recorded it, the latest last."""
    return [c for s in store.query("steps", {"run_id": run_id}) for c in s.checks or [] if c["name"] == "probe_ran"]


def _probe_file(ctx) -> str:
    """The file the probe step's latest reply names as its probe."""
    named = [s.produced["probe_file"] for s in ctx.store.query("steps", {"run_id": ctx.run.id})
             if isinstance(s.produced, dict) and isinstance(s.produced.get("probe_file"), str)]
    return named[-1].strip() if named else ""


@register("probe_ran")
def probe_ran(ctx) -> CheckResult:
    """The factory runs a spike's probe itself, contained as the tests are (FR-114): the codebase's `probe_command`,
    with {path} the file the probe step named. Whatever it exits with is what it measured, a refusal included. It
    cannot run when that file is not in the checkout, the setup fails, it does not finish in time, or it exits with
    a code that means nothing ran (`probe_cannot_run_exit_codes`, else `no_tests_exit_code`); then it fails, and
    goes back to be mended."""
    settings, path = ctx.target_config, _probe_file(ctx)
    file = (ctx.checkout.path / path).resolve()
    if not path or not file.is_file() or not file.is_relative_to(ctx.checkout.path.resolve()):
        return CheckResult(False, f"the probe step named {path or 'no file'} as its probe, and there is no such file"
                                  " in the run's checkout, so it cannot be run")
    try:
        code, output, contained = _set_up_then(ctx, config.probe_argv(settings, path))
    except SetupFailed as failed:
        return CheckResult(False, f"the probe was not run, because {failed.note}", output=failed.output,
                           contained=failed.contained)
    if code is None:
        return CheckResult(False, _unfinished(f"probe {path}", ctx.timeout), output=output,
                           contained=contained)
    if code in config.cannot_run_codes(settings):
        return CheckResult(False, _said(f"the probe {path} exited {code}, which on this codebase means nothing ran",
                                        output), output=output, contained=contained)
    return CheckResult(True, f"the probe {path} ran, contained, and exited {code}", output=output, contained=contained)


QUOTE = re.compile(r"^```[ \t]*(\S*)[^\n]*\n(.*?)^```", re.M | re.S)     # a fenced block: its language, its lines


@register("findings_quoted")
def findings_quoted(ctx) -> CheckResult:
    """A spike's findings note is where it belongs and quotes only what is there (FR-115): every block of code in it
    is, line for line, in a file on the branch the findings step did not write, and every block fenced as `text` is
    in what the probe printed. A person reads the note as what happened; a quote that is not would mislead him."""
    note = run_record.findings_note(ctx.run)
    if not (ctx.checkout.path / note).is_file():
        return CheckResult(False, f"there is no findings note at {note}; the note is written there and nowhere else")
    printed = [c["output"].splitlines() for c in probe_runs(ctx.store, ctx.run.id)]
    code = [(ctx.checkout.path / name).read_text(errors="replace").splitlines() for name in ctx.checkout.on_branch()
            if name != note and name not in ctx.changed and (ctx.checkout.path / name).is_file()]
    quotes = [(fence, _quoted(block)) for fence, block in QUOTE.findall((ctx.checkout.path / note).read_text())]
    wrong = [_first_missing(lines, printed if fence == "text" else code) for fence, lines in quotes
             if lines and not any(_holds(text, lines) for text in (printed if fence == "text" else code))]
    if wrong:
        return CheckResult(False, "the note quotes what is not, as quoted, in a file on the branch (code) or in what"
                                  " the probe printed (a `text` block); quote whole lines, unchanged, and close a"
                                  " block rather than leave lines out of it. Not found: "
                                  + "; ".join(repr(line) for line in wrong))
    return CheckResult(True, f"each of the note's {len(quotes)} quoted blocks is on the branch or in what the probe"
                             " printed")


def _quoted(block) -> list[str]:
    """A quoted block's lines, without trailing spaces or the blank lines around them."""
    lines = [line.rstrip() for line in block.splitlines()]
    while lines and not lines[0]:
        lines.pop(0)
    while lines and not lines[-1]:
        lines.pop()
    return lines


def _holds(text, quoted) -> bool:
    """Are the `quoted` lines in `text`, one after another, as written, up to an indentation they share?"""
    want = textwrap.dedent("\n".join(quoted)).splitlines()
    for start, line in enumerate(text):
        if line.strip() == want[0].strip():
            window = textwrap.dedent("\n".join(kept.rstrip() for kept in text[start:start + len(want)])).splitlines()
            if window == want:
                return True
    return False


def _first_missing(quoted, texts) -> str:
    """The first quoted line found in none of `texts`; or, where each is somewhere, the block's first line."""
    seen = {line.strip() for text in texts for line in text}
    return next((line.strip() for line in quoted if line.strip() not in seen), quoted[0].strip())
