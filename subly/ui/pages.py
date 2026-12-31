"""The pages, each one a thin layer over its module in ``core``."""
from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import Property, Signal, Slot

from ..core import clean, movies, rename, renaming, sync, tvshows
from ..core.formats import AUDIO_EXTENSIONS, SUBTITLE_EXTENSION, VIDEO_EXTENSIONS, is_subtitle, is_video
from ..core.models import Ignored
from ..core.workspace import Workspace, attach_imported_srts
from ..services import media
from .app_controller import AppController, to_path
from .page_controller import BatchController, FilesController


def _name(path: str | None) -> str:
    return os.path.basename(path) if path else ""


def _plural(count: int, noun: str) -> str:
    return f"{count} {noun}{'' if count == 1 else 's'}"


class MoviesController(FilesController):
    title = "Movies subtitles"
    extensions = (*VIDEO_EXTENSIONS, SUBTITLE_EXTENSION)
    accepted_types = "videos and SRT files"
    not_here = "Files with an episode number like S01E01 go to TV Show subtitles."
    belongs = staticmethod(movies.belongs)

    def __init__(self, app: AppController, parent=None) -> None:
        super().__init__(app, ("english", "french", "target", "note"), parent)

    def make_plan(self) -> tuple[list, list[Ignored]]:
        listings, unattached = attach_imported_srts(self._workspace.listings())
        plan = movies.plan(listings)
        return plan.jobs, plan.ignored + unattached

    def make_row(self, job: movies.MovieJob) -> dict:
        replaces = os.path.exists(job.output_file)
        return {
            "path": job.video_path, "name": job.file,
            "english": _name(job.srt_en), "french": _name(job.srt_fr),
            "target": os.path.join(job.base_name, job.output_name),
            "note": "Replaces an existing file" if replaces else "",
        }

    def companions(self, video: str) -> list[str]:
        if not is_video(video):
            return []
        folder, name = os.path.split(video)
        return [os.path.join(folder, srt) for srt in movies.expected_srt_names(name)]

    def execute(self, job, runner):
        return movies.execute(job, runner)

    def job_folders(self, job) -> set[str]:
        return {os.path.dirname(path) for path in (job.video_path, job.srt_en, job.srt_fr) if path}

    def success_text(self, count: int) -> str:
        return f"Subtitles added to {_plural(count, 'movie')}"


class TvShowsController(FilesController):
    title = "TV Show subtitles"
    extensions = (*VIDEO_EXTENSIONS, SUBTITLE_EXTENSION)
    accepted_types = "videos and SRT files"
    not_here = "Only files with an episode number like S01E01 belong here."
    belongs = staticmethod(tvshows.belongs)

    def __init__(self, app: AppController, parent=None) -> None:
        super().__init__(app, ("episode", "season", "english", "french", "target", "note"), parent)

    def make_plan(self) -> tuple[list, list[Ignored]]:
        listings, unattached = attach_imported_srts(self._workspace.listings())
        plan = tvshows.plan(listings)
        return plan.jobs, plan.ignored + unattached

    def make_row(self, job: tvshows.EpisodeJob) -> dict:
        season = f"Season {int(job.episode_id[1:].split('E')[0])}"
        if len(self._workspace.folders) > 1:
            season = f"{os.path.basename(job.folder)}  ·  {season}"
        return {
            "path": job.video_path, "name": job.file,
            "episode": job.episode_id, "season": season,
            "english": _name(job.srt_en), "french": _name(job.srt_fr),
            "target": _name(job.output_file),
            "note": "This name is already taken" if job.has_name_conflict() else "",
        }

    def companions(self, video: str) -> list[str]:
        """The SRT files the script would pick for this episode in its folder."""
        if not is_video(video):
            return []
        folder = Workspace(self.extensions, self.belongs)
        folder.add_folder(os.path.dirname(video))
        for job in tvshows.plan(folder.listings()).jobs:
            if os.path.normcase(job.video_path) == os.path.normcase(video):
                return [path for path in (job.srt_en, job.srt_fr) if path]
        return []

    def execute(self, job, runner):
        return tvshows.execute(job, runner)

    def job_folders(self, job) -> set[str]:
        return {os.path.dirname(path) for path in (job.video_path, job.srt_en, job.srt_fr) if path}

    def success_text(self, count: int) -> str:
        return f"Subtitles added to {_plural(count, 'episode')}"


