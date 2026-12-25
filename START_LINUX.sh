#!/bin/sh
cd "$(dirname "$0")"
python3 -m venv .venv || exit 1
.venv/bin/python -m pip install -r requirements.txt || exit 1
echo "Open http://127.0.0.1:8765"
exec .venv/bin/python server.py
