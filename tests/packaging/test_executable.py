"""Starts the built Subly.exe like a user would. Skipped until it is built."""
import ctypes
import os
import subprocess
import time
from ctypes import wintypes
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
EXE = ROOT / "dist" / "Subly" / "Subly.exe"
WM_CLOSE = 0x0010

pytestmark = pytest.mark.skipif(not EXE.exists(), reason="run tools/build.py first")
user32 = ctypes.WinDLL("user32")


def window_of(pid):
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def visit(handle, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(wintypes.HWND(handle), ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(wintypes.HWND(handle)):
            title = ctypes.create_unicode_buffer(100)
            user32.GetWindowTextW(wintypes.HWND(handle), title, 100)
            if title.value == "Subly":
                found.append(handle)
        return True

    user32.EnumWindows(visit, 0)
    return found[0] if found else None


def wait(condition, timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if value := condition():
            return value
        time.sleep(0.1)
    raise AssertionError("timed out")


def drive(process, *command):
    """Run drive.ps1 and return the lines it prints, or ``None`` if it failed."""
    done = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
         Path(__file__).with_name("drive.ps1"), str(process.pid), *map(str, command)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    return done.stdout.splitlines() if done.returncode == 0 else None


def shows(process, text):
    wait(lambda: any(text in name for name in drive(process, "names") or []))


def act(process, *command):
    """Retries, because a page, a popup or a dialog may still be opening."""
    wait(lambda: drive(process, *command) is not None)


@pytest.fixture
def subly(tmp_path):
    """The application on a PC without Python and without FFmpeg."""
    environment = {name: value for name, value in os.environ.items()
                   if not name.startswith(("PYTHON", "VIRTUAL_ENV", "QT_", "QML_", "QSG_"))}
    environment |= {"SUBLY_DATA_DIR": str(tmp_path / "données"),
                    "PATH": os.path.join(os.environ["SystemRoot"], "System32"),
                    "QML_DISABLE_DISK_CACHE": "1", "QSG_RHI_DISABLE_DISK_CACHE": "1"}
    process = subprocess.Popen([EXE], cwd=tmp_path, env=environment)
    process.environment = environment
    try:
        yield process
    finally:
        if process.poll() is None:
            process.kill()


def test_adds_subtitles_to_a_movie_from_start_to_finish(subly, tmp_path):
    video = tmp_path / "Mes films" / "L'été (2020).avi"
    video.parent.mkdir()
    ffmpeg = EXE.parent / "ffmpeg" / "bin" / "ffmpeg.exe"
    subprocess.run(
        [ffmpeg, "-v", "error", "-f", "lavfi", "-i", "testsrc=d=4:s=160x90:r=10", "-f", "lavfi", "-i",
         "sine=d=4", "-c:v", "mpeg4", "-c:a", "libmp3lame", video], check=True, stdin=subprocess.DEVNULL)
    video.with_name("L'été (2020) fr.srt").write_text(
        "1\n00:00:01,000 --> 00:00:02,000\nBonjour é\n", encoding="utf-8")

    handle = wait(lambda: window_of(subly.pid))
    assert user32.IsZoomed(wintypes.HWND(handle)), "the window must start maximized"
    shows(subly, "FFmpeg ready")
    second = subprocess.run([EXE], cwd=tmp_path, env=subly.environment, timeout=30)
    assert second.returncode == 0, "a second launch must hand over to the first window"
    assert subly.poll() is None

    act(subly, "click", "Movies subtitles")
    act(subly, "click", "Add movies")
    act(subly, "pick", video)
    shows(subly, "1 movie ready")
    act(subly, "click-last", "Add subtitles")  # the main button, below the one that adds SRT files
    shows(subly, "Add subtitles to 1 movie?")
    act(subly, "click-last", "Add subtitles")
    shows(subly, "1 of 1 completed")
    result = video.parent / "L'été (2020)" / "L'été (2020).mp4"
    assert [path for path in video.parent.rglob("*") if path.is_file()] == [result]

    user32.PostMessageW(wintypes.HWND(handle), WM_CLOSE, 0, 0)
    assert subly.wait(15) == 0
    assert [path.name for path in (tmp_path / "données").iterdir()] == ["settings.json"]


def test_icon_and_version_are_embedded():
    import pefile
    from subly import __version__

    pe = pefile.PE(str(EXE))
    kinds = {entry.id for entry in pe.DIRECTORY_ENTRY_RESOURCE.entries}
    assert pefile.RESOURCE_TYPE["RT_GROUP_ICON"] in kinds
    values = pe.FileInfo[0][0].StringTable[0].entries
    assert values[b"ProductName"] == b"Subly" and values[b"FileVersion"] == __version__.encode()
    # The icon data in the executable is the provided file.
    ico = (ROOT / "assets" / "Subly_icon.ico").read_bytes()
    size, offset = (int.from_bytes(ico[14 + s:18 + s], "little") for s in (0, 4))
    assert ico[offset:offset + size] in EXE.read_bytes()
