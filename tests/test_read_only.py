"""Reading without side effects, and a brief status for a board (FR-146, FR-147).

`factory show`, `factory status` (with `--target`, FR-190), `factory costs` (FR-189) and `factory codebases`
(FR-191) take `--read-only`: the home's database is opened read-only, nothing is reconciled or migrated, and a home this
version would have to change is refused, saying why.
`factory status --brief` gives each recent run as a board needs it, without the steps' prompts or bodies, so it does
not grow with them.
"""
import json
import sqlite3

import pytest

from factory import cli, driver, operations, proc, records
from factory.store import VERSION, Gateway, open_store
from tests.drivers.runs import drive_with, make_target, script
from tests.fake_agent import FakeAgent


def a_run(target, request="Add a greeting"):
    drive_with(FakeAgent(script()))
    return operations.request(request, target)


def database(home):
    """Everything the home's database holds, and its version: what a write or a migration would change."""
    with sqlite3.connect(home / "factory.db") as db:
        return [*db.iterdump(), db.execute("PRAGMA user_version").fetchone()[0]]


@pytest.fixture
def orphaned(home, target, fake_notify, monkeypatch):
    """A planning run whose driver has died: any ordinary command ends it as interrupted."""
    run = a_run(target)
    records.set_state(open_store(home), run.id, "planning", current_step="plan", driver_pid=999999,
                      driver_started="long ago")
    monkeypatch.setattr(proc, "is_alive", lambda pid, started: False)
    return run


# ---- FR-146: --read-only reads and changes nothing ----

@pytest.mark.fr("FR-146")
@pytest.mark.parametrize(("command", "expected"), [
    (["show", "--json", "--read-only"], "{id}"), (["status", "--json", "--read-only"], "{id}"),
    (["status", "--brief", "--read-only"], "{id}"), (["show", "--read-only"], "{id}"),
    (["status", "--read-only"], "{id}"), (["costs", "--json", "--read-only"], "{id}"),
    (["costs", "--read-only"], "{id}"),
    (["status", "--target", "{target}", "--json", "--read-only"], "{id}"),      # FR-190
    (["codebases", "--json", "--read-only"], "{target}"),                       # FR-191
])
def test_a_read_only_read_leaves_a_run_whose_driver_died_as_it_was_and_the_database_unchanged(
        home, target, orphaned, capsys, monkeypatch, command, expected):
    monkeypatch.setattr(driver, "end_run", lambda *args: pytest.fail("a run was ended, its processes stopped"))
    before = database(home)
    assert cli.main([part.format(target=target) for part in command]) == 0
    assert expected.format(id=orphaned.id, target=target.resolve()) in capsys.readouterr().out
    assert database(home) == before
    assert open_store(home).get("runs", orphaned.id).state == "planning"      # not ended as interrupted


@pytest.mark.fr("FR-146")
def test_without_read_only_the_same_read_ends_that_run_as_before(home, orphaned):
    assert operations.show(orphaned.id).run.reason == "interrupted"


def read_only(reader, run_id=None):
    """`factory <reader> --read-only`, as an operation."""
    if reader == "show":
        return operations.show(run_id, read_only=True)
    return getattr(operations, reader)(read_only=True)


@pytest.mark.fr("FR-146")
@pytest.mark.fr("FR-189")
@pytest.mark.parametrize("reader", ["show", "status", "costs"])
def test_a_home_older_than_this_factory_is_refused_read_only_and_not_migrated(home, target, fake_notify, reader):
    run = a_run(target)
    operations.abandon(run.id)
    with sqlite3.connect(home / "factory.db") as db:
        db.execute(f"PRAGMA user_version = {VERSION - 1}")
    before = database(home)
    with pytest.raises(operations.Refused, match=f"version {VERSION - 1}.*this factory reads version {VERSION}"):
        read_only(reader, run.id)
    assert database(home) == before


@pytest.mark.fr("FR-146")
@pytest.mark.fr("FR-189")
@pytest.mark.parametrize("reader", ["show", "status", "costs"])
def test_a_home_with_no_database_is_refused_read_only_and_nothing_is_made(tmp_path, monkeypatch, reader):
    monkeypatch.setenv("TOMFACTORY_HOME", str(tmp_path / "nowhere"))
    with pytest.raises(operations.Refused, match="no factory database"):
        read_only(reader)
    assert not (tmp_path / "nowhere").exists()


@pytest.mark.fr("FR-146")
def test_a_store_opened_read_only_cannot_write(home, target, fake_notify):
    run = a_run(target)
    store = open_store(home, read_only=True)
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        records.event(store, run.id, "note", "written")


# ---- FR-147: status --brief, what a board needs ----

BRIEF_KEYS = ["id", "state", "outcome", "request_words", "current_step", "stages"]


@pytest.mark.fr("FR-147")
def test_status_brief_gives_each_run_newest_first_without_its_steps(home, target, fake_notify, capsys):
    first = a_run(target, "Add a greeting")
    operations.abandon(first.id)
    second = a_run(target, " ".join(f"word{n}" for n in range(30)))
    capsys.readouterr()
    assert cli.main(["status", "--brief"]) == 0
    brief = json.loads(capsys.readouterr().out)
    assert [list(run) for run in brief] == [BRIEF_KEYS, BRIEF_KEYS]
    newest, oldest = brief
    assert (newest["id"], newest["state"], newest["outcome"], newest["current_step"]) == (
        second.id, "awaiting_approval", None, "plan")
    assert newest["request_words"] == " ".join(f"word{n}" for n in range(20)) + " …"
    assert (oldest["id"], oldest["outcome"], oldest["request_words"]) == (first.id, "rejected", "Add a greeting")
    assert newest["stages"] == [dict(vars(stage)) for stage in operations.show(second.id).stages]


