"""Third-party files needed to build and publish, pinned by SHA-256.

Everything is kept in ``.tools/`` inside the project and downloaded once. A file
whose hash differs from the one below is refused.
"""
import hashlib
import os
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".tools"

_FFMPEG = "https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/autobuild-2026-12-30-12-43/"

FILES = {
    "ffmpeg-windows": (
        _FFMPEG + "ffmpeg-n9.1-69-g8cae55430e-win64-gpl-shared-9.1.zip",
        "e1f910f2fd1c3ab3ba4f78238c3bdc8bdcc8884cd39cdce51318e905df32aaea"),
    "ffmpeg-linux": (
        _FFMPEG + "ffmpeg-n9.1-69-g8cae55430e-linux64-gpl-shared-9.1.tar.xz",
        "abdb92380fd9b34f4e3619896814f9003523e1980bf3a7a427e569ce2281f7de"),
    "github-cli": (
        "https://github.com/cli/cli/releases/download/v2.108.0/gh_2.108.0_windows_amd64.zip",
        "fbf16c540c4c167fd0b55da15e52cd62ee47a36bdb54e3092583699eff301ef7"),
    "inno-setup": (
        "https://github.com/jrsoftware/issrc/releases/download/is-7_1_1/innosetup-7.1.1-x64.exe",
        "8a5a6711c3766a6e5fb74f280ba0e3551e719ce94538d901fdbd1f8f9920b3f0"),
    "python-linux": (
        "https://github.com/astral-sh/python-build-standalone/releases/download/20261215/"
        "cpython-3.14.11%2B20261215-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz",
        "af8720bd1e0d71d84f3da6cbf0d8ac93fc1bc381e868f173c880a3f134bd0b19"),
    "pyside-linux": (
        "https://files.pythonhosted.org/packages/84/58/7ecca315073e1ef37bacc1d5afcf005cb91a9ca1c98224d17cfd7bb252f4/"
        "pyside6_essentials-6.12.1-cp310-abi3-manylinux_2_34_x86_64.whl",
        "a00502f8690532b30eb5a40fc2b9268cb43448c668030812f29b542c09f5cec2"),
    "shiboken-linux": (
        "https://files.pythonhosted.org/packages/09/5d/9312919bf4b9697d55eab81345e7e549e0d45f0414452ef7624782f5721e/"
        "shiboken6-6.12.1-cp310-abi3-manylinux_2_34_x86_64.whl",
        "d03e14ac31e1c14929ac3962120000165a14d87ffef518c6b06457786c1b6f03"),
}


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fetch(name: str) -> Path:
    """Return the verified local copy of a file, downloading it if needed."""
    url, expected = FILES[name]
    target = CACHE / urllib.request.unquote(url.rsplit("/", 1)[1])
    if target.is_file() and digest(target) == expected:
        return target
    CACHE.mkdir(exist_ok=True)
    partial = target.with_name(target.name + ".part")
    print(f"Downloading {target.name}", flush=True)
    with urllib.request.urlopen(url, timeout=60) as response, partial.open("wb") as output:
        while chunk := response.read(1 << 20):
            output.write(chunk)
    if (actual := digest(partial)) != expected:
        partial.unlink()
        raise SystemExit(f"{target.name}: unexpected SHA-256 {actual}")
    os.replace(partial, target)
    return target


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        for path in pool.map(fetch, sys.argv[1:] or FILES):
            print("OK", path.name)
