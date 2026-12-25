"""The operator signs off a codebase's scenarios before they are built (FR-202 to FR-204, run 291); the feature's
own glue is tests/test_signing_off_scenarios.py. Nothing here runs git at import: a failed import binds no scenario."""
import json
import pathlib

import pytest

from factory import cli, config, operations, records
from factory.operations import Refused
from factory.store import open_store
from tests.conftest import (aligned_round, blob_of, commit_files, git, make_target, merged, script, signed_off,
                            to_the_end)
from tests.fake_agent import FakeAgent
from tests.test_dialogue import BUILD_TO_THE_END, not_driven, start, stopped

F, RECORD = "features/greet.feature", "features/greet.sign-offs.json"
GREET = ("Feature: Greeting\n\n  Scenario: Hello\n    Given a visitor\n    When they arrive\n"
         "    Then they are greeted\n\n  Scenario Outline: Named\n    Given a visitor called <name>\n"
         "    Then they see <greeting>\n\n    Examples:\n      | name | greeting  |\n      | Ann  | Hello Ann |\n"
         "      | Bo   | Hi Bo     |\n")
CHANGED = GREET.replace("Hello Ann", "Hi Ann")


def earlier() -> str:
    """A record from before records were kept, matching GREET."""
    return json.dumps([{"blob": blob_of(GREET), "signed_off": "2026-12-20", "before_records": True, "words": None,
                        "shown": None}])


def signed() -> str:
    """A sign-off record matching GREET, signed off on 2026-12-24T00:00:00Z."""
    return signed_off({F: GREET})[RECORD]


def codebase(tmp_path, files=None, **chosen):
    """A scratch codebase whose features/ is hand-built, holding `files` (a callable gives its text), committed."""
    files = {name: text() if callable(text) else text for name, text in (files or {}).items()}
    settings = config.factory_toml(hand_built=("features/",), **chosen)
    return make_target(tmp_path / "target", {".factory.toml": settings, **files})


def written(target, files):
    """These files written into the working tree, nothing committed."""
    for name, text in files.items():
        (target / name).parent.mkdir(parents=True, exist_ok=True)
        (target / name).write_text(text)
    return target


@pytest.mark.fr("FR-202")
@pytest.mark.parametrize("text, shown, hidden", [
    ("Feature: F\n  Background:\n    Given a base\n", ["# F", "**Background**", "- Given a base"], []),
    ("Feature: F\n  Rule: R\n    Scenario: S\n      Then t\n", ["## R", "**1. S**", "- Then t"], []),
    ("Feature: F\n  Scenario: S\n    Given these\n      | a | b |\n", ["- Given these", "  - a | b"], []),
    ('Feature: F\n  Scenario: S\n    Given a text\n      """\n      hello\n      """\n', ["  > hello"], []),
    ("Feature: F\n  @slow @web\n  Scenario: S\n    Then t\n", ["**1. S** _@slow @web_"], []),
    ("Feature: F\n  Scenario Outline: S\n    Then <x>\n    @edge\n    Examples: Few\n      | x |\n      | 1 |\n",
     ["Examples: Few _@edge_", "- x: 1"], []),
    ("Feature: F\n  Scenario: A\n    Then a\n  Rule: R\n    Scenario: B\n      Then b\n", ["**2. B**"], []),
    ("# secret\nFeature: F\n  # hidden\n  Scenario: S\n    Then t\n", ["# F", "**1. S**"], ["secret", "hidden"]),
    ("Feature: F\n  Scenario Outline: S\n    Given a <state>\n    Examples:\n      | state |\n      | new |\n",
     ["- Given a `<state>`", "- state: new"], [" <state>"]),
], ids=["background", "rule", "step table", "doc string", "tags on a scenario", "tags on examples",
        "numbered across a rule", "comment", "placeholders shown as code"])
def test_a_feature_is_shown_as_markdown_made_from_its_lines(text, shown, hidden):
    from factory import feature_markdown
    lines = feature_markdown.markdown(text).splitlines()
    assert [line for line in shown if line not in lines] == [], lines
    assert [word for word in hidden if word in "\n".join(lines)] == [], lines


@pytest.mark.fr("FR-202")
@pytest.mark.parametrize("name, given", [(F, True), ("features/gone.feature", False), ("README.md", False)],
                         ids=["data, not markdown", "missing", "not a feature"])
def test_a_feature_is_given_as_its_text_and_fingerprint_and_anything_else_is_refused(tmp_path, name, given):
    target = written(codebase(tmp_path), {F: GREET, "README.md": "# x\n"})
    if given:
        assert operations.scenarios(name, target) == {"feature": F, "fingerprint": blob_of(GREET), "text": GREET}
        return
    with pytest.raises(Refused):
        operations.scenarios(name, target)


