"""Behaviour common to the pages: files, preview, background batch."""
from __future__ import annotations

import os

from PySide6.QtCore import Property, QObject, Signal, Slot

from ..core.ffmpeg import FFmpegRunner
from ..core.models import Ignored, Result, Status
from ..core.workspace import Workspace
from .app_controller import AppController, to_path
from .batch import BatchThread
from .models import RowModel

ROW_KEYS = ("path", "name", "status", "progress", "message", "output")


class BatchController(QObject):
    """Runs jobs whose rows are shown in ``rows``. Subclasses provide the jobs."""

    # PySide6 crashes when a property is notified by a signal inherited from a
    # parent class, so each subclass declares signals for its own properties.

    title = ""
    needs_ffmpeg = True

    stateChanged = Signal()
    progressChanged = Signal()

    def __init__(self, app: AppController, row_keys: tuple[str, ...] = (), parent=None) -> None:
        super().__init__(parent)
        self.app = app
        self._rows = RowModel(*ROW_KEYS, *row_keys, parent=self)
        self._phase = "ready"  # ready, running, finished
        self._cancelling = False
        self._thread: BatchThread | None = None
        self._jobs: list = []
        self._results: dict[int, Result] = {}
        self._fraction = 0.0

    # --- to implement -----------------------------------------------------------

    def execute(self, job, runner: FFmpegRunner) -> Result:
        raise NotImplementedError

    def job_folders(self, job) -> set[str]:
        """Folders this job writes to or deletes from."""
        raise NotImplementedError

    def success_text(self, count: int) -> str:
        raise NotImplementedError

    def inputs_ready(self) -> bool:
        """Whether everything besides the files has been filled in."""
        return True

    # --- batch ---------------------------------------------------------------------

    @Slot()
    def start(self) -> None:
        if not self.canStart:
            return
        ffmpeg = self.app.tool_path("ffmpeg")
        if self.needs_ffmpeg and self.app.checkingTools:
            self.app.notify("info", "Still looking for FFmpeg", "Try again in a moment.")
            return
        if self.needs_ffmpeg and not ffmpeg:
            self.app.notify("error", "FFmpeg is required", "Set its location in Settings.")
            return
        folders = set().union(*(self.job_folders(job) for job in self._jobs))
        blocker = self.app.claim(self, self.title, folders)
        if blocker:
            self.app.notify("warning", "This folder is in use", f"Wait until “{blocker}” is done.")
            return
        self._results = {}
        self._fraction = 0.0
        self._cancelling = False
        self._phase = "running"
        self.app.record(f"{self.title}: {len(self._jobs)} item(s) started.", "title")
        thread = BatchThread(self._jobs, self.execute, ffmpeg, self)
        thread.itemStarted.connect(self._item_started)
        thread.itemProgress.connect(self._item_progress)
        thread.itemFinished.connect(self._item_finished)
        thread.line.connect(self.app.record)
        thread.finished.connect(self._batch_finished)
        self._thread = thread
        self.stateChanged.emit()
        self.progressChanged.emit()
        thread.start()

    @Slot()
    def cancel(self) -> None:
        if self._thread is not None and not self._cancelling:
            self._cancelling = True
            self._thread.cancel()
            self.stateChanged.emit()

    def stopAndWait(self) -> None:
        if self._thread is not None:
            self._thread.cancel()
            self._thread.wait()

    def _item_started(self, row: int) -> None:
        self._fraction = 0.0
        self._rows.change(row, status="running", progress=0.0)
        self.app.record(self._rows.rows()[row]["name"], "title")
        self.progressChanged.emit()

    def _item_progress(self, row: int, fraction: float) -> None:
        self._fraction = fraction
        self._rows.change(row, progress=fraction)
        self.progressChanged.emit()

    def _item_finished(self, row: int, result: Result) -> None:
        self._results[row] = result
        self._fraction = 0.0
        self._rows.change(
            row, status=str(result.status), message=result.message, output=result.output,
            progress=1.0 if result.ok else 0.0,
        )
        name = self._rows.rows()[row]["name"]
        kind = {Status.FAILED: "error", Status.WARNING: "warning"}.get(result.status, "info")
        self.app.record(f"{name}: {result.message}", kind)
        # What FFmpeg printed is already in the log, unlike other errors.
        if result.detail and (result.status == Status.WARNING or "Traceback" in result.detail):
            self.app.record(result.detail, kind)
        self.progressChanged.emit()

    def _batch_finished(self) -> None:
        self._thread.wait()
        self._thread.deleteLater()
        self._thread = None
        self._phase = "finished"
        self._cancelling = False
        self.app.release(self)
        self.stateChanged.emit()
        self.progressChanged.emit()
        done, failed, cancelled = self.doneCount, self.failedCount, self.cancelledCount
        if failed:
            self.app.notify("error", f"{failed} of {len(self._jobs)} failed",
                            "The reason is shown next to each file.")
        elif cancelled:
            self.app.notify("warning", "Cancelled", f"{done} of {len(self._jobs)} completed.")
        else:
            self.app.notify("success", self.success_text(done))

    # --- state for QML ----------------------------------------------------------------

    @Property(QObject, constant=True)
    def rows(self):
        return self._rows

    @Property(str, notify=stateChanged)
    def phase(self) -> str:
        return self._phase

    @Property(bool, notify=stateChanged)
    def running(self) -> bool:
        return self._phase == "running"

    @Property(bool, notify=stateChanged)
    def cancelling(self) -> bool:
        return self._cancelling

    @Property(bool, notify=stateChanged)
    def canStart(self) -> bool:
        return self._phase == "ready" and bool(self._jobs) and self.inputs_ready()

    @Property(int, notify=stateChanged)
    def jobCount(self) -> int:
        return len(self._jobs)

    @Property(float, notify=progressChanged)
    def progress(self) -> float:
        if not self._jobs or self._phase == "ready":
            return 0.0
        return min((len(self._results) + self._fraction) / len(self._jobs), 1.0)

    def _count(self, *statuses: Status) -> int:
        return sum(result.status in statuses for result in self._results.values())

    @Property(int, notify=progressChanged)
    def finishedCount(self) -> int:
        return len(self._results)

    @Property(int, notify=progressChanged)
    def doneCount(self) -> int:
        return self._count(Status.DONE, Status.WARNING)

    @Property(int, notify=progressChanged)
    def failedCount(self) -> int:
        return self._count(Status.FAILED)

    @Property(int, notify=progressChanged)
    def cancelledCount(self) -> int:
        return self._count(Status.CANCELLED)


