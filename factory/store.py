"""Data: everything the factory keeps, behind one gateway.

The gateway has five operations, and each takes a table:

    gw.insert(table, row)                         -> the stored row
    gw.get(table, key)                            -> one row, by its primary key
    gw.query(table, where, order, limit, columns) -> rows, with every column or only those given
    gw.update(table, where, changes)              -> the rows it changed
    gw.delete(table, where)                       -> how many it removed

Beside them, `gw.transaction()` groups operations so they happen together or not at all, and
`gw.snapshot()` groups reads so they see one moment.

It learns each table's columns from the database itself, so a new table needs its DDL
below and nothing else: no class, no methods. Rows are plain mappings (JSON, with access
by name as a convenience). Conditions are values, not SQL text; table and column names
are checked against the catalog, so nothing a caller passes is ever run as SQL.

There are no rules about runs, plans or steps here. Those are business rules and live in
the control layer, in records.py.

The schema is the contract with the observability app: contracts/run-store.md.
`gw.files` owns every per-run file, so no other module opens a file under the home.
"""
import json
import pathlib
import re
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone


# ---- the schema: where it started, and every change since, each in one place ----
#
# A new home is made at version 2 and brought up to date like any other. A home at an
# earlier version than 2 is refused, not misread.
#
# A column typed "JSON TEXT" is stored as JSON text and handed back parsed.
# A column typed "BOOLEAN" is stored as 1 or 0 and handed back as True or False.

OLDEST = 2
BASE = """
CREATE TABLE IF NOT EXISTS runs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    request         TEXT    NOT NULL,
    target          TEXT    NOT NULL,
    base_commit     TEXT    NOT NULL,
    branch          TEXT,
    workspace       TEXT,
    state           TEXT    NOT NULL CHECK (state IN ('planning','awaiting_approval','working','ended')),
    current_step    TEXT,
    outcome         TEXT    CHECK (outcome IN ('accepted','rejected','needs-me')),
    reason          TEXT,
    ideals          TEXT    NOT NULL DEFAULT '',
    attempt_limit   INTEGER NOT NULL DEFAULT 3,
    driver_pid      INTEGER,
    driver_started  TEXT,
    child_pgid      INTEGER,
    created_at      TEXT    NOT NULL,
    ended_at        TEXT,
    CHECK ((state = 'ended') = (outcome IS NOT NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS one_open_run ON runs ((state != 'ended')) WHERE state != 'ended';
CREATE TABLE IF NOT EXISTS plans (
    run_id            INTEGER NOT NULL REFERENCES runs(id),
    version           INTEGER NOT NULL,
    text              TEXT    NOT NULL,
    ideals_addressed  JSON TEXT NOT NULL,
    conflicts         JSON TEXT NOT NULL,
    comment           TEXT,
    decision          TEXT    NOT NULL CHECK (decision IN ('pending','approved','revised','abandoned')),
    created_at        TEXT    NOT NULL,
    PRIMARY KEY (run_id, version)
);
CREATE TABLE IF NOT EXISTS steps (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id         INTEGER NOT NULL REFERENCES runs(id),
    name           TEXT    NOT NULL,
    kind           TEXT    NOT NULL CHECK (kind IN ('agent','code')),
    persona        TEXT,
    attempt        INTEGER NOT NULL,
    asked          TEXT    NOT NULL,
    produced       JSON TEXT,
    checks         JSON TEXT,
    passed         BOOLEAN,
    failure        TEXT    CHECK (failure IN ('timeout','error','guard','malformed','check')),
    started_at     TEXT    NOT NULL,
    ended_at       TEXT,
    tokens         JSON TEXT,
    cost_estimate  REAL
);
CREATE TABLE IF NOT EXISTS events (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id    INTEGER NOT NULL REFERENCES runs(id),
    step_id   INTEGER REFERENCES steps(id),
    at        TEXT    NOT NULL,
    kind      TEXT    NOT NULL,
    summary   TEXT    NOT NULL,
    payload   JSON TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS questions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id       INTEGER NOT NULL REFERENCES runs(id),
    step         TEXT    NOT NULL,
    asked_by     TEXT,
    question     TEXT    NOT NULL,
    answer       TEXT,
    answered_by  TEXT    CHECK (answered_by IN ('lead','operator')),
    asked_at     TEXT    NOT NULL,
    answered_at  TEXT
);
CREATE INDEX IF NOT EXISTS events_by_run ON events (run_id, id);
CREATE INDEX IF NOT EXISTS steps_by_run  ON steps  (run_id, id);
"""


