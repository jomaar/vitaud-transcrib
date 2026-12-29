#!/bin/sh
set -eu

PROJECT_DIR="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
PYINSTALLER="$PROJECT_DIR/.venv/bin/pyinstaller"

if [ ! -x "$PYINSTALLER" ]; then
	echo "PyInstaller fehlt. Installiere es mit: .venv/bin/pip install pyinstaller" >&2
	exit 1
fi

"$PYINSTALLER" --windowed --name "Vitaud Transcrib" --noconfirm "$PROJECT_DIR/desktop_app.py"
APP="$PROJECT_DIR/dist/Vitaud Transcrib.app"

echo "Created: $APP"
open "$APP"