class RenameController(FilesController):
    title = "Rename episodes"
    extensions = (".mp4", ".mkv", SUBTITLE_EXTENSION)
    accepted_types = "MP4, MKV and SRT files"
    needs_ffmpeg = False
    PLACEHOLDER = "Series name"

    seriesChanged = Signal()
    planChanged = Signal()

    def __init__(self, app: AppController, parent=None) -> None:
        super().__init__(app, ("target", "language", "kind", "note"), parent)
        self._series = ""
        self.filesChanged.connect(self.planChanged)

    @Property(str, notify=seriesChanged)
    def series(self) -> str:
        return self._series

    @series.setter
    def series(self, value: str) -> None:
        if value != self._series and not self.running:
            self._series = value
            self.seriesChanged.emit()
            self.refresh()

    @Property(bool, notify=seriesChanged)
    def seriesReady(self) -> bool:
        return bool(self._series.strip()) and not self.seriesProblem

    @Property(str, notify=seriesChanged)
    def seriesProblem(self) -> str:
        return renaming.name_problem(self._series.strip())

    def make_plan(self) -> tuple[list, list[Ignored]]:
        series = self._series.strip() if self.seriesReady else self.PLACEHOLDER
        plan = rename.plan(self._workspace.listings(), series)
        return plan.jobs, plan.ignored

    def make_row(self, job: rename.RenameJob) -> dict:
        note = ""
        if self.seriesReady:
            note = ("This name is already taken" if job.conflict else
                    "Already named correctly" if job.unchanged else "")
        return {
            "path": job.path, "name": job.file, "target": job.new_name, "language": job.language,
            "kind": "subtitle" if job.language else "video", "note": note,
        }

    def inputs_ready(self) -> bool:
        return self.seriesReady

    @Property(int, notify=planChanged)
    def videoCount(self) -> int:
        return sum(not job.language for job in self._jobs)

    @Property(int, notify=planChanged)
    def subtitleCount(self) -> int:
        return sum(bool(job.language) for job in self._jobs)

    def execute(self, job, _runner):
        return renaming.execute(job)

    def job_folders(self, job) -> set[str]:
        return {job.folder}

    def success_text(self, count: int) -> str:
        return f"{_plural(count, 'file')} renamed"


class CleanController(FilesController):
    title = "Clean file names"
    extensions = (*VIDEO_EXTENSIONS, *AUDIO_EXTENSIONS, SUBTITLE_EXTENSION)
    accepted_types = "videos, audio files and SRT files"
    needs_ffmpeg = False

    planChanged = Signal()

    def __init__(self, app: AppController, parent=None) -> None:
        super().__init__(app, ("target", "extension", "kind", "note"), parent)
        self.filesChanged.connect(self.planChanged)
        self._corrections: dict[str, str] = {}

    def make_plan(self) -> tuple[list, list[Ignored]]:
        plan = clean.plan(self._workspace.listings(), self._corrections)
        return plan.jobs, plan.ignored

    def make_row(self, job: renaming.RenameJob) -> dict:
        target, extension = os.path.splitext(job.new_name)
        return {
            "path": job.path, "name": job.file, "target": target, "extension": extension,
            "kind": "subtitle" if is_subtitle(job.file) else "video" if is_video(job.file) else "audio",
            "note": "This name is already taken" if job.conflict else
                    "Already clean" if job.unchanged else "",
        }

    @Slot(str, str)
    def correct(self, path: str, name: str) -> None:
        """Use the name typed by the user; an empty one brings the guess back."""
        if self.running:
            return
        name = name.strip()
        problem = renaming.name_problem(name)
        if problem:
            self.app.notify("warning", "Name not changed", problem)
        elif name:
            self._corrections[path] = name
        else:
            self._corrections.pop(path, None)
        self.refresh()

    @Slot()
    def clear(self) -> None:
        if not self.running:
            self._corrections.clear()
            super().clear()

    def inputs_ready(self) -> bool:
        return self.changeCount > 0

    @Property(int, notify=planChanged)
    def changeCount(self) -> int:
        return sum(not job.unchanged for job in self._jobs)

    def execute(self, job, _runner):
        return renaming.execute(job)

    def job_folders(self, job) -> set[str]:
        return {job.folder}

    def success_text(self, count: int) -> str:
        return f"{_plural(count, 'file name')} checked and cleaned"


