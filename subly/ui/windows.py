"""Small Windows integrations that Qt does not cover."""
from __future__ import annotations

import ctypes
import sys

from PySide6.QtGui import QColor, QWindow

DWMWA_CAPTION_COLOR = 35


def set_app_id(app_id: str) -> None:
    """Give Subly its own taskbar group and icon when run from Python."""
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(app_id)


def hold_mutex(name: str) -> None:
    """Lets the installer see that Subly is open. Windows frees it at exit."""
    if sys.platform == "win32":
        ctypes.windll.kernel32.CreateMutexW(None, False, name)


def set_caption_color(window: QWindow, color: str) -> None:
    """Blend the title bar into the interface. Ignored by older Windows."""
    if sys.platform != "win32":
        return
    rgb = QColor(color)
    value = ctypes.c_uint32(rgb.red() | rgb.green() << 8 | rgb.blue() << 16)
    ctypes.windll.dwmapi.DwmSetWindowAttribute(
        ctypes.c_void_p(int(window.winId())), DWMWA_CAPTION_COLOR,
        ctypes.byref(value), ctypes.sizeof(value),
    )
