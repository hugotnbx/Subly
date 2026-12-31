# Developing Subly

## Run from source

Python 3.12 or later is required (the project is tested with Python 3.14).

```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python main.py
```

To run the application without testing or building it, `requirements.txt` is enough.

## Build

From Windows, for both systems:

```powershell
.venv\Scripts\python tools\build.py        # dist\Subly\Subly.exe, with FFmpeg
.venv\Scripts\python tools\installers.py   # all installers and SHA256SUMS.txt
```

The first time, `tools/downloads.py` downloads about 280 MB into `.tools\` (FFmpeg, Inno Setup, Python and Qt for Linux, AppImage tools). Each file is checked against a SHA-256 hash pinned in the code. Nothing is installed or written outside the project. The Linux packages contain Python bytecode, so they must be built with the Python version they include (3.14).

## Test

```powershell
.venv\Scripts\python -m pytest
```

| Folder | Content |
|---|---|
| `tests/core` | Runs the original scripts and Subly on identical folders, 340 of them randomly generated, then compares commands, files and contents. |
| `tests/integration` | Same comparison with the real FFmpeg, byte for byte, then checks the tracks with FFprobe. |
| `tests/ui` | Drives the window: clicks, keyboard, drag and drop, real processing, cancelling, closing. |
| `tests/packaging` | Drives `Subly.exe` until a movie is done, without Python or FFmpeg in the `PATH`. Unpacks the Windows installer, and reads back the Linux packages: files, links, permissions, libraries and dependencies. Subly itself is not started on Linux. Skipped when nothing has been built. |

`tools/screenshots.py FOLDER [--light] [--bundled-icons]` takes a picture of every page to review the design.

## Architecture

```
main.py                    entry point
subly/core/                business rules, without any dependency on Qt
  movies.py tvshows.py sync.py rename.py    one module per script
  clean.py                                  guessed names
  language.py episodes.py muxing.py formats.py renaming.py    shared rules
  workspace.py                              selection of files and folders
  ffmpeg.py                                 running, progress, cancelling
subly/services/            settings, FFmpeg detection, FFprobe
subly/ui/                  Qt controllers and background work
subly/ui/qml/              Qt Quick interface (Subly/ components, pages/ screens)
assets/                    logo, icon, icon font for systems without the Windows 11 one
packaging/                 installer recipes
tools/                     build, installers, release, screenshots
reference/original_scripts/  the four scripts, unchanged
```

Each business module has two steps: `plan()` decides what to do, which is what the preview shows, and `execute()` does it.

`reference/original_scripts` is the reference. Do not change these files: a test checks their hash.

## Differences from the scripts

For an MP4, the rules for detection, naming, mapping, codecs, metadata and deletion are the same. Two rules were added on request: movies and episodes are kept apart, and other video formats are accepted. Situations where a script stopped on a Python error are handled differently:

- **Name already taken (TV Show subtitles).** The script deleted the source episode, then crashed while renaming and left a `.temp.mp4` behind. Subly reports the conflict and touches nothing.
- **Name already taken (Rename episodes).** The script stopped at the first conflict. Subly shows it in the preview, leaves that file alone and continues with the others.
- **Cancelling.** It did not exist. Subly stops FFmpeg and deletes the incomplete file.

Original rules that were kept and may surprise:

- Rename episodes only handles lowercase extensions (`.mp4`, `.mkv`, `.srt`);
- the language must be a separate word: `Show S01E01 en.srt` is recognized, `Show S01E01_en.srt` is not;
- `1x01` is recognized by Rename episodes, but not by TV Show subtitles;
- if FFmpeg fails, it can leave an incomplete output file, as with the scripts.

An SRT file imported from another folder than the video follows the same naming rules, and is also deleted after success.

## Publish a version

1. Change `__version__` in `subly/__init__.py` (for example `2.2.0`).
2. Add a `## 2.2.0 - YYYY-MM-DD` section at the top of `CHANGELOG.md`: it becomes the release text on GitHub.
3. Build and test:

   ```powershell
   .venv\Scripts\python tools\build.py
   .venv\Scripts\python tools\installers.py
   .venv\Scripts\python -m pytest
   ```

4. Save the changes with `git commit`, then publish:

   ```powershell
   .venv\Scripts\python tools\release.py
   ```

`tools/release.py` checks that everything is committed, that the version is new and that the installers match it. It then creates the `v2.2.0` tag, pushes it and publishes the installers. The links in the README always lead to the latest version.

Versions are numbered `MAJOR.MINOR.PATCH`: a breaking change, a new feature or a fix.

The GitHub sign-in belongs to the project (`.tools\gh-config`, never pushed). If it is missing, `tools/release.py` shows the command to run.
