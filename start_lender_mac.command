#!/bin/bash
# Finds Python 3.11 or newer, sets up the app once, then starts it.
cd "$(dirname "$0")" || exit 1
good() { "$1" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; }
if ! good .venv/bin/python; then
  found=""
  for p in /usr/local/bin/python3 /opt/homebrew/bin/python3 /Library/Frameworks/Python.framework/Versions/3.*/bin/python3 python3; do
    if good "$p"; then found="$p"; break; fi
  done
  if [ -z "$found" ]; then
    echo "Python 3.11 or newer was not found. Install it from https://www.python.org/downloads/ and start this again."
    exit 1
  fi
  echo "Setting up with $("$found" --version). This takes a few minutes the first time."
  "$found" -m venv --clear .venv || exit 1
fi
.venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt && .venv/bin/python -m streamlit run lender_app.py
