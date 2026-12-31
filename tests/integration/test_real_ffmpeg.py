"""Real FFmpeg: the original scripts and Subly run on identical videos.

Outputs are compared byte for byte, then inspected with FFprobe.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time

import pytest

from subly.core import movies, rename, renaming, sync, tvshows
from subly.core.ffmpeg import CancelToken, FFmpegRunner
from subly.core.formats import VIDEO_EXTENSIONS
from subly.core.models import Status
from subly.services import media
from tests.core.helpers import folder_listings
from tests.originals import SCRIPTS

pytestmark = [
    pytest.mark.ffmpeg,
    pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"),
                       reason="FFmpeg and FFprobe are required"),
]

SRT = "1\n00:00:01,000 --> 00:00:02,000\n{0} un\n\n2\n00:00:03,000 --> 00:00:04,000\n{0} deux é\n"


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True,
                   stdin=subprocess.DEVNULL)


def probe(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_chapters", "-show_format", "-of", "json",
         str(path)], check=True, capture_output=True).stdout
    return json.loads(out)


def streams(path, kind):
    return [s for s in probe(path)["streams"] if s["codec_type"] == kind]


def cue_times(path):
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:s:0", "-f", "srt", "-"],
        check=True, capture_output=True).stdout.decode("utf-8")
    return [line.split(" --> ")[0] for line in out.splitlines() if " --> " in line]


def digest(folder):
    return {p.relative_to(folder).as_posix():
            "<dir>" if p.is_dir() else hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob("*")}


def run_original(script, folder, text=None):
    return subprocess.run([sys.executable, str(SCRIPTS / f"{script}.py")], cwd=folder,
                          input=text, text=True, encoding="utf-8", capture_output=True,
                          env={**os.environ, "PYTHONUTF8": "1"})


@pytest.fixture(scope="session")
def video(tmp_path_factory):
    """5 s of video, Hindi + English + French audio, two chapters."""
    folder = tmp_path_factory.mktemp("media")
    chapters = folder / "chapters.txt"
    chapters.write_text(";FFMETADATA1\n" + "".join(
        f"[CHAPTER]\nTIMEBASE=1/1\nSTART={a}\nEND={b}\ntitle=C{a}\n" for a, b in ((0, 2), (2, 5))))
    path = folder / "video.mp4"
    ffmpeg("-f", "lavfi", "-i", "testsrc=d=5:s=160x90:r=10", "-f", "lavfi", "-i", "sine=d=5",
           "-i", chapters, "-map", "0:v", "-map", "1:a", "-map", "1:a", "-map", "1:a",
           "-map_chapters", "2", "-c:v", "libx264", "-c:a", "aac",
           "-metadata:s:a:0", "language=hin", "-metadata:s:a:1", "language=eng",
           "-metadata:s:a:2", "language=fre", path)
    return path


@pytest.fixture(scope="session")
def subtitled(video, tmp_path_factory):
    folder = tmp_path_factory.mktemp("subtitled")
    (folder / "s.srt").write_text(SRT.format("Texte"), encoding="utf-8")
    ffmpeg("-i", video, "-i", folder / "s.srt", "-map", "0:v", "-map", "0:a", "-map", "1:0",
           "-c", "copy", "-c:s", "mov_text", folder / "v.mp4")
    return folder / "v.mp4"


def twins(tmp_path, video, videos, srts):
    folders = tmp_path / "original été", tmp_path / "subly été"
    for folder in folders:
        folder.mkdir()
        for name in videos:
            shutil.copy(video, folder / name)
        for name in srts:
            (folder / name).write_text(SRT.format(name), encoding="utf-8")
    return folders


def test_movies(tmp_path, video):
    original, ours = twins(
        tmp_path, video, ["L'été & moi (2020).mp4", "Heat 100%.mp4", "Alone.mp4"],
        ["L'été & moi (2020) en.srt", "L'été & moi (2020) fr.srt", "Heat 100% fr.srt"])
    before = digest(original)
    run_original("add_subtitles_movies", original)
    progress, results = [], []
    for job in movies.plan(folder_listings(ours)).jobs:
        results.append(movies.execute(job, FFmpegRunner("ffmpeg", progress=progress.append)))

    assert [r.status for r in results] == [Status.DONE, Status.DONE]
    assert digest(original) == digest(ours)
    assert set(digest(ours)) == {
        "Alone.mp4", "Heat 100%", "Heat 100%/Heat 100%.mp4",
        "L'été & moi (2020)", "L'été & moi (2020)/L'été & moi (2020).mp4"}
    assert digest(ours)["Alone.mp4"] == before["Alone.mp4"]
    assert progress and progress[-1] == pytest.approx(1, abs=0.1)

    output = ours / "L'été & moi (2020)" / "L'été & moi (2020).mp4"
    assert [s["codec_name"] for s in streams(output, "video")] == ["h264"]
    assert [s["tags"]["language"] for s in streams(output, "audio")] == ["eng", "fre"]
    subs = streams(output, "subtitle")
    assert [(s["codec_name"], s["tags"]["language"]) for s in subs] == [
        ("mov_text", "eng"), ("mov_text", "fre")]
    assert probe(output)["chapters"] == []
    info = media.probe("ffprobe", str(output))
    assert ["English" in info.subtitles[0], "Français" in info.subtitles[1]] == [True, True]
    assert info.duration == pytest.approx(5, abs=0.3)


def test_tvshows(tmp_path, video):
    original, ours = twins(
        tmp_path, video,
        ["Série.S01E01.1080p.mp4", "Série s1 e2.mp4", "Série - S01E03.mp4", "Série S01E04.mp4"],
        ["x S01E01 eng.srt", "x S01E01 french.srt", "x.s1e2.fr.srt", "x S01E03 en.srt"])
    run_original("add_subtitles_tvshows", original)
    results = [tvshows.execute(job, FFmpegRunner("ffmpeg"))
               for job in tvshows.plan(folder_listings(ours)).jobs]
    assert [r.status for r in results] == [Status.DONE] * 3
    assert digest(original) == digest(ours)
    assert set(digest(ours)) == {"Série - S01E01.mp4", "Série - S01E02.mp4", "Série - S01E03.mp4",
                                 "Série S01E04.mp4"}
    output = ours / "Série - S01E01.mp4"
    assert [s["tags"]["language"] for s in streams(output, "audio")] == ["eng", "fre"]
    assert [s["tags"]["language"] for s in streams(output, "subtitle")] == ["eng", "fre"]


@pytest.mark.parametrize("offset, first", [("1.5", "00:00:02,500"), ("-0.5", "00:00:00,500")])
def test_sync(tmp_path, subtitled, offset, first):
    original, ours = twins(tmp_path, subtitled, ["Film à voir.mp4"], [])
    assert run_original("fix_subtitles_time", original, offset + "\n").returncode == 0
    result = sync.execute(sync.SyncJob(sync.find_mp4(ours), offset), FFmpegRunner("ffmpeg"))
    assert result.status == Status.DONE
    assert digest(original) == digest(ours)
    assert cue_times(subtitled)[0] == "00:00:01,000"
    assert cue_times(ours / "Film à voir.mp4")[0] == first


def test_sync_without_subtitles_explains_and_keeps_the_file(tmp_path, video):
    original, ours = twins(tmp_path, video, ["a.mp4"], [])
    before = digest(ours)["a.mp4"]
    assert run_original("fix_subtitles_time", original, "1\n").returncode == 1
    result = sync.execute(sync.SyncJob(ours / "a.mp4", "1"), FFmpegRunner("ffmpeg"))
    assert result.status == Status.FAILED
    assert "no embedded subtitles" in result.message
    assert digest(ours)["a.mp4"] == digest(original)["a.mp4"] == before


def test_rename_leaves_content_untouched(tmp_path, video):
    original, ours = twins(tmp_path, video, ["s 1x01.mkv", "s S1 E2.mp4"],
                           ["s 1x01.srt", "s 1x01 (1).srt", "s S1 E2 FR.srt"])
    process = subprocess.run(
        [sys.executable, str(SCRIPTS / "rename_episodes.py"), "Ma", "Série", "(2024)"],
        cwd=original, env={**os.environ, "PYTHONUTF8": "1"}, capture_output=True)
    assert process.returncode == 0
    plan = rename.plan(folder_listings(ours, (".mp4", ".mkv", ".srt")), "Ma Série (2024)")
    assert all(renaming.execute(job).ok for job in plan.jobs)
    assert digest(original) == digest(ours)
    assert set(digest(ours)) == {
        "Ma Série (2024) - S01E01.mp4", "Ma Série (2024) - S01E01 en.srt",
        "Ma Série (2024) - S01E01 fr.srt", "Ma Série (2024) - S01E02.mp4",
        "Ma Série (2024) - S01E02 fr.srt"}


def test_damaged_video_keeps_every_source(tmp_path):
    (tmp_path / "Bad.mp4").write_bytes(b"not a video")
    (tmp_path / "Bad en.srt").write_text(SRT.format("a"), encoding="utf-8")
    (tmp_path / "Bad S01E01.mp4").write_bytes(b"not a video")
    (tmp_path / "Bad S01E01 fr.srt").write_text(SRT.format("a"), encoding="utf-8")
    listings = folder_listings(tmp_path)
    before = {name for name in digest(tmp_path)}
    for module in (movies, tvshows):
        for job in module.plan(listings).jobs:
            result = module.execute(job, FFmpegRunner("ffmpeg"))
            assert result.status == Status.FAILED and "damaged" in result.message
            assert result.detail
    assert before <= set(digest(tmp_path))


def test_cancel_stops_ffmpeg_and_removes_the_partial_file(tmp_path, video):
    """FFmpeg reads at 1x speed, so the kill happens in the middle of the copy."""
    source, srt = tmp_path / "Long.mp4", tmp_path / "Long en.srt"
    shutil.copy(video, source)
    srt.write_text(SRT.format("x"), encoding="utf-8")
    job, = movies.plan(folder_listings(tmp_path)).jobs

    class SlowRunner(FFmpegRunner):
        def run(self, cmd):
            return super().run([cmd[0], cmd[1], "-re", *cmd[2:]])

    token = CancelToken()
    seen = threading.Event()
    results = []
    runner = SlowRunner("ffmpeg", progress=lambda _f: seen.set(), cancel=token)
    worker = threading.Thread(target=lambda: results.append(movies.execute(job, runner)))
    worker.start()
    assert seen.wait(20)
    started = time.monotonic()
    token.cancel()
    worker.join(10)
    assert time.monotonic() - started < 5
    assert results[0].status == Status.CANCELLED
    assert source.exists() and srt.exists()
    assert not os.path.exists(job.output_file)


# --- other formats, always turned into MP4 --------------------------------------

LAVFI = ["-f", "lavfi", "-i", "testsrc=d=4:s=161x91:r=10", "-f", "lavfi", "-i", "sine=d=4"]
EVEN = ["-vf", "crop=160:90", "-pix_fmt", "yuv420p"]
FORMATS = {
    "h264.mkv": ([*EVEN, "-c:v", "libx264", "-c:a", "aac"], "h264", "aac"),
    "bframes.avi": ([*EVEN, "-c:v", "mpeg4", "-bf", "2", "-c:a", "libmp3lame"], "mpeg4", "mp3"),
    "vp8.webm": ([*EVEN, "-c:v", "libvpx", "-c:a", "libvorbis"], "h264", "aac"),
    "windows.wmv": ([*EVEN, "-c:v", "wmv2", "-c:a", "wmav2"], "h264", "aac"),
    "odd-size.mkv": (["-c:v", "libvpx", "-c:a", "libvorbis"], "h264", "aac"),
    "pcm.mov": ([*EVEN, "-c:v", "libx264", "-c:a", "pcm_s16le"], "h264", None),
    "stream.ts": ([*EVEN, "-c:v", "libx264", "-c:a", "aac"], "h264", "aac"),
    "old.flv": ([*EVEN, "-c:v", "flv1", "-c:a", "libmp3lame"], "h264", None),
    "upper.MP4": ([*EVEN, "-c:v", "libx264", "-c:a", "aac"], "h264", "aac"),
}


@pytest.mark.parametrize("name", FORMATS)
def test_every_format_becomes_a_playable_mp4(tmp_path, name):
    encoding, video_codec, audio_codec = FORMATS[name]
    extension = os.path.splitext(name)[1]
    assert extension.lower() in VIDEO_EXTENSIONS
    for stem in ("Été", "Show S01E02"):
        ffmpeg(*LAVFI, *encoding, tmp_path / (stem + extension))
        (tmp_path / f"{stem} fr.srt").write_text(SRT.format("Texte"), encoding="utf-8")
    lines = []
    runner = FFmpegRunner("ffmpeg", log=lambda text, *_: lines.append(text))
    film, = [job for job in movies.plan(folder_listings(tmp_path, (extension.lower(), ".srt"))).jobs
             if movies.belongs(job.file)]
    episode, = tvshows.plan(folder_listings(tmp_path, (extension.lower(), ".srt"))).jobs
    assert movies.execute(film, runner).ok and tvshows.execute(episode, runner).ok, "\n".join(lines)

    outputs = tmp_path / "Été" / "Été.mp4", tmp_path / "Show - S01E02.mp4"
    assert {p for p in tmp_path.rglob("*") if p.is_file()} == set(outputs)  # sources are gone
    for output in outputs:
        info = probe(output)
        assert "mp4" in info["format"]["format_name"]
        assert float(info["format"]["duration"]) == pytest.approx(4, abs=0.4)
        picture, = streams(output, "video")
        assert picture["codec_name"] == video_codec and int(picture["width"]) % 2 == 0
        sound, = streams(output, "audio")
        assert audio_codec in (None, sound["codec_name"])
        assert [s["tags"]["language"] for s in streams(output, "subtitle")] == ["fre"]
        assert cue_times(output) == ["00:00:01,000", "00:00:03,000"]
        ffmpeg("-xerror", "-i", output, "-f", "null", "-")  # decodes to the end


def test_mkv_with_cover_and_its_own_subtitles(tmp_path, video):
    (tmp_path / "own.srt").write_text(SRT.format("Own"), encoding="utf-8")
    ffmpeg("-f", "lavfi", "-i", "color=red:s=64x64", "-frames:v", "1", tmp_path / "cover.png")
    ffmpeg("-i", video, "-i", tmp_path / "own.srt", "-map", "0:v", "-map", "0:a", "-map", "1", "-c", "copy",
           "-attach", tmp_path / "cover.png", "-metadata:s:t", "mimetype=image/png", tmp_path / "Film.mkv")
    (tmp_path / "own.srt").unlink()
    (tmp_path / "Film en.srt").write_text(SRT.format("New"), encoding="utf-8")
    job, = movies.plan(folder_listings(tmp_path, (".mkv", ".srt"))).jobs
    assert movies.execute(job, FFmpegRunner("ffmpeg")).ok
    output = tmp_path / "Film" / "Film.mp4"
    assert streams(output, "video")[0]["codec_name"] == "h264"
    assert [s["tags"]["language"] for s in streams(output, "audio")] == ["eng", "fre"]
    assert [s["tags"]["language"] for s in streams(output, "subtitle")] == ["eng"]


def test_damaged_mkv_is_kept_and_not_retried(tmp_path):
    (tmp_path / "Bad.mkv").write_bytes(b"not a video")
    (tmp_path / "Bad en.srt").write_text(SRT.format("a"), encoding="utf-8")
    job, = movies.plan(folder_listings(tmp_path, (".mkv", ".srt"))).jobs
    runs = []

    class Counting(FFmpegRunner):
        def run(self, cmd):
            runs.append(cmd)
            return super().run(cmd)

    assert movies.execute(job, Counting("ffmpeg")).status == Status.FAILED
    assert len(runs) == 1
    assert (tmp_path / "Bad.mkv").exists() and (tmp_path / "Bad en.srt").exists()


def test_cancelling_a_conversion_keeps_the_source(tmp_path):
    ffmpeg("-f", "lavfi", "-i", "testsrc2=d=60:s=1280x720:r=30", "-c:v", "libvpx", "-deadline", "realtime",
           "-cpu-used", "16", "-b:v", "4M", tmp_path / "Long.webm")
    (tmp_path / "Long en.srt").write_text(SRT.format("a"), encoding="utf-8")
    before = digest(tmp_path)
    job, = movies.plan(folder_listings(tmp_path, (".webm", ".srt"))).jobs
    token, runs = CancelToken(), []

    class Cancelling(FFmpegRunner):
        def run(self, cmd):
            runs.append(cmd)
            if "libx264" in cmd:
                threading.Timer(0.6, token.cancel).start()
            return super().run(cmd)

    result = movies.execute(job, Cancelling("ffmpeg", cancel=token))
    assert "libx264" in runs[-1] and result.status == Status.CANCELLED
    assert {name: value for name, value in digest(tmp_path).items() if value != "<dir>"} == before