@pytest.mark.fr("FR-203")
@pytest.mark.parametrize("feature, words, then, record", [
    ("features/gone.feature", "Yes", None, None),
    ("other/greet.feature", "Yes", None, None),
    (F, "", None, None),
    (F, "Yes", CHANGED, None),
    (F, "Yes", None, "not json\n"),
], ids=["missing", "outside hand_built", "no words", "changed since shown", "unreadable record"])
def test_a_sign_off_is_refused_committing_nothing(tmp_path, feature, words, then, record):
    target = codebase(tmp_path, {"other/greet.feature": GREET, F: GREET, **({RECORD: record} if record else {})})
    at = git(target, "rev-parse", "HEAD")
    written(target, {F: then} if then else {})
    path = target / (feature.removesuffix(".feature") + ".sign-offs.json")
    before = path.read_text() if path.exists() else None
    with pytest.raises(Refused):
        operations.sign_off(feature, target, words, blob_of(GREET))
    assert (git(target, "rev-parse", "HEAD"), path.read_text() if path.exists() else None) == (at, before)


@pytest.mark.fr("FR-203")
@pytest.mark.parametrize("data", [b"Feature: F\n  Scenario: S\n    Then t", b"Feature: F\r\n  Scenario: S\r\n"],
                         ids=["no last newline", "crlf"])     # bytes a text read would change
def test_the_fingerprint_is_of_the_files_exact_bytes_so_the_gate_reads_it_signed_off(tmp_path, data):
    from factory import sign_offs
    target = written(codebase(tmp_path), {F: ""})
    (target / F).write_bytes(data)
    shown = operations.scenarios(F, target)["fingerprint"]
    assert shown == blob_of(data)
    operations.sign_off(F, target, "Yes", shown)
    assert sign_offs.unsigned(target, git(target, "rev-parse", "HEAD"), ("features/",)) == []


@pytest.mark.fr("FR-203")
@pytest.mark.parametrize("ruling", ["Yes", None])
def test_a_feature_agreed_before_records_were_kept_is_recorded_claiming_nothing_shown(tmp_path, ruling):
    target = codebase(tmp_path, {F: GREET})
    operations.sign_off_earlier(F, target, "2026-12-20", ruling=ruling)
    assert json.loads((target / RECORD).read_text()) == [{"blob": blob_of(GREET), "signed_off": "2026-12-20",
                                                          "before_records": True, "words": ruling, "shown": None}]
    assert git(target, "show", "--name-only", "--format=", "HEAD") == RECORD      # one commit, the record alone


@pytest.mark.fr("FR-203")
@pytest.mark.parametrize("committed, working, feature, on", [
    ({F: GREET, RECORD: earlier}, {}, F, "2026-12-20"),
    ({F: GREET}, {}, F, "20 December"),
    ({}, {F: GREET}, F, "2026-12-20"),
    ({F: GREET}, {F: CHANGED}, F, "2026-12-20"),
    ({"other/greet.feature": GREET}, {}, "other/greet.feature", "2026-12-20"),
], ids=["already recorded", "bad date", "not committed", "differs from head", "outside hand_built"])
def test_an_earlier_sign_off_is_refused_recording_nothing(tmp_path, committed, working, feature, on):
    target = written(codebase(tmp_path, committed), working)
    at = git(target, "rev-parse", "HEAD")
    with pytest.raises(Refused):
        operations.sign_off_earlier(feature, target, on)
    assert git(target, "rev-parse", "HEAD") == at


@pytest.mark.fr("FR-203")
@pytest.mark.parametrize("operation", ["sign_off", "sign_off_earlier"])
def test_the_sign_off_operations_never_move_the_queue(home, tmp_path, fake_notify, operation):
    target = codebase(tmp_path)
    first, _ = to_the_end(target, FakeAgent(script()))
    assert first.outcome == "accepted", first.reason
    queued = operations.request("Add a farewell", target)       # held by the accepted run, not yet merged
    merged(target, first)                                       # by git alone: now nothing holds the line
    if operation == "sign_off":                                 # its feature made only now: requests are gated
        operations.sign_off(F, written(target, {F: GREET}), "Yes", blob_of(GREET))
    else:
        operations.sign_off_earlier(F, commit_files(target, {F: GREET}), "2026-12-20")
    store = open_store(home)
    run = store.get("runs", queued.id)
    assert [waiting.id for waiting in records.queued(store)] == [queued.id]
    assert (run.state, run.outcome, run.current_step) == ("queued", None, None)     # neither started nor ended
    assert not pathlib.Path(run.workspace).exists()


