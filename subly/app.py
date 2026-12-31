"""Builds the application: settings, controllers and the main window."""
from __future__ import annotations

import sys

import shiboken6
from PySide6.QtCore import QObject, Qt, QUrl
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

from . import APP_NAME, __version__, paths
from .services.settings import Settings
from .ui import windows
from .ui.app_controller import AppController
from .ui.pages import (
    CleanController, MoviesController, RenameController, SyncController, TvShowsController,
)
from .ui.single_instance import SingleInstance


class SublyApp(QObject):
    """Owns the controllers and the QML engine."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.app = AppController(Settings(paths.data_dir() / "settings.json"), self)
        self.movies = MoviesController(self.app, self)
        self.tvshows = TvShowsController(self.app, self)
        self.sync = SyncController(self.app, self)
        self.rename = RenameController(self.app, self)
        self.clean = CleanController(self.app, self)

        self.engine = QQmlApplicationEngine(self)
        self.engine.addImportPath(str(paths.QML_ROOT))
        for name in ("app", "movies", "tvshows", "sync", "rename", "clean"):
            self.engine.rootContext().setContextProperty(name, getattr(self, name))
        self.engine.load(QUrl.fromLocalFile(str(paths.QML_ROOT / "Main.qml")))
        if not self.engine.rootObjects():
            raise RuntimeError("The interface could not be loaded.")
        self.window = self.engine.rootObjects()[0]
        self.app.themeChanged.connect(self._apply_theme)
        self._apply_theme()

    def _apply_theme(self) -> None:
        dark = self.app.dark
        QGuiApplication.styleHints().setColorScheme(
            Qt.ColorScheme.Dark if dark else Qt.ColorScheme.Light)
        windows.set_caption_color(self.window, "#0E1528" if dark else "#EBF0F9")

    def show(self) -> None:
        self.window.showMaximized()
        self.app.detectTools()

    def raise_window(self) -> None:
        if self.window.visibility() == self.window.Visibility.Minimized:
            self.window.showMaximized()
        self.window.raise_()
        self.window.requestActivate()

    def close(self) -> None:
        """Stop the work, then remove the views before the objects they show."""
        self.app.shutdown()
        self.window.hide()
        shiboken6.delete(self.engine)


def configure_qt() -> None:
    """Must run before the QGuiApplication exists."""
    QQuickStyle.setStyle("Basic")
    QGuiApplication.setApplicationName(APP_NAME)
    QGuiApplication.setApplicationVersion(__version__)
    QGuiApplication.setDesktopFileName("subly")  # Linux: icon and grouping of the window


def main() -> int:
    windows.set_app_id("Subly.Desktop")
    windows.hold_mutex("Subly.Desktop")
    configure_qt()
    qt = QGuiApplication(sys.argv)
    qt.setWindowIcon(QIcon(str(paths.ICON)))

    instance = SingleInstance()
    if not instance.acquire():
        return 0
    subly = SublyApp()
    instance.activated.connect(subly.raise_window)
    qt.aboutToQuit.connect(subly.close)
    subly.show()
    return qt.exec()
