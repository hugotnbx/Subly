"""State shared by every page: tools, settings, activity log, notifications."""
from __future__ import annotations

import os
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot
from PySide6.QtGui import QGuiApplication

from .. import __version__, paths
from ..core.formats import AUDIO_EXTENSIONS, VIDEO_EXTENSIONS
from ..services import tools
from ..services.settings import Settings
from .batch import CallThread
from .models import LogModel

SOURCES = {"settings": "Chosen in settings", "portable": "Portable copy", "path": "Found on this PC"}


def to_path(url) -> str:
    """QML hands over QUrl objects; tests and drops may hand over text."""
    if isinstance(url, QUrl):
        return url.toLocalFile()
    text = str(url)
    return QUrl(text).toLocalFile() if text.startswith("file:") else text


class AppController(QObject):
    toolsChanged = Signal()
    themeChanged = Signal()
    folderChanged = Signal()
    busyChanged = Signal()
    notified = Signal(str, str, str, arguments=["kind", "title", "text"])

    def __init__(self, settings: Settings, parent=None) -> None:
        super().__init__(parent)
        self._settings = settings
        self._activity = LogModel(self)
        self._tools = {name: tools.Tool(name) for name in ("ffmpeg", "ffprobe")}
        self._checking = False
        self._recheck = False
        self._calls: set[CallThread] = set()
        self._busy: dict[QObject, tuple[str, set[str]]] = {}

    # --- activity and notifications -------------------------------------------

    def record(self, text: str, kind: str = "info") -> None:
        for line in text.splitlines():
            self._activity.append(kind, line)

    def notify(self, kind: str, title: str, text: str = "") -> None:
        self.notified.emit(kind, title, text)

    @Property(QObject, constant=True)
    def activity(self):
        return self._activity

    @Slot()
    def copyActivity(self) -> None:
        QGuiApplication.clipboard().setText(self._activity.text())
        self.notify("info", "Activity log copied")

    # --- running batches ----------------------------------------------------------

    def claim(self, owner: QObject, name: str, folders: set[str]) -> str:
        """Reserve folders for a batch, or return the page already using one."""
        wanted = {os.path.normcase(folder) for folder in folders}
        for other, (other_name, used) in self._busy.items():
            if other is not owner and wanted & used:
                return other_name
        self._busy[owner] = (name, wanted)
        self.busyChanged.emit()
        return ""

    def release(self, owner: QObject) -> None:
        self._busy.pop(owner, None)
        self.busyChanged.emit()

    @Property(bool, notify=busyChanged)
    def busy(self) -> bool:
        return bool(self._busy)

    @Slot()
    def shutdown(self) -> None:
        """Stop everything and wait, so that no partial file is left behind."""
        for page in list(self._busy):
            page.stopAndWait()
        for thread in self._calls:
            thread.wait()

    def call(self, function: Callable[[], object], then: Callable[[object], None]) -> None:
        """Run ``function`` in the background and hand its result to ``then``."""
        thread = CallThread(function)
        thread.ready.connect(then)
        thread.finished.connect(self._call_finished)
        self._calls.add(thread)  # destroying a running thread would crash
        thread.start()

    @Slot()
    def _call_finished(self) -> None:
        for thread in [item for item in self._calls if item.isFinished()]:
            thread.wait()
            self._calls.discard(thread)

    # --- FFmpeg and FFprobe ----------------------------------------------------------

    @Slot()
    def detectTools(self) -> None:
        if self._checking:
            self._recheck = True
            return
        self._checking = True
        self.toolsChanged.emit()
        chosen = {name: self._settings.get(name) for name in self._tools}
        base = paths.app_dir()
        self.call(lambda: tools.locate_all(chosen, base), self._tools_found)

    def _tools_found(self, found: dict) -> None:
        self._checking = False
        self._tools = found
        for tool in found.values():
            self.record(
                f"{tool.name} {tool.version} - {tool.path}" if tool.available
                else f"{tool.name} was not found.",
                "info" if tool.available else "error",
            )
        self.toolsChanged.emit()
        if self._recheck:
            self._recheck = False
            self.detectTools()

    @Slot(str, QUrl)
    def chooseTool(self, name: str, url: QUrl) -> None:
        self._settings.set(name, os.path.normpath(to_path(url)))
        if name == "ffmpeg" and not self._settings.get("ffprobe"):
            # FFprobe ships in the same folder as FFmpeg.
            sibling = Path(self._settings.get("ffmpeg")).with_name(tools.program("ffprobe"))
            if sibling.is_file():
                self._settings.set("ffprobe", str(sibling))
        self.detectTools()

    @Slot()
    def resetTools(self) -> None:
        for name in self._tools:
            self._settings.set(name, "")
        self.detectTools()

    def tool_path(self, name: str) -> str:
        tool = self._tools[name]
        return tool.path if tool.available else ""

    def _describe(self, name: str) -> dict:
        tool, chosen = self._tools[name], self._settings.get(name)
        ignored = bool(chosen) and tool.source != "settings" and not self._checking
        return {
            "available": tool.available, "version": tool.version, "path": tool.path,
            "source": SOURCES.get(tool.source, ""), "ignoredPath": chosen if ignored else "",
        }

    @Property("QVariantMap", notify=toolsChanged)
    def ffmpeg(self) -> dict:
        return self._describe("ffmpeg")

    @Property("QVariantMap", notify=toolsChanged)
    def ffprobe(self) -> dict:
        return self._describe("ffprobe")

    @Property(bool, notify=toolsChanged)
    def checkingTools(self) -> bool:
        return self._checking

    # --- preferences ------------------------------------------------------------------

    @Property(bool, notify=themeChanged)
    def dark(self) -> bool:
        return self._settings.get("theme") != "light"

    @dark.setter
    def dark(self, value: bool) -> None:
        if value != self.dark:
            self._settings.set("theme", "dark" if value else "light")
            self.themeChanged.emit()

    @Property(QUrl, notify=folderChanged)
    def lastFolder(self) -> QUrl:
        folder = self._settings.get("last_folder")
        return QUrl.fromLocalFile(folder) if folder and os.path.isdir(folder) else QUrl()

    def remember_folder(self, folder: str) -> None:
        self._settings.set("last_folder", folder)
        self.folderChanged.emit()

    @Property(str, constant=True)
    def version(self) -> str:
        return __version__

    @Property(str, constant=True)
    def portableFolder(self) -> str:
        return str(paths.app_dir() / "ffmpeg")

    @Property(str, constant=True)
    def videoPatterns(self) -> str:
        """For file dialogs: ``*.mp4 *.mkv ...``"""
        return " ".join("*" + extension for extension in VIDEO_EXTENSIONS)

    @Property(str, constant=True)
    def audioPatterns(self) -> str:
        return " ".join("*" + extension for extension in AUDIO_EXTENSIONS)

    @Property(QUrl, constant=True)
    def iconFont(self) -> QUrl:
        return QUrl.fromLocalFile(str(paths.ICON_FONT))

    @Property(QUrl, constant=True)
    def logo(self) -> QUrl:
        return QUrl.fromLocalFile(str(paths.LOGO))
