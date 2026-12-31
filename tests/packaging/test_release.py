"""What tools/release.py checks before it publishes anything."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import installers  # noqa: E402
import release  # noqa: E402


def test_the_current_version_has_its_own_notes():
    text = release.notes(installers.VERSION)
    assert text.strip() and "\n## " not in text


def test_a_version_without_notes_is_refused():
    with pytest.raises(SystemExit, match="no section"):
        release.notes("99.0.0")


def test_a_modified_installer_is_refused(tmp_path, monkeypatch):
    for name in ("WINDOWS_SETUP", "LINUX_SETUP"):
        path = tmp_path / getattr(installers, name).name
        path.write_bytes(b"changed")
        monkeypatch.setattr(installers, name, path)
    monkeypatch.setattr(installers, "DIST", tmp_path)
    (tmp_path / "SHA256SUMS.txt").write_text(
        "".join(f"{'0' * 64}  {path.name}\n" for path in (installers.WINDOWS_SETUP, installers.LINUX_SETUP)))
    with pytest.raises(SystemExit, match="does not match"):
        release.files()


def test_readme_links_point_to_the_published_files():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for path in (installers.WINDOWS_SETUP, installers.LINUX_SETUP):
        assert f"https://github.com/hugotnbx/Subly/releases/latest/download/{path.name}" in readme
    for picture in ("docs/images/home.png", "docs/images/clean-names.png", "docs/DEVELOPMENT.md"):
        assert picture in readme and (ROOT / picture).is_file()
