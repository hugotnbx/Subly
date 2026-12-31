import os

from subly.core import movies, rename, renaming, tvshows
from subly.core.formats import VIDEO_EXTENSIONS
from subly.core.workspace import Workspace, attach_imported_srts
from tests.originals import populate


def make(*paths, extensions=(".mp4", ".srt")):
    workspace = Workspace(extensions)
    for path in paths:
        workspace.add_file(str(path))
    return workspace


def test_selection_keeps_listdir_order_and_ignores_duplicates(tmp_path):
    populate(tmp_path, ["c.mp4", "a.mp4", "b.srt", "d.txt"])
    workspace = make(tmp_path / "c.mp4", tmp_path / "a.mp4", tmp_path / "A.MP4", tmp_path / "d.txt")
    assert len(workspace) == 2
    assert workspace.listings()[0].names == [n for n in os.listdir(tmp_path) if n[0] in "ac"]


def test_remove_clear_and_vanished_files(tmp_path):
    populate(tmp_path, ["a.mp4", "b.mp4"])
    workspace = make(tmp_path / "a.mp4", tmp_path / "b.mp4")
    workspace.remove(str(tmp_path / "a.mp4"))
    assert workspace.listings()[0].names == ["b.mp4"]
    (tmp_path / "b.mp4").unlink()
    assert workspace.listings() == []
    workspace.clear()
    assert len(workspace) == 0 and workspace.folders == []


def test_folder_is_not_recursive(tmp_path):
    populate(tmp_path, ["a.mp4"])
    populate(tmp_path / "sub", ["b.mp4"])
    workspace = make()
    assert workspace.add_folder(str(tmp_path)) == 1


def test_imported_movie_subtitles_follow_the_same_naming_rule(tmp_path):
    populate(tmp_path / "films", ["Heat.mp4"])
    populate(tmp_path / "downloads", ["Heat en.srt", "Heat french.srt"])
    workspace = make(tmp_path / "films/Heat.mp4", tmp_path / "downloads/Heat en.srt",
                     tmp_path / "downloads/Heat french.srt")
    listings, _ = attach_imported_srts(workspace.listings())
    plan = movies.plan(listings)
    assert plan.jobs[0].srt_en == str(tmp_path / "downloads" / "Heat en.srt")
    assert plan.jobs[0].srt_fr is None
    assert [os.path.basename(item.path) for item in plan.ignored] == ["Heat french.srt"]


def test_imported_subtitles_are_not_guessed_between_two_shows(tmp_path):
    populate(tmp_path / "A", ["A S01E01.mp4"])
    populate(tmp_path / "B", ["B S01E01.mp4"])
    populate(tmp_path / "dl", ["x S01E01 en.srt"])
    workspace = make(tmp_path / "A/A S01E01.mp4", tmp_path / "B/B S01E01.mp4",
                     tmp_path / "dl/x S01E01 en.srt")
    listings, ignored = attach_imported_srts(workspace.listings())
    assert tvshows.plan(listings).jobs == []
    assert "several folders" in ignored[0].reason


def test_every_listed_file_is_either_planned_or_explained(tmp_path):
    names = ["S S01E01.mp4", "S S01E01 en.srt", "S S01E01 eng.srt", "S S01E01.srt", "S S01E02.mp4",
             "S S01E09 fr.srt", "x.srt", "y.mp4", "Z S01E03.MP4", "Z S01E03 EN.SRT", "S S01E04.mkv"]
    populate(tmp_path, names)
    workspace = Workspace((".mp4", ".mkv", ".srt"))
    workspace.add_folder(str(tmp_path))
    listings = workspace.listings()

    tv = tvshows.plan(listings)
    seen = {os.path.basename(item.path) for item in tv.ignored}
    for job in tv.jobs:
        seen |= {job.file} | {os.path.basename(p) for p in (job.srt_en, job.srt_fr) if p}
    assert seen == set(names)

    renames = rename.plan(listings, "S")
    assert {job.file for job in renames.jobs} | {
        os.path.basename(item.path) for item in renames.ignored} == set(names)


def test_every_movie_file_is_either_planned_or_explained(tmp_path):
    names = ["A.mp4", "A en.srt", "A.srt", "B.MKV", "B fr.srt", "C.avi", "D.mov", "D.mp4", "D en.srt"]
    populate(tmp_path, names)
    workspace = Workspace((*VIDEO_EXTENSIONS, ".srt"), movies.belongs)
    workspace.add_folder(str(tmp_path))
    film = movies.plan(workspace.listings())
    assert [job.file for job in film.jobs] == ["A.mp4", "B.MKV", "D.mp4"]
    assert all(job.output_name.endswith(".mp4") for job in film.jobs)
    seen = {os.path.basename(item.path) for item in film.ignored}
    for job in film.jobs:
        seen |= {job.file} | {os.path.basename(p) for p in (job.srt_en, job.srt_fr) if p}
    assert seen == set(names)


def test_pages_only_take_their_own_kind_of_file(tmp_path):
    films = ["Film.mp4", "Film en.srt", "Show 1x01.mkv", "Class of 09.avi"]
    episodes = ["S.S01E01.mkv", "s s1 e2 fr.srt", "S01E03.webm"]
    populate(tmp_path, films + episodes + ["poster.jpg", "notes S01E01.txt"])
    for belongs, expected in ((movies.belongs, films), (tvshows.belongs, episodes)):
        workspace = Workspace((*VIDEO_EXTENSIONS, ".srt"), belongs)
        workspace.add_folder(str(tmp_path))
        for name in films + episodes:
            workspace.add_file(str(tmp_path / name))
        assert set(workspace.listings()[0].names) == set(expected)


def test_rename_conflicts_see_files_outside_the_selection(tmp_path):
    populate(tmp_path, ["S 1x01.mkv", "S - S01E01.mp4"])
    workspace = make(tmp_path / "S 1x01.mkv", extensions=(".mp4", ".mkv", ".srt"))
    job, = rename.plan(workspace.listings(), "S").jobs
    assert job.conflict
    result = renaming.execute(job)
    assert not result.ok and (tmp_path / "S 1x01.mkv").exists()


def test_series_name_validation():
    assert renaming.name_problem("Mr. Robot (2015)") == ""
    assert ":" in renaming.name_problem("Star Trek: Picard")
