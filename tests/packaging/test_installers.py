"""The installers in dist/. Everything is installed inside the test folder.

The Linux script runs in Git Bash: this covers its own work (checks, files,
menu entry, upgrade, removal), not the start of Subly on a real Linux.
"""
import ctypes
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tarfile
import time
from ctypes import wintypes
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import elf  # noqa: E402
import installers  # noqa: E402

GIT = shutil.which("git")
BASH = next((path for parent in Path(GIT).parents if (path := parent / "bin" / "bash.exe").exists()),
            None) if GIT else None
needs_linux = pytest.mark.skipif(not installers.LINUX_SETUP.exists(), reason="run tools/installers.py first")
needs_windows = pytest.mark.skipif(
    not installers.WINDOWS_SETUP.exists(), reason="run tools/installers.py first")


def files_of(folder):
    return {path.relative_to(folder).as_posix(): path.stat().st_size
            for path in folder.rglob("*") if path.is_file()}


def subly_is_open():
    kernel32 = ctypes.WinDLL("kernel32")
    kernel32.OpenMutexW.restype = wintypes.HANDLE
    synchronize = 0x00100000
    if handle := kernel32.OpenMutexW(synchronize, False, "Subly.Desktop"):
        kernel32.CloseHandle(wintypes.HANDLE(handle))
    return bool(handle)


def run_setup(tmp_path, target):
    log = tmp_path / "setup.log"
    temporary = tmp_path / "temp"
    temporary.mkdir(exist_ok=True)
    done = subprocess.run(
        [installers.WINDOWS_SETUP, "/PORTABLE=1", "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
         f"/DIR={target}", f"/LOG={log}"],
        env={**os.environ, "TEMP": str(temporary), "TMP": str(temporary)}, timeout=100)
    return done.returncode, log.read_text(encoding="utf-8", errors="replace")


@needs_windows
def test_windows_setup_unpacks_the_built_application(tmp_path):
    target = tmp_path / "Mes outils" / "Subly"
    # The setup refuses to run while Subly is open, as in the test of the executable.
    for _ in range(60):
        if not subly_is_open():
            code, log = run_setup(tmp_path, target)
            if "currently running" not in log:
                break
        time.sleep(1)
    assert code == 0, log
    installed = files_of(target)
    assert installed.pop("THIRD-PARTY.txt")
    assert installed == files_of(ROOT / "dist" / "Subly")


@needs_windows
def test_windows_setup_needs_no_administrator_rights():
    import pefile
    pe = pefile.PE(str(installers.WINDOWS_SETUP))
    manifest = next(
        pe.get_data(language.data.struct.OffsetToData, language.data.struct.Size)
        for kind in pe.DIRECTORY_ENTRY_RESOURCE.entries if kind.id == pefile.RESOURCE_TYPE["RT_MANIFEST"]
        for entry in kind.directory.entries for language in entry.directory.entries)
    assert b'level="asInvoker"' in manifest


@needs_linux
def test_checksums():
    lines = (ROOT / "dist" / "SHA256SUMS.txt").read_text().splitlines()
    assert lines
    for line in lines:
        expected, name = line.split("  ")
        with (ROOT / "dist" / name).open("rb") as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == expected


@pytest.fixture(scope="module")
def linux_archive():
    data = installers.LINUX_SETUP.read_bytes()
    with tarfile.open(fileobj=io.BytesIO(data[data.index(b"\nexit 0\n") + 8:])) as archive:
        members = {member.name: member for member in archive}
        binaries = {name: elf.needed(archive.extractfile(member).read())
                    for name, member in members.items() if member.isfile() and (
                        ".so" in name or "/bin/" in name)}
    return members, binaries


# Part of glibc, or named in the hint that install.sh prints when they are missing.
FROM_THE_SYSTEM = (
    "ld-linux libc. libdl. libm. libmvec. libpthread. libresolv. librt. libutil. libgcc_s. libstdc++. "
    "libz. libzstd. libbrotli libglib-2.0. libgthread-2.0. libgssapi_krb5. libfontconfig. libfreetype. "
    "libdbus-1. libEGL. libGL. libX11 libxcb libxkbcommon libwayland-").split()


