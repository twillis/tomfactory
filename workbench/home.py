"""The workbench's own home on disk: the conversation kept there and the lock on its coordinator (WB-9, WB-10)."""

import fcntl
import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import IO


@dataclass
class Kept:
    session_id: str | None
    entries: list[dict]


class Home:
    def __init__(self, folder: Path):
        self.folder = folder
        self.conversation_file = folder / "conversation.json"

    def load(self) -> Kept:
        if not self.conversation_file.exists():
            return Kept(None, [])
        kept = json.loads(self.conversation_file.read_text(encoding="utf-8"))
        return Kept(kept["session_id"], kept["entries"])

    def save(self, kept: Kept) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        written = self.folder / "conversation.json.tmp"
        written.write_text(json.dumps({"session_id": kept.session_id, "entries": kept.entries}), encoding="utf-8")
        os.replace(written, self.conversation_file)

    def claim_coordinator(self) -> IO[str] | None:
        """The lock that lets this workbench alone start a coordinator, held while the file is open; None if taken."""
        self.folder.mkdir(parents=True, exist_ok=True)
        file = open(self.folder / "coordinator.lock", "a")
        try:
            fcntl.flock(file.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            file.close()
            return None
        return file