def _v3_kind_of_run(db) -> None:
    """Every run has a kind (FR-066). Homes made before this version may have it as `workflow`."""
    columns = [row["name"] for row in db.execute("PRAGMA table_info(runs)")]
    if "workflow" in columns:
        db.execute("ALTER TABLE runs RENAME COLUMN workflow TO run_kind")
    else:
        db.execute("ALTER TABLE runs ADD COLUMN run_kind TEXT NOT NULL DEFAULT 'change'")


STEPS_BY_RUN = "CREATE INDEX IF NOT EXISTS steps_by_run ON steps (run_id, id)"


def _widen(db, table, old, new, indexes=()) -> None:
    """Remake `table` with `old` in the SQL that made it replaced by `new`, keeping every row; SQLite cannot widen
    a CHECK in place. Each of `indexes` is made again. Raises, having changed nothing, where `old` is not in that
    SQL: a CHECK is never left narrow in silence."""
    made = db.execute("SELECT sql FROM sqlite_master WHERE type = 'table' AND name = ?", (table,)).fetchone()["sql"]
    if old not in made:
        raise RuntimeError(f"the {table} table cannot be widened: {old!r} is not in the SQL that made it")
    widened = re.sub(rf'^CREATE TABLE "?{table}"?', f"CREATE TABLE {table}_widened", made.replace(old, new))
    db.execute(widened)                 # the name is quoted once a table has been renamed
    db.execute(f"INSERT INTO {table}_widened SELECT * FROM {table}")
    db.execute(f"DROP TABLE {table}")
    db.execute(f"ALTER TABLE {table}_widened RENAME TO {table}")
    for index in indexes:
        db.execute(index)


def _v4_question_is_a_failure(db) -> None:
    """A step that asked a question is recorded as such, not as a failed check."""
    _widen(db, "steps", "'malformed','check')", "'malformed','check','question')", [STEPS_BY_RUN])


def _v5_a_spike_ends_answered_or_inconclusive(db) -> None:
    """A spike ends answered or inconclusive (FR-116). SQLite cannot widen a CHECK in place, so runs is remade."""
    _widen(db, "runs", "'rejected','needs-me')", "'rejected','needs-me','answered','inconclusive')",
           ["CREATE UNIQUE INDEX IF NOT EXISTS one_open_run ON runs ((state != 'ended')) WHERE state != 'ended'"])


def _v6_planning_is_a_dialogue(db) -> None:
    """A plan may be agreed, before it is approved, or found stale after (FR-122, FR-125); a question may belong to a
    round of a dialogue and be a request for a measurement (FR-120). plans is remade to widen its CHECK."""
    _widen(db, "plans", "'pending','approved'", "'pending','agreed','approved','stale'")
    db.execute("ALTER TABLE questions ADD COLUMN round INTEGER")
    db.execute("ALTER TABLE questions ADD COLUMN measure BOOLEAN NOT NULL DEFAULT 0")


def _v7_who_answered(db) -> None:
    """An answer may be the orchestrator's, not only the lead's or the operator's (FR-139). questions is remade to
    widen its CHECK; every answer already kept stays as it was recorded."""
    _widen(db, "questions", "IN ('lead','operator')", "IN ('lead','operator','orchestrator')")


