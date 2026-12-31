"""Make the installers in ``dist/``, from Windows, for Windows and Linux.

    .venv/Scripts/python tools/build.py        first: the Windows application
    .venv/Scripts/python tools/installers.py [windows] [linux]

Nothing is installed or written outside the project.
"""
import gzip
import hashlib
import io
import os
import posixpath
import re
import subprocess
import sys
import tarfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import downloads  # noqa: E402
import elf  # noqa: E402

DIST = ROOT / "dist"
VERSION = re.search(r'__version__ = "(.+)"', (ROOT / "subly/__init__.py").read_text()).group(1)
# No version in these names, so that the download links of the README never change.
WINDOWS_SETUP = DIST / "Subly-windows-x64-setup.exe"
LINUX_SETUP = DIST / "Subly-linux-x86_64.run"


# --- Windows -------------------------------------------------------------------

def inno_compiler() -> Path:
    """Unpack Inno Setup in the project. Portable mode does not use the registry."""
    folder = downloads.CACHE / "inno"
    compiler = folder / "ISCC.exe"
    if not compiler.exists():
        temporary = ROOT / "build" / "tmp"
        temporary.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [downloads.fetch("inno-setup"), "/PORTABLE=1", "/VERYSILENT", "/SUPPRESSMSGBOXES",
             "/CURRENTUSER", "/NORESTART", f"/DIR={folder}"],
            check=True, env={**os.environ, "TEMP": str(temporary), "TMP": str(temporary)})
    return compiler


def windows() -> Path:
    source = DIST / "Subly"
    if not (source / "Subly.exe").exists() or not (source / "ffmpeg/bin/ffmpeg.exe").exists():
        raise SystemExit("Run tools/build.py first.")
    subprocess.run(
        [inno_compiler(), "/Q", f"/DVersion={VERSION}", f"/DRoot={ROOT}", f"/DSource={source}",
         f"/DOutput={DIST}", ROOT / "packaging/windows/Subly.iss"], check=True)
    return WINDOWS_SETUP


# --- Linux ---------------------------------------------------------------------

PYTHON = "3.14"
SITE = f"python/lib/python{PYTHON}/site-packages/"
QT = SITE + "PySide6/Qt/"

UNUSED_PYTHON = re.compile(
    rf"python/(include|share|bin/(?!python[\d.]*$)|lib/(?!python{PYTHON}/)"
    rf"|lib/python{PYTHON}/(test|idlelib|tkinter|turtledemo|ensurepip|venv|pydoc_data|site-packages"
    r"|config-[^/]*|lib-dynload/_(tkinter|test)[^/]*)(/|$)|.*/__pycache__/)")
QT_MODULES = ("QtCore", "QtGui", "QtNetwork", "QtQml", "QtQuick", "QtQuickControls2", "QtOpenGL")
# What Subly loads. The libraries behind these files are found by reading them.
QT_FILES = re.compile(
    r"PySide6/(" + "|".join(QT_MODULES) + r")\.abi3\.so$"
    r"|PySide6/([^/]+\.py|support/.*\.py|libpyside6(qml)?\.abi3\.so[^/]*)$"
    r"|PySide6/Qt/plugins/(platforms/libq(xcb|wayland|offscreen)[^/]*|xcbglintegrations/.*"
    r"|wayland-(decoration-client|graphics-integration-client|shell-integration)/.*"
    r"|platforminputcontexts/lib(compose|ibus).*|platformthemes/.*|imageformats/libqico\.so)$"
    r"|PySide6/Qt/qml/(QtQml/(?!StateMachine)|QtCore/|Qt/labs/folderlistmodel/|QtQuick/(?!(LocalStorage|NativeStyle|Particles"
    r"|Pdf|Scene2D|Scene3D|Timeline|VectorImage|VirtualKeyboard|tooling"
    r"|Controls/(Fusion|Imagine|Material|Universal|FluentWinUI3|Windows|designer))/)).*(?<!\.qmltypes)$"
    r"|shiboken6/.*(?<!\.pyi)$|[^/]*\.dist-info/(METADATA|licenses/.*|LICENSE.*)$")


