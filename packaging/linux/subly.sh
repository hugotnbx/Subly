#!/bin/sh
# Starts Subly with the Python that comes with it.
here=$(dirname "$(readlink -f "$0")")
exec "$here/python/bin/python3" -E -s "$here/main.py" "$@"
