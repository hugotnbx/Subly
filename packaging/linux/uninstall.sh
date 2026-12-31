#!/bin/sh
# Removes Subly and its settings. Videos and subtitles are never touched.
set -eu
here=$(dirname "$(readlink -f "$0")")
if [ ! -f "$here/.subly-install" ]; then
    echo "Subly is not installed in $here." >&2
    exit 1
fi
bin="$HOME/.local/bin/subly"
data="${XDG_DATA_HOME:-$HOME/.local/share}"
config="${XDG_CONFIG_HOME:-$HOME/.config}/subly"

if [ "$(readlink -f "$bin" 2>/dev/null)" = "$here/subly.sh" ]; then rm -f "$bin"; fi
if grep -qF "$here/subly.sh" "$data/applications/subly.desktop" 2>/dev/null; then
    rm -f "$data/applications/subly.desktop" "$data/icons/hicolor/256x256/apps/subly.png"
fi
rm -f "$config/settings.json"
rmdir "$config" 2>/dev/null || true
rm -rf "$here"
echo "Subly was removed."
