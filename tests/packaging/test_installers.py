"""The installers in dist/. Everything is unpacked inside the test folder.

The Linux packages are read back and compared with what they must contain.
Subly is not started on Linux here.
"""
import ctypes
import hashlib
import importlib.util
import io
import os
import posixpath
import re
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
import linux  # noqa: E402

needs_linux = pytest.mark.skipif(
    not (installers.LINUX_DEB.exists() and installers.LINUX_APPIMAGE.exists()),
    reason="run tools/installers.py first")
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


def test_checksums():
    sums = ROOT / "dist" / "SHA256SUMS.txt"
    if not sums.exists():
        pytest.skip("run tools/installers.py first")
    listed = dict(reversed(line.split("  ")) for line in sums.read_text().splitlines())
    assert set(listed) == {path.name for path in installers.PACKAGES}
    for name, expected in listed.items():
        with (ROOT / "dist" / name).open("rb") as stream:
            assert hashlib.file_digest(stream, "sha256").hexdigest() == expected


class Package:
    """The files of a package, as Linux will see them."""

    def __init__(self, archive):
        self.members, self.data = {}, {}
        for member in archive:
            name = member.name.removeprefix("./").strip("/")
            if name in ("", "."):
                continue
            self.members[name] = member
            if member.isfile():
                self.data[name] = archive.extractfile(member).read()

    def resolve(self, name):
        """Follow a link, like readlink -f, to a file of the package."""
        while self.members[name].issym():
            target = self.members[name].linkname
            assert not target.startswith("/")
            name = posixpath.normpath(posixpath.join(posixpath.dirname(name), target))
        return name


@pytest.fixture(scope="module")
def deb():
    content = installers.LINUX_DEB.read_bytes()
    with linux.deb_member(content, "data.tar") as archive:
        package = Package(archive)
    with linux.deb_member(content, "control.tar") as archive:
        package.information = Package(archive).data
    return package


@pytest.fixture(scope="module")
def image():
    """What the AppImage holds, read by the squashfs tools after its first program."""
    content = installers.LINUX_APPIMAGE.read_bytes()
    runtime = linux.downloads.fetch("appimage-runtime").read_bytes()
    assert content.startswith(runtime) and content[8:11] == b"AI\x02"
    # The runtime looks for the image right after its own last section.
    sections, size, count = (int.from_bytes(content[a:b], "little") for a, b in ((40, 48), (58, 60), (60, 62)))
    assert sections + size * count == len(runtime)
    assert content[len(runtime):len(runtime) + 4] == b"hsqs"
    file = ROOT / "build" / f"check-{os.getpid()}.squashfs"
    file.write_bytes(content[len(runtime):])
    try:
        done = subprocess.run([linux.squashfs_tool("sqfs2tar.exe"), file], capture_output=True, timeout=100)
    finally:
        file.unlink()
    assert done.returncode == 0, done.stderr
    with tarfile.open(fileobj=io.BytesIO(done.stdout)) as archive:
        return Package(archive)


@pytest.fixture(params=["deb", "image"])
def package(request):
    return request.getfixturevalue(request.param)


