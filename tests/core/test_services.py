import json
import subprocess

from subly.core.ffmpeg import CancelToken, PartialOutput, RunOutcome, _iter_lines, explain_failure
from subly.services import tools
from subly.services.settings import Settings


class Chunks:
    def __init__(self, *chunks):
        self.chunks = list(chunks)

    def read1(self, _size):
        return self.chunks.pop(0) if self.chunks else b""


def test_lines_split_on_carriage_returns_and_across_chunks():
    data = "Durée: é\r\nframe=1 time".encode()
    assert list(_iter_lines(Chunks(data[:5], data[5:], b"=2\rend"))) == [
        "Durée: é", "frame=1 time=2", "end"]


def test_partial_output_only_removes_what_changed(tmp_path):
    kept, created = tmp_path / "kept.mp4", tmp_path / "new.mp4"
    kept.write_text("earlier result")
    partial_kept, partial_new = PartialOutput(str(kept)), PartialOutput(str(created))
    created.write_text("half")
    partial_kept.discard()
    partial_new.discard()
    assert kept.exists() and not created.exists()


def test_cancelling_before_start_kills_the_process_as_soon_as_it_is_attached():
    class Process:
        killed = False

        def kill(self):
            self.killed = True

    token, process = CancelToken(), Process()
    token.cancel()
    token.attach(process)
    assert process.killed


def test_unknown_failure_still_has_a_message():
    assert "code 42" in explain_failure(RunOutcome(42, "???"))


def test_settings_roundtrip_and_old_format(tmp_path):
    path = tmp_path / "Réglages" / "settings.json"
    settings = Settings(path)
    settings.set("theme", "light")
    settings.set("ffmpeg", r"C:\Outils é\ffmpeg.exe")
    again = Settings(path)
    assert again.get("theme") == "light" and again.get("ffmpeg") == r"C:\Outils é\ffmpeg.exe"

    path.write_text(json.dumps({"ffmpeg": "ffmpeg", "theme": "Clair", "output_dir": "x"}))
    old = Settings(path)
    assert old.get("ffmpeg") == "" and old.get("theme") == "light"
    path.write_text("{broken")
    assert Settings(path).get("theme") == "dark"


def test_tool_lookup_order(tmp_path, monkeypatch):
    portable = tmp_path / "ffmpeg" / "bin"
    portable.mkdir(parents=True)
    (portable / "ffmpeg.exe").touch()
    monkeypatch.setattr(tools.shutil, "which", lambda name: str(tmp_path / "on_path.exe"))
    paths = [path for path, _ in tools.candidates("ffmpeg", "mine.exe", tmp_path)]
    on_path = str(tmp_path / "on_path.exe")
    assert paths == ["mine.exe", str(portable / "ffmpeg.exe"), on_path]

    monkeypatch.setattr(tools, "read_version", lambda path, name: "9" if path == on_path else "")
    assert tools.locate("ffmpeg", "broken.exe", tmp_path).source == "path"
    monkeypatch.setattr(tools, "read_version", lambda path, name: "")
    assert not tools.locate("ffmpeg", "", tmp_path).available


def test_another_program_is_not_accepted_as_ffmpeg(monkeypatch):
    monkeypatch.setattr(tools.subprocess, "run",
                        lambda *a, **k: subprocess.CompletedProcess(a, 0, "Python 3.14", ""))
    assert tools.read_version("python.exe", "ffmpeg") == ""


def test_a_program_in_the_current_folder_is_never_used(tmp_path, monkeypatch):
    (tmp_path / "ffmpeg.exe").write_bytes(b"MZ")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("PATH", "")
    assert tools.find_on_path("ffmpeg") is None
    monkeypatch.setenv("PATH", ".")
    assert tools.find_on_path("ffmpeg") is None
    monkeypatch.setenv("PATH", str(tmp_path))
    assert tools.find_on_path("ffmpeg").lower() == str(tmp_path / "ffmpeg.exe").lower()
