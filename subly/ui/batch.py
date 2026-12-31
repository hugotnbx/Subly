"""Runs a list of jobs, one after the other, away from the interface thread."""
from __future__ import annotations

import traceback
from collections.abc import Callable, Sequence

from PySide6.QtCore import QThread, Signal

from ..core.ffmpeg import CancelToken, FFmpegRunner
from ..core.models import Result, Status


def describe_error(error: Exception) -> str:
    if isinstance(error, PermissionError):
        return "Access to a file was denied. It may be open in another application."
    if isinstance(error, FileNotFoundError):
        return "A file could not be found. It may have been moved or renamed."
    if isinstance(error, OSError):
        return f"The system reported an error: {error.strerror or error}."
    return f"Unexpected error: {error}"


class BatchThread(QThread):
    """A failing job never stops the following ones."""

    itemStarted = Signal(int)
    itemProgress = Signal(int, float)
    itemFinished = Signal(int, object)
    line = Signal(str)

    def __init__(
        self, jobs: Sequence, execute: Callable[[object, FFmpegRunner], Result],
        ffmpeg: str, parent=None,
    ) -> None:
        super().__init__(parent)
        self._jobs = list(jobs)
        self._execute = execute
        self._ffmpeg = ffmpeg
        self._token = CancelToken()

    def cancel(self) -> None:
        self._token.cancel()

    def run(self) -> None:
        for index, job in enumerate(self._jobs):
            if self._token.cancelled:
                self.itemFinished.emit(index, Result(Status.CANCELLED, "Not started."))
                continue
            self.itemStarted.emit(index)
            runner = FFmpegRunner(
                self._ffmpeg, self.line.emit,
                lambda fraction, row=index: self.itemProgress.emit(row, fraction), self._token,
            )
            try:
                result = self._execute(job, runner)
            except Exception as error:  # reported to the user, the batch goes on
                result = Result(Status.FAILED, describe_error(error), detail=traceback.format_exc())
            self.itemFinished.emit(index, result)


class CallThread(QThread):
    """Computes one value in the background."""

    ready = Signal(object)

    def __init__(self, function: Callable[[], object], parent=None) -> None:
        super().__init__(parent)
        self._function = function

    def run(self) -> None:
        self.ready.emit(self._function())
