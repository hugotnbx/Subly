"""Render every page with generated sample files, to review the design.

    python tools/screenshots.py OUTPUT_FOLDER [--light] [--bundled-icons]
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["SUBLY_DATA_DIR"] = tempfile.mkdtemp()

from PySide6.QtCore import QObject, QPoint  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

from subly.app import SublyApp, configure_qt  # noqa: E402
from subly.core.models import Result, Status  # noqa: E402

FILES = {
    "movies": [
        "Amélie (2001).mp4", "Amélie (2001) en.srt", "Amélie (2001) fr.srt", "Heat (1995).mp4",
        "Heat (1995) en.srt", "Interstellar (2014).mp4", "Interstellar (2014) fr.srt",
        "Whiplash (2014).mp4", "Whiplash_english.srt"],
    "tvshows": [
        f"The.Bear.S0{s}E0{e}.1080p.WEB.{ext}" for s in (1, 2) for e in (1, 2, 3)
        for ext in ("mp4", "en.srt", "fr.srt") if (s, e, ext) != (2, 3, "en.srt")]
        + ["The.Bear.S02E04.mp4"],
    "rename": [
        "the bear 1x01.mkv", "the bear 1x01 french.srt", "the bear 1x01.eng.srt",
        "the bear S1 E2.mp4", "the bear S1 E2.srt", "the bear S1 E2 (1).srt", "trailer.mp4"],
    "clean": [
        "Adults.2025.S01E01.1080p.WEB.h264-GRACE-en.srt", "Adults.2025.S01E01.1080p.WEB.h264-GRACE.mkv",
        "Heat.1995.REMASTERED.1080p.BluRay.x264-GRP.mkv", "Interstellar.2014.FRENCH.DTS.mka",
        "Whiplash (2014).mp4", "1080p.WEB.mkv"],
}


def main(output: Path, light: bool, bundled_icons: bool) -> None:
    output.mkdir(parents=True, exist_ok=True)
    configure_qt()
    qt = QGuiApplication(sys.argv[:1])
    subly = SublyApp()
    subly.app.dark = not light
    if bundled_icons:  # what systems without the Windows 11 icons show
        subly.engine.singletonInstance("Subly", "Theme").setProperty("bundledIcons", True)
    window = subly.window
    window.setPosition(QPoint(-4000, 100))  # rendered, but out of the way
    window.show()
    subly.app.detectTools()
    suffix = "-light" if light else ""

    def shot(name: str, page: int) -> None:
        window.setProperty("page", page)
        QTest.qWait(500)
        todo = [window.contentItem()]
        while todo:  # these pictures are published: hide where the project is
            item = todo.pop()
            todo.extend(item.childItems())
            if str(item.property("text")).startswith(tempfile.gettempdir()):
                item.setProperty("text", "D:\\Videos")
        window.grabWindow().save(str(output / f"{name}{suffix}.png"))

    with tempfile.TemporaryDirectory() as folder:
        for name, files in FILES.items():
            target = Path(folder, name)
            target.mkdir()
            for file in files:
                (target / file).write_text("sample")
        QTest.qWait(1200)
        shot("1-home", 0)
        shot("2-movies-empty", 1)
        subly.movies.addUrls([str(Path(folder, "movies"))])
        shot("3-movies", 1)
        subly.tvshows.addUrls([str(Path(folder, "tvshows"))])
        shot("4-tvshows", 2)
        # Show a batch in progress. Only the display is driven, nothing runs.
        subly.tvshows._phase = "running"
        subly.tvshows.stateChanged.emit()
        subly.tvshows._item_finished(0, Result(Status.DONE, "Subtitles added."))
        subly.tvshows._item_finished(
            1, Result(Status.FAILED, "A file is damaged or is not in the expected format."))
        subly.tvshows._item_started(2)
        subly.tvshows._item_progress(2, 0.62)
        shot("5-tvshows-running", 2)
        subly.tvshows._phase = "ready"
        subly.tvshows.stateChanged.emit()
        shot("6-sync-empty", 3)
        subly.sync.addUrls([str(Path(folder, "movies", "Heat (1995).mp4"))])
        subly.sync.offset = "-1.5"
        shot("7-sync", 3)
        subly.rename.addUrls([str(Path(folder, "rename"))])
        shot("8-rename-unnamed", 4)
        subly.rename.series = "The Bear (2022)"
        shot("9-rename", 4)
        shot("10-clean-empty", 5)
        subly.clean.addUrls([str(Path(folder, "clean"))])
        shot("11-clean", 5)
        subly.app.record("Heat (1995).mp4", "title")
        subly.app.record("ffmpeg -i Heat (1995).mp4 ...")
        subly.app.record("Heat (1995).mp4: A file is damaged.", "error")
        shot("12-activity", 6)
        shot("13-settings", 7)
        subly.app.notify("error", "2 of 6 failed", "The reason is shown next to each file.")
        subly.app.notify("success", "Subtitles added to 4 movies")
        shot("14-notifications", 1)
        page = window.findChild(QObject, "page1")
        page.findChild(QObject, "startButton").click()
        shot("15-confirm", 1)
    subly.close()
    del qt


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--light" in sys.argv, "--bundled-icons" in sys.argv)
