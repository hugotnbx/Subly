"""Drives the real window with real mouse, keyboard and drop events."""
import os
import time
from pathlib import Path

# A relative path, because Qt splits this setting at every colon.
SCREEN = os.path.relpath(Path(__file__).with_name("screen.json")).replace("\\", "/")
os.environ["QT_QPA_PLATFORM"] = f"offscreen:configfile={SCREEN}"
os.environ["QT_QUICK_BACKEND"] = "software"
os.environ["QML_DISABLE_DISK_CACHE"] = "1"

import pytest
from PySide6.QtCore import (
    QMetaObject, QMimeData, QObject, QPoint, QPointF, Qt, QUrl, qInstallMessageHandler,
)
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QGuiApplication
from PySide6.QtTest import QTest

from subly.app import SublyApp, configure_qt

IGNORED_MESSAGES = (
    "This plugin does not support",  # the offscreen platform has no window manager
    "QFont", "qt.qpa.fonts", "DirectWrite",
)


@pytest.fixture(scope="session")
def qt():
    configure_qt()
    yield QGuiApplication([])


class Driver:
    def __init__(self, subly: SublyApp) -> None:
        self.subly = subly
        self.window = subly.window

    def __getattr__(self, name):
        return getattr(self.subly, name)

    def wait(self, condition, timeout=20000, message="condition"):
        deadline = time.monotonic() + timeout / 1000
        while not condition():
            assert time.monotonic() < deadline, f"Timed out: {message}"
            QTest.qWait(10)

    def items(self, name):
        """Visible items with this object name, in every page and popup."""
        found, todo = [], [self.window.contentItem()]
        while todo:
            item = todo.pop()
            if not item.isVisible():
                continue
            if item.objectName() == name:
                found.append(item)
            todo.extend(reversed(item.childItems()))
        return found

    def item(self, name):
        found = self.items(name)
        assert found, f"{name} is not visible"
        return found[0]

    def click(self, name, index=0):
        self.wait(lambda: len(self.items(name)) > index, 3000, f"{name} visible")
        QTest.qWait(260)  # let page and popup transitions settle
        item = self.items(name)[index]
        assert item.isEnabled(), f"{name} is disabled"
        center = item.mapToScene(QPointF(item.width() / 2, item.height() / 2)).toPoint()
        QTest.mouseClick(self.window, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                         center)

    def type(self, name, text):
        self.click(name)
        QTest.keySequence(self.window, "Ctrl+A")
        for char in text:
            QTest.keyClick(self.window, char)

    def open(self, page):
        self.click(f"nav{page}")
        self.wait(lambda: self.window.property("page") == page, 2000, "page opened")
        QTest.qWait(260)

    def drop(self, *paths):
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(path)) for path in paths])
        where = QPoint(self.window.width() // 2, self.window.height() // 2)
        args = (Qt.DropAction.CopyAction, mime, Qt.MouseButton.LeftButton,
                Qt.KeyboardModifier.NoModifier)
        enter = QDragEnterEvent(QPointF(where), *args)
        QGuiApplication.sendEvent(self.window, enter)
        drop = QDropEvent(QPointF(where), *args)
        QGuiApplication.sendEvent(self.window, drop)
        QTest.qWait(50)
        return drop.isAccepted()

    def pick(self, button, dialog, path):
        """Click a button, select ``path`` in the dialog it opens and accept."""
        page = self.window.findChild(QObject, f"page{self.window.property('page')}")
        box = page.findChild(QObject, dialog)
        self.click(button)
        self.wait(lambda: box.property("visible"), 3000, "dialog opened")
        url = QUrl.fromLocalFile(str(path))
        if dialog == "folderDialog":
            box.setProperty("selectedFolder", url)
            QMetaObject.invokeMethod(box, "accept")
        else:
            # The stand-in for the Windows file dialog used off screen drops a
            # selection made by code, so hand the file over in its place.
            box.close()
            page.findChild(QObject, "pickers").picked.emit([url])
        self.wait(lambda: not box.property("visible"), 3000, "dialog closed")

    def text(self, name):
        return self.item(name).property("text")

    def confirm(self):
        self.click("acceptButton")

    def toasts(self):
        """Titles of the notifications on screen; waits for the first one."""
        self.wait(lambda: self.items("toast"), 2000, "notification")
        return [item.property("title") for item in self.items("toast")]

    def finish(self, controller, timeout=30000):
        self.wait(lambda: controller.phase == "finished", timeout, "batch finished")


@pytest.fixture
def driver(qt, tmp_path, monkeypatch):
    monkeypatch.setenv("SUBLY_DATA_DIR", str(tmp_path / "data"))
    messages = []
    previous = qInstallMessageHandler(lambda _kind, _ctx, text: messages.append(text))
    subly = SublyApp()
    subly.show()
    driver = Driver(subly)
    driver.wait(lambda: not subly.app.checkingTools, message="FFmpeg lookup")
    yield driver
    subly.close()
    qInstallMessageHandler(previous)
    unexpected = [text for text in messages if not any(part in text for part in IGNORED_MESSAGES)]
    assert not unexpected, "\n".join(unexpected)
