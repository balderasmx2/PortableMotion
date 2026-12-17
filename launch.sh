#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  python3 -m venv --system-site-packages --without-pip .venv
fi
if ! .venv/bin/python -B -c 'import cv2,numpy'; then echo 'Install project dependencies first. See README.md'; exit 1; fi
exec .venv/bin/python -B studio.py "$@"
