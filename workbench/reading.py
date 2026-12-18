"""Reading the codebases the factory's runs worked on, as last committed (WB-17 to WB-19). No HTTP, no JSON."""

from dataclasses import dataclass
from pathlib import Path

from workbench.codebase import Codebase
from workbench.errors import NotFound
from workbench.tree import Folder, folder_tree


@dataclass(frozen=True)
class FileText:
    path: str
    text: str


class Reading:
    def __init__(self, factory):
        self.factory = factory

    def codebases(self) -> list[Path]:
        """Each codebase the factory's recent runs worked on, once, in the order of its newest run."""
        targets = [run.codebase for run in self.factory.recent_runs()]
        # dict.fromkeys keeps the first appearance of each path, in order.
        return list(dict.fromkeys(targets))

    def files(self, codebase: str) -> Folder:
        committed = self._codebase(codebase).committed_files()
        return folder_tree({path: None for path in committed})

    def text(self, codebase: str, path: str) -> FileText:
        found = self._codebase(codebase)
        if path not in found.committed_files():
            raise NotFound(f'"{path}" is not among the codebase\'s files')
        return FileText(path, found.text_at("HEAD", path))

    def _codebase(self, given: str) -> Codebase:
        for codebase in self.codebases():
            if str(codebase) == given:
                return Codebase(codebase)
        raise NotFound(f'no codebase "{given}" among the factory\'s recent runs')
