"""Episode numbers and names, as understood by ``add_subtitles_tvshows.py``."""
from __future__ import annotations

import re


def extract_episode_id(name: str) -> str | None:
    match = re.search(r"S(\d+)\s*E(\d+)", name, re.IGNORECASE)
    if not match:
        return None
    return f"S{int(match.group(1)):02d}E{int(match.group(2)):02d}"


def normalize_name(name: str) -> str:
    episode_id = extract_episode_id(name)
    if not episode_id:
        return name

    title = re.split(r"S\d+\s*E\d+", name, flags=re.IGNORECASE)[0]
    title = re.sub(r"[\s\-_.]+$", "", title.strip())

    return f"{title} - {episode_id}"