class Payload:
    """Files of the application, held in memory with their mode or link target."""

    def __init__(self) -> None:
        self.files: dict[str, tuple[bytes, int]] = {}
        self.links: dict[str, str] = {}

    def add(self, name: str, data: bytes, mode: int = 0o644) -> None:
        self.files[name] = data, mode

    def add_folder(self, folder: Path, name: str) -> None:
        for path in sorted(folder.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts:
                self.add(f"{name}/{path.relative_to(folder).as_posix()}", path.read_bytes())

    def write(self) -> bytes:
        """A tar.gz that only depends on the content."""
        buffer = io.BytesIO()
        with gzip.GzipFile(fileobj=buffer, mode="wb", compresslevel=6, mtime=0) as zipped, \
                tarfile.open(fileobj=zipped, mode="w", format=tarfile.GNU_FORMAT) as archive:
            # Links last: some systems cannot create one before its target.
            for name in [*sorted(self.files), *sorted(self.links)]:
                member = tarfile.TarInfo(name)
                if name in self.links:
                    member.type, member.linkname = tarfile.SYMTYPE, self.links[name]
                    archive.addfile(member)
                else:
                    data, member.mode = self.files[name]
                    member.size = len(data)
                    archive.addfile(member, io.BytesIO(data))
        return buffer.getvalue()


def add_python(payload: Payload) -> None:
    with tarfile.open(downloads.fetch("python-linux")) as archive:
        for member in archive:
            if UNUSED_PYTHON.match(member.name):
                continue
            if member.issym():
                payload.links[member.name] = member.linkname
            elif member.isfile():
                payload.add(member.name, archive.extractfile(member).read(), member.mode & 0o755)


def add_ffmpeg(payload: Payload) -> None:
    with tarfile.open(downloads.fetch("ffmpeg-linux"), "r|xz") as archive:
        for member in archive:
            name = member.name.partition("/")[2]
            if not re.match(r"bin/ff(mpeg|probe)$|lib/lib[^/]+\.so\.|LICENSE", name):
                continue
            if member.issym():
                payload.links["ffmpeg/" + name] = member.linkname
            elif member.isfile():
                payload.add("ffmpeg/" + name, archive.extractfile(member).read(), member.mode & 0o755)


def add_qt(payload: Payload) -> None:
    """Add the Qt files that Subly loads, then every library they need."""
    available: dict[str, tuple[zipfile.ZipFile, str]] = {}
    for wheel in ("shiboken-linux", "pyside-linux"):
        archive = zipfile.ZipFile(downloads.fetch(wheel))
        for name in archive.namelist():
            if name.startswith("PySide6/Qt/lib/"):
                available[posixpath.basename(name)] = archive, name
            elif QT_FILES.match(name) and not name.endswith("/"):
                payload.add(SITE + name, archive.read(name))
    waiting = [data for name, (data, _) in payload.files.items() if name.startswith(SITE)]
    while waiting:
        for library in elf.needed(waiting.pop())[0]:
            if library in available and QT + "lib/" + library not in payload.files:
                archive, name = available[library]
                payload.add(QT + "lib/" + library, archive.read(name))
                waiting.append(payload.files[QT + "lib/" + library][0])


def system_libraries(payload: Payload) -> dict[str, set[str]]:
    """Libraries that are needed but not included, with the files that need them."""
    included = {posixpath.basename(name) for name in [*payload.files, *payload.links]}
    missing: dict[str, set[str]] = {}
    for name, (data, _) in payload.files.items():
        for library in elf.needed(data)[0]:
            if library not in included:
                missing.setdefault(library, set()).add(name)
    return missing


def linux_icon() -> bytes:
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
    from PySide6.QtGui import QImage, QPainter

    logo = QImage(str(ROOT / "assets/Subly_logo_transparent.png")).scaled(
        256, 256, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    icon = QImage(256, 256, QImage.Format.Format_ARGB32_Premultiplied)
    icon.fill(Qt.GlobalColor.transparent)
    painter = QPainter(icon)
    painter.drawImage((256 - logo.width()) // 2, (256 - logo.height()) // 2, logo)
    painter.end()
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    icon.save(buffer, "PNG")
    return data.data()


def linux_payload() -> Payload:
    payload = Payload()
    add_python(payload)
    add_qt(payload)
    add_ffmpeg(payload)
    payload.add_folder(ROOT / "subly", "subly")
    payload.add_folder(ROOT / "assets", "assets")
    payload.add("main.py", (ROOT / "main.py").read_bytes())
    payload.add("THIRD-PARTY.txt", (ROOT / "packaging/THIRD-PARTY.txt").read_bytes())
    payload.add("subly.png", linux_icon())
    for script in ("subly.sh", "uninstall.sh"):
        payload.add(script, unix_text(script), 0o755)
    return payload


def unix_text(script: str) -> bytes:
    return (ROOT / "packaging/linux" / script).read_bytes().replace(b"\r\n", b"\n")


def linux() -> Path:
    content = linux_payload().write()
    script = unix_text("install.sh").decode()
    for key, value in {
        "VERSION": VERSION, "PYTHON": PYTHON, "SHA256": hashlib.sha256(content).hexdigest(),
        "FIRST_LINE": str(script.count("\n") + 1),
    }.items():
        script = script.replace(f"@{key}@", value)
    LINUX_SETUP.write_bytes(script.encode() + content)
    return LINUX_SETUP


def main(targets: list[str]) -> None:
    DIST.mkdir(exist_ok=True)
    makers = {"windows": windows, "linux": linux}
    with ThreadPoolExecutor() as pool:
        paths = list(pool.map(lambda target: makers[target](), targets or makers))
    for path in paths:
        print(f"{path.name} is ready ({path.stat().st_size / 1e6:.0f} MB).", flush=True)
    installers = [path for path in (WINDOWS_SETUP, LINUX_SETUP) if path.exists()]
    (DIST / "SHA256SUMS.txt").write_text(
        "".join(f"{downloads.digest(path)}  {path.name}\n" for path in installers), newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