def _v8_a_request_may_wait_its_turn(db) -> None:
    """A request may wait in the queue as a run that has not started (FR-161): runs is remade to widen its state's
    CHECK, and the one open run is one that is neither ended nor queued."""
    _widen(db, "runs", "'working','ended')", "'working','ended','queued')",
           ["CREATE UNIQUE INDEX IF NOT EXISTS one_open_run ON runs ((state NOT IN ('ended','queued')))"
            " WHERE state NOT IN ('ended','queued')"])


# The failure kinds are written out here, not derived from engine.FAILURES: a migration is the schema as it was at
# its version, and must not change when the rules grow; the data layer imports no rule; and tests/test_store.py
# already checks that the two lists match.
def _v9_uncontained_is_a_failure(db) -> None:
    """A check or a generator that could not be contained fails its step as such (FR-171)."""
    _widen(db, "steps", "'malformed','check','question')", "'malformed','check','question','uncontained')",
           [STEPS_BY_RUN])


def _v10_a_plan_may_be_superseded(db) -> None:
    """A plan agreed with notes taken into it is recorded as a new version; the version the asker read is superseded
    by it, never sent back (2026-12-24). plans is remade to widen its CHECK."""
    _widen(db, "plans", "'approved','stale'", "'approved','stale','superseded'")


MIGRATIONS = [_v3_kind_of_run, _v4_question_is_a_failure, _v5_a_spike_ends_answered_or_inconclusive,
              _v6_planning_is_a_dialogue, _v7_who_answered, _v8_a_request_may_wait_its_turn,
              _v9_uncontained_is_a_failure, _v10_a_plan_may_be_superseded]   # each one up
VERSION = OLDEST + len(MIGRATIONS)


