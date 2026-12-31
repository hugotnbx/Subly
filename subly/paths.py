"""Locations of bundled resources and of the user's data."""
from __future__ import annotations

import os
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
PROJECT_ROOT = Path(__file__).resolve().parents[1]
BUNDLE_ROOT = Path(getattr(sys, "_MEIPASS", PROJECT_ROOT))

ASSETS = BUNDLE_ROOT / "assets"
LOGO = ASSETS / "Subly_logo_transparent.png"
ICON = ASSETS / "Subly_icon.ico"
ICON_FONT = ASSETS / "fonts" / "FluentSystemIcons-Regular.ttf"  # where Windows 11 icons are missing
QML_ROOT = BUNDLE_ROOT / "subly" / "ui" / "qml"


def app_dir() -> Path:
    """Folder of ``Subly.exe``, or of ``main.py`` when run by Python."""
    return Path(sys.executable).resolve().parent if FROZEN else PROJECT_ROOT


def data_dir() -> Path:
    """Where the settings are. ``SUBLY_DATA_DIR`` overrides the default location."""
    override = os.environ.get("SUBLY_DATA_DIR")
    if override:
        return Path(override)
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA") or Path.home()) / "Subly"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "subly"
