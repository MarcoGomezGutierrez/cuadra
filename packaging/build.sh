#!/usr/bin/env bash
# Builds the self-contained bundle (own Python + code + web) for one target.
# Usage: packaging/build.sh <windows-x64|macos-arm64|macos-x64|linux-x64> [output dir]
# Needs: bash, curl, tar, sha256sum, zip (Windows only), python3.13 with pip, and the built web in frontend/dist.
# Dependencies are downloaded as wheels for the TARGET system, so one Linux machine builds every bundle.
set -euo pipefail

TARGET="${1:?target required}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
mkdir -p "${2:-dist}"
OUT="$(cd "${2:-dist}" && pwd)"  # absolute: the archive step runs in another folder

# Self-contained Python (python-build-standalone). Pinned by version and SHA-256.
PBS_TAG="20261208"
PY="3.13.18"
case "$TARGET" in
  windows-x64) TRIPLE="x86_64-pc-windows-msvc";   SHA="6d098792842b513c60c6e96f087257553cc705b9e06e8d7a200e10021eaf1c05"; SITE="python/Lib/site-packages" ;;
  macos-arm64) TRIPLE="aarch64-apple-darwin";     SHA="84822e190b61355cb221ae0f376a29e386f0017e908876914c6bc0a15886b45a"; SITE="python/lib/python3.13/site-packages" ;;
  macos-x64)   TRIPLE="x86_64-apple-darwin";      SHA="6680a3d717b40d522eb4b5bc3ee564b12d78e1b9dfb4a04630d8f158640aa1d0"; SITE="python/lib/python3.13/site-packages" ;;
  linux-x64)   TRIPLE="x86_64-unknown-linux-gnu"; SHA="7bbc44ee15a9fc40f164506682064d1014695a9cbec99e3c1cba7ae7e37a2f4b"; SITE="python/lib/python3.13/site-packages" ;;
  *) echo "Unknown target: $TARGET" >&2; exit 1 ;;
esac

# Wheel platform tags pip may pick for the target.
platforms() {
  case "$TARGET" in
    windows-x64) echo "win_amd64" ;;
    linux-x64)
      echo "manylinux2014_x86_64"
      for v in $(seq 17 39); do echo "manylinux_2_${v}_x86_64"; done ;;
    macos-arm64)
      for v in 11 12 13 14 15; do echo "macosx_${v}_0_arm64"; echo "macosx_${v}_0_universal2"; done
      echo "macosx_10_9_universal2"; echo "macosx_10_13_universal2" ;;
    macos-x64)
      for v in 9 10 11 12 13 14 15; do echo "macosx_10_${v}_x86_64"; echo "macosx_10_${v}_universal2"; done
      for v in 11 12 13 14 15; do echo "macosx_${v}_0_x86_64"; echo "macosx_${v}_0_universal2"; done ;;
  esac
}

[ -f "$ROOT/frontend/dist/index.html" ] || { echo "Build the web first: frontend/dist is missing." >&2; exit 1; }

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
STAGE="$WORK/cuadra"
mkdir -p "$STAGE"

echo "== Python $PY for $TARGET"
curl -fsSL -o "$WORK/python.tar.gz" \
  "https://github.com/astral-sh/python-build-standalone/releases/download/$PBS_TAG/cpython-$PY+$PBS_TAG-$TRIPLE-install_only_stripped.tar.gz"
echo "$SHA  $WORK/python.tar.gz" | sha256sum -c -
tar -xzf "$WORK/python.tar.gz" -C "$STAGE"

echo "== Dependencies"
PLATFORM_FLAGS=()
while read -r tag; do PLATFORM_FLAGS+=(--platform "$tag"); done < <(platforms)
python3 -m pip install --quiet --no-cache-dir --target "$STAGE/$SITE" --only-binary=:all: \
  --python-version 3.13 --implementation cp --abi cp313 "${PLATFORM_FLAGS[@]}" \
  -r "$ROOT/backend/requirements.txt"

echo "== Code, web and scripts"
mkdir -p "$STAGE/backend"
cp -r "$ROOT/backend/app" "$STAGE/backend/app"
find "$STAGE/backend" -name __pycache__ -type d -prune -exec rm -rf {} +
cp -r "$ROOT/frontend/dist" "$STAGE/web"
case "$TARGET" in
  windows-x64) cp -r "$ROOT/scripts/windows" "$STAGE/scripts" ;;
  *) cp -r "$ROOT/scripts/unix" "$STAGE/scripts"; chmod +x "$STAGE"/scripts/*.sh ;;
esac
echo "${VERSION:-dev}" > "$STAGE/VERSION"

echo "== Archive"
case "$TARGET" in
  windows-x64) (cd "$STAGE" && zip -qr "$OUT/cuadra-$TARGET.zip" .) ;;
  *) tar -C "$STAGE" -czf "$OUT/cuadra-$TARGET.tar.gz" . ;;
esac
ls -lh "$OUT"/cuadra-$TARGET.*