def now() -> str:
    """The current time, UTC, ISO 8601."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


class Row(dict):
    """A row: a plain mapping, with `row.column` as a shorter way to write `row["column"]`."""

    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError:
            raise AttributeError(name) from None


# ---- conditions: values that say which rows, composed by putting them in a list ----

@dataclass(frozen=True)
class Condition:
    column: str
    test: str           # one of the keys of TESTS
    value: object = None


TESTS = {"eq": "= ?", "ne": "!= ?", "gt": "> ?", "lt": "< ?", "is_null": "IS NULL", "not_null": "IS NOT NULL"}


def eq(column, value) -> Condition:
    return Condition(column, "is_null") if value is None else Condition(column, "eq", value)


def ne(column, value) -> Condition:
    return Condition(column, "ne", value)


def gt(column, value) -> Condition:
    return Condition(column, "gt", value)


def lt(column, value) -> Condition:
    return Condition(column, "lt", value)


def is_null(column) -> Condition:
    return Condition(column, "is_null")


def not_null(column) -> Condition:
    return Condition(column, "not_null")


def conditions(where) -> list[Condition]:
    """Normalise a `where`: a mapping means "all of these are equal"; a list combines several."""
    if not where:
        return []
    if isinstance(where, Condition):
        return [where]
    if isinstance(where, dict):
        return [eq(column, value) for column, value in where.items()]
    return [condition for part in where for condition in conditions(part)]


# ---- the gateway ----

class Gateway:
    def __init__(self, home, read_only=False):
        """The home's database. Read-only (FR-146), it is opened so that nothing can be written, and a home this
        version would have to make or bring up to date is refused instead."""
        self.home = pathlib.Path(home)
        path = self.home / "factory.db"
        if read_only:
            if not path.is_file():
                raise RuntimeError(f"there is no factory database in {self.home} to read")
            self.db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True, timeout=10,
                                      isolation_level=None, check_same_thread=False)
        else:
            self.home.mkdir(parents=True, exist_ok=True)
            self.db = sqlite3.connect(path, timeout=10, isolation_level=None, check_same_thread=False)
            self.db.execute("PRAGMA journal_mode = WAL")
        self.db.row_factory = sqlite3.Row
        self.files = Files(self.home)
        self._catalog: dict = {}
        self._depth = 0
        if read_only:
            self._check_up_to_date()
        else:
            self._bring_up_to_date()

    def _check_up_to_date(self) -> None:
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if version != VERSION:
            raise RuntimeError(f"{self.home / 'factory.db'} is at version {version}, and this factory reads version"
                               f" {VERSION}; read-only, it is not brought up to date. Any other factory command"
                               " brings it up to date.")

    def _bring_up_to_date(self) -> None:
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if not self.db.execute("SELECT 1 FROM sqlite_master WHERE name = 'runs'").fetchone():
            self.db.executescript(BASE)
            version = OLDEST
        elif version < OLDEST or version > VERSION:
            raise RuntimeError(f"{self.home / 'factory.db'} was made by a version of the factory this one cannot"
                               " read. Move it aside, or point TOMFACTORY_HOME at a new directory.")
        for number, migrate in enumerate(MIGRATIONS, start=OLDEST + 1):
            if number > version:
                with self.transaction():
                    migrate(self.db)
                    self.db.execute(f"PRAGMA user_version = {number}")

    # -- the five operations --

    def insert(self, table, row) -> Row:
        columns = self._columns(table, row)
        sql = (f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join('?' * len(columns))})"
               if columns else f"INSERT INTO {table} DEFAULT VALUES")
        return self._rows(table, sql + " RETURNING *", self._encode(table, row))[0]

    def get(self, table, key) -> Row:
        primary = self._table(table)["primary_key"]
        if len(primary) != 1:
            raise ValueError(f"{table} has no single-column primary key; use query")
        found = self.query(table, {primary[0]: key})
        if not found:
            raise LookupError(f"there is no row {key} in {table}")
        return found[0]

    def query(self, table, where=None, order=None, limit=None, columns=None) -> list[Row]:
        """Rows, each with every column, or with only `columns` where they are given."""
        info = self._table(table)
        clause, values = self._where(table, where)
        ordering = [order] if order else info["primary_key"]
        self._columns(table, [name.lstrip("-") for name in ordering])
        selected = ", ".join(self._columns(table, columns)) if columns else "*"
        sql = f"SELECT {selected} FROM {table}{clause} ORDER BY " + ", ".join(
            f"{name[1:]} DESC" if name.startswith("-") else name for name in ordering)
        if limit is not None:
            sql, values = sql + " LIMIT ?", [*values, int(limit)]
        return self._rows(table, sql, values)

    def update(self, table, where, changes) -> list[Row]:
        columns = self._columns(table, changes)
        clause, values = self._where(table, where, required=True)
        assignments = ", ".join(f"{column} = ?" for column in columns)
        return self._rows(table, f"UPDATE {table} SET {assignments}{clause} RETURNING *",
                          [*self._encode(table, changes), *values])

    def delete(self, table, where) -> int:
        clause, values = self._where(table, where, required=True)
        return self.db.execute(f"DELETE FROM {table}{clause}", values).rowcount

    def transaction(self):
        """Group several operations so they happen together or not at all. May be nested."""
        return self._grouped("BEGIN IMMEDIATE")

    def snapshot(self):
        """Reads that see one moment: a deferred transaction, which takes no write lock and works on a read-only
        store. Inside a transaction it joins the outer one; a transaction inside it takes no write lock until it
        first writes."""
        return self._grouped("BEGIN")

    @contextmanager
    def _grouped(self, begin):
        """One transaction, begun with `begin`; any grouping inside it joins it, so nothing nests a BEGIN."""
        self._depth += 1
        try:
            if self._depth == 1:
                self.db.execute(begin)
            yield
            if self._depth == 1:
                self.db.execute("COMMIT")
        except BaseException:
            if self._depth == 1:
                self.db.execute("ROLLBACK")
            raise
        finally:
            self._depth -= 1

    # -- the catalog: what the database says its tables are --

    def _table(self, table) -> dict:
        if table not in self._catalog:
            known = self.db.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                                    (str(table),)).fetchone()
            if not known:
                raise ValueError(f"there is no table named {table!r}")
            described = self.db.execute(f"PRAGMA table_info({table})").fetchall()
            self._catalog[table] = {
                "types": {column["name"]: column["type"].upper() for column in described},
                "primary_key": [column["name"] for column in sorted(described, key=lambda c: c["pk"]) if column["pk"]],
            }
        return self._catalog[table]

    def _columns(self, table, names) -> list[str]:
        """The names given, once each is known to be a column of the table."""
        types = self._table(table)["types"]
        for name in names:
            if name not in types:
                raise ValueError(f"{table} has no column named {name!r}")
        return list(names)

    def _where(self, table, where, required=False):
        parts = conditions(where)
        if required and not parts:
            raise ValueError("this operation needs conditions saying which rows; none were given")
        self._columns(table, [part.column for part in parts])
        clause = " AND ".join(f"{part.column} {TESTS[part.test]}" for part in parts)
        values = [part.value for part in parts if "?" in TESTS[part.test]]
        return (f" WHERE {clause}" if clause else ""), values

    def _encode(self, table, row) -> list:
        types = self._table(table)["types"]
        return [value if value is None
                else json.dumps(value) if types[name].startswith("JSON")
                else int(bool(value)) if types[name] == "BOOLEAN"
                else value
                for name, value in row.items()]

    def _rows(self, table, sql, values) -> list[Row]:
        types = self._table(table)["types"]
        found = []
        for stored in self.db.execute(sql, values).fetchall():
            row = Row(stored)
            for name, value in row.items():
                if value is not None and types[name].startswith("JSON"):
                    row[name] = json.loads(value)
                elif value is not None and types[name] == "BOOLEAN":
                    row[name] = bool(value)
            found.append(row)
        return found


class Files:
    """Every per-run file. Other modules are handed sinks and open files, never paths to choose."""

    def __init__(self, home):
        self.home = pathlib.Path(home)

    def workspace_path(self, run_id) -> pathlib.Path:
        return self.home / "workspaces" / str(run_id)

    def snapshot_dir(self, run_id) -> pathlib.Path:
        return self._run_dir(run_id) / "snapshot"

    def displaced_dir(self, run_id) -> pathlib.Path:
        """Where changed versions of the factory's own files are kept when they are put back."""
        return self._run_dir(run_id) / "displaced"

    def answers_draft(self, run_id) -> pathlib.Path:
        """Where the asker's answers to a dialogue's batch are written, and kept if they are refused (FR-121)."""
        return self._run_dir(run_id) / "answers.md"

    def raw_sink(self, run_id, step_id):
        """A function that appends each line it is given to the step's raw event file."""
        file = open(self._step_file(run_id, step_id, "jsonl"), "a", buffering=1)

        def sink(line):
            file.write(line + "\n")
        return sink

    def stderr_file(self, run_id, step_id):
        return open(self._step_file(run_id, step_id, "stderr"), "a")

    def driver_log(self, run_id):
        return open(self._run_dir(run_id) / "driver.log", "a")

    def checkpoints(self) -> sqlite3.Connection:
        """LangGraph's checkpoints (FR-178): a cache rebuilt from the records, in a file of its own so factory.db's
        schema never sees its tables. Dropped by deleting checkpoints.db, -wal and -shm while no driver runs."""
        return sqlite3.connect(self.home / "checkpoints.db", timeout=10, check_same_thread=False)

    def _run_dir(self, run_id) -> pathlib.Path:
        path = self.home / "runs" / str(run_id)
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _step_file(self, run_id, step_id, extension) -> pathlib.Path:
        folder = self._run_dir(run_id) / "steps"
        folder.mkdir(exist_ok=True)
        return folder / f"{step_id}.{extension}"


def open_store(home, read_only=False) -> Gateway:
    return Gateway(home, read_only)
