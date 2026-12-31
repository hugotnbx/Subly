"""Finding FFmpeg and FFprobe: chosen path, portable copy, then PATH."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from ..core.ffmpeg import NO_WINDOW

PORTABLE_FOLDERS = ("ffmpeg", "ffmpeg/bin")  # next to the application


def program(name: str) -> str:
    return name + ".exe" if sys.platform == "win32" else name


def find_on_path(name: str) -> str | None:
    """Look in the folders of PATH only.

    By default Windows tries the current folder first, so an ``ffmpeg.exe``
    lying among downloaded files could be run by mistake.
    """
    os.environ["NoDefaultCurrentDirectoryInExePath"] = "1"
    found = shutil.which(name)
    return found if found and os.path.isabs(found) else None


@dataclass(frozen=True)
class Tool:
    name: str
    path: str = ""
    source: str = ""  # "settings", "portable" or "path"
    version: str = ""

    @property
    def available(self) -> bool:
        return bool(self.path and self.version)


def read_version(path: str, name: str) -> str:
    """Run ``<tool> -version``; return an empty string if it is not that tool."""
    try:
        completed = subprocess.run(
            [path, "-version"], capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=15, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    match = re.match(rf"{name} version (\S+)", completed.stdout)
    return match.group(1) if match else ""


def candidates(name: str, configured: str, base: Path) -> list[tuple[str, str]]:
    found = []
    if configured:
        found.append((configured, "settings"))
    for folder in PORTABLE_FOLDERS:
        path = base / folder / program(name)
        if path.is_file():
            found.append((str(path), "portable"))
    on_path = find_on_path(name)
    if on_path:
        found.append((on_path, "path"))
    return found


def locate(name: str, configured: str, base: Path) -> Tool:
    """First candidate that really runs. A broken setting falls back to the rest."""
    for path, source in candidates(name, configured, base):
        version = read_version(path, name)
        if version:
            return Tool(name, path, source, version)
    return Tool(name)


def locate_all(configured: dict[str, str], base: Path) -> dict[str, Tool]:
    with ThreadPoolExecutor() as pool:
        found = pool.map(lambda item: locate(*item, base), configured.items())
        return {tool.name: tool for tool in found}
