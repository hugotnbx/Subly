import pytest
from PySide6.QtCore import QObject, Qt, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest

from subly import paths
from tests.originals import populate

CATEGORIES = [
    ("Movies subtitles", "Import Movies and add their matching English or French SRT files."),
    ("TV Show subtitles", "Import TV Show episodes and add their matching English or French SRT files."),
    ("Fix subtitles time", "Advance or delay embedded subtitles."),
    ("Rename episodes", "Preview and apply consistent episode file names."),
    ("Clean file names", "Guess clean names for movies, episodes, audio and SRT files."),
]


def test_categories_have_the_exact_names_descriptions_and_order(driver):
    cards = [driver.item(f"card{i}") for i in range(1, 6)]
    assert [(c.property("title"), c.property("description")) for c in cards] == CATEGORIES
    rows = [(round(c.y()), round(c.x())) for c in cards]
    assert rows == sorted(rows)
    entries = [driver.item(f"nav{i}") for i in range(1, 6)]
    assert [e.property("text") for e in entries] == [name for name, _ in CATEGORIES]
    assert [e.y() for e in entries] == sorted(e.y() for e in entries)
    assert driver.window.title() == "Subly"
    assert paths.LOGO.is_file() and paths.ICON.is_file()


def test_every_page_opens_from_the_sidebar_and_from_the_dashboard(driver):
    for page in (1, 2, 3, 4, 5, 6, 7, 0):
        driver.open(page)
        assert driver.item(f"page{page}")
    for page in (1, 2, 3, 4, 5):
        driver.open(0)
        driver.click(f"card{page}")
        driver.wait(lambda p=page: driver.window.property("page") == p, 2000)


@pytest.mark.parametrize("page, controller, buttons", [
    (1, "movies", ["chooseFolder", "addVideos", "addSubtitles"]),
    (2, "tvshows", ["chooseFolder", "addVideos", "addSubtitles"]),
    (4, "rename", ["chooseFolder", "addVideos", "addSubtitles"]),
    (5, "clean", ["chooseFolder", "addVideos", "addSubtitles"]),
])
def test_pickers(driver, tmp_path, page, controller, buttons):
    folder = tmp_path / "été 100% & co"
    names = ["Show S01E01.mkv", "Show S01E01 en.srt", "Show S01E02.mp4", "Show S01E02 fr.srt"]
    if page == 1:
        names = [name.replace(" S01E0", " ") for name in names]
    populate(folder, names)
    target = getattr(driver, controller)
    driver.open(page)
    driver.pick(buttons[0], "folderDialog", folder)
    assert target.hasFiles and target.jobCount == (4 if page >= 4 else 2)
    assert target.location == str(folder)
    driver.click("clearButton")
    driver.wait(lambda: not target.hasFiles, 2000)

    driver.pick(buttons[1], "fileDialog", folder / names[0])
    driver.pick(buttons[2], "fileDialog", folder / names[3])
    assert target.jobCount == (2 if page >= 4 else 1)
    if page < 4:  # the matching SRT comes with its video
        assert target.rows.rows()[0]["english"] == names[1]


def test_drop_files_folder_and_unsupported(driver, tmp_path):
    populate(tmp_path / "in", ["Film.mp4", "Film fr.srt", "poster.jpg", "Autre.mp4"])
    driver.open(1)
    assert driver.drop(tmp_path / "in" / "poster.jpg")
    assert driver.toasts() == ["1 file(s) not added"]
    assert not driver.movies.hasFiles
    driver.drop(tmp_path / "in")
    assert driver.movies.jobCount == 1
    assert driver.movies.ignored.count == 1
    driver.drop(tmp_path / "in")
    assert "Nothing new to add" in driver.toasts()


def test_drop_goes_to_the_open_page_only(driver, tmp_path):
    populate(tmp_path / "in", ["S S01E01.mp4", "S S01E01 en.srt"])
    driver.open(2)
    driver.drop(tmp_path / "in")
    assert driver.tvshows.jobCount == 1
    assert not driver.movies.hasFiles and not driver.rename.hasFiles


def test_remove_one_row(driver, tmp_path):
    populate(tmp_path / "in", ["A.mp4", "A en.srt", "B.mp4", "B en.srt"])
    driver.open(1)
    driver.drop(tmp_path / "in")
    driver.click("removeRow", 0)
    driver.wait(lambda: driver.movies.jobCount == 1, 2000)
    assert driver.movies.rows.rows()[0]["name"] == "B.mp4"
    assert (tmp_path / "in" / "A.mp4").exists()


