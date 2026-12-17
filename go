#!/bin/bash
set -eu
cd -- "$(dirname "$0")"
if [[ ${1-} != scan && ${2-} != render ]]; then
  exec /usr/bin/python3 -I -S -B motion.py "$@"
fi
exec .venv/bin/python -B motion.py "$@"
