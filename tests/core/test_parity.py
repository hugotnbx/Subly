"""Same folder in, same commands and same files out as the original scripts."""
import hashlib
import random
from pathlib import Path

import pytest

from subly.core import language, movies, rename, renaming, sync, tvshows
from tests.core.helpers import FakeRunner, folder_listings, relative
from tests.originals import (
    SCRIPTS, FakeFFmpeg, load, populate, run_mux_script, run_sync_script, snapshot,
)

SHA256 = {
    "add_subtitles_movies.py": "b30521ae0120136151120686c704f52ef0f621ddb23c39473f8aebf0b7d5150a",
    "add_subtitles_tvshows.py": "c21ace4d68a9a477b24f994093afdd542108f8619339da738b52e54fd6ed24c0",
    "fix_subtitles_time.py": "f4b9a7f0270edb213a534aac7237e9881a79e4cbf8fba0c08e05fb7cb7a541f0",
    "rename_episodes.py": "970342f94549d9505b263fbddb63458fde6db167d33d6ed52f17591d66d965f3",
}
SEEDS = range(150)


@pytest.mark.parametrize("name", SHA256)
def test_reference_scripts_are_untouched(name):
    assert hashlib.sha256((SCRIPTS / name).read_bytes()).hexdigest() == SHA256[name]


# --- random but reproducible names -----------------------------------------

EPISODES = ["S01E01", "s1e1", "S1 E1", "S01E02", "1x01", "1X02", "S2  E10", "S001E003", "E05", ""]
LANGS = ["en", "fr", "EN", "Fre", "eng", "French", "english", "_en", "fr.en", "(1)", "", "es"]
TITLES = ["Show", "The English", "Café Zoé", "It's 100% & co", "A - B", "x.y_", "Show 1080x720", ""]
SEPARATORS = [" ", ".", " - ", "_", "-"]


def random_names(rng, extensions):
    titles = rng.sample(TITLES, 2)
    names = {}
    for _ in range(rng.randint(2, 11)):
        sep = rng.choice(SEPARATORS)
        parts = [rng.choice(titles), rng.choice(EPISODES)]
        extension = rng.choice(extensions)
        if extension == ".srt" or rng.random() < 0.15:
            parts.append(rng.choice(LANGS))
        name = sep.join(part for part in parts if part).strip() or "file"
        names.setdefault((name + extension).lower(), name + extension)
    return list(names.values())


def twin_folders(tmp_path, names):
    populate(tmp_path / "original", names)
    populate(tmp_path / "subly", names)
    return tmp_path / "original", tmp_path / "subly"


@pytest.mark.parametrize("text", [
    "Show S1E1 fr", "Show S1 E1 en", "Show 1x01 FRENCH", "Show.s02e10.eng", "Show_en", "Show fr en",
    "Show 1080x720 S03E04", "Show 1920X1080", "no episode", "friend enough", "The English S01E01 fr",
    "S01E01", "Show S0001E0012", "Show S1-E1", "Show S1.E1", "Frère S1E2 fre", "a1x2S3E4",
])
def test_detection_functions(text):
    original_tv, original_rename = load("add_subtitles_tvshows"), load("rename_episodes")
    for name in (text, text + ".srt", text + ".mp4"):
        assert language.detect_language(name) == original_tv.detect_language(name)
        assert language.detect_language(name) == original_rename.detect_language(name)
        assert tvshows.extract_episode_id(name) == original_tv.extract_episode_id(name)
        assert tvshows.normalize_name(name) == original_tv.normalize_name(name)
        assert rename.extract_info(name) == original_rename.extract_info(name)


# --- movies ------------------------------------------------------------------

MOVIE_FILES = [
    "Alien (1979).mp4", "Alien (1979) en.srt", "Alien (1979) fr.srt",
    "Amélie & Co [1080p].mp4", "Amélie & Co [1080p] fr.srt",
    "Heat.mp4", "Heat EN.srt",
    "No subs.mp4", "orphan.srt", "Wrong_en.srt", "notes.txt",
]


