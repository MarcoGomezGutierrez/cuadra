#!/usr/bin/env bash
# Runs from the installed folder: creates the launcher and starts the app (macOS and Linux).
set -euo pipefail
APP="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LAUNCHER="$APP/scripts/cuadra.sh"

if [ "$(uname -s)" = "Darwin" ]; then
  BUNDLE="$HOME/Applications/Cuadra.app"
  mkdir -p "$BUNDLE/Contents/MacOS"
  cat > "$BUNDLE/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>Cuadra</string>
  <key>CFBundleExecutable</key><string>Cuadra</string>
  <key>CFBundleIdentifier</key><string>local.cuadra</string>
  <key>CFBundlePackageType</key><string>APPL</string>
</dict></plist>
PLIST
  printf '#!/bin/bash\nexec "%s" start\n' "$LAUNCHER" > "$BUNDLE/Contents/MacOS/Cuadra"
  chmod +x "$BUNDLE/Contents/MacOS/Cuadra"
  echo "Launcher: $BUNDLE (open it from Launchpad or Spotlight)"
else
  ENTRY="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
  mkdir -p "$ENTRY"
  printf '[Desktop Entry]\nType=Application\nName=Cuadra\nExec=%s start\nTerminal=false\nCategories=Office;\n' "$LAUNCHER" > "$ENTRY/cuadra.desktop"
  echo "Launcher: Cuadra in your applications menu"
fi

bash "$LAUNCHER" start
echo "Ready: http://localhost:8737"
