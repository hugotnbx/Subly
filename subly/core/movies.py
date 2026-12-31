"""Movies subtitles - port of ``add_subtitles_movies.py``.

Added to the script at the user's request: every video format is accepted, the
output is always an MP4, and files named like episodes (S01E01) are left out.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

from .episodes import extract_episode_id
from .ffmpeg import FFmpegRunner, PartialOutput, explain_failure
from .formats import is_video
from .models import Ignored, Listing, Result, Status
from .muxing import mux


@dataclass(frozen=True)
class MovieJob:
    folder: str
    file: str
    base_name: str
    srt_en: str | None
    srt_fr: str | None

    @property
    def video_path(self) -> str:
        return os.path.join(self.folder, self.file)

    @property
    def output_folder(self) -> str:
        return os.path.join(self.folder, self.base_name)

    @property
    def output_file(self) -> str:
        return os.path.join(self.output_folder, self.output_name)

    @property
    def output_name(self) -> str:
        return self.file if self.file.endswith(".mp4") else self.base_name + ".mp4"


@dataclass(frozen=True)
class MoviePlan:
    jobs: list[MovieJob] = field(default_factory=list)
    ignored: list[Ignored] = field(default_factory=list)


def belongs(name: str) -> bool:
    """Whether a video or SRT file is about a movie, not about an episode."""
    return extract_episode_id(name) is None


def expected_srt_names(video_name: str) -> tuple[str, str]:
    """The only two subtitle names the script looks for."""
    base_name = os.path.splitext(video_name)[0]
    return base_name + " en.srt", base_name + " fr.srt"


def plan(listings: list[Listing]) -> MoviePlan:
    result = MoviePlan()
    for listing in listings:
        _plan_folder(listing, result)
    return result


def _plan_folder(listing: Listing, result: MoviePlan) -> None:
    folder = listing.folder
    # Windows file names are case-insensitive, like os.path.exists() in the script.
    available = {os.path.normcase(name): os.path.join(folder, name) for name in listing.names}
    imported = {os.path.normcase(os.path.basename(path)): path for path in listing.extra_srts}
    used: set[str] = set()

    def find(name: str) -> str | None:
        key = os.path.normcase(name)
        if key in available:
            used.add(available[key])
            return os.path.join(folder, name)
        if key in imported:
            used.add(imported[key])
            return imported[key]
        return None

    jobs: list[MovieJob] = []
    taken: dict[str, str] = {}  # base name -> video that will use its subtitles
    # The scripts only knew MP4: it goes first when two videos share a name.
    for file in sorted(filter(is_video, listing.names), key=lambda name: not name.endswith(".mp4")):
        base_key = os.path.normcase(os.path.splitext(file)[0])
        if base_key in taken:
            result.ignored.append(Ignored(
                os.path.join(folder, file), f"“{taken[base_key]}” has the same name and is used instead.",
            ))
            continue
        en_name, fr_name = expected_srt_names(file)
        srt_en, srt_fr = find(en_name), find(fr_name)
        if not srt_en and not srt_fr:
            result.ignored.append(Ignored(
                os.path.join(folder, file),
                f"No subtitles. Expected “{en_name}” or “{fr_name}”.",
            ))
            continue
        taken[base_key] = file
        jobs.append(MovieJob(folder, file, os.path.splitext(file)[0], srt_en, srt_fr))
    result.jobs.extend(sorted(jobs, key=lambda job: listing.names.index(job.file)))

    for path in [*(os.path.join(folder, name) for name in listing.names), *listing.extra_srts]:
        if not is_video(path) and path not in used:
            result.ignored.append(Ignored(
                path, "No movie has this exact name followed by “ en” or “ fr”.",
            ))


def execute(job: MovieJob, runner: FFmpegRunner) -> Result:
    """Create ``<movie>/<movie>.mp4``, then delete the sources on success only."""
    os.makedirs(job.output_folder, exist_ok=True)
    partial = PartialOutput(job.output_file)
    outcome, note = mux(
        runner, job.video_path, job.srt_en, job.srt_fr, job.output_file, drop_chapters=True,
    )

    if outcome.cancelled:
        partial.discard()
        return Result(Status.CANCELLED, "Cancelled. Source files kept.")
    if outcome.returncode != 0 or not os.path.exists(job.output_file):
        return Result(
            Status.FAILED, f"{explain_failure(outcome)} Source files kept.", detail=outcome.output,
        )

    leftovers = remove_sources([job.video_path, job.srt_en, job.srt_fr])
    if leftovers:
        return Result(
            Status.WARNING, "Movie created, but some source files could not be deleted.",
            job.output_file, leftovers,
        )
    return Result(Status.DONE, f"Subtitles added. {note}".strip(), job.output_file)


def remove_sources(paths: list[str | None]) -> str:
    """Delete files whose content is now in the output; return what failed."""
    errors = []
    for path in paths:
        if path:
            try:
                os.remove(path)
            except OSError as exc:
                errors.append(str(exc))
    return "\n".join(errors)