@needs_linux
class TestLinux:
    APP = "opt/subly/"

    def test_files_links_and_permissions(self, package):
        members = package.members
        for name, member in members.items():
            assert ".." not in name and (member.uid, member.gid) == (0, 0)
            parent = posixpath.dirname(name)
            assert not parent or members[parent].isdir(), f"no folder for {name}"
            if member.issym():
                assert package.resolve(name) in members
            else:
                assert member.mode == (0o755 if member.isdir() or member.mode & 0o111 else 0o644), name
        for program in ("subly.sh", "python/bin/python3", "ffmpeg/bin/ffmpeg", "ffmpeg/bin/ffprobe"):
            assert members[package.resolve(self.APP + program)].mode == 0o755
        assert package.resolve("usr/bin/subly") == self.APP + "subly.sh"
        for name in ("main.py", "subly/app.py", "subly/ui/qml/Main.qml", "assets/Subly_icon.ico"):
            assert package.data[self.APP + name] == (ROOT / name).read_bytes()
        for script in ("subly.sh", "subly/app.py"):
            assert b"\r" not in package.data[self.APP + script]

    def test_bytecode_matches_the_included_python(self, package):
        """Another Python version would ignore it and start slowly every time."""
        with tarfile.open(linux.downloads.fetch("python-linux")) as archive:
            header = archive.extractfile("python/include/python3.14/internal/pycore_magic_number.h").read()
        magic = int(re.search(rb"#define PYC_MAGIC_NUMBER (\d+)", header)[1])
        assert importlib.util.MAGIC_NUMBER == magic.to_bytes(2, "little") + b"\r\n"
        for module in ("subly/__pycache__/app", "python/lib/python3.14/__pycache__/os"):
            code = package.data[f"{self.APP}{module}.cpython-314.pyc"]
            assert code[:4] == importlib.util.MAGIC_NUMBER and code[4] == 1  # never checked again

    def test_every_library_is_included_or_known(self, package):
        included = {posixpath.basename(name) for name in package.members}
        for name, data in package.data.items():
            for library in elf.needed(data)[0]:
                assert (library in included or library in linux.DEBIAN_PACKAGES
                        or name.endswith(linux.OPTIONAL)), f"{name} needs {library}"
        # FFmpeg looks for its libraries in ../lib, for these two programs only.
        bundled = {name for name in included if name.startswith(("libav", "libsw")) and name.count(".") == 2}
        for program in ("ffmpeg", "ffprobe"):
            libraries, paths = elf.needed(package.data[f"{self.APP}ffmpeg/bin/{program}"])
            assert "$ORIGIN/../lib" in paths and bundled <= set(libraries)

    def test_nothing_needs_a_newer_system_than_announced(self, package):
        """glibc 2.34, and the C++ library of Ubuntu 22.04 (GCC 12)."""
        for name, data in package.data.items():
            if data[:4] == b"\x7fELF":
                for prefix, latest in ((b"GLIBC_2", 34), (b"GLIBCXX_3\\.4", 30)):
                    found = {int(number) for number in re.findall(prefix + rb"\.(\d+)\0", data)}
                    assert max(found, default=0) <= latest, name

    def test_menu_entry(self, package):
        entry = package.data["usr/share/applications/subly.desktop"].decode()
        fields = dict(line.split("=", 1) for line in entry.splitlines() if "=" in line)
        assert f"usr/bin/{fields['Exec']}" in package.members
        assert package.data[f"usr/share/icons/hicolor/256x256/apps/{fields['Icon']}.png"][:4] == b"\x89PNG"

    def test_debian_information(self, deb):
        assert installers.LINUX_DEB.read_bytes().startswith(b"!<arch>\ndebian-binary   ")
        text = deb.information["control"].decode()
        fields = dict(re.findall(r"^([A-Z][\w-]*): (.*)$", text, re.M))
        assert (fields["Package"], fields["Version"], fields["Architecture"]) == ("subly", linux.VERSION, "amd64")
        assert "@" not in text.replace("@users.noreply.github.com", "") and text.endswith("\n")
        assert "libc6 (>= 2.34)" in fields["Depends"] and "libxcb-cursor0" in fields["Depends"]
        sums = dict(reversed(line.split("  ", 1)) for line in deb.information["md5sums"].decode().splitlines())
        assert sums == {name: hashlib.md5(data).hexdigest() for name, data in deb.data.items()}
        assert set(deb.information) == {"control", "md5sums"}  # no script runs as root

    def test_appimage_entry_points(self, image):
        assert image.resolve("AppRun") == self.APP + "subly.sh"
        assert image.resolve(".DirIcon") == "subly.png"
        assert "subly.desktop" in image.data
        for package in linux.EXTRA_LIBRARIES:
            assert f"usr/share/doc/{package}/copyright" in image.data