@pytest.mark.parametrize("failing", ["", "Heat", "Amélie"])
def test_movies(tmp_path, failing):
    original, ours = twin_folders(tmp_path, MOVIE_FILES)
    fail = (lambda cmd: failing in Path(cmd[3]).name) if failing else (lambda cmd: False)
    fake_a, fake_b = FakeFFmpeg(fail), FakeFFmpeg(fail)

    run_mux_script("add_subtitles_movies", original, fake_a)
    results = [movies.execute(job, FakeRunner(fake_b))
               for job in movies.plan(folder_listings(ours)).jobs]

    assert len(fake_a.commands) == 3
    assert relative(fake_a.commands, original) == relative(fake_b.commands, ours)
    assert snapshot(original) == snapshot(ours)
    assert sum(not result.ok for result in results) == bool(failing)


@pytest.mark.parametrize("seed", range(40))
def test_movies_random(tmp_path, seed):
    rng = random.Random(seed)
    names = {}
    for title in rng.sample(TITLES[:-1], 4):
        for suffix in (".mp4", " en.srt", " fr.srt", " EN.srt", "_en.srt", " en.mp4", " en en.srt"):
            if rng.random() < 0.5:
                names.setdefault((title + suffix).lower(), title + suffix)
    original, ours = twin_folders(tmp_path, names.values())
    fake_a, fake_b = FakeFFmpeg(), FakeFFmpeg()
    run_mux_script("add_subtitles_movies", original, fake_a)
    for job in movies.plan(folder_listings(ours)).jobs:
        movies.execute(job, FakeRunner(fake_b))
    assert relative(fake_a.commands, original) == relative(fake_b.commands, ours)
    assert snapshot(original) == snapshot(ours)


# --- TV shows ----------------------------------------------------------------

def run_both_tv(tmp_path, names, fail=lambda cmd: False):
    original, ours = twin_folders(tmp_path, names)
    fake_a, fake_b = FakeFFmpeg(fail), FakeFFmpeg(fail)
    crashed = False
    try:
        run_mux_script("add_subtitles_tvshows", original, fake_a)
    except FileExistsError:
        crashed = True
    results = [tvshows.execute(job, FakeRunner(fake_b))
               for job in tvshows.plan(folder_listings(ours)).jobs]
    return original, ours, fake_a, fake_b, crashed, results


@pytest.mark.parametrize("failing", ["", "S01E02"])
def test_tvshows(tmp_path, failing):
    names = [
        "Show.S01E01.1080p.mp4", "show s1e1 english.srt", "Show S01E01 fr.srt",
        "Show s1 e2.mp4", "Show.S01E02.eng.srt", "Show - S01E03.mp4", "Show S01E03 fre.srt",
        "Show S01E04.mp4", "Show S01E05 en.srt", "Show 1x06.mp4", "Show S01E06 en.srt",
        "S01E07.mp4", "S01E07 en.srt", "Show S01E08.mp4", "Show S01E08_en.srt",
    ]
    fail = (lambda cmd: failing in Path(cmd[-1]).name) if failing else (lambda cmd: False)
    original, ours, fake_a, fake_b, crashed, results = run_both_tv(tmp_path, names, fail)
    assert not crashed
    assert len(fake_a.commands) == 4
    assert relative(fake_a.commands, original) == relative(fake_b.commands, ours)
    assert snapshot(original) == snapshot(ours)
    assert sum(not result.ok for result in results) == bool(failing)


@pytest.mark.parametrize("seed", SEEDS)
def test_tvshows_random(tmp_path, seed):
    names = random_names(random.Random(seed), [".mp4", ".srt", ".srt"])
    original, ours, fake_a, fake_b, crashed, results = run_both_tv(tmp_path, names)
    if crashed:
        # The script deletes the episode, then crashes on a name already taken.
        # Subly reports it and keeps the source; nothing may be lost.
        assert any("already exists" in result.message for result in results)
        assert sum(name.endswith(".mp4") for name in snapshot(ours)) == sum(
            name.endswith(".mp4") for name in names)
        return
    assert snapshot(original) == snapshot(ours)
    # Subly may skip a run that cannot succeed, never add or alter one.
    ran = relative(fake_b.commands, ours)
    assert ran == [cmd for cmd in relative(fake_a.commands, original) if cmd in ran]


# --- fix subtitles time --------------------------------------------------------

