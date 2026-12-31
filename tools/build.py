"""Build ``dist/Subly/Subly.exe``. Nothing is written outside the project.

    .venv/Scripts/python tools/build.py

FFmpeg is included next to ``Subly.exe``, so that the application works alone.
"""
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import downloads

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "build"
OUTPUT = ROOT / "dist" / "Subly"


def add_ffmpeg() -> None:
    """Copy the programs, their libraries and their licence; FFplay is not used."""
    with zipfile.ZipFile(downloads.fetch("ffmpeg-windows")) as archive:
        for name in archive.namelist():
            inside = name.partition("/")[2]
            wanted = inside == "LICENSE.txt" or (
                inside.startswith("bin/") and inside.endswith((".exe", ".dll")))
            if wanted and inside != "bin/ffplay.exe":
                target = OUTPUT / "ffmpeg" / inside
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(name))


def main() -> int:
    temporary = WORK / "tmp"
    temporary.mkdir(parents=True, exist_ok=True)
    environment = {
        **os.environ, "TEMP": str(temporary), "TMP": str(temporary),
        "PYINSTALLER_CONFIG_DIR": str(WORK / "pyinstaller"),
    }
    subprocess.run(
        [sys.executable, "-m", "PyInstaller", "Subly.spec", "--noconfirm", "--log-level", "WARN",
         "--workpath", str(WORK), "--distpath", str(ROOT / "dist")],
        cwd=ROOT, env=environment, check=True,
    )
    add_ffmpeg()
    size = sum(path.stat().st_size for path in OUTPUT.rglob("*") if path.is_file())
    print(f"{OUTPUT / 'Subly.exe'} is ready ({size / 1e6:.0f} MB in the folder).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
