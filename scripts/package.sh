#!/bin/sh
# Build dist/homm3.alfredworkflow from workflow/
set -eu
cd "$(dirname "$0")/.."
python3 scripts/build_data.py
mkdir -p dist
rm -f dist/homm3.alfredworkflow
cd workflow
zip -qr ../dist/homm3.alfredworkflow . -x '*.DS_Store' prefs.plist
echo "Wrote dist/homm3.alfredworkflow"
