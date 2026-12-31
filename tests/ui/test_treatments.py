"""The four treatments started from the window, with the real FFmpeg."""
import shutil
import time

import pytest
from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest

from subly.core.ffmpeg import FFmpegRunner
from subly.services import media
from tests.originals import populate
from tests.ui.media import make_srt, make_video, names, slow

pytestmark = [
    pytest.mark.ffmpeg,
    pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"),
                       reason="FFmpeg and FFprobe are required"),
]


def run(driver, controller):
    driver.click("startButton")
    driver.confirm()
    driver.finish(controller)


def test_movies(driver, tmp_path):
    folder = tmp_path / "Mes films"
    make_video(folder / "L'été.mp4")
    make_srt(folder / "L'été en.srt")
    make_srt(folder / "L'été fr.srt")
    (folder / "Broken.mp4").write_bytes(b"nope")
    make_srt(folder / "Broken fr.srt")
    driver.open(1)
    driver.drop(folder)
    assert driver.text("summary") == "2 movies ready"
    run(driver, driver.movies)

    assert names(folder) >= {"L'été/L'été.mp4", "Broken.mp4", "Broken fr.srt"}
    assert not (folder / "L'été.mp4").exists() and not (folder / "L'été en.srt").exists()
    assert (driver.movies.doneCount, driver.movies.failedCount) == (1, 1)
    details = [item.property("text") for item in driver.items("rowDetail")]
    assert any("damaged" in text and "Source files kept" in text for text in details)
    assert driver.toasts() == ["1 of 2 failed"]
    assert "Invalid data" in driver.app.activity.text()  # technical details

    # The failed movie can be repaired and processed again.
    make_video(folder / "Broken.mp4")
    driver.click("retryButton")
    driver.wait(lambda: driver.movies.canStart, 2000)
    assert driver.movies.jobCount == 1
    run(driver, driver.movies)
    assert (folder / "Broken" / "Broken.mp4").exists() and driver.movies.failedCount == 0
    driver.click("newButton")
    driver.wait(lambda: not driver.movies.hasFiles, 2000)


def test_cancelling_the_confirmation_does_nothing(driver, tmp_path):
    populate(tmp_path / "in", ["A.mp4", "A en.srt"])
    driver.open(1)
    driver.drop(tmp_path / "in")
    driver.click("startButton")
    driver.click("rejectButton")
    QTest.qWait(200)
    assert driver.movies.phase == "ready"
    assert names(tmp_path / "in") == {"A.mp4", "A en.srt"}


def test_tvshows(driver, tmp_path):
    folder = tmp_path / "Série"
    for episode in (1, 2, 3):
        make_video(folder / f"Série.s1e{episode}.1080p.mp4")
        make_srt(folder / f"x S01E0{episode} french.srt")
    driver.open(2)
    driver.drop(folder)
    assert [row["season"] for row in driver.tvshows.rows.rows()] == ["Season 1"] * 3
    run(driver, driver.tvshows)
    assert names(folder) == {f"Série - S01E0{episode}.mp4" for episode in (1, 2, 3)}
    info = media.probe("ffprobe", str(folder / "Série - S01E02.mp4"))
    assert len(info.subtitles) == 1 and "fre" in info.subtitles[0]
    assert driver.toasts() == ["Subtitles added to 3 episodes"]