@pytest.mark.parametrize("offset", ["-1.5", "1.5", " 2 ", "0", "+3", "1e1"])
@pytest.mark.parametrize("name", ["Film.mp4", "Été à Paris (2020).MP4"])
def test_sync(tmp_path, monkeypatch, offset, name):
    original, ours = twin_folders(tmp_path, [name, "other.srt"])
    fake_a, fake_b = FakeFFmpeg(), FakeFFmpeg()
    assert run_sync_script(original, offset, fake_a, monkeypatch) == 0
    job = sync.SyncJob(sync.find_mp4(ours), sync.parse_offset(offset))
    assert sync.execute(job, FakeRunner(fake_b)).ok

    ran = [arg.replace("<root>\\", "") for arg in relative(fake_b.commands, ours)[0]]
    assert ran == fake_a.commands[0]
    assert snapshot(original) == snapshot(ours)


@pytest.mark.parametrize("names, offset", [
    ([], "1"), (["a.mp4", "b.mp4"], "1"), (["a.mp4"], "abc"), (["a.mp4"], ""), (["a.mp4"], "1,5"),
])
def test_sync_rejects_what_the_script_rejects(tmp_path, monkeypatch, names, offset):
    original, ours = twin_folders(tmp_path, names)
    fake = FakeFFmpeg()
    assert run_sync_script(original, offset, fake, monkeypatch) == 1
    with pytest.raises(sync.SyncError):
        sync.SyncJob(sync.find_mp4(ours), sync.parse_offset(offset))
    assert not fake.commands


def test_sync_failure_keeps_original(tmp_path, monkeypatch):
    original, ours = twin_folders(tmp_path, ["a.mp4"])
    fail = lambda cmd: True
    assert run_sync_script(original, "1", FakeFFmpeg(fail), monkeypatch) == 1
    result = sync.execute(sync.SyncJob(ours / "a.mp4", "1"), FakeRunner(FakeFFmpeg(fail)))
    assert not result.ok
    assert snapshot(original) == snapshot(ours) == {"a.mp4": "content of a.mp4"}


# --- rename ----------------------------------------------------------------------

EXTENSIONS = (".mp4", ".mkv", ".srt")


def run_both_rename(tmp_path, names, series):
    original, ours = twin_folders(tmp_path, names)
    script = load("rename_episodes")
    crashed = False
    try:
        script.rename_files(str(original), series)
    except FileExistsError:
        crashed = True
    plan = rename.plan(folder_listings(ours, EXTENSIONS), series)
    results = [renaming.execute(job) for job in plan.jobs]
    return original, ours, crashed, plan, results


def test_rename(tmp_path):
    names = [
        "show.S1E1.mkv", "show.S1E1.en.srt", "show.S1E1.FR.srt", "show S1 E2.mp4",
        "show S1 E2.srt", "show S1 E2 (1).srt", "show 1x03.mkv", "show 1x03 french.srt",
        "show 1x03 unknown.srt", "extras.mp4", "random.srt", "Upper S01E04.MKV", "poster.jpg",
    ]
    original, ours, crashed, plan, results = run_both_rename(tmp_path, names, "Mon Été (2024)")
    assert not crashed and all(result.ok for result in results)
    assert snapshot(original) == snapshot(ours)
    after = snapshot(ours)
    assert after["Mon Été (2024) - S01E01.mp4"] == "content of show.S1E1.mkv"  # no conversion
    assert after["Mon Été (2024) - S01E02 en.srt"] == "content of show S1 E2.srt"
    assert after["Mon Été (2024) - S01E02 fr.srt"] == "content of show S1 E2 (1).srt"
    assert after["Mon Été (2024) - S01E03 fr.srt"] == "content of show 1x03 french.srt"
    assert "show 1x03 unknown.srt" in after


@pytest.mark.parametrize("seed", SEEDS)
def test_rename_random(tmp_path, seed):
    names = random_names(random.Random(1000 + seed), [".mp4", ".mkv", ".srt", ".srt"])
    original, ours, crashed, plan, results = run_both_rename(tmp_path, names, "Series 2020")
    # The preview must announce exactly what happens.
    assert [job.conflict for job in plan.jobs] == [not result.ok for result in results]
    assert crashed == any(job.conflict for job in plan.jobs)
    assert len(snapshot(ours)) == len(names)  # nothing is ever overwritten
    if not crashed:
        assert snapshot(original) == snapshot(ours)
