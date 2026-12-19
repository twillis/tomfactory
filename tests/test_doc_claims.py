"""FR-201: what a doc names, read from its code blocks and its table of steps only, and which of it the factory does
not have. `doc_claims` is built by this run, so it is imported inside the test."""
import pytest

KNOWN = {"command": {"doctor", "status", "canary"}, "setting": {"docs_paths"}, "step": {"plan"}}


def fenced(tag, *lines):
    return f"```{tag}\n" + "\n".join(lines) + "\n```\n"


STEP_TABLE = ("| # | Step | Done by |\n|---|---|---|\n| 1 | `plan` | planner |\n| 2 | `frobnicate` | nobody |\n"
              "|   | *wait* | the operator |\n\n| Setting | Meaning |\n|---|---|\n| `elsewhere` | not a step |\n")


@pytest.mark.fr("FR-201")
@pytest.mark.parametrize("text, named, unknown", [
    pytest.param("", [], [], id="nothing at all"),
    pytest.param(fenced("bash", "factory doctor   # then factory frobnicate"), [("command", "doctor")], [],
                 id="a comment at the end of a bash line is not read"),
    pytest.param(fenced("bash", "# factory frobnicate first", "factory status"), [("command", "status")], [],
                 id="a whole comment line is not read"),
    pytest.param(fenced("bash", "uv run python -m factory canary <the factory's checkout>"), [("command", "canary")],
                 [], id="python -m factory canary <...> names canary only"),
    pytest.param(fenced("bash", "factory --help"), [], [], id="factory --help names nothing"),
    pytest.param(fenced("console", "~/bin/factory doctor"), [("command", "doctor")], [],
                 id="a path ending in /factory, in a console block, names its command"),
    pytest.param(fenced("text", "/factory status", "factory frobnicate"), [], [],
                 id="a text block is not read"),
    pytest.param(fenced("python", "huge = [1, 2]"), [], [], id="huge = [...] in a python block is not read"),
    pytest.param(fenced("toml", 'docs_paths = ["docs/"]', "", "[steps.review]", "rework_at_most = 3"),
                 [("setting", "docs_paths")], [], id="a key under [steps.review] is not read"),
    pytest.param(STEP_TABLE, [("step", "plan"), ("step", "frobnicate")], [("step", "frobnicate")],
                 id="a step-table row is named, *wait* is not, and the table ends at its last row"),
    pytest.param(fenced("sh", "factory frobnicate") + fenced("toml", "frobnicate = true"),
                 [("command", "frobnicate"), ("setting", "frobnicate")],
                 [("command", "frobnicate"), ("setting", "frobnicate")],
                 id="an unknown command and an unknown setting are each returned"),
])
def test_a_doc_names_only_what_its_code_blocks_and_step_table_show(text, named, unknown):
    from factory import doc_claims
    assert sorted((found.kind, found.name) for found in doc_claims.named(text)) == sorted(named)
    assert sorted((found.kind, found.name) for found in doc_claims.unknown(text, KNOWN)) == sorted(unknown)
