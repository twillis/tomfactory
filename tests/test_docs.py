"""The written explanation exists and covers what the operator needs (FR-036): the README, and the manual it points
to for everything past starting."""
import pathlib
import re

import pytest

from factory import config, workflows

ROOT = config.PACKAGE_DIR.parent
HEADINGS = ["How a run flows", "Using the factory", "Adding a step", "Adding a persona",
            "Where the rules live", "What this proof of concept does not protect you from"]


@pytest.mark.fr("FR-036")
def test_the_readme_has_its_named_sections():
    readme = _written()
    found = re.findall(r"^#+ (.+)$", readme, re.M)
    for heading in HEADINGS:
        assert heading in found, f"the README and manual have no section titled {heading!r}"


def _written() -> str:
    return (ROOT / "README.md").read_text() + (ROOT / "docs" / "manual.md").read_text()


def _commands():
    """The commands the parser itself accepts, so a new one cannot go undocumented."""
    from factory import cli
    choices = next(a for a in cli.build_parser()._actions if a.dest == "command").choices
    return [name for name in choices if not name.startswith("_")]


@pytest.mark.fr("FR-036")
def test_the_readme_names_every_command_step_input_and_module():
    from factory import inputs
    readme = _written()
    for command in _commands():
        assert f"factory {command}" in readme, f"the README and manual do not show `factory {command}`"
    for step in {s.name for table in workflows.WORKFLOWS for s in table}:
        assert f"`{step}`" in readme, f"the README and manual do not mention the {step} step"
    for name in inputs.INPUTS:
        assert f"`{name}`" in readme, f"the README and manual do not list the input {name}"
    for module in (ROOT / "factory").glob("*.py"):
        if module.name not in ("__init__.py", "__main__.py"):
            assert f"`{module.name}`" in readme, f"the manual's map has no row for {module.name}"
    for limit in ("contained", "bubblewrap", "kernel", "not contained by the factory"):     # the limits, stated
        assert limit in readme, f"the README and manual do not state: {limit}"
