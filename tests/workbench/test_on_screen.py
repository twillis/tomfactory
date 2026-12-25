import pytest

NOTHING = "nothing on screen"


@pytest.mark.fr("WB-20")
@pytest.mark.parametrize(("lines", "naming"), [
    (NOTHING, ""),
    ((3, 5), "I am reading lines 3 to 5 of app/greet.py, as last committed in the codebase /c.\n\n"),
    ((4, 4), "I am reading line 4 of app/greet.py, as last committed in the codebase /c.\n\n"),
    (None, "I am reading app/greet.py, as last committed in the codebase /c.\n\n"),
])
def test_the_coordinator_is_told_what_is_on_screen_in_plain_words(lines, naming):
    from workbench.on_screen import Lines, OnScreen, told

    on_screen = None if lines == NOTHING else OnScreen("/c", "app/greet.py", lines and Lines(*lines))
    assert told("why?\n", on_screen) == naming + "why?\n"
