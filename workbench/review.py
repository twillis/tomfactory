"""Reviewing a run: its files as a folder tree and each file's two sides. No HTTP, no JSON."""

from dataclasses import dataclass

from workbench.codebase import Change, ChangedFile, Codebase
from workbench.errors import NotFound
from workbench.factory import Run
from workbench.tree import Folder, folder_tree


@dataclass(frozen=True)
class Sides:
    path: str
    before: str
    after: str


class Review:
    def __init__(self, factory):
        self.factory = factory

    def runs(self) -> list[Run]:
        return self.factory.recent_runs()

    def files(self, run_id: int) -> Folder:
        run = self._run(run_id)
        changes = self._changes(run)
        return folder_tree({changed.path: changed.change for changed in changes})

    def sides(self, run_id: int, path: str) -> Sides:
        run = self._run(run_id)
        changed = self._changed_file(run, path)
        codebase = Codebase(run.codebase)
        before = "" if changed.change == Change.ADDED else codebase.text_at(run.base_commit, path)
        after = "" if changed.change == Change.DELETED else codebase.text_at(run.branch, path)
        return Sides(path, before, after)

    def _run(self, run_id: int) -> Run:
        for run in self.runs():
            if run.id == run_id:
                return run
        raise NotFound(f"no run {run_id} among the factory's recent runs")

    def _changes(self, run: Run) -> list[ChangedFile]:
        codebase = Codebase(run.codebase)
        if not codebase.has_branch(run.branch):
            raise NotFound(f'run {run.id}\'s branch "{run.branch}" is not in the codebase')
        return codebase.changed_files(run.base_commit, run.branch)

    def _changed_file(self, run: Run, path: str) -> ChangedFile:
        for changed in self._changes(run):
            if changed.path == path:
                return changed
        raise NotFound(f'"{path}" is not among run {run.id}\'s changes')
