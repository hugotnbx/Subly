"""Fix subtitles time - port of ``fix_subtitles_time.py``."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .ffmpeg import FFmpegRunner, PartialOutput, explain_failure
from .models import Result, Status


class SyncError(ValueError):
    """The input cannot be processed; the message is ready for display."""


def find_mp4(folder: str | Path) -> Path:
    """The script needs exactly one MP4 in the folder."""
    mp4_files = list(Path(folder).glob("*.mp4"))
    if not mp4_files:
        raise SyncError("No MP4 file found in this folder.")
    if len(mp4_files) > 1:
        raise SyncError(
            f"This folder contains {len(mp4_files)} MP4 files. Choose the video itself instead."
        )
    return mp4_files[0]


def parse_offset(text: str) -> str:
    """Validate like the script and return the text passed on to FFmpeg."""
    offset = text.strip()
    try:
        float(offset)
    except ValueError:
        raise SyncError("Enter a number of seconds, for example -1.5 or 2.") from None
    return offset


@dataclass(frozen=True)
class SyncJob:
    video: Path
    offset: str

    @property
    def temp_file(self) -> Path:
        return self.video.with_name(self.video.stem + "_shifted.mp4")

    def command(self, ffmpeg: str) -> list[str]:
        return [
            ffmpeg,
            "-i", str(self.video),
            "-itsoffset", self.offset,
            "-i", str(self.video),
            "-map", "0:v",
            "-map", "0:a?",
            "-map", "1:s",
            "-c:v", "copy",
            "-c:a", "copy",
            "-c:s", "mov_text",
            "-y", str(self.temp_file),
        ]


def execute(job: SyncJob, runner: FFmpegRunner) -> Result:
    """Write ``<name>_shifted.mp4``, then replace the original with it."""
    partial = PartialOutput(str(job.temp_file))
    outcome = runner.run(job.command(runner.executable))

    if outcome.cancelled:
        partial.discard()
        return Result(Status.CANCELLED, "Cancelled. The original video was kept.")
    if outcome.returncode != 0:
        return Result(
            Status.FAILED, f"{explain_failure(outcome)} The original video was kept.",
            detail=outcome.output,
        )

    os.replace(job.temp_file, job.video)
    return Result(Status.DONE, "Subtitles shifted.", str(job.video))