@needs_linux
def test_linux_libraries_are_included_or_expected_from_the_system(linux_archive):
    members, binaries = linux_archive
    included = {name.rsplit("/", 1)[-1] for name in members}
    optional = ("libqgtk3.so", "_curses", "readline")  # skipped by Qt or never imported
    unexplained = {
        (library, name) for name, (libraries, _) in binaries.items() for library in libraries
        if library not in included and not library.startswith(tuple(FROM_THE_SYSTEM))
        and not any(part in name for part in optional)}
    assert not unexplained
    # Their libraries are looked for in ../lib, for these two programs only.
    bundled = {name for name in included if name.startswith(("libav", "libsw")) and name.count(".") == 2}
    for program in ("ffmpeg", "ffprobe"):
        libraries, paths = binaries[f"ffmpeg/bin/{program}"]
        assert "$ORIGIN/../lib" in paths and bundled <= set(libraries)


@needs_linux
def test_linux_links_and_modes(linux_archive):
    members, _ = linux_archive
    for name, member in members.items():
        assert not name.startswith(("/", "..")) and member.uid == 0
        if member.issym():
            assert name.rsplit("/", 1)[0] + "/" + member.linkname in members
    for name in ("subly.sh", "uninstall.sh", "python/bin/python3.14", "ffmpeg/bin/ffmpeg"):
        assert members[name].mode & 0o111
    assert "main.py" in members and "subly/ui/qml/Main.qml" in members and "THIRD-PARTY.txt" in members
    assert not any("__pycache__" in name for name in members)


def bash_path(path):
    return "/" + path.drive[0].lower() + path.as_posix()[2:]


class Linux:
    def __init__(self, home):
        self.home = home
        self.prefix = home / ".local/share/subly-app"

    def sh(self, script, *arguments, check="1"):
        environment = {**os.environ, "HOME": bash_path(self.home), "SUBLY_SKIP_SYSTEM_CHECK": check}
        for name in ("XDG_DATA_HOME", "XDG_CONFIG_HOME"):
            environment.pop(name, None)
        return subprocess.run([BASH, bash_path(Path(script)), *arguments], env=environment,
                              capture_output=True, text=True, encoding="utf-8", timeout=200)


@pytest.fixture
def machine(tmp_path):
    if not BASH:
        pytest.skip("Git Bash is required")
    home = tmp_path / "home été"
    home.mkdir()
    return Linux(home)


@needs_linux
def test_linux_install_upgrade_and_removal(machine):
    movie = machine.home / "Film.mp4"
    movie.write_text("mine")
    for upgrade in (False, True):  # the second time replaces the first installation
        for _ in range(3):
            done = machine.sh(installers.LINUX_SETUP)
            # Windows locks a folder while its antivirus reads the new files. The
            # script must then give up without losing the installed version.
            if "Permission denied" not in done.stderr:
                break
            assert not upgrade or (machine.prefix / "main.py").exists()
        assert done.returncode == 0, done.stderr
        assert "Done." in done.stdout
        assert (machine.prefix / "main.py").read_bytes() == (ROOT / "main.py").read_bytes()
        assert not (machine.prefix / "old file").exists()
        (machine.prefix / "old file").touch()
    entry = (machine.home / ".local/share/applications/subly.desktop").read_text(encoding="utf-8")
    assert "subly-app/subly.sh" in entry and "Icon=subly" in entry
    assert (machine.home / ".local/share/icons/hicolor/256x256/apps/subly.png").stat().st_size > 1000
    assert (machine.home / ".local/bin/subly").exists()
    settings = machine.home / ".config/subly/settings.json"
    settings.parent.mkdir(parents=True)
    settings.write_text("{}")

    done = machine.sh(machine.prefix / "uninstall.sh")
    assert done.returncode == 0, done.stderr
    left = set(files_of(machine.home))
    # Git Bash copies instead of linking, so the script rightly keeps that file.
    assert left - {".local/bin/subly"} == {"Film.mp4"}


@needs_linux
def test_linux_installer_refuses_what_could_do_harm(machine, tmp_path):
    other = machine.home / "photos"
    other.mkdir()
    (other / "a.jpg").write_text("mine")
    refused = machine.sh(installers.LINUX_SETUP, "--prefix", bash_path(other))
    assert refused.returncode == 1 and "other files" in refused.stderr
    assert files_of(other) == {"a.jpg": 4}

    damaged = tmp_path / "damaged.run"
    data = bytearray(installers.LINUX_SETUP.read_bytes())
    data[-1000] ^= 1
    damaged.write_bytes(data)
    refused = machine.sh(damaged)
    assert refused.returncode == 1 and "damaged" in refused.stderr
    assert not machine.prefix.exists()

    refused = machine.sh(installers.LINUX_SETUP, check="0")
    assert refused.returncode == 1 and "64-bit" in refused.stderr
    assert "--prefix" in machine.sh(installers.LINUX_SETUP, "--help").stdout
