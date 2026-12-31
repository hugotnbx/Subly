"""Read-only information about a video, shown before a treatment."""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass, field

from ..core.ffmpeg import NO_WINDOW


@dataclass(frozen=True)
class MediaInfo:
    duration: float = 0.0
    video: str = ""
    audio: list[str] = field(default_factory=list)
    subtitles: list[str] = field(default_factory=list)


def _track(stream: dict) -> str:
    tags = stream.get("tags", {})
    # MP4 keeps a track title in "name" or "handler_name".
    title = tags.get("title") or tags.get("name") or tags.get("handler_name", "")
    if title in ("SubtitleHandler", "SoundHandler", "VideoHandler"):
        title = ""
    language = tags.get("language", "und")
    return f"{title} ({language})" if title else language


def probe(ffprobe: str, path: str) -> MediaInfo | None:
    """Return ``None`` when the file cannot be read."""
    try:
        completed = subprocess.run(
            [ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", path],
            capture_output=True, timeout=30, stdin=subprocess.DEVNULL, creationflags=NO_WINDOW,
        )
        data = json.loads(completed.stdout)
        streams = data["streams"]
        duration = float(data["format"].get("duration", 0))
    except (OSError, subprocess.SubprocessError, ValueError, KeyError):
        return None
    video = next((item for item in streams if item.get("codec_type") == "video"), {})
    size = f"{video['width']} × {video['height']}" if video.get("width") else ""
    return MediaInfo(
        duration,
        " · ".join(part for part in (video.get("codec_name", "").upper(), size) if part),
        [_track(item) for item in streams if item.get("codec_type") == "audio"],
        [_track(item) for item in streams if item.get("codec_type") == "subtitle"],
    )
