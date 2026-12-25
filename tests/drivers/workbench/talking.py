"""What the modules that talk to the coordinator share: the lines it writes, and sending a message as the page does."""

import json

import pytest

COMMAND_ARGS = ["-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
                "--include-partial-messages", "--permission-mode", "auto", "--permission-prompts", "none"]
TOOL_USE = {"type": "tool_use", "name": "Bash", "input": {"command": "git push"}}
DENIED = "Permission to use Bash has been denied."


def piece(text):
    delta = {"type": "text_delta", "text": text}
    return {"type": "stream_event", "event": {"type": "content_block_delta", "delta": delta}}


def result(text, cost):
    return {"type": "result", "subtype": "success", "result": text, "total_cost_usd": cost}


def tool_result(is_error, content):
    block = {"type": "tool_result", "is_error": is_error, "content": content}
    return {"type": "user", "message": {"content": [block]}}


def post(app, text, on_screen=None):
    message = {"text": text}
    if on_screen is not None:
        message["on_screen"] = on_screen
    return app.answer("/api/conversation/messages?token=s3cret", "POST", json.dumps(message).encode())


def read_until_answered(stream):
    """The events until an entry that ends the reply: the reply itself, or the coordinator having ended."""
    events = []
    while not (events and events[-1][0] == "entry" and events[-1][1]["kind"] in ("reply", "ended")):
        chunk = stream.next_chunk(10).decode()
        if chunk.startswith(":"):
            pytest.fail(f"no reply within 10 s; the events so far: {events}")
        event_line, data_line = chunk.strip().split("\n")
        kind = event_line.removeprefix("event: ")
        data = data_line.removeprefix("data: ")
        events.append((kind, json.loads(data)))
    return events


def send(app, text, on_screen=None):
    """Post a message with the events stream open; if it is taken, read the events until its reply has ended."""
    stream = app.answer("/api/conversation/events?token=s3cret")
    try:
        posted = post(app, text, on_screen)
        return posted, read_until_answered(stream) if posted.status == 202 else []
    finally:
        stream.close()
