import pytest

from subly.core import clean, movies, renaming, tvshows
from subly.core.workspace import Workspace
from tests.originals import populate, snapshot

CASES = {
    # the user's example, then the same episode in other shapes
    "Adults.2025.S01E01.1080p.WEB.h264-GRACE-en.srt": "Adults (2025) - S01E01 en.srt",
    "Adults.2025.S01E01.1080p.WEB.h264-GRACE.mkv": "Adults (2025) - S01E01.mkv",
    "Adults.2025.S01E01.1080p.WEB.h264-GRACE.fr.forced.srt": "Adults (2025) - S01E01 fr forced.srt",
    "Adults (2025) - S01E01 en.srt": "Adults (2025) - S01E01 en.srt",
    "The.Bear.S02E03.720p.HDTV.x264-GRP.eng.srt": "The Bear - S02E03 en.srt",
    "The.Bear.S02E03.FRENCH.1080p.WEB-DL.srt": "The Bear - S02E03 fr.srt",
    "the.office.us.s03e07.dvdrip.avi": "The Office Us - S03E07.avi",
    "Show Name 1x05 HDTV.mp4": "Show Name - S01E05.mp4",
    "Show.S01E01E02.1080p.mkv": "Show - S01E01-E02.mkv",
    "[ www.site.com ] - Show.S01E02.mkv": "Show - S01E02.mkv",
    "www.site.org - Show.S01E02.mkv": "Show - S01E02.mkv",
    "Marvels.Agents.of.S.H.I.E.L.D.S01E02.1080p.mkv": "Marvels Agents of S.H.I.E.L.D. - S01E02.mkv",
    "S.W.A.T.2017.S01E02.720p.mkv": "S.W.A.T. (2017) - S01E02.mkv",
    "Mr. Robot S01E01 1080p.mkv": "Mr. Robot - S01E01.mkv",
    "1923.S01E01.1080p.mkv": "1923 - S01E01.mkv",
    "Spider-Man.S01E01.mkv": "Spider-Man - S01E01.mkv",
    # movies
    "Heat.1995.REMASTERED.1080p.BluRay.x264-GRP.mkv": "Heat (1995).mkv",
    "Heat.1995.1080p.BluRay.x264-GRP.en.srt": "Heat (1995) en.srt",
    "Heat.1995.1080p.BluRay.x264-GRP.eng.sdh.srt": "Heat (1995) en.srt",
    "Heat (1995) fr.srt": "Heat (1995) fr.srt",
    "Max.mkv": "Max.mkv",
    "Cam (2018).mkv": "Cam (2018).mkv",
    "Heat.1995.en-US.srt": "Heat (1995) en.srt",
    "The.Bear.S03E01.pt-BR.srt": "The Bear - S03E01 pt.srt",
    "The.Bear.S03E01.en.hi.srt": "The Bear - S03E01 en.srt",
    "Heat.srt": "Heat.srt",
    "Blade.Runner.2049.2017.2160p.UHD.mkv": "Blade Runner 2049 (2017).mkv",
    "Blade Runner 2049 1080p.mkv": "Blade Runner 2049.mkv",
    "1917.2019.1080p.mkv": "1917 (2019).mkv",
    "2001.A.Space.Odyssey.1968.mkv": "2001 A Space Odyssey (1968).mkv",
    "The.French.Dispatch.2021.1080p.mkv": "The French Dispatch (2021).mkv",
    "The.French.Connection.1080p.BluRay.mkv": "The French Connection.mkv",
    "Amélie.FRENCH.1080p.BluRay.mkv": "Amélie.mkv",
    "Dune.Part.Two.2024.MULTi.VFF.2160p.WEB-DL.DDP5.1.Atmos.H.265-GRP.mkv": "Dune Part Two (2024).mkv",
    "le_fabuleux_destin_d'amélie_poulain_2001_dvdrip.avi": "Le Fabuleux Destin D'amélie Poulain (2001).avi",
    "E.T.1982.1080p.mkv": "E.T. (1982).mkv",
    "WALL-E.2008.720p.mkv": "WALL-E (2008).mkv",
    "Movie [1080p] [BluRay].mp4": "Movie.mp4",
    "Movie.2020.1080p(1).srt": "Movie (2020).srt",
    "Learn.English.2020.srt": "Learn English (2020).srt",
    "English.srt": "English.srt",
    # audio tracks
    "Heat.1995.1080p.BluRay.DTS-GRP.fr.ac3": "Heat (1995) fr.ac3",
    "Adults.2025.S01E01.1080p.WEB.h264-GRACE.eng.M4A": "Adults (2025) - S01E01 en.m4a",
}


@pytest.mark.parametrize("name", CASES)
def test_guess(name):
    assert clean.guess_name(name) == CASES[name]


@pytest.mark.parametrize("name", CASES)
def test_a_clean_name_stays_as_it_is(name):
    assert clean.guess_name(CASES[name]) == CASES[name]


def test_result_is_understood_by_the_subtitle_pages():
    """The point of cleaning: files then match each other."""
    video = clean.guess_name("Heat.1995.1080p.BluRay.x264-AAA.mkv")
    subtitle = clean.guess_name("Heat.1995.720p.WEB.h264-BBB-en.srt")
    assert subtitle in movies.expected_srt_names(video)
    episode = clean.guess_name("Adults.2025.S01E01.1080p.WEB.h264-GRACE.mkv")
    assert tvshows.normalize_name(episode[:-4]) == episode[:-4]


def listings(folder):
    workspace = Workspace((".mkv", ".srt", ".mp3"))
    workspace.add_folder(str(folder))
    return workspace.listings()


def test_two_files_with_the_same_guess_never_overwrite_each_other(tmp_path):
    populate(tmp_path, ["Heat.1995.1080p-A.mkv", "Heat.1995.720p-B.mkv"])
    jobs = clean.plan(listings(tmp_path)).jobs
    assert [job.conflict for job in jobs] == [False, True]
    assert [renaming.execute(job).ok for job in jobs] == [True, False]
    assert set(snapshot(tmp_path)) == {"Heat (1995).mkv", "Heat.1995.720p-B.mkv"}


def test_a_correction_replaces_the_guess(tmp_path):
    populate(tmp_path, ["hte.xx.S01E01.mkv"])
    path = str(tmp_path / "hte.xx.S01E01.mkv")
    job, = clean.plan(listings(tmp_path), {path: "The XX - S01E01"}).jobs
    assert renaming.execute(job).ok
    assert set(snapshot(tmp_path)) == {"The XX - S01E01.mkv"}


@pytest.mark.parametrize("name", [".srt.srt", "S01E01.mkv", "1080p.mkv", "()", "-.mkv", "[x].mkv", "www.a.com.mkv"])
def test_odd_names_do_not_crash(name):
    guess = clean.guess_name(name)
    assert guess is None or guess.strip()


@pytest.mark.parametrize("name", ["S01E01.srt", "1080p.WEB.mkv", "2160p.mkv"])
def test_a_name_without_title_is_left_alone(name):
    assert clean.guess_name(name) is None
