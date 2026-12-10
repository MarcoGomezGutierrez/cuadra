#!/usr/bin/env bash
# Cuadra installer for macOS and Linux. It is attached to every release, which stamps its version into it.
# Install or update with one command (replace "latest/download" by "download/vX.Y.Z" to pin a version):
#   curl -fsSL https://github.com/<owner>/<repo>/releases/latest/download/get.sh | bash
# It needs nothing installed: the release carries its own Python. Nothing here asks for administrator rights.
# Running it again updates the app. Your data (the "data" folder) is never touched.
set -euo pipefail

VERSION="__VERSION__"
REPO="__REPO__"
BASE="https://github.com/$REPO/releases/download/$VERSION"

case "$VERSION" in
  v[0-9]*) ;;
  *) echo "Download this script from a release, not from the source tree." >&2; exit 1 ;;
esac
for tool in curl tar; do
  command -v "$tool" >/dev/null 2>&1 || { echo "'$tool' was not found. Install it and try again." >&2; exit 1; }
done

case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) TARGET="linux-x64" ;;
  Darwin-arm64) TARGET="macos-arm64" ;;
  Darwin-x86_64) echo "Intel Macs are not supported: the macOS bundle is for Apple Silicon." >&2; exit 1 ;;
  *) echo "Unsupported system: $(uname -s) $(uname -m)" >&2; exit 1 ;;
esac

DIR="${CUADRA_HOME:-$HOME/.local/share/cuadra}"
APP="$DIR/app"

# 1. Stop the running app.
[ -f "$APP/scripts/cuadra.sh" ] && bash "$APP/scripts/cuadra.sh" stop || true

# 2. Leftovers of the old Docker version: stop its containers (the data volume is kept) and set its files aside.
if [ -f "$DIR/docker-compose.yml" ]; then
  if command -v docker >/dev/null 2>&1; then (cd "$DIR" && docker compose down >/dev/null 2>&1) || true; fi
  mkdir -p "$DIR/old-docker"
  for name in docker-compose.yml install.cmd backup.cmd README.md scripts VERSION .env; do
    [ -e "$DIR/$name" ] && mv "$DIR/$name" "$DIR/old-docker/" || true
  done
  echo "The old Docker files were moved to $DIR/old-docker"
fi

# 3. Download this release and replace the app folder.
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
echo "Downloading Cuadra $VERSION ..."
curl -fsSL "$BASE/cuadra-$TARGET.tar.gz" -o "$TMP/cuadra.tar.gz"
mkdir -p "$TMP/files" "$DIR"
tar -xzf "$TMP/cuadra.tar.gz" -C "$TMP/files"
rm -rf "$APP"
mv "$TMP/files" "$APP"
echo "Installed in $DIR"

# 4. Launcher and start.
exec bash "$APP/scripts/install.sh"
