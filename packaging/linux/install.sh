#!/bin/sh
# Subly @VERSION@ for Linux. Installs for the current user, without root.
#
#   sh Subly-linux-x86_64.run [--prefix FOLDER]
#
# The application follows this script in the same file.
set -eu

version="@VERSION@"
first_line=@FIRST_LINE@
checksum="@SHA256@"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
prefix="$data/subly-app"

fail() { echo "Error: $*" >&2; exit 1; }

while [ $# -gt 0 ]; do
    case "$1" in
        --prefix) [ $# -gt 1 ] || fail "--prefix needs a folder."; prefix=$2; shift 2 ;;
        --prefix=*) prefix=${1#--prefix=}; shift ;;
        -h|--help) sed -n '2,6s/^# \{0,1\}//p' "$0"; exit 0 ;;
        *) fail "Unknown option: $1" ;;
    esac
done
case "$prefix" in /*) ;; *) prefix="$PWD/$prefix" ;; esac

# --- can it run here? --------------------------------------------------------
if [ "${SUBLY_SKIP_SYSTEM_CHECK:-0}" != 1 ]; then
    [ "$(id -u)" != 0 ] || fail "Run this as your normal user, not as root."
    [ "$(uname -s)-$(uname -m)" = "Linux-x86_64" ] || fail "This version is for 64-bit Intel or AMD Linux."
    glibc=$(getconf GNU_LIBC_VERSION 2>/dev/null | sed 's/^glibc 2\.//')
    case "$glibc" in
        ''|*[!0-9]*) fail "Subly needs a Linux based on glibc (Ubuntu, Debian, Fedora, Arch...)." ;;
    esac
    [ "$glibc" -ge 34 ] || fail "This Linux is too old: glibc 2.34 is needed (Ubuntu 22.04, Debian 12, Fedora 35 or later)."
fi
if [ -e "$prefix" ] && [ ! -f "$prefix/.subly-install" ] && [ -n "$(ls -A "$prefix")" ]; then
    fail "$prefix already contains other files. Choose another folder with --prefix."
fi

echo "Checking the file..."
actual=$(tail -n "+$first_line" "$0" | sha256sum | cut -d ' ' -f 1)
[ "$actual" = "$checksum" ] || fail "This installer is damaged or was modified. Download it again."

# --- install next to the old version, then swap ---------------------------------
echo "Installing Subly $version in $prefix"
mkdir -p "$(dirname "$prefix")"
# The real path: uninstall.sh compares it, and /home can be a link.
prefix=$(readlink -f "$prefix")
new="$prefix.new"
rm -rf "$new"
mkdir -p "$new"
trap 'rm -rf "$new"' EXIT INT TERM
tail -n "+$first_line" "$0" | tar -xzf - -C "$new" || fail "The files could not be unpacked."
touch "$new/.subly-install"
"$new/python/bin/python3" -E -s -m compileall -q "$new/subly" "$new/main.py" >/dev/null 2>&1 || true
old="$prefix.old"
rm -rf "$old"
if [ -e "$prefix" ]; then mv "$prefix" "$old"; fi
if ! mv "$new" "$prefix"; then
    if [ -e "$old" ]; then mv "$old" "$prefix"; fi
    fail "The files could not be moved to $prefix."
fi
rm -rf "$old"
trap - EXIT INT TERM

mkdir -p "$HOME/.local/bin" "$data/applications" "$data/icons/hicolor/256x256/apps"
ln -sf "$prefix/subly.sh" "$HOME/.local/bin/subly"
cp "$prefix/subly.png" "$data/icons/hicolor/256x256/apps/subly.png"
cat > "$data/applications/subly.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Subly
Comment=Add, fix and rename subtitles
Exec="$prefix/subly.sh"
Icon=subly
Terminal=false
Categories=AudioVideo;Video;
StartupWMClass=subly
EOF
update-desktop-database "$data/applications" >/dev/null 2>&1 || true

# --- libraries that only the system can provide ------------------------------------
plugins="$prefix/python/lib/python@PYTHON@/site-packages/PySide6/Qt/plugins/platforms"
missing=$(ldd "$plugins/libqxcb.so" "$prefix/ffmpeg/bin/ffmpeg" 2>/dev/null \
    | sed -n 's/^[[:space:]]*\([^ ]*\) => not found.*/\1/p' | sort -u | tr '\n' ' ')
if [ -n "$missing" ]; then
    echo
    echo "Your system lacks libraries that Subly needs: $missing"
    echo "  Ubuntu, Debian: sudo apt install libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-shape0 libxcb-util1 libxcb-xkb1 libxkbcommon-x11-0 libegl1 libgl1 libfontconfig1 libdbus-1-3"
    echo "  Fedora:         sudo dnf install xcb-util xcb-util-cursor xcb-util-image xcb-util-keysyms xcb-util-renderutil xcb-util-wm libxkbcommon-x11 libglvnd-egl libglvnd-glx fontconfig dbus-libs"
    echo "  Arch:           sudo pacman -S xcb-util xcb-util-cursor xcb-util-image xcb-util-keysyms xcb-util-renderutil xcb-util-wm libxkbcommon-x11 libglvnd fontconfig dbus"
fi
echo
echo "Done. Open Subly from your applications menu, or run: $prefix/subly.sh"
echo "To remove it: $prefix/uninstall.sh"
exit 0
