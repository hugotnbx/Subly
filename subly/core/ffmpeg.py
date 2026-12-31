"""Running FFmpeg: argument lists only, live progress, safe cancellation."""
from __future__ import annotations

import os
import re
import subprocess
import threading
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

LogFn = Callable[[str], None]
ProgressFn = Callable[[float], None]

NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_DURATION = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_TIME = re.compile(r"\btime=\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_TAIL_LINES = 60


def _seconds(match: re.Match[str]) -> float:
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


class CancelToken:
    """Cancels a batch and stops the FFmpeg process that is currently running."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._cancelled = False
        self._process: subprocess.Popen | None = None

    @property
    def cancelled(self) -> bool:
        return self._cancelled

    def cancel(self) -> None:
        with self._lock:
            self._cancelled = True
            if self._process is not None:
                # Never ask FFmpeg to quit with "q": it would exit with code 0
                # and a truncated file would look like a success.
                self._process.kill()

    def attach(self, process: subprocess.Popen) -> None:
        with self._lock:
            self._process = process
            if self._cancelled:
                process.kill()

    def detach(self) -> None:
        with self._lock:
            self._process = None


@dataclass(frozen=True)
class RunOutcome:
    returncode: int
    output: str
    cancelled: bool = False


def _iter_lines(stream):
    """Yield text lines; FFmpeg ends its progress lines with a bare CR."""
    pending = b""
    while chunk := stream.read1(65536):
        *lines, pending = re.split(rb"[\r\n]+", pending + chunk)
        for line in lines:
            if line:
                yield line.decode("utf-8", "replace")
    if pending:
        yield pending.decode("utf-8", "replace")


class FFmpegRunner:
    """Runs one command at a time on the calling (background) thread."""

    def __init__(
        self,
        executable: str = "ffmpeg",
        log: LogFn = lambda _line: None,
        progress: ProgressFn = lambda _fraction: None,
        cancel: CancelToken | None = None,
    ) -> None:
        self.executable = executable
        self.log = log
        self.progress = progress
        self.cancel = cancel or CancelToken()

    def run(self, cmd: list[str]) -> RunOutcome:
        if self.cancel.cancelled:
            return RunOutcome(1, "", cancelled=True)

        self.log("$ " + subprocess.list2cmdline(cmd))
        process = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            creationflags=NO_WINDOW,
        )
        self.cancel.attach(process)
        tail: deque[str] = deque(maxlen=_TAIL_LINES)
        duration = 0.0
        try:
            with process.stderr:
                for line in _iter_lines(process.stderr):
                    if not duration and (match := _DURATION.search(line)):
                        duration = _seconds(match)
                    if match := _TIME.search(line):
                        if duration:
                            self.progress(min(_seconds(match) / duration, 1.0))
                        if line.startswith(("frame=", "size=")):
                            continue  # periodic statistics would flood the log
                    tail.append(line)
                    self.log(line)
            returncode = process.wait()
        finally:
            self.cancel.detach()
        # A process that finished on its own just before the kill is a success.
        cancelled = returncode != 0 and self.cancel.cancelled
        return RunOutcome(returncode, "\n".join(tail), cancelled)


class PartialOutput:
    """Removes the unfinished file a cancelled FFmpeg run leaves behind.

    Only a file FFmpeg created or changed is removed, never one it had not
    touched yet.
    """

    def __init__(self, path: str) -> None:
        self._path = path
        self._before = self._stamp()

    def _stamp(self) -> tuple[int, int] | None:
        try:
            info = os.stat(self._path)
        except OSError:
            return None
        return info.st_mtime_ns, info.st_size

    def discard(self) -> None:
        after = self._stamp()
        if after is not None and after != self._before:
            try:
                os.remove(self._path)
            except OSError:
                pass


_EXPLANATIONS = (
    (r"No space left on device", "The disk is full."),
    (r"Stream map '1:s' matches no streams|Failed to set value '1:s' for option 'map'", "This video has no embedded subtitles."),
    (r"Permission denied", "Access to a file was denied. It may be open in another application."),
    (r"moov atom not found|Invalid data found when processing input", "A file is damaged or is not in the expected format."),
    (r"No such file or directory", "A file could not be found. It may have been moved or renamed."),
    (r"[Oo]utput .*same as [Ii]nput|cannot edit existing files in-place", "The output would overwrite the file being read."),
    (r"Unknown encoder", "This FFmpeg cannot convert to H.264. Use the one that comes with Subly."),
    (r"[Cc]ould not find tag for codec|codec not currently supported in container|[Cc]ould not write header", "The MP4 container does not support one of the streams."),
    (r"Subtitle encoding currently only possible from text to text", "The subtitles are images and cannot be converted to text."),
)


def explain_failure(outcome: RunOutcome) -> str:
    """Translate FFmpeg output into one sentence a person can act on."""
    for pattern, message in _EXPLANATIONS:
        if re.search(pattern, outcome.output):
            return message
    code = outcome.returncode
    if code >= 2**31:  # Windows reports negative exit codes as unsigned
        code -= 2**32
    return f"FFmpeg stopped with error code {code}."
