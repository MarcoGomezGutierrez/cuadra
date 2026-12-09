#!/usr/bin/env bash
# Cuadra installer for macOS and Linux. It is attached to every release, which stamps its version into it.
# Install or update with one command (replace "latest/download" by "download/vX.Y.Z" to pin a version):
#   curl -fsSL https://github.com/<owner>/<repo>/releases/latest/download/get.sh | bash
# It downloads the files of that release, installs them in ~/.local/share/cuadra and starts the app.
# Running it again updates the app. Your data and your .env file are kept.
set -euo pipefail

VERSION="__VERSION__"
REPO="__REPO__"
BASE="https://github.com/$REPO/releases/download/$VERSION"

case "$VERSION" in
  v[0-9]*) ;;
  *) echo "Download this script from a release, not from the source tree." >&2; exit 1 ;;
esac
for tool in docker curl tar; do
  command -v "$tool" >/dev/null 2>&1 || { echo "'$tool' was not found. Install it and try again." >&2; exit 1; }
done

DIR="${CUADRA_HOME:-$HOME/.local/share/cuadra}"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "Downloading Cuadra $VERSION ..."
curl -fsSL "$BASE/cuadra.tar.gz" -o "$TMP/cuadra.tar.gz"
mkdir -p "$TMP/files" "$DIR"
tar -xzf "$TMP/cuadra.tar.gz" -C "$TMP/files"
rm -rf "$DIR/scripts"
cp -R "$TMP/files/." "$DIR/"
echo "Installed in $DIR"

exec bash "$DIR/scripts/install.sh"
