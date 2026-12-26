"""A codebase whose features the operator signs off (FR-202 to FR-204); nothing runs git at import."""
from factory import config, operations
from tests.drivers.runs import make_target, signed_off

F, RECORD = "features/greet.feature", "features/greet.sign-offs.json"
GREET = ("Feature: Greeting\n\n  Scenario: Hello\n    Given a visitor\n    When they arrive\n"
         "    Then they are greeted\n\n  Scenario Outline: Named\n    Given a visitor called <name>\n"
         "    Then they see <greeting>\n\n    Examples:\n      | name | greeting  |\n      | Ann  | Hello Ann |\n"
         "      | Bo   | Hi Bo     |\n")
CHANGED = GREET.replace("Hello Ann", "Hi Ann")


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


def feature_given(name, target) -> dict:
    """A feature as `factory scenarios` gives it: its name, fingerprint and text."""
    return operations.scenarios(name, target)


def fingerprint(feature, target):
    """The fingerprint `factory scenarios` gives the feature, to sign it off by."""
    return feature_given(feature, target)["fingerprint"]


def markdown(text):
    """The feature's text as the operator is shown it."""
    from factory import feature_markdown
    return feature_markdown.markdown(text)


def sign_off(feature, target, words, fingerprint):
    """`factory sign-off`: the operator's words recorded for the feature shown."""
    return operations.sign_off(feature, target, words, fingerprint)
