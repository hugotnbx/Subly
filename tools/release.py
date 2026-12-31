"""Publish the current version on GitHub, with its installers.

    .venv/Scripts/python tools/release.py [--check]

The version comes from ``subly/__init__.py`` and the text from ``CHANGELOG.md``.
``--check`` verifies everything and publishes nothing.
"""
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import downloads  # noqa: E402
import installers  # noqa: E402
import linux  # noqa: E402

GH = downloads.CACHE / "gh" / "bin" / "gh.exe"
# The sign-in stays in the project, in a folder that Git ignores.
ENVIRONMENT = {**os.environ, "GH_CONFIG_DIR": str(downloads.CACHE / "gh-config")}
TAG = f"v{installers.VERSION}"


def run(*command) -> str:
    done = subprocess.run([str(part) for part in command], cwd=ROOT, env=ENVIRONMENT,
                          capture_output=True, text=True, encoding="utf-8")
    if done.returncode:
        raise SystemExit(f"{' '.join(map(str, command[:3]))} failed:\n{done.stderr.strip()}")
    return done.stdout.strip()


def git(*arguments) -> str:
    """Git, signed in to GitHub through the project's own GitHub CLI."""
    helper = f"!'{GH.as_posix()}' auth git-credential"
    return run("git", "-c", "credential.helper=", "-c", f"credential.helper={helper}", *arguments)


def github_cli() -> None:
    if not GH.exists():
        zipfile.ZipFile(downloads.fetch("github-cli")).extractall(downloads.CACHE / "gh")
    signed_in = subprocess.run([GH, "auth", "status"], env=ENVIRONMENT, capture_output=True)
    if signed_in.returncode:
        raise SystemExit(
            "Sign in to GitHub first, in PowerShell, from the project folder:\n"
            '  $env:GH_CONFIG_DIR = "$PWD\\.tools\\gh-config"\n'
            "  .tools\\gh\\bin\\gh.exe auth login --web --git-protocol https --insecure-storage")


def notes(version: str) -> str:
    """The section of this version in the changelog, without its title."""
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    found = re.search(rf"^## {re.escape(version)}\b.*?\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    if not found or not found[1].strip():
        raise SystemExit(f"CHANGELOG.md has no section for {version}.")
    return found[1].strip() + "\n"


def files() -> list[Path]:
    """The installers, if they are intact and were made from this version."""
    sums = installers.DIST / "SHA256SUMS.txt"
    expected = installers.PACKAGES
    if not sums.exists() or not all(path.exists() for path in expected):
        raise SystemExit("Run tools/build.py and tools/installers.py first.")
    listed = dict(reversed(line.split("  ")) for line in sums.read_text().splitlines())
    for path in expected:
        if listed.get(path.name) != downloads.digest(path):
            raise SystemExit(f"{path.name} does not match SHA256SUMS.txt. Run tools/installers.py again.")
    with linux.deb_member(installers.LINUX_DEB.read_bytes(), "control.tar") as archive:
        control = archive.extractfile("./control").read().decode()
    same_version = f"\nVersion: {installers.VERSION}\n" in control
    built = installers.DIST / "Subly" / "Subly.exe"
    sources = [path for folder in ("subly", "assets") for path in (ROOT / folder).rglob("*")
               if path.is_file() and "__pycache__" not in path.parts]
    newest = max(path.stat().st_mtime for path in sources)
    if not same_version or built.stat().st_mtime < newest or any(
            path.stat().st_mtime < built.stat().st_mtime for path in expected):
        raise SystemExit("The installers are older than the code. Build them again.")
    return [*expected, sums]


def main() -> None:
    text, assets = notes(installers.VERSION), files()
    github_cli()
    if git("status", "--porcelain"):
        raise SystemExit("Some changes are not committed.")
    if git("ls-remote", "--tags", "origin", TAG):
        raise SystemExit(f"{TAG} is already published. Change __version__ in subly/__init__.py.")
    if "--check" in sys.argv:
        print(f"{TAG} is ready to be published.")
        return
    branch = git("branch", "--show-current")
    if not git("tag", "--list", TAG):
        git("tag", "-a", TAG, "-m", f"Subly {installers.VERSION}")
    if git("rev-list", "-n", "1", TAG) != git("rev-parse", "HEAD"):
        raise SystemExit(f"The local tag {TAG} is not on the current commit.")
    git("push", "origin", branch, TAG)
    description = ROOT / "build" / "notes.md"
    description.parent.mkdir(exist_ok=True)
    description.write_text(text, encoding="utf-8")
    print(run(GH, "release", "create", TAG, *assets, "--verify-tag", "--title",
              f"Subly {installers.VERSION}", "--notes-file", description))


if __name__ == "__main__":
    main()