@pytest.mark.fr("FR-147")
@pytest.mark.parametrize("limit, shown", [(["--limit", "1"], 1), (["--limit", "5"], 3), ([], 3)])
def test_status_takes_a_limit(home, target, fake_notify, capsys, limit, shown):
    for _ in range(3):
        operations.abandon(a_run(target).id)
    capsys.readouterr()
    assert cli.main(["status", "--brief", *limit]) == 0
    assert len(json.loads(capsys.readouterr().out)) == shown


@pytest.mark.fr("FR-147")
def test_status_brief_does_not_grow_with_what_the_steps_were_asked(home, target, fake_notify, capsys):
    run = a_run(target)
    capsys.readouterr()
    cli.main(["status", "--brief"])
    small = len(capsys.readouterr().out)
    with sqlite3.connect(home / "factory.db") as db:
        db.execute("UPDATE steps SET asked = ?, produced = ? WHERE run_id = ?",
                   ("x" * 100_000, json.dumps({"plan": "y" * 100_000}), run.id))
    cli.main(["status", "--brief"])
    assert len(capsys.readouterr().out) == small
    cli.main(["status", "--json"])
    assert len(capsys.readouterr().out) > 200_000                          # the full form carries them


# ---- FR-190: status --target, every run on one codebase; FR-191: codebases ----

def ended_runs(*targets):
    """One run on each target in turn, each abandoned before the next is asked for. Returns their ids."""
    ids = []
    for on in targets:
        ids.append(a_run(on).id)
        operations.abandon(ids[-1])
    return ids


@pytest.fixture
def two_codebases(home, target, fake_notify, tmp_path):
    """Codebase A (the target) with 12 runs, then codebase B with 1. Returns A, B, A's ids and B's id."""
    other = make_target(tmp_path / "other")
    on_a = ended_runs(*[target] * 12)
    [on_b] = ended_runs(other)
    return target, other, on_a, on_b


@pytest.mark.fr("FR-190")
@pytest.mark.parametrize(("args", "inside_a", "expected"), [
    (["--target", "{a}", "--json"], False, lambda a, b: a[::-1]),
    (["--target", "{a}", "--brief"], False, lambda a, b: a[::-1]),
    (["--target", "{a}", "--json", "--limit", "3"], False, lambda a, b: a[::-1][:3]),
    (["--target", ".", "--json"], True, lambda a, b: a[::-1]),  # resolved as a submitted target is
    (["--brief"], False, lambda a, b: sorted([*a, b], reverse=True)[:10]),  # without --target, the newest 10
])
def test_status_with_a_target_gives_every_run_on_it_newest_first_unless_limited(
        two_codebases, capsys, monkeypatch, args, inside_a, expected):
    a, b, on_a, on_b = two_codebases
    if inside_a:
        monkeypatch.chdir(a)
    capsys.readouterr()
    assert cli.main(["status", *[arg.format(a=a) for arg in args], "--read-only"]) == 0
    given = json.loads(capsys.readouterr().out)
    assert [entry.get("run", entry)["id"] for entry in given] == expected(on_a, on_b)


@pytest.mark.fr("FR-190")
def test_status_with_a_target_the_factory_holds_no_run_on_gives_none(two_codebases, tmp_path, capsys):
    capsys.readouterr()
    assert cli.main(["status", "--target", str(tmp_path / "nowhere"), "--json", "--read-only"]) == 0
    assert json.loads(capsys.readouterr().out) == []


@pytest.mark.fr("FR-190")
def test_status_with_a_target_chooses_its_runs_in_the_query_and_reads_no_other_run(two_codebases, monkeypatch):
    a, b, on_a, on_b = two_codebases
    queried, real = [], Gateway.query

    def spy(self, table, where=None, *args, **kwargs):
        rows = real(self, table, where, *args, **kwargs)
        queried.append((table, where, rows))
        return rows

    monkeypatch.setattr(Gateway, "query", spy)
    operations.status(target=a, read_only=True)
    runs_read = [row for table, _, rows in queried if table == "runs" for row in rows]
    assert runs_read and str(b.resolve()) not in [row.get("target") for row in runs_read]
    assert {where["run_id"] for table, where, _ in queried if table == "steps"} == set(on_a)


@pytest.mark.fr("FR-191")
@pytest.mark.parametrize(("submitted", "args", "expected"), [
    ("", ["--json"], []),
    ("ABA", ["--json"], ["A", "B"]),
    ("AB", ["--json"], ["B", "A"]),             # with ABA: in the order of each one's newest run
    ("AB", [], ["B", "A"]),                     # one path per line
])
def test_codebases_gives_each_target_once_in_the_order_of_its_newest_run(
        home, target, fake_notify, tmp_path, capsys, submitted, args, expected):
    codebase = {"A": target, "B": make_target(tmp_path / "other")}
    open_store(home)
    ended_runs(*[codebase[letter] for letter in submitted])
    capsys.readouterr()
    assert cli.main(["codebases", *args, "--read-only"]) == 0
    out = capsys.readouterr().out
    paths = [str(codebase[letter].resolve()) for letter in expected]
    assert (json.loads(out) if args else out.splitlines()) == paths


@pytest.mark.fr("FR-146")
def test_show_of_a_run_the_factory_does_not_hold_ends_with_its_refusal_line(home, capsys):
    open_store(home)
    assert cli.main(["show", "999", "--json", "--read-only"]) == 1
    assert capsys.readouterr().err.splitlines()[-1] == "factory: there is no run 999"
