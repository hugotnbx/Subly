"""The Linux packages, assembled from any system: a .deb and an AppImage.

Both contain the same files, in /opt/subly: Subly, Python, Qt and FFmpeg.
"""
import datetime
import hashlib
import io
import os
import posixpath
import re
import subprocess
import sys
import tarfile
import zipfile
from compression import zstd
from importlib._bootstrap_external import _code_to_hash_pyc
from importlib.util import source_hash
from pathlib import Path, PurePosixPath

import downloads
import elf

ROOT = Path(__file__).resolve().parents[1]
VERSION = re.search(r'__version__ = "(.+)"', (ROOT / "subly/__init__.py").read_text()).group(1)
FOLDER = "opt/subly"
WORKERS = max(1, (os.cpu_count() or 4) // 2)  # each package; both are made together


def version_date() -> int:
    """Date of every file in the packages: the one of the version."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    found = re.search(rf"^## {re.escape(VERSION)} - (\d{{4}}-\d\d-\d\d)", text, re.MULTILINE)
    if not found:
        raise SystemExit(f"CHANGELOG.md has no dated section for {VERSION}.")
    return int(datetime.datetime.fromisoformat(found[1] + "T12:00:00+00:00").timestamp())


DATE = version_date()
PYTHON = "3.14"
SITE = f"python/lib/python{PYTHON}/site-packages/"
QT = SITE + "PySide6/Qt/"

UNUSED_PYTHON = re.compile(
    rf"python/(include|share|bin/(?!python[\d.]*$)|lib/(?!python{PYTHON}/)"
    rf"|lib/python{PYTHON}/(test|idlelib|tkinter|turtledemo|ensurepip|venv|pydoc_data|site-packages"
    r"|config-[^/]*|lib-dynload/(_tkinter|_test|_curses|readline)[^/]*)(/|$)|.*/__pycache__/)")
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

    def compile(self, folder: str) -> None:
        """Add the bytecode, since Python cannot save it in a read-only folder.

        It is never compared with the source, whose date changes in a package.
        """
        if sys.version_info[:2] != tuple(map(int, PYTHON.split("."))):
            raise SystemExit(f"Python {PYTHON} is needed to prepare the Linux packages.")
        for name in [name for name in self.files if name.endswith(".py")]:
            source = self.files[name][0]
            try:
                code = compile(source, f"{folder}/{name}", "exec", dont_inherit=True)
            except SyntaxError:  # templates that are not real modules
                continue
            parent, file = posixpath.split(name)
            self.add(f"{parent}/__pycache__/{file[:-3]}.cpython-{PYTHON.replace('.', '')}.pyc".lstrip("/"),
                     _code_to_hash_pyc(code, source_hash(source), checked=False))

    def moved_to(self, folder: str) -> "Payload":
        moved = Payload()
        moved.files = {f"{folder}/{name}": file for name, file in self.files.items()}
        moved.links = {f"{folder}/{name}": target for name, target in self.links.items()}
        return moved

    def write_tar(self, output, prefix: str = "") -> None:
        """Write a tar with every folder, owned by root, that only depends on the content."""
        folders = {str(parent) for name in [*self.files, *self.links]
                   for parent in PurePosixPath(name).parents if str(parent) != "."}
        with tarfile.open(fileobj=output, mode="w|", format=tarfile.GNU_FORMAT) as archive:
            for name in ["", *sorted([*folders, *self.files, *self.links])]:
                member = tarfile.TarInfo(prefix + name or "./")
                member.mtime = DATE
                member.uname = member.gname = "root"
                if name in self.links:
                    member.type, member.linkname, member.mode = tarfile.SYMTYPE, self.links[name], 0o777
                elif name in self.files:
                    data, member.mode = self.files[name]
                    member.size = len(data)
                    archive.addfile(member, io.BytesIO(data))
                    continue
                else:
                    member.type, member.mode = tarfile.DIRTYPE, 0o755
                archive.addfile(member)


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


def application() -> Payload:
    """The files of both packages, with their place in the system."""
    payload = Payload()
    add_python(payload)
    add_qt(payload)
    add_ffmpeg(payload)
    payload.add_folder(ROOT / "subly", "subly")
    payload.add_folder(ROOT / "assets", "assets")
    payload.add("main.py", (ROOT / "main.py").read_bytes())
    payload.add("THIRD-PARTY.txt", unix_text("packaging/THIRD-PARTY.txt"))
    payload.add("subly.sh", unix_text("packaging/linux/subly.sh"), 0o755)
    payload.compile("/" + FOLDER)
    payload = payload.moved_to(FOLDER)
    payload.add("usr/share/applications/subly.desktop", unix_text("packaging/linux/subly.desktop"))
    payload.add("usr/share/icons/hicolor/256x256/apps/subly.png", linux_icon())
    payload.links["usr/bin/subly"] = f"../../{FOLDER}/subly.sh"
    return payload


def unix_text(path: str) -> bytes:
    return (ROOT / path).read_bytes().replace(b"\r\n", b"\n")


# --- .deb ------------------------------------------------------------------------

# Debian and Ubuntu package of each library that is not included.
DEBIAN_PACKAGES = {
    "ld-linux-x86-64.so.2": "libc6", "libc.so.6": "libc6", "libdl.so.2": "libc6", "libm.so.6": "libc6",
    "libmvec.so.1": "libc6", "libpthread.so.0": "libc6", "libresolv.so.2": "libc6", "librt.so.1": "libc6",
    "libutil.so.1": "libc6", "libgcc_s.so.1": "libgcc-s1", "libstdc++.so.6": "libstdc++6",
    "libz.so.1": "zlib1g", "libzstd.so.1": "libzstd1",
    "libbrotlidec.so.1": "libbrotli1", "libbrotlicommon.so.1": "libbrotli1",
    "libglib-2.0.so.0": "libglib2.0-0", "libgthread-2.0.so.0": "libglib2.0-0",
    "libgssapi_krb5.so.2": "libgssapi-krb5-2", "libdbus-1.so.3": "libdbus-1-3",
    "libfontconfig.so.1": "libfontconfig1", "libfreetype.so.6": "libfreetype6",
    "libEGL.so.1": "libegl1", "libGL.so.1": "libgl1", "libX11.so.6": "libx11-6", "libX11-xcb.so.1": "libx11-xcb1",
    "libxcb.so.1": "libxcb1", "libxcb-cursor.so.0": "libxcb-cursor0", "libxcb-glx.so.0": "libxcb-glx0",
    "libxcb-icccm.so.4": "libxcb-icccm4", "libxcb-image.so.0": "libxcb-image0",
    "libxcb-keysyms.so.1": "libxcb-keysyms1", "libxcb-randr.so.0": "libxcb-randr0",
    "libxcb-render.so.0": "libxcb-render0", "libxcb-render-util.so.0": "libxcb-render-util0",
    "libxcb-shape.so.0": "libxcb-shape0", "libxcb-shm.so.0": "libxcb-shm0", "libxcb-sync.so.1": "libxcb-sync1",
    "libxcb-util.so.1": "libxcb-util1", "libxcb-xfixes.so.0": "libxcb-xfixes0", "libxcb-xkb.so.1": "libxcb-xkb1",
    "libxkbcommon.so.0": "libxkbcommon0", "libxkbcommon-x11.so.0": "libxkbcommon-x11-0",
    "libwayland-client.so.0": "libwayland-client0", "libwayland-cursor.so.0": "libwayland-cursor0",
    "libwayland-egl.so.1": "libwayland-egl1",
}
MINIMUM = {"libc6": "libc6 (>= 2.34)", "libglib2.0-0": "libglib2.0-0t64 | libglib2.0-0"}
OPTIONAL = "/libqgtk3.so"  # GNOME theme: Qt goes on without it when GTK is missing


def debian_dependencies(payload: Payload) -> list[str]:
    packages = set()
    for library, users in system_libraries(payload).items():
        if all(user.endswith(OPTIONAL) for user in users):
            continue
        if library not in DEBIAN_PACKAGES:
            raise SystemExit(f"Which Debian package has {library}? Needed by {sorted(users)[0]}")
        packages.add(DEBIAN_PACKAGES[library])
    return [MINIMUM.get(package, package) for package in sorted(packages)]


def deb(payload: Payload, output: Path) -> None:
    files = Payload()
    files.files, files.links = dict(payload.files), dict(payload.links)
    files.add("usr/share/doc/subly/copyright", unix_text("packaging/THIRD-PARTY.txt"))

    control = unix_text("packaging/linux/control").decode()
    size = sum(len(data) + 1023 >> 10 for data, _ in files.files.values())
    for key, value in {"VERSION": VERSION, "SIZE": str(size),
                       "DEPENDS": ", ".join(debian_dependencies(payload))}.items():
        control = control.replace(f"@{key}@", value)
    information = Payload()
    information.add("control", control.encode())
    information.add("md5sums", "".join(
        f"{hashlib.md5(data).hexdigest()}  {name}\n" for name, (data, _) in sorted(files.files.items())).encode())

    with output.open("wb") as package:
        package.write(b"!<arch>\n")
        for name, content in (("debian-binary", b"2.0\n"), ("control.tar.zst", compressed(information)),
                              ("data.tar.zst", compressed(files))):
            package.write(f"{name:<16}{DATE:<12}{0:<6}{0:<6}{'100644':<8}{len(content):<10}`\n".encode())
            package.write(content + b"\n" * (len(content) % 2))


def compressed(payload: Payload) -> bytes:
    """Zstandard: read by dpkg since Debian 12 and Ubuntu 21.10, as old as glibc 2.34 allows."""
    buffer = io.BytesIO()
    options = {zstd.CompressionParameter.compression_level: 12, zstd.CompressionParameter.nb_workers: WORKERS}
    with zstd.open(buffer, "wb", options=options) as stream:
        payload.write_tar(stream, "./")
    return buffer.getvalue()


# --- AppImage ----------------------------------------------------------------------

# Often missing on a fresh system, and nothing can install them for an AppImage.
EXTRA_LIBRARIES = (
    "libxcb-cursor0", "libxcb-icccm4", "libxcb-image0", "libxcb-keysyms1", "libxcb-render-util0",
    "libxcb-shape0", "libxcb-util1", "libxcb-xkb1", "libxkbcommon0", "libxkbcommon-x11-0",
)


def deb_member(package: bytes, prefix: str) -> tarfile.TarFile:
    """Open ``control.tar`` or ``data.tar`` of a Debian package."""
    position = 8
    while position < len(package):
        name = package[position:position + 16].decode().strip().rstrip("/")
        size = int(package[position + 48:position + 58])
        if name.startswith(prefix):
            return tarfile.open(fileobj=io.BytesIO(package[position + 60:position + 60 + size]))
        position += 60 + size + size % 2
    raise ValueError(f"No {prefix} in this package")


def add_extra_libraries(payload: Payload) -> None:
    for package in EXTRA_LIBRARIES:
        with deb_member(downloads.fetch(package).read_bytes(), "data.tar") as archive:
            for member in archive:
                name = posixpath.basename(member.name)
                if ".so." in name and member.issym():
                    payload.links[f"{FOLDER}/{QT}lib/{name}"] = member.linkname
                elif ".so." in name and member.isfile():
                    payload.add(f"{FOLDER}/{QT}lib/{name}", archive.extractfile(member).read())
                elif name == "copyright" and member.isfile():
                    payload.add(f"usr/share/doc/{package}/copyright", archive.extractfile(member).read())


def appimage_payload(payload: Payload) -> Payload:
    image = Payload()
    image.files, image.links = dict(payload.files), dict(payload.links)
    add_extra_libraries(image)
    image.files["subly.desktop"] = image.files["usr/share/applications/subly.desktop"]
    image.files["subly.png"] = image.files["usr/share/icons/hicolor/256x256/apps/subly.png"]
    image.links[".DirIcon"] = "subly.png"
    image.links["AppRun"] = f"{FOLDER}/subly.sh"
    return image


def squashfs_tool(name: str) -> Path:
    folder = downloads.CACHE / "squashfs"
    if not folder.exists():
        zipfile.ZipFile(downloads.fetch("squashfs-tools")).extractall(folder)
    return next(folder.rglob(name))


def appimage(payload: Payload, output: Path) -> None:
    """An AppImage is a small program followed by a compressed disk image."""
    work = ROOT / "build"
    work.mkdir(exist_ok=True)
    image = work / "subly.squashfs"
    process = subprocess.Popen(
        [squashfs_tool("tar2sqfs.exe"), "--quiet", "--force", "--no-skip", "--compressor", "zstd",
         "--comp-extra", "level=12", "--block-size", "262144", "--num-jobs", str(WORKERS), image],
        stdin=subprocess.PIPE)
    with process.stdin as stream:
        appimage_payload(payload).write_tar(stream)
    if process.wait():
        raise SystemExit("The disk image of the AppImage could not be made.")
    output.write_bytes(downloads.fetch("appimage-runtime").read_bytes() + image.read_bytes())
    image.unlink()
