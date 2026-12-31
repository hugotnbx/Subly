"""Small value types shared by the four workflows."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum


class Status(StrEnum):
    DONE = "done"
    WARNING = "warning"  # the output is complete, but a clean-up step failed
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True)
class Result:
    """Outcome of one job. ``detail`` holds technical text for the log."""

    status: Status
    message: str
    output: str = ""
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.status in (Status.DONE, Status.WARNING)


@dataclass(frozen=True)
class Listing:
    """The files of one folder a workflow may look at, in ``os.listdir`` order.

    The original scripts work on every file of the current folder. A listing is
    the same thing, optionally narrowed to the files the user selected.
    ``extra_srts`` are full paths of SRT files imported from another folder.
    """

    folder: str
    names: list[str] = field(default_factory=list)
    extra_srts: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Ignored:
    """A listed file the original rules leave untouched, and why."""

    path: str
    reason: str
