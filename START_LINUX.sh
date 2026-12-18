#!/bin/sh
cd "$(dirname "$0")" || exit 1
if command -v python3.12 >/dev/null 2>&1; then exec python3.12 bootstrap.py "$@"; fi
if command -v python3.11 >/dev/null 2>&1; then exec python3.11 bootstrap.py "$@"; fi
if command -v python3 >/dev/null 2>&1; then exec python3 bootstrap.py "$@"; fi
echo "Install host Python 3.12 from your Linux distribution package manager and retry."
exit 1
