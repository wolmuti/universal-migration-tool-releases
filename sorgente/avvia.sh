#!/bin/sh
# Avvia Universal Migration Tool su macOS o Linux senza compilarlo (serve Python 3.10+).
cd "$(dirname "$0")" || exit 1
PY=$(command -v python3 || command -v python) || { echo "Installa Python 3 (Mac: https://www.python.org/downloads/ – Linux: sudo apt install python3 python3-venv)"; exit 1; }
if [ ! -f .venv/pronto.txt ]; then
  echo "Preparazione al primo avvio…"
  "$PY" -m venv .venv && .venv/bin/python -m pip install -q --upgrade pip \
    && .venv/bin/python -m pip install -q -r requirements.txt && echo ok > .venv/pronto.txt || exit 1
fi
exec .venv/bin/python -m umt "$@"
