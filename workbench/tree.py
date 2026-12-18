"""The folder tree a run's changes and a codebase's files are both shown as (WB-4, WB-18)."""

from dataclasses import dataclass

from workbench.codebase import Change


@dataclass
class TreeFile:
    name: str
    path: str
    change: Change | None


@dataclass
class Folder:
    name: str
    folders: list["Folder"]
    files: list[TreeFile]


def folder_tree(files: dict[str, Change | None]) -> Folder:
    """The files, keyed by path with each one's change (None for none), arranged in folders,
    each folder's contents sorted by name."""
    root = Folder("", [], [])
    for path, change in files.items():
        *folder_names, file_name = path.split("/")
        folder = root
        for name in folder_names:
            folder = _subfolder(folder, name)
        folder.files.append(TreeFile(file_name, path, change))
    _sort(root)
    return root


def _subfolder(folder: Folder, name: str) -> Folder:
    for subfolder in folder.folders:
        if subfolder.name == name:
            return subfolder
    subfolder = Folder(name, [], [])
    folder.folders.append(subfolder)
    return subfolder


def _sort(folder: Folder) -> None:
    folder.folders.sort(key=lambda subfolder: subfolder.name)
    folder.files.sort(key=lambda file: file.name)
    for subfolder in folder.folders:
        _sort(subfolder)
