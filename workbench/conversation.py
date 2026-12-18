"""The conversation with the factory's coordinator: its entries, the one coordinator and those listening.

No HTTP and no Claude Code JSON: the coordinator module reads Claude Code, the web module answers requests."""

import queue
import threading
import uuid
from pathlib import Path

from workbench.coordinator import Coordinator, CoordinatorEnded, Piece, ReplyEnded, ToolError, ToolUse
from workbench.home import Home, Kept
from workbench.on_screen import OnScreen, told


class Refused(Exception):
    """A message the conversation will not take now; the message says why."""


STILL_REPLYING = "the coordinator is still replying"
ANOTHER_WORKBENCH = "another workbench is talking to the coordinator"


class Conversation:
    def __init__(self, factory, home: Home, workdir: Path):
        self.factory = factory
        self.home = home
        self.workdir = workdir
        kept = home.load()
        self._session_id = kept.session_id
        self._entries = kept.entries
        self._replying = False
        self._coordinator = None
        self._claim = None
        self._listeners = []
        self._lock = threading.Lock()  # guards everything above, as requests and the reader thread share it

    def state(self) -> dict:
        with self._lock:
            return self._state()

    def listen(self) -> queue.Queue:
        """A queue of events, opened with the conversation so far so that no entry falls between the two."""
        events = queue.Queue()
        with self._lock:
            events.put(("conversation", self._state()))
            self._listeners.append(events)
        return events

    def stop_listening(self, events: queue.Queue) -> None:
        with self._lock:
            if events in self._listeners:
                self._listeners.remove(events)

    def send(self, text: str, on_screen: OnScreen | None = None) -> dict:
        """Send the operator's words, and what is on screen, to the coordinator, starting it if none is running;
        raises Refused."""
        with self._lock:
            if self._replying:
                raise Refused(STILL_REPLYING)
            message = told(text, on_screen)
            if self._session_id is None:
                message = self.factory.coordinator_prompt(message)
            if self._coordinator is None:
                self._start_coordinator()
            self._coordinator.send(message)
            self._replying = True
            entry = {"kind": "operator", "text": text}
            if on_screen is not None:
                entry["on_screen"] = _on_screen_entry(on_screen)
            self._add(entry)
            return entry

    def stop(self) -> None:
        with self._lock:
            coordinator, claim = self._coordinator, self._claim
            self._coordinator, self._claim = None, None
            self._replying = False
        # Outside the lock: the reader thread needs it while the coordinator ends.
        if coordinator is not None:
            coordinator.stop()
        if claim is not None:
            claim.close()

    def _state(self) -> dict:
        return {"entries": list(self._entries), "replying": self._replying}

    def _start_coordinator(self) -> None:
        claim = self.home.claim_coordinator()
        if claim is None:
            raise Refused(ANOTHER_WORKBENCH)
        session_id = self._session_id
        if session_id is None:
            session_id = str(uuid.uuid4())
            session_args = ["--session-id", session_id]
        else:
            session_args = ["--resume", session_id]
        try:
            coordinator = Coordinator(session_args, self.workdir, self._on_event)
        except OSError:
            claim.close()
            raise
        self._claim = claim
        self._coordinator = coordinator
        self._session_id = session_id

    def _on_event(self, event) -> None:
        with self._lock:
            match event:
                case Piece(text):
                    self._publish("piece", {"text": text})
                case ToolUse(name, tool_input):
                    self._add({"kind": "tool", "name": name, "input": tool_input})
                case ToolError(text):
                    self._add({"kind": "tool_error", "text": text})
                case ReplyEnded(text, cost_usd, session_id):
                    self._replying = False
                    if session_id is not None:
                        self._session_id = session_id
                    self._add({"kind": "reply", "text": text, "cost_usd": cost_usd})
                case CoordinatorEnded():
                    self._let_go_of_ended_coordinator()

    def _let_go_of_ended_coordinator(self) -> None:
        """The coordinator ended: release it and the lock, and say so if its reply was unfinished (WB-22).

        The session is kept, so the next message starts a coordinator again with --resume."""
        if self._coordinator is None:  # the workbench stopped it, and lets go of it itself
            return
        self._claim.close()
        self._coordinator, self._claim = None, None
        if self._replying:
            self._replying = False
            self._add({"kind": "ended"})

    def _add(self, entry: dict) -> None:
        self._entries.append(entry)
        self.home.save(Kept(self._session_id, self._entries))
        self._publish("entry", entry)

    def _publish(self, kind: str, data: dict) -> None:
        for events in self._listeners:
            events.put((kind, data))


def _on_screen_entry(on_screen: OnScreen) -> dict:
    """What was on screen, as the operator's entry keeps it (WB-14)."""
    lines = None
    if on_screen.lines is not None:
        lines = {"first": on_screen.lines.first, "last": on_screen.lines.last}
    return {"codebase": on_screen.codebase, "path": on_screen.path, "lines": lines}
