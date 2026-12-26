"""What the final review and the documenter are told about untrue docs: FR-200 and FR-198 beyond the scenarios of
features/keeping-the-docs-true.feature, moved out of its glue."""
import pytest

from factory import config
from tests.drivers.docs import MENDED, REVIEWING, UNTRUE, UNTRUE_DOCS
from tests.drivers.runs import (PLAN, REVIEW, SOUND, commit_files, make_target, script, sprint_settings, to_the_end,
                                told)
from tests.fake_agent import FakeAgent
from tests.test_cycle import EXISTING, TIDIED
from tests.test_sprint_cycle import sprint_script

CONVERGING = "# Task: is what was built what was approved?"


def plain(tmp_path):
    return make_target(tmp_path / "plain"), script(), REVIEWING, {}


def sprinted(tmp_path):
    return commit_files(make_target(tmp_path / "sprint"), sprint_settings()), sprint_script(), CONVERGING, {}


def tidied(tmp_path):
    entries = [{"envelope": PLAN}, TIDIED, SOUND, REVIEW]
    return commit_files(make_target(tmp_path / "tidy"), EXISTING), entries, REVIEWING, {"run_kind": "tidy-code"}


@pytest.mark.fr("FR-200")
@pytest.mark.parametrize("run, offered", [(plain, True), (sprinted, True), (tidied, False)],
                         ids=["plain review", "sprint converge", "tidy-code review: no documenter to send it to"])
def test_every_final_review_names_untrue_docs_and_only_a_change_run_may_send_one_back(home, tmp_path, fake_notify,
                                                                                      run, offered):
    target, entries, task, kind = run(tmp_path)
    fake = FakeAgent(entries)
    to_the_end(target, fake, **kind)
    prompt = told(fake, task)
    for phrase in UNTRUE_DOCS:
        assert phrase in prompt, phrase
    sent_back = f"The documenter may write {', '.join(config.TargetConfig().docs_paths)}"
    assert (sent_back in prompt) is offered


@pytest.mark.fr("FR-198")
def test_the_documenter_sent_back_for_an_untrue_doc_is_told_to_keep_the_docs_true(cycle):
    _, fake, _, _ = cycle(script(review=[UNTRUE, MENDED, REVIEW]))
    assert "Keep the documentation true" in told(fake, "# Task: mend the docs")
