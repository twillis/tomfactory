"""A small git codebase for the workbench to read, and its files as bytes."""

import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import pytest


@dataclass
class Repo:  # a small git repository standing in for the codebase run 7 worked on
    path: Path
    branch: str = "factory/7-greet"
    base_commit: str = ""
    before: dict[str, str] = field(default_factory=dict)
    after: dict[str, str] = field(default_factory=dict)

    def git(self, *args: str) -> str:
        command = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
        command += ["-C", str(self.path), *args]
        return subprocess.run(command, capture_output=True, text=True, check=True).stdout.strip()

    def commit(self, files: dict[str, str | bytes | None], message: str) -> None:
        for name, content in files.items():
            file = self.path / name
            if content is None:
                file.unlink()
            else:
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(content if isinstance(content, bytes) else content.encode())
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)


@pytest.fixture
def codebase(tmp_path):
    repo = Repo(tmp_path / "codebase")
    repo.path.mkdir()
    repo.git("init", "-q", "-b", "main")
    base = {"app/greet.py": "print('hello')\n", "app/old.py": "print('old')\n", "README.md": "# Greeter\n"}
    repo.commit(base, "base")
    repo.base_commit = repo.git("rev-parse", "HEAD")
    repo.git("checkout", "-q", "-b", repo.branch)
    tip = {"app/greet.py": "print('hello, world')\n", "app/farewell.py": "print('goodbye')\n", "app/old.py": None}
    repo.commit(tip, "run 7")
    repo.git("checkout", "-q", "main")
    repo.commit({"README.md": "# Greeter, moved on\n"}, "main moves on since the run started")
    repo.before = {"app/greet.py": base["app/greet.py"], "app/old.py": base["app/old.py"], "app/farewell.py": ""}
    repo.after = {path: text or "" for path, text in tip.items()}
    return repo


def snapshot(root):
    return {path.relative_to(root): path.read_bytes() for path in root.rglob("*") if path.is_file()}
