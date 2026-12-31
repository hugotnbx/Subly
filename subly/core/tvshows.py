"""TV Show subtitles - port of ``add_subtitles_tvshows.py``.

Added to the script at the user's request: every video format is accepted and
the output is always an MP4.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from .episodes import extract_episode_id, normalize_name
from .ffmpeg import FFmpegRunner, PartialOutput, explain_failure
from .formats import is_subtitle, is_video
from .language import detect_language
from .models import Ignored, Listing, Result, Status
from .movies import remove_sources
from .muxing import mux


def belongs(name: str) -> bool:
    """Whether a video or SRT file has an episode number such as S01E01."""
    return extract_episode_id(name) is not None


@dataclass(frozen=True)
class EpisodeJob:
    folder: str
    file: str
    episode_id: str
    srt_en: str | None
    srt_fr: str | None

    @property
    def video_path(self) -> str:
        return os.path.join(self.folder, self.file)

    @property
    def normalized_base(self) -> str:
        return normalize_name(os.path.splitext(self.file)[0])

    @property
    def temp_output(self) -> str:
        return os.path.join(self.folder, self.normalized_base + ".temp.mp4")

    @property
    def output_file(self) -> str:
        return os.path.join(self.folder, self.normalized_base + ".mp4")

    def has_name_conflict(self) -> bool:
        """Another file already has the final name, so Windows cannot rename."""
        if os.path.normcase(self.output_file) == os.path.normcase(self.video_path):
            return False
        return os.path.exists(self.output_file)


@dataclass(frozen=True)
class EpisodePlan:
    jobs: list[EpisodeJob] = field(default_factory=list)
    ignored: list[Ignored] = field(default_factory=list)


def plan(listings: list[Listing]) -> EpisodePlan:
    result = EpisodePlan()
    for listing in listings:
        _plan_folder(listing, result)
    return result


def _plan_folder(listing: Listing, result: EpisodePlan) -> None:
    folder = listing.folder
    srt_map: dict[str, dict[str, str]] = {}
    srt_paths = [os.path.join(folder, name) for name in listing.names if name.endswith(".srt")]
    srt_paths += [path for path in listing.extra_srts if path.endswith(".srt")]
    notes: dict[str, str] = {}

    # As in the script, the last file listed wins for an episode and language.
    for path in srt_paths:
        name = os.path.basename(path)
        episode_id = extract_episode_id(name)
        if not episode_id:
            notes[path] = "No SxxExx episode number in the name."
            continue
        lang = detect_language(name)
        if not lang:
            notes[path] = "No language found. The name needs “en” or “fr” as a separate word."
            continue
        previous = srt_map.setdefault(episode_id, {}).get(lang)
        if previous:
            notes[previous] = f"Another {lang.upper()} file for {episode_id} is used instead."
        srt_map[episode_id][lang] = path
        notes[path] = f"No video for {episode_id}."

    for file in listing.names:
        path = os.path.join(folder, file)
        if not is_video(file):
            if is_subtitle(file) and path not in notes:
                notes[path] = "Only files ending in lowercase “.srt” are processed."
            continue
        episode_id = extract_episode_id(file)
        if not episode_id:
            notes[path] = "No SxxExx episode number in the name."
            continue
        subs = srt_map.get(episode_id, {})
        srt_en, srt_fr = subs.get("en"), subs.get("fr")
        if not srt_en and not srt_fr:
            notes[path] = f"No English or French subtitles for {episode_id}."
            continue
        for used in (srt_en, srt_fr):
            notes.pop(used, None)
        result.jobs.append(EpisodeJob(folder, file, episode_id, srt_en, srt_fr))

    result.ignored.extend(Ignored(path, reason) for path, reason in notes.items())


def execute(job: EpisodeJob, runner: FFmpegRunner) -> Result:
    """Write a temporary file, then replace the episode and delete its SRTs."""
    if job.has_name_conflict():
        # The script would delete the source first and then crash on the rename.
        name = os.path.basename(job.output_file)
        return Result(Status.FAILED, f"“{name}” already exists. Source files kept.")

    partial = PartialOutput(job.temp_output)
    outcome, note = mux(
        runner, job.video_path, job.srt_en, job.srt_fr, job.temp_output, drop_chapters=False,
    )

    if outcome.cancelled:
        partial.discard()
        return Result(Status.CANCELLED, "Cancelled. Source files kept.")
    if outcome.returncode != 0 or not os.path.exists(job.temp_output):
        return Result(
            Status.FAILED, f"{explain_failure(outcome)} Source files kept.", detail=outcome.output,
        )

    os.remove(job.video_path)
    os.rename(job.temp_output, job.output_file)

    leftovers = remove_sources([job.srt_en, job.srt_fr])
    if leftovers:
        return Result(
            Status.WARNING, "Episode updated, but some SRT files could not be deleted.",
            job.output_file, leftovers,
        )
    return Result(Status.DONE, f"Subtitles added. {note}".strip(), job.output_file)
