#!/bin/sh
# Starts Subly with the Python that comes with it. The folder can be read-only.
here=$(dirname "$(readlink -f "$0")")
exec "$here/python/bin/python3" -E -s -B "$here/main.py" "$@"
