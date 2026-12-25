import pytest

from tests.drivers.workbench.talking import DENIED, TOOL_USE, piece, result, tool_result


@pytest.mark.fr("WB-11")
@pytest.mark.parametrize(("command", "words", "prompt"), [
    ("---\ndescription: c\n---\nDo @TOMFACTORY@: $ARGUMENTS\n", "next", "Do {clone}: next\n"),
    ("Do $ARGUMENTS\n---\nkept\n", "next", "Do next\n---\nkept\n"),
    ("---\nno end to the front matter: $ARGUMENTS\n", "next", "---\nno end to the front matter: next\n"),
    ("Do $ARGUMENTS\n", "keep @TOMFACTORY@ as typed", "Do keep @TOMFACTORY@ as typed\n"),
])
def test_the_first_prompt_is_the_coordinator_command_without_its_front_matter(tmp_path, command, words, prompt):
    from workbench.factory import Factory

    (tmp_path / "orchestrator").mkdir()
    (tmp_path / "orchestrator" / "factory.md").write_text(command)
    assert Factory(tmp_path).coordinator_prompt(words) == prompt.format(clone=tmp_path.resolve())


@pytest.mark.fr("WB-12")
@pytest.mark.parametrize(("line", "events"), [  # each expected event: its class's name, then its fields
    (piece("Run "), [("Piece", "Run ")]),
    ({"type": "stream_event", "event": {"type": "content_block_start"}}, []),
    ({"type": "assistant", "message": {"content": [{"type": "text", "text": "Pushing."}, TOOL_USE]}},
     [("ToolUse", "Bash", {"command": "git push"})]),
    (tool_result(True, DENIED), [("ToolError", DENIED)]),
    (tool_result(True, [{"type": "text", "text": "a"}, {"type": "image"}, {"type": "text", "text": "b"}]),
     [("ToolError", "a\nb")]),
    (tool_result(False, "done"), []),
    ({"type": "user", "message": {"content": "a message typed as a string"}}, []),
    (result("Run 246.", 0.04) | {"session_id": "s-2"}, [("ReplyEnded", "Run 246.", 0.04, "s-2")]),
    ({"type": "result", "subtype": "error_during_execution"}, [("ReplyEnded", "", None, None)]),
    ({"type": "system", "subtype": "init"}, []),
])
def test_each_line_the_coordinator_writes_is_read_for_what_the_conversation_shows(line, events):
    from workbench import coordinator

    expected = [getattr(coordinator, name)(*fields) for name, *fields in events]
    assert coordinator.events_from(line) == expected
