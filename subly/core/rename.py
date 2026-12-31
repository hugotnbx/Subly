"""Rename episodes - port of ``rename_episodes.py``."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from .language import detect_language
from .models import Ignored, Listing
from .renaming import RenameJob, find_conflicts


def extract_info(filename: str) -> tuple[int, int] | None:
    name = os.path.splitext(filename)[0]

    # S1E1, S1 E1, etc.
    match = re.search(r"[Ss](\d+)\s*[Ee](\d+)", name)
    if not match:  # fallback 1x01
        match = re.search(r"(\d+)[xX](\d+)", name)
    if not match:
        return None

    return int(match.group(1)), int(match.group(2))


@dataclass(frozen=True)
class RenamePlan:
    jobs: list[RenameJob] = field(default_factory=list)
    ignored: list[Ignored] = field(default_factory=list)


def plan(listings: list[Listing], series_name: str) -> RenamePlan:
    result = RenamePlan()
    for listing in listings:
        _plan_folder(listing, series_name, result)
    return result


def _plan_folder(listing: Listing, series_name: str, result: RenamePlan) -> None:
    folder, files = listing.folder, listing.names
    operations: list[tuple[str, str, str]] = []  # file, new name, language
    reasons: dict[str, str] = {}

    def base_name(file: str) -> str:
        season, episode = extract_info(file)
        return f"{series_name} - S{season:02d}E{episode:02d}"

    srt_groups: dict[str, list[str]] = {}
    for file in files:
        if not file.endswith(".srt"):
            continue
        info = extract_info(file)
        if not info:
            reasons[file] = "No episode number in the name."
            continue
        srt_groups.setdefault(f"{info[0]}_{info[1]}", []).append(file)

    for srt_list in srt_groups.values():
        lang_map: dict[str, str | None] = {"en": None, "fr": None}
        for file in srt_list:
            lang = detect_language(file)
            if lang:
                lang_map[lang] = file

        if lang_map["en"] or lang_map["fr"]:
            mapping = [(lang_map[lang], lang) for lang in ("en", "fr") if lang_map[lang]]
            for file in srt_list:
                if file not in lang_map.values():
                    reasons[file] = (
                        "Another subtitle of this episode is used for this language."
                        if detect_language(file) else
                        "No language in the name, while another subtitle of this episode has one."
                    )
        else:  # fallback based on "(1)"
            mapping = [(file, "fr" if "(1)" in file else "en") for file in srt_list]

        operations += [(file, f"{base_name(file)} {lang}.srt", lang) for file, lang in mapping]

    for file in files:
        if not (file.endswith(".mp4") or file.endswith(".mkv")):
            if not file.endswith(".srt"):
                reasons[file] = "Only lowercase .mp4, .mkv and .srt extensions are processed."
            continue
        if not extract_info(file):
            reasons[file] = "No episode number in the name."
            continue
        # The script names MKV files .mp4 as well, without converting them.
        operations.append((file, base_name(file) + ".mp4", ""))

    result.jobs.extend(_with_conflicts(folder, operations))
    result.ignored.extend(
        Ignored(os.path.join(folder, file), reasons[file]) for file in files if file in reasons
    )


def _with_conflicts(folder: str, operations: list[tuple[str, str, str]]) -> list[RenameJob]:
    conflicts = find_conflicts(folder, [(file, new_name) for file, new_name, _ in operations])
    return [
        RenameJob(folder, file, new_name, language, conflict)
        for (file, new_name, language), conflict in zip(operations, conflicts)
    ]