def test_theme_is_applied_and_remembered(driver, tmp_path):
    driver.open(7)
    driver.click("lightTheme")
    QTest.qWait(200)
    assert driver.window.color().lightness() > 200
    assert '"theme": "light"' in (tmp_path / "data" / "settings.json").read_text()
    driver.click("darkTheme")
    QTest.qWait(200)
    assert driver.window.color().lightness() < 60


def test_ffmpeg_setup(driver, tmp_path, monkeypatch):
    """Without FFmpeg the user is told, and can point to it in Settings."""
    from subly.services import tools
    found = {name: driver.app.tool_path(name) for name in ("ffmpeg", "ffprobe")}
    if not all(found.values()):
        pytest.skip("FFmpeg and FFprobe are required")
    monkeypatch.setattr(tools.shutil, "which", lambda name: None)
    populate(tmp_path / "in", ["A.mp4", "A en.srt"])

    driver.open(7)
    driver.click("detectTools")
    driver.wait(lambda: not driver.app.checkingTools and not driver.app.ffmpeg["available"])
    driver.open(0)
    assert driver.item("ffmpegMissing")
    driver.open(1)
    driver.drop(tmp_path / "in")
    driver.click("startButton")
    driver.confirm()
    driver.wait(lambda: driver.toasts() == ["FFmpeg is required"], 3000)
    assert (tmp_path / "in" / "A.mp4").exists() and not driver.movies.running

    (tmp_path / "fake.exe").write_text("not a program")
    driver.app.chooseTool("ffmpeg", QUrl.fromLocalFile(str(tmp_path / "fake.exe")))
    driver.wait(lambda: not driver.app.checkingTools)
    assert driver.app.ffmpeg["ignoredPath"].endswith("fake.exe")

    driver.open(7)
    dialog = driver.window.findChild(QObject, "toolDialog")
    driver.click("browse-ffmpeg")
    driver.wait(lambda: dialog.property("visible"), 3000)
    dialog.close()
    driver.app.chooseTool("ffmpeg", QUrl.fromLocalFile(found["ffmpeg"]))
    driver.wait(lambda: not driver.app.checkingTools and driver.app.ffmpeg["available"])
    assert driver.app.ffmpeg["source"] == "Chosen in settings"
    assert driver.app.ffprobe["available"]  # found next to FFmpeg


def test_movies_and_episodes_never_mix(driver, tmp_path):
    populate(tmp_path / "in", ["Film.mkv", "Film en.srt", "S.S01E01.avi", "S.S01E01.en.srt",
                               "S s1e2.mp4", "Autre.webm"])
    seen = {}
    for page, controller in ((1, driver.movies), (2, driver.tvshows)):
        driver.open(page)
        driver.drop(tmp_path / "in")
        rows = controller.rows.rows() + controller.ignored.rows()
        seen[page] = {row["name"] for row in rows}
        seen[page] |= {row.get("english") for row in rows} - {None, ""}
    assert seen == {1: {"Film.mkv", "Film en.srt", "Autre.webm"},
                    2: {"S.S01E01.avi", "S.S01E01.en.srt", "S s1e2.mp4"}}
    assert [driver.movies.rows.rows()[0]["target"], driver.tvshows.rows.rows()[0]["target"]] == [
        "Film\\Film.mp4", "S - S01E01.mp4"]

    # Picking the wrong kind of file says where it goes.
    driver.drop(tmp_path / "in" / "Film.mkv")
    assert driver.toasts() == ["1 file(s) not added"]
    assert driver.items("toast")[0].property("body") == driver.tvshows.not_here


def test_starts_maximized_and_f11_toggles_full_screen(driver):
    window = driver.window
    assert window.visibility() == window.Visibility.Maximized
    QTest.keyClick(window, Qt.Key.Key_F11)
    assert window.visibility() == window.Visibility.FullScreen
    QTest.keyClick(window, Qt.Key.Key_F11)
    assert window.visibility() == window.Visibility.Maximized


def test_activity_has_its_own_page_and_is_never_saved(driver, tmp_path):
    driver.app.record("a line")
    driver.open(6)
    assert driver.item("activityList").property("count") == driver.app.activity.rowCount() > 0
    driver.click("copyActivity")
    assert "a line" in QGuiApplication.clipboard().text()
    driver.click("clearActivity")
    driver.wait(lambda: driver.app.activity.rowCount() == 0, 2000)
    driver.open(7)
    driver.click("lightTheme")
    assert [path.name for path in (tmp_path / "data").iterdir()] == ["settings.json"]