class FilesController(BatchController):
    """A page that works on a list of files taken from folders or picked."""

    extensions: tuple[str, ...] = ()

    filesChanged = Signal()

    def __init__(self, app: AppController, row_keys: tuple[str, ...] = (), parent=None) -> None:
        super().__init__(app, row_keys, parent)
        self._workspace = Workspace(self.extensions, self.belongs)
        self._ignored = RowModel("path", "name", "reason", parent=self)

    # --- to implement -----------------------------------------------------------

    accepted_types = ""  # for people: "videos and SRT files"
    not_here = ""  # why a file of an accepted type is refused by belongs()

    @staticmethod
    def belongs(name: str) -> bool:
        """Whether a file of an accepted type is meant for this page."""
        return True

    def make_plan(self) -> tuple[list, list[Ignored]]:
        raise NotImplementedError

    def make_row(self, job) -> dict:
        raise NotImplementedError

    def companions(self, video: str) -> list[str]:
        """Files to add together with a picked video."""
        return []

    # --- files ------------------------------------------------------------------------

    @Slot("QVariantList")
    def addUrls(self, urls: list) -> None:
        """Files and folders, from a dialog or from a drop."""
        if self.running:
            return
        items = [os.path.normpath(path) for path in map(to_path, urls) if path]
        added = 0
        wrong_type, misplaced = [], []
        for path in items:
            try:
                if os.path.isdir(path):
                    added += self._workspace.add_folder(path)
                    self.app.remember_folder(path)
                elif self._workspace.accepts(path):
                    added += self._workspace.add_file(path)
                    for companion in self.companions(path):
                        added += self._workspace.add_file(companion)
                    self.app.remember_folder(os.path.dirname(path))
                elif self._workspace.has_accepted_type(path):
                    misplaced.append(path)
                else:
                    wrong_type.append(path)
            except OSError as error:
                self.app.record(f"{path}: {error}", "error")
                self.app.notify("error", "A folder could not be read", str(error.strerror))
        if misplaced:
            self.app.notify("warning", f"{len(misplaced)} file(s) not added", self.not_here)
        if wrong_type:
            self.app.notify("warning", f"{len(wrong_type)} file(s) not added",
                            f"This page accepts {self.accepted_types}.")
        if items and not added and not misplaced and not wrong_type:
            self.app.notify("info", "Nothing new to add", "" if len(self._workspace) else self.not_here
                            or f"This page accepts {self.accepted_types}.")
        self.refresh()

    @Slot(str)
    def remove(self, path: str) -> None:
        if not self.running:
            self._workspace.remove(path)
            self.refresh()

    @Slot()
    def clear(self) -> None:
        if not self.running:
            self._workspace.clear()
            self.refresh()

    @Slot()
    def refresh(self) -> None:
        """Recompute the preview from what is on disk now."""
        if self.running:
            return
        jobs, ignored = self.make_plan()
        self._jobs = jobs
        self._results = {}
        self._phase = "ready"
        blank = {"status": "pending", "progress": 0.0, "message": "", "output": ""}
        self._rows.reset([{**blank, **self.make_row(job)} for job in jobs])
        self._ignored.reset([
            {"path": item.path, "name": os.path.basename(item.path), "reason": item.reason}
            for item in ignored
        ])
        self.filesChanged.emit()
        self.stateChanged.emit()
        self.progressChanged.emit()

    @Property(QObject, constant=True)
    def ignored(self):
        return self._ignored

    @Property(bool, notify=filesChanged)
    def hasFiles(self) -> bool:
        return self._rows.count + self._ignored.count > 0

    @Property(str, notify=filesChanged)
    def location(self) -> str:
        folders = self._workspace.folders
        return folders[0] if len(folders) == 1 else f"{len(folders)} folders" if folders else ""
