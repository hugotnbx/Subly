"""Make the installers in ``dist/``, from Windows, for Windows and Linux.

    .venv/Scripts/python tools/build.py        first: the Windows application
    .venv/Scripts/python tools/installers.py [windows] [linux]

Nothing is installed or written outside the project.
"""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import downloads  # noqa: E402
import linux as linux_packages  # noqa: E402

DIST = ROOT / "dist"
VERSION = linux_packages.VERSION
# No version in these names, so that the download links of the README never change.
WINDOWS_SETUP = DIST / "Subly-windows-x64-setup.exe"
LINUX_DEB = DIST / "Subly-linux-amd64.deb"
LINUX_APPIMAGE = DIST / "Subly-linux-x86_64.AppImage"
PACKAGES = [WINDOWS_SETUP, LINUX_DEB, LINUX_APPIMAGE]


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


def windows() -> list[Path]:
    source = DIST / "Subly"
    if not (source / "Subly.exe").exists() or not (source / "ffmpeg/bin/ffmpeg.exe").exists():
        raise SystemExit("Run tools/build.py first.")
    subprocess.run(
        [inno_compiler(), "/Q", f"/DVersion={VERSION}", f"/DRoot={ROOT}", f"/DSource={source}",
         f"/DOutput={DIST}", ROOT / "packaging/windows/Subly.iss"], check=True)
    return [WINDOWS_SETUP]


def linux() -> list[Path]:
    payload = linux_packages.application()
    with ThreadPoolExecutor() as pool:
        for made in (pool.submit(linux_packages.deb, payload, LINUX_DEB),
                     pool.submit(linux_packages.appimage, payload, LINUX_APPIMAGE)):
            made.result()
    return [LINUX_DEB, LINUX_APPIMAGE]


def main(targets: list[str]) -> None:
    DIST.mkdir(exist_ok=True)
    makers = {"windows": windows, "linux": linux}
    with ThreadPoolExecutor() as pool:
        paths = list(pool.map(lambda target: makers[target](), targets or makers))
    for path in sum(paths, []):
        print(f"{path.name} is ready ({path.stat().st_size / 1e6:.0f} MB).", flush=True)
    installers = [path for path in PACKAGES if path.exists()]
    (DIST / "SHA256SUMS.txt").write_text(
        "".join(f"{downloads.digest(path)}  {path.name}\n" for path in installers), newline="\n")


if __name__ == "__main__":
    main(sys.argv[1:])
