"""A codebase, read through git and never written (WB-4, WB-5, WB-7, WB-18, WB-19)."""

import enum
import subprocess
from dataclasses import dataclass
from pathlib import Path


class Change(enum.StrEnum):
    ADDED = "added"
    CHANGED = "changed"
    DELETED = "deleted"


CHANGE_BY_LETTER = {"A": Change.ADDED, "D": Change.DELETED}


@dataclass(frozen=True)
class ChangedFile:
    path: str
    change: Change


class Codebase:
    def __init__(self, path: Path):
        self.path = path

    def _git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(["git", "-C", str(self.path), *args], capture_output=True, check=check)

    def has_branch(self, branch: str) -> bool:
        result = self._git("show-ref", "--verify", "--quiet", f"refs/heads/{branch}", check=False)
        return result.returncode == 0

    def changed_files(self, base_commit: str, branch: str) -> list[ChangedFile]:
        """The files the branch changed since base_commit, each with its kind of change."""
        result = self._git("diff", "--name-status", "--no-renames", "-z", base_commit, branch, "--")
        fields = _names(result.stdout)
        letters_and_paths = zip(fields[0::2], fields[1::2])
        return [ChangedFile(path, CHANGE_BY_LETTER.get(letter, Change.CHANGED)) for letter, path in letters_and_paths]

    def committed_files(self) -> list[str]:
        """The paths of the files in the last commit on the current branch (WB-18)."""
        return _names(self._git("ls-tree", "-r", "--name-only", "-z", "HEAD").stdout)

    def text_at(self, commit: str, path: str) -> str:
        return self._git("show", f"{commit}:{path}").stdout.decode("utf-8", errors="replace")


def _names(stdout: bytes) -> list[str]:
    """The fields of git's `-z` output: separated by NUL, with the one trailing empty field dropped."""
    fields = stdout.decode("utf-8", errors="replace").split("\0")
    if fields and fields[-1] == "":
        fields = fields[:-1]
    return fields