class SyncController(BatchController):
    title = "Fix subtitles time"

    videoChanged = Signal()
    offsetChanged = Signal()
    resultChanged = Signal()

    def __init__(self, app: AppController, parent=None) -> None:
        super().__init__(app, (), parent)
        self._video: Path | None = None
        self._info: media.MediaInfo | None = None
        self._offset = ""
        app.toolsChanged.connect(self._probe_if_needed)
        self.progressChanged.connect(self.resultChanged)

    # --- video ------------------------------------------------------------------

    @Slot("QVariantList")
    def addUrls(self, urls: list) -> None:
        """One MP4, or a folder that contains exactly one, like the script."""
        items = [os.path.normpath(path) for path in map(to_path, urls) if path]
        if self.running or not items:
            return
        if len(items) > 1:
            self.app.notify("warning", "One video at a time", "Choose a single MP4 file.")
            return
        path = Path(items[0])
        try:
            if path.is_dir():
                path = sync.find_mp4(path)
            elif path.suffix.lower() != ".mp4":
                raise sync.SyncError("This page accepts MP4 files.")
        except (sync.SyncError, OSError) as error:
            self.app.notify("warning", "Video not added", str(error))
            return
        self._video = path
        self.app.remember_folder(str(path.parent))
        self._load_info()
        self._prepare()

    @Slot()
    def clear(self) -> None:
        if not self.running:
            self._video = None
            self._info = None
            self.videoChanged.emit()
            self._prepare()

    def _load_info(self) -> None:
        self._info = None
        ffprobe = self.app.tool_path("ffprobe")
        if ffprobe and self._video:
            video = self._video
            self.app.call(lambda: (video, media.probe(ffprobe, str(video))), self._info_ready)
        self.videoChanged.emit()

    def _probe_if_needed(self) -> None:
        if self._video and self._info is None:
            self._load_info()

    def _info_ready(self, answer: tuple) -> None:
        video, info = answer
        if video == self._video:
            self._info = info
            self.videoChanged.emit()

    @Property(str, notify=videoChanged)
    def videoName(self) -> str:
        return self._video.name if self._video else ""

    @Property(str, notify=videoChanged)
    def videoFolder(self) -> str:
        return str(self._video.parent) if self._video else ""

    @Property("QVariantMap", notify=videoChanged)
    def info(self) -> dict:
        if self._info is None:
            return {"known": False, "duration": "", "video": "", "audio": [], "subtitles": []}
        seconds = round(self._info.duration)
        return {
            "known": True, "video": self._info.video, "audio": self._info.audio,
            "duration": f"{seconds // 3600}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}",
            "subtitles": self._info.subtitles,
        }

    # --- offset ---------------------------------------------------------------------

    @Property(str, notify=offsetChanged)
    def offset(self) -> str:
        return self._offset

    @offset.setter
    def offset(self, value: str) -> None:
        if value != self._offset and not self.running:
            self._offset = value
            self.offsetChanged.emit()
            self._prepare()

    @Property(bool, notify=offsetChanged)
    def offsetValid(self) -> bool:
        try:
            sync.parse_offset(self._offset)
        except sync.SyncError:
            return False
        return True

    @Property(float, notify=offsetChanged)
    def offsetSeconds(self) -> float:
        value = float(self._offset) if self.offsetValid else 0.0
        return value if abs(value) < 1e9 else 0.0  # also discards "nan" and "inf"

    @Slot(float)
    def nudge(self, step: float) -> None:
        self.offset = f"{round(self.offsetSeconds + step, 3) + 0.0:g}"

    # --- job --------------------------------------------------------------------------

    def _prepare(self) -> None:
        self._jobs = []
        if self._video and self.offsetValid:
            self._jobs = [sync.SyncJob(self._video, sync.parse_offset(self._offset))]
        self._results = {}
        self._phase = "ready"
        self._rows.reset([
            {"path": str(job.video), "name": job.video.name, "status": "pending", "progress": 0.0,
             "message": "", "output": ""} for job in self._jobs
        ])
        self.stateChanged.emit()
        self.progressChanged.emit()

    @Slot()
    def again(self) -> None:
        """Keep the video, forget the shift that has just been applied."""
        if not self.running:
            self._offset = ""
            self.offsetChanged.emit()
            self._load_info()
            self._prepare()

    @Property(str, notify=resultChanged)
    def resultStatus(self) -> str:
        return str(self._results[0].status) if self._results else ""

    @Property(str, notify=resultChanged)
    def resultMessage(self) -> str:
        return self._results[0].message if self._results else ""

    def execute(self, job, runner):
        return sync.execute(job, runner)

    def job_folders(self, job) -> set[str]:
        return {str(job.video.parent)}

    def success_text(self, count: int) -> str:
        return "Subtitles shifted"