@pytest.mark.fr("FR-203")
def test_the_commands_show_a_feature_and_record_its_sign_off(tmp_path, capsys):
    target = written(codebase(tmp_path), {F: GREET})
    assert cli.main(["scenarios", F, "--target", str(target)]) == 0
    said = capsys.readouterr()
    from factory import feature_markdown
    assert said.out.strip() == feature_markdown.markdown(GREET).strip()     # the Markdown alone, to relay
    assert f"factory sign-off {F}" in said.err and f"--shown {blob_of(GREET)}" in said.err
    assert cli.main(["sign-off", F, "Yes", "--shown", blob_of(GREET), "--target", str(target)]) == 0
    assert RECORD in capsys.readouterr().out and git(target, "ls-files", RECORD) == RECORD
    at = git(target, "rev-parse", "HEAD")
    both = ["sign-off", F, "Yes", "--shown", blob_of(GREET), "--before-records", "2026-12-20"]
    assert cli.main([*both, "--target", str(target)]) != 0 and git(target, "rev-parse", "HEAD") == at


@pytest.mark.fr("FR-204")
@pytest.mark.parametrize("files, hand_built, said", [
    ({F: GREET}, ("features/",), [f"{F}: never signed off"]),
    ({F: CHANGED, RECORD: signed}, ("features/",), [f"{F}: changed since it was signed off on 2026-12-24T00:00:00Z"]),
    ({F: GREET, RECORD: "{\n"}, ("features/",), [f"{F}: its sign-off record cannot be read; mend it by hand"]),
    ({F: GREET, RECORD: earlier}, ("features/",), []),
    ({"other/greet.feature": GREET}, ("features/",), []),
    ({F: GREET}, (), []),
], ids=["never", "changed", "unreadable record", "earlier, matching", "outside hand_built", "no hand_built"])
def test_what_is_not_signed_off_at_a_commit(tmp_path, files, hand_built, said):
    from factory import sign_offs
    target = codebase(tmp_path, files)
    assert sign_offs.unsigned(target, git(target, "rev-parse", "HEAD"), hand_built) == said


def a_queued_start(home, tmp_path, monkeypatch):
    # queued behind an accepted run, signed off when requested; main changes the feature, then merges the run
    target = codebase(tmp_path, {F: GREET, RECORD: signed})
    first, _ = to_the_end(target, FakeAgent(script()))
    queued = operations.request("Add a farewell", target)
    monkeypatch.setattr(operations, "launch", not_driven)      # started, it waits where it is
    merged(commit_files(target, {F: CHANGED}), first)
    operations.get_run(queued.id)                       # any command moves the queue
    run = open_store(home).get("runs", queued.id)
    return run.reason or "", queued, run


def a_resume(home, tmp_path, monkeypatch):
    # approved, unbuilt, ended needs-me; main gains a feature never signed off
    target = codebase(tmp_path, cycle="sprint")
    run = stopped(home, target, monkeypatch)
    commit_files(target, {F: GREET})
    with pytest.raises(Refused) as refused:
        operations.resume(run.id)
    return str(refused.value), run, open_store(home).get("runs", run.id)


@pytest.mark.fr("FR-204")
@pytest.mark.parametrize("way, ends", [(a_queued_start, "; abandon it and request again"), (a_resume, "")],
                         ids=["queued start", "resume"])
def test_a_run_given_a_base_whose_feature_is_not_signed_off_ends_needing_the_operator(home, tmp_path, fake_notify,
                                                                                     monkeypatch, way, ends):
    said, before, after = way(home, tmp_path, monkeypatch)
    assert f"{F}: " in said and "signed off" in said and said.endswith(ends), said
    assert (after.outcome, after.base_commit) == ("needs-me", before.base_commit)


@pytest.mark.fr("FR-125")
def test_an_approval_onto_a_head_whose_settings_cannot_be_read_is_refused(home, tmp_path, fake_notify):
    target = codebase(tmp_path, cycle="sprint")
    run, _ = start(target, aligned_round())
    operations.agree(run.id)
    commit_files(target, {".factory.toml": "cycle = [\n"})
    with pytest.raises(Refused):
        operations.approve(run.id)


@pytest.mark.fr("FR-204")
def test_a_codebase_init_target_made_with_no_feature_files_is_not_gated(home, tmp_path, fake_notify):
    target = operations.init_target(tmp_path / "canary")
    run, _ = to_the_end(target, FakeAgent([*aligned_round(), *BUILD_TO_THE_END]))
    assert run.outcome == "accepted", run.reason