def test_sync(driver, tmp_path):
    video = tmp_path / "Film.mp4"
    make_video(video, subtitles=True)
    before = video.read_bytes()
    driver.open(3)
    driver.drop(video)
    driver.wait(lambda: driver.sync.info["known"], message="video information")
    assert driver.sync.info["duration"] == "0:00:04" and len(driver.sync.info["subtitles"]) == 1
    assert not driver.item("startButton").isEnabled()

    driver.type("offsetField", "abc")
    assert not driver.sync.canStart
    driver.type("offsetField", "1,5")
    assert driver.sync.offset == "1.5" and driver.text("offsetField") == "1.5"
    assert driver.text("offsetMeaning") == "Subtitles will appear 1.5 s later."
    for name in ("nudge-1", "nudge-0.5", "nudge-0.5", "nudge+0.1"):
        driver.click(name)
    assert driver.sync.offset == "-0.4"
    assert driver.text("offsetMeaning") == "Subtitles will appear 0.4 s earlier."

    run(driver, driver.sync)
    assert driver.sync.resultStatus == "done"
    assert names(tmp_path) - {"data/settings.json"} == {"Film.mp4"}
    assert video.read_bytes() != before
    driver.click("againButton")
    driver.wait(lambda: driver.sync.phase == "ready" and driver.sync.offset == "", 2000)
    assert driver.sync.videoName == "Film.mp4"


def test_sync_input_rules(driver, tmp_path):
    populate(tmp_path / "two", ["a.mp4", "b.mp4"])
    populate(tmp_path / "one", ["a.mp4", "x.mkv"])
    driver.open(3)
    driver.drop(tmp_path / "two")
    assert driver.toasts() == ["Video not added"] and driver.sync.videoName == ""
    driver.drop(tmp_path / "one" / "x.mkv")
    assert driver.sync.videoName == ""
    driver.drop(tmp_path / "one")
    assert driver.sync.videoName == "a.mp4"


def test_rename(driver, tmp_path):
    folder = tmp_path / "in"
    populate(folder, ["show 1x01.mkv", "show S1 E2.mp4", "show 1x01 en.srt", "show S1 E2.srt",
                      "show S1 E2 (1).srt", "trailer.mp4"])
    driver.open(4)
    driver.drop(folder)
    assert not driver.item("startButton").isEnabled()
    driver.type("seriesField", "Bad: name")
    assert driver.rename.seriesProblem and not driver.item("startButton").isEnabled()
    driver.type("seriesField", "My Show (2024)")
    assert driver.text("summary") == "2 videos and 3 subtitles to rename"
    preview = {item.property("text") for item in driver.items("newName")}
    assert names(folder) == {"show 1x01.mkv", "show S1 E2.mp4", "show 1x01 en.srt",
                             "show S1 E2.srt", "show S1 E2 (1).srt", "trailer.mp4"}
    run(driver, driver.rename)
    assert names(folder) == preview | {"trailer.mp4"}
    assert preview == {"My Show (2024) - S01E01.mp4", "My Show (2024) - S01E02.mp4",
                       "My Show (2024) - S01E01 en.srt", "My Show (2024) - S01E02 en.srt",
                       "My Show (2024) - S01E02 fr.srt"}


def test_clean_names(driver, tmp_path):
    folder = tmp_path / "in"
    populate(folder, ["Adults.2025.S01E01.1080p.WEB.h264-GRACE-en.srt", "Heat.1995.1080p.mkv",
                      "Score.Of.Heat.FLAC.mp3", "Alien (1979).mp4"])
    driver.open(5)
    driver.drop(folder)
    assert driver.text("summary") == "3 names to change"
    fields = [item.property("text") for item in driver.items("cleanName")]
    wrong = fields.index("Score of Heat") if "Score of Heat" in fields else fields.index("Score Of Heat")

    driver.click("cleanName", wrong)
    QTest.keySequence(driver.window, "Ctrl+A")
    for char in "a:b":
        QTest.keyClick(driver.window, char)
    QTest.keyClick(driver.window, Qt.Key.Key_Return)
    assert driver.toasts() == ["Name not changed"]
    assert [item.property("text") for item in driver.items("cleanName")] == fields

    QTest.keySequence(driver.window, "Ctrl+A")
    for char in "Heat OST":
        QTest.keyClick(driver.window, char)
    driver.click("startButton")  # leaving the field is enough to keep the correction
    driver.confirm()
    driver.finish(driver.clean)
    assert names(folder) == {"Adults (2025) - S01E01 en.srt", "Heat (1995).mkv", "Heat OST.mp3",
                             "Alien (1979).mp4"}


