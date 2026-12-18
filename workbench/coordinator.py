"""The coordinator: Claude Code's program and the stream-json lines it reads and writes (WB-10, WB-12)."""

import dataclasses
import json
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path

COMMAND = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
           "--include-partial-messages", "--permission-mode", "auto", "--permission-prompts", "none"]
STOP_WAIT_SECONDS = 5


@dataclass(frozen=True)
class Piece:
    text: str


@dataclass(frozen=True)
class ToolUse:
    name: str
    input: object


@dataclass(frozen=True)
class ToolError:
    text: str


@dataclass(frozen=True)
class ReplyEnded:
    text: str
    cost_usd: float | None
    session_id: str | None


@dataclass(frozen=True)
class CoordinatorEnded:
    """Its standard output closed: it ended by itself, or was stopped."""


def events_from(line: dict) -> list:
    """What one line the coordinator wrote means to the conversation; nothing for a line it does not need."""
    match line:
        case {"type": "stream_event",
              "event": {"type": "content_block_delta", "delta": {"type": "text_delta", "text": str() as text}}}:
            return [Piece(text)]
        case {"type": "assistant", "message": {"content": list() as blocks}}:
            return [ToolUse(block["name"], block["input"]) for block in blocks if block.get("type") == "tool_use"]
        case {"type": "user", "message": {"content": list() as blocks}}:
            errors = [block for block in blocks if block.get("type") == "tool_result" and block.get("is_error")]
            return [ToolError(_result_text(block["content"])) for block in errors]
        case {"type": "result"}:
            return [ReplyEnded(line.get("result", ""), line.get("total_cost_usd"), line.get("session_id"))]
        case _:
            return []


def _result_text(content) -> str:
    if isinstance(content, str):
        return content
    texts = [block["text"] for block in content if block.get("type") == "text"]
    return "\n".join(texts)


class Coordinator:
    """One running coordinator: messages go to its standard input, its events to `on_event` from a reader thread."""

    def __init__(self, session_args: list[str], workdir: Path, on_event):
        self.on_event = on_event
        self.spent_usd = 0.0  # a running claude reports its total cost so far, never one reply's
        self.process = subprocess.Popen(
            [*COMMAND, *session_args], cwd=workdir, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, encoding="utf-8", bufsize=1,
        )
        self._input_lock = threading.Lock()  # the reader thread and stop() may both close the input
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def send(self, text: str) -> None:
        message = {"type": "user", "message": {"role": "user", "content": text}}
        with self._input_lock:
            self.process.stdin.write(json.dumps(message) + "\n")
            self.process.stdin.flush()

    def _read(self) -> None:
        for raw in self.process.stdout:
            if not raw.strip():
                continue
            try:
                line = json.loads(raw)
            except ValueError:
                continue
            for event in events_from(line):
                self.on_event(self._own_cost(event))
        self._close_input()
        self._wait_to_end()
        self.on_event(CoordinatorEnded())

    def _close_input(self) -> None:
        """Close its standard input; closing it a second time does nothing."""
        with self._input_lock:
            self.process.stdin.close()

    def _wait_to_end(self) -> None:
        try:
            self.process.wait(timeout=STOP_WAIT_SECONDS)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait()

    def _own_cost(self, event):
        """A reply's `ReplyEnded` with the cost of that reply alone: its total less the total before it."""
        if not isinstance(event, ReplyEnded) or event.cost_usd is None:
            return event
        own_cost = event.cost_usd - self.spent_usd
        self.spent_usd = event.cost_usd
        return dataclasses.replace(event, cost_usd=own_cost)

    def stop(self) -> None:
        self._close_input()
        self._wait_to_end()
        self.reader.join()
