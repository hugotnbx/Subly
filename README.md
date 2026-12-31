<div align="center">

<img src="assets/Subly_logo_transparent.png" alt="Subly logo" width="120">

# Subly

Add, sync and tidy up the subtitles of your movies and TV shows.

**[⬇ Windows](https://github.com/hugotnbx/Subly/releases/latest/download/Subly-windows-x64-setup.exe)** &nbsp;·&nbsp;
**[⬇ Linux AppImage](https://github.com/hugotnbx/Subly/releases/latest/download/Subly-linux-x86_64.AppImage)** &nbsp;·&nbsp;
**[⬇ Linux .deb](https://github.com/hugotnbx/Subly/releases/latest/download/Subly-linux-amd64.deb)**

[All versions](https://github.com/hugotnbx/Subly/releases) &nbsp;·&nbsp;
[What's new](CHANGELOG.md)

</div>

![Subly home page](docs/images/home.png)

## Install

FFmpeg is included: there is nothing else to install. No administrator rights are needed.

### Windows

Windows 10 (1809 or later) or Windows 11, 64-bit.

1. Download [`Subly-windows-x64-setup.exe`](https://github.com/hugotnbx/Subly/releases/latest/download/Subly-windows-x64-setup.exe).
2. Open the file and follow the steps.
3. If Windows shows "Windows protected your PC", click **More info**, then **Run anyway**. This message appears because the installer is not signed.

To uninstall: **Settings > Apps > Installed apps > Subly**.

### Linux

64-bit (Intel or AMD), glibc 2.34 or later: Ubuntu 22.04, Debian 12, Fedora 35 or later.

> The Linux packages have not been tried on a real Linux machine yet.

**Debian, Ubuntu, Linux Mint: the `.deb` package**

1. Download [`Subly-linux-amd64.deb`](https://github.com/hugotnbx/Subly/releases/latest/download/Subly-linux-amd64.deb).
2. In the download folder, run:

   ```sh
   sudo apt install ./Subly-linux-amd64.deb
   ```

3. Open Subly from the applications menu.

To uninstall: `sudo apt remove subly`

**Every other distribution: the AppImage**

1. Download [`Subly-linux-x86_64.AppImage`](https://github.com/hugotnbx/Subly/releases/latest/download/Subly-linux-x86_64.AppImage).
2. In the download folder, allow it to run, then open it. There is nothing to install:

   ```sh
   chmod +x Subly-linux-x86_64.AppImage
   ./Subly-linux-x86_64.AppImage
   ```

If it complains about FUSE, install the `fuse3` package or add `--appimage-extract-and-run`. To uninstall, delete the file.

### Update or go back to an earlier version

Close Subly, then install the version you want: it replaces the installed one and keeps your settings. With `apt`, going back needs `--allow-downgrades`. Every version stays available on the [Releases](https://github.com/hugotnbx/Subly/releases) page, with its changes and a `SHA256SUMS.txt` file to check the downloads.

## Use

| Page | What it does |
|---|---|
| **Movies subtitles** | Adds English and French subtitles to a movie: `Movie en.srt` and `Movie fr.srt` go with `Movie.mkv`. |
| **TV Show subtitles** | Does the same for episodes, matched by their `S01E01` number. |
| **Fix subtitles time** | Advances or delays the subtitles embedded in an MP4. |
| **Rename episodes** | Gives episodes consistent names: `Series - S01E01.mp4`. |
| **Clean file names** | Guesses the real name: `Adults.2025.S01E01.1080p.WEB.h264-GRACE-en.srt` becomes `Adults (2025) - S01E01 en.srt`. |

![Clean file names page](docs/images/clean-names.png)

> **Warning: the original files are deleted.** When subtitles are added successfully, the original video and SRT files are permanently deleted. If it fails or is cancelled, they are kept. Subly always asks for confirmation first.

- **Movies or episodes:** a file with `S01E01` in its name only appears in TV Show subtitles, every other file only in Movies subtitles.
- **Formats:** MP4, MKV, AVI, MOV, WMV, WebM and more. The result is always an MP4, converted only when needed. Subtitles already embedded in the original video are not kept.
- **Full screen:** press `F11`.
- **Privacy:** no log is written to the disk, only the settings are saved.

## For developers

Build, test, understand the code and publish a version: [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md).

The licences of the included components (FFmpeg, Qt, Python, icons) are in [THIRD-PARTY.txt](packaging/THIRD-PARTY.txt).
