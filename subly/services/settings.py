"""User settings stored as JSON."""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path

log = logging.getLogger(__name__)

DEFAULTS = {"ffmpeg": "", "ffprobe": "", "theme": "dark", "last_folder": ""}


class Settings:
    def __init__(self, path: Path) -> None:
        self._path = path
        self._values = dict(DEFAULTS)
        self._load()

    def _load(self) -> None:
        try:
            stored = json.loads(self._path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return
        except (OSError, ValueError) as exc:
            log.warning("Settings could not be read, using defaults: %s", exc)
            return
        if not isinstance(stored, dict):
            return
        for key in DEFAULTS:
            if isinstance(stored.get(key), str):
                self._values[key] = stored[key]
        # Subly 1.x stored "Light"/"Clair" and bare command names.
        theme = self._values["theme"].lower()
        self._values["theme"] = "light" if theme in ("light", "clair") else "dark"
        for tool in ("ffmpeg", "ffprobe"):
            if self._values[tool].lower() in (tool, tool + ".exe"):
                self._values[tool] = ""

    def get(self, key: str) -> str:
        return self._values[key]

    def set(self, key: str, value: str) -> None:
        if key not in DEFAULTS:
            raise KeyError(key)
        if self._values[key] == value:
            return
        self._values[key] = value
        self._save()

    def _save(self) -> None:
        temporary = self._path.with_suffix(".tmp")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(
                json.dumps(self._values, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            os.replace(temporary, self._path)
        except OSError as exc:
            log.error("Settings could not be saved: %s", exc)
