"""Applying new names safely; shared by the two pages that rename files."""
from __future__ import annotations

import os
from collections.abc import Iterable
from dataclasses import dataclass

from .models import Result, Status

INVALID_CHARACTERS = '<>:"/\\|?*'


@dataclass(frozen=True)
class RenameJob:
    folder: str
    file: str
    new_name: str
    language: str = ""  # empty when the name has none
    conflict: bool = False

    @property
    def path(self) -> str:
        return os.path.join(self.folder, self.file)

    @property
    def new_path(self) -> str:
        return os.path.join(self.folder, self.new_name)

    @property
    def unchanged(self) -> bool:
        return self.file == self.new_name


def name_problem(name: str) -> str:
    """Explain why Windows would refuse this name, or return an empty string."""
    found = sorted({char for char in name if char in INVALID_CHARACTERS or ord(char) < 32})
    if found:
        return "These characters are not allowed in file names: " + " ".join(found)
    return ""


def find_conflicts(folder: str, operations: Iterable[tuple[str, str]]) -> list[bool]:
    """Replay the renames on a virtual folder to find names already taken."""
    try:
        present = {os.path.normcase(name) for name in os.listdir(folder)}
    except OSError:
        present = set()
    conflicts = []
    for file, new_name in operations:
        source, target = os.path.normcase(file), os.path.normcase(new_name)
        conflict = target != source and target in present
        if not conflict:
            present.discard(source)
            present.add(target)
        conflicts.append(conflict)
    return conflicts


def _taken_by_another_file(job: RenameJob) -> bool:
    try:
        return not os.path.samefile(job.path, job.new_path)
    except FileNotFoundError:
        return False


def execute(job: RenameJob) -> Result:
    taken = Result(Status.FAILED, f"“{job.new_name}” already exists. File kept.")
    # Windows refuses to overwrite in os.rename(), Linux does not.
    if _taken_by_another_file(job):
        return taken
    try:
        os.rename(job.path, job.new_path)
    except FileExistsError:
        return taken
    if job.unchanged:
        return Result(Status.DONE, "Already named correctly.", job.new_path)
    return Result(Status.DONE, "Renamed.", job.new_path)
