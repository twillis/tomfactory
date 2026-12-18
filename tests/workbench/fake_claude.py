"""Stands in for `claude` (the `claude` fixture puts it on the PATH): records its start and input in $FAKE_CLAUDE_DIR,
and writes canned replies, whose string lines are written as they are so a reply can hold lines that are not JSON.
The item {"fake": "exit"} in a reply ends the program there, after the lines before it, as a coordinator that
crashed."""

import json
import os
import sys
from pathlib import Path

FOLDER = Path(os.environ["FAKE_CLAUDE_DIR"])
EXIT = {"fake": "exit"}
DEFAULT_REPLY = [
    {"type": "stream_event",
     "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": "Run 246."}}},
    {"type": "result", "subtype": "success", "result": "Run 246.", "total_cost_usd": 0.01},
]


def log(name, record):
    with open(FOLDER / name, "a", encoding="utf-8") as file:
        file.write(json.dumps(record) + "\n")


def next_reply():
    file = FOLDER / "replies.json"
    replies = json.loads(file.read_text()) if file.exists() else []
    if not replies:
        return DEFAULT_REPLY
    file.write_text(json.dumps(replies[1:]))
    return replies[0]


def session_of(args):
    """The session named after --session-id or --resume, or None."""
    for flag, value in zip(args, args[1:]):
        if flag in ("--session-id", "--resume"):
            return value
    return None


args = sys.argv[1:]
session = session_of(args)
log("starts.jsonl", {"args": args, "cwd": os.getcwd(), "pid": os.getpid()})
for line in iter(sys.stdin.readline, ""):
    log("received.jsonl", {"pid": os.getpid(), "message": json.loads(line)})
    for out in next_reply():
        if out == EXIT:
            sys.exit(0)
        if isinstance(out, dict) and out.get("type") == "result":
            out["session_id"] = session
        print(out if isinstance(out, str) else json.dumps(out), flush=True)
