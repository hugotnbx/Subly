"""Adding SRT files to a video, for the movie and TV show pages.

An MP4 is processed with the exact command of the original scripts. The scripts
did not handle other formats: those are first copied to MP4 the same way, and
the streams that MP4 cannot hold are converted.
"""
from __future__ import annotations

import re

from .ffmpeg import FFmpegRunner, RunOutcome

COPY_VIDEO = ("-c:v", "copy")
COPY_AUDIO = ("-c:a", "copy")
# Visually lossless H.264 that every player reads; it needs even dimensions.
CONVERT_VIDEO = (
    "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
    "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
)
CONVERT_AUDIO = ("-c:a", "aac", "-b:a", "256k")

# Tried in order until one works: no conversion, audio only, then everything.
ATTEMPTS = (
    (COPY_VIDEO, COPY_AUDIO, ""),
    (COPY_VIDEO, CONVERT_AUDIO, "Audio converted for MP4."),
    (CONVERT_VIDEO, CONVERT_AUDIO, "Video and audio converted for MP4."),
)

# Converting cannot help when a file is missing, locked or damaged.
_NOT_A_FORMAT_PROBLEM = re.compile(
    r"No space left on device|Permission denied|No such file or directory"
    r"|moov atom not found|Error opening input|matches no streams|Failed to set value"
)


def build_mux_command(
    ffmpeg: str,
    video: str,
    srt_en: str | None,
    srt_fr: str | None,
    output: str,
    *,
    drop_chapters: bool,
    video_codec: tuple[str, ...] = COPY_VIDEO,
    audio_codec: tuple[str, ...] = COPY_AUDIO,
) -> list[str]:
    """Same arguments, in the same order, as the original scripts."""
    cmd = [ffmpeg, "-y"]
    if not video.lower().endswith(".mp4"):
        # AVI and similar formats do not store every timestamp MP4 needs.
        cmd += ["-fflags", "+genpts"]
    cmd += ["-i", video]

    if srt_en:
        cmd += ["-f", "srt", "-i", srt_en]
    if srt_fr:
        cmd += ["-f", "srt", "-i", srt_fr]

    cmd += ["-map", "0:v", "-map", "0:a?", "-map", "-0:a:m:language:hin"]

    input_index = 1
    if srt_en:
        cmd += ["-map", f"{input_index}:0"]
        input_index += 1
    if srt_fr:
        cmd += ["-map", f"{input_index}:0"]

    cmd += [*video_codec, *audio_codec, "-c:s", "mov_text"]
    if drop_chapters:
        cmd += ["-map_chapters", "-1"]

    sub_index = 0
    if srt_en:
        cmd += [
            f"-metadata:s:s:{sub_index}", "language=eng",
            f"-metadata:s:s:{sub_index}", "title=English",
        ]
        sub_index += 1
    if srt_fr:
        cmd += [
            f"-metadata:s:s:{sub_index}", "language=fre",
            f"-metadata:s:s:{sub_index}", "title=Français",
        ]

    cmd.append(output)
    return cmd


def mux(
    runner: FFmpegRunner,
    video: str,
    srt_en: str | None,
    srt_fr: str | None,
    output: str,
    *,
    drop_chapters: bool,
) -> tuple[RunOutcome, str]:
    """Create ``output`` and return the outcome with a note about conversions."""
    attempts = ATTEMPTS[:1] if video.lower().endswith(".mp4") else ATTEMPTS
    for video_codec, audio_codec, note in attempts:
        if note:
            runner.log("MP4 cannot hold these streams as they are. Converting.")
        outcome = runner.run(build_mux_command(
            runner.executable, video, srt_en, srt_fr, output,
            drop_chapters=drop_chapters, video_codec=video_codec, audio_codec=audio_codec,
        ))
        if outcome.returncode == 0:
            return outcome, note
        if outcome.cancelled or _NOT_A_FORMAT_PROBLEM.search(outcome.output):
            break
    return outcome, ""
