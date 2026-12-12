#!/bin/sh
# Mac: crea dist/UniversalMigrationTool.app  ·  Linux: crea dist/Universal Migration Tool (file unico)
cd "$(dirname "$0")" || exit 1
PY=$(command -v python3 || command -v python) || { echo "Installa Python 3"; exit 1; }
[ -d .venv-build ] || "$PY" -m venv .venv-build || exit 1
.venv-build/bin/python -m pip install -q --upgrade pip
.venv-build/bin/python -m pip install -q -r requirements.txt pyinstaller || exit 1
.venv-build/bin/python -m PyInstaller --noconfirm --log-level WARN --workpath build/tmp build/umt.spec || exit 1
echo "Fatto: $(pwd)/dist"