def test_rename_conflict_is_announced_and_nothing_is_lost(driver, tmp_path):
    folder = tmp_path / "in"
    populate(folder, ["s 1x01 a.mp4", "s 1x01 b.mkv"])
    driver.open(4)
    driver.drop(folder)
    driver.rename.series = "S"
    assert [row["note"] for row in driver.rename.rows.rows()] == ["", "This name is already taken"]
    run(driver, driver.rename)
    assert names(folder) == {"S - S01E01.mp4", "s 1x01 b.mkv"}
    assert driver.rename.failedCount == 1


def test_window_stays_responsive_and_batches_run_side_by_side(driver, tmp_path, monkeypatch):
    monkeypatch.setattr(FFmpegRunner, "run", slow(FFmpegRunner.run))
    make_video(tmp_path / "films" / "A.mp4")
    make_srt(tmp_path / "films" / "A en.srt")
    make_video(tmp_path / "tv" / "S S01E01.mp4")
    make_srt(tmp_path / "tv" / "S S01E01 en.srt")
    populate(tmp_path / "films", ["s 1x01.mkv"])

    driver.open(1)
    driver.drop(tmp_path / "films")
    driver.click("startButton")
    driver.confirm()
    driver.wait(lambda: driver.movies.running, 3000)

    gaps, last = [], time.monotonic()

    def tick():
        nonlocal last
        now = time.monotonic()
        gaps.append(now - last)
        last = now

    timer = QTimer(interval=10)
    timer.timeout.connect(tick)
    timer.start()

    driver.open(2)
    driver.drop(tmp_path / "tv")
    driver.click("startButton")
    driver.confirm()
    driver.wait(lambda: driver.tvshows.running, 3000)
    assert driver.movies.running  # both at the same time

    # The folder being processed is protected from the other pages.
    driver.open(4)
    driver.drop(tmp_path / "films")
    driver.rename.series = "S"
    driver.click("startButton")
    driver.confirm()
    driver.wait(lambda: "This folder is in use" in driver.toasts(), 3000)
    assert not driver.rename.running

    driver.wait(lambda: 0 < driver.tvshows.progress < 1, 5000, "live progress")
    driver.finish(driver.movies)
    driver.finish(driver.tvshows)
    timer.stop()
    assert driver.movies.doneCount == driver.tvshows.doneCount == 1
    assert max(gaps) < 0.5, f"the interface froze for {max(gaps):.2f} s"
    assert not driver.app.busy


def test_cancel(driver, tmp_path, monkeypatch):
    monkeypatch.setattr(FFmpegRunner, "run", slow(FFmpegRunner.run))
    folder = tmp_path / "in"
    for name in ("A", "B"):
        make_video(folder / f"{name}.mp4")
        make_srt(folder / f"{name} en.srt")
    before = names(folder)
    driver.open(1)
    driver.drop(folder)
    driver.click("startButton")
    driver.confirm()
    driver.wait(lambda: driver.movies.progress > 0, 5000, "live progress")
    driver.click("cancelButton")
    driver.finish(driver.movies, 5000)
    assert driver.movies.cancelledCount == 2
    assert names(folder) == before
    assert driver.toasts() == ["Cancelled"]


def test_closing_during_a_treatment_asks_first_and_keeps_sources(driver, tmp_path, monkeypatch):
    monkeypatch.setattr(FFmpegRunner, "run", slow(FFmpegRunner.run))
    folder = tmp_path / "in"
    make_video(folder / "S S01E01.mp4")
    make_srt(folder / "S S01E01 en.srt")
    before = names(folder)
    driver.open(2)
    driver.drop(folder)
    driver.click("startButton")
    driver.confirm()
    driver.wait(lambda: driver.tvshows.progress > 0, 5000, "live progress")
    driver.window.close()
    assert driver.window.isVisible()
    driver.confirm()
    driver.wait(lambda: not driver.window.isVisible(), 3000, "window closed")
    driver.app.shutdown()
    assert names(folder) == before
