# Subly versions

The installers of each version are on the [Releases](https://github.com/hugotnbx/Subly/releases) page.

## 2.1.1 - 2026-12-31

### Changed
- Linux: a `.deb` package (Debian, Ubuntu, Mint...) and an AppImage (every distribution) replace the `.run` installer. If you installed the `.run`, remove it first with `~/.local/share/subly-app/uninstall.sh`.
- The explanation in Settings about where FFmpeg comes from is shorter.

### Good to know
- The Windows installer is not signed: Windows may show "Unknown publisher".
- The Linux packages have not been tried on a real Linux machine yet.

## 2.1.0 - 2026-12-31

First version published on GitHub.

### New
- New **Clean file names** page: guesses the real name of movies, episodes, audio and SRT files. Every name can be corrected before it is applied.
- Installers for Windows and Linux, with FFmpeg included and no administrator rights needed.
- Movies and TV Show subtitles accept every common video format. The result is always an MP4.

### Changed
- Movies and episodes are kept apart: a name with `S01E01` goes to TV Show subtitles, the others to Movies subtitles.
- The Activity log has its own page and no log file is written any more.
- The window opens maximized. `F11` toggles full screen.

### Good to know
- The Windows installer is not signed: Windows may show "Unknown publisher".
- The Linux installer has not been tried on a real Linux machine yet.
