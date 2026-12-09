#!/usr/bin/env bash
# Installs or updates Cuadra from this folder (macOS and Linux). Works from a clone and from a release.
# Usage: scripts/install.sh [--build]   (--build builds the images from the source instead of downloading them)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
URL="http://localhost:8737"
BUILD=0
[ "${1:-}" = "--build" ] && BUILD=1
cd "$ROOT"

command -v docker >/dev/null 2>&1 || { echo "Docker was not found. Install Docker first." >&2; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "Docker Compose v2 is required." >&2; exit 1; }
docker info >/dev/null 2>&1 || { echo "Docker is not running. Start it and try again." >&2; exit 1; }

secret() {
  if command -v openssl >/dev/null 2>&1; then openssl rand -hex 32
  else head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n'; fi
}

# Secrets are created once and kept: without them the stored data cannot be read again.
if [ ! -f .env ]; then
  printf 'POSTGRES_PASSWORD=%s\nAPP_SECRET_KEY=%s\n' "$(secret)" "$(secret)" > .env
  chmod 600 .env
fi

# A release carries a VERSION file: pin the images to it so they match these files.
if [ -f VERSION ]; then
  { grep -v '^CUADRA_VERSION=' .env || true; printf 'CUADRA_VERSION=%s\n' "$(tr -d '[:space:]' < VERSION)"; } > .env.tmp
  mv .env.tmp .env
  chmod 600 .env
fi

if [ "$BUILD" = 1 ]; then
  docker compose up -d --build
elif docker compose pull --quiet 2>/dev/null; then
  docker compose up -d --no-build
elif [ -d backend ]; then
  echo "The images could not be downloaded; building them locally."
  docker compose up -d --build
else
  echo "The images could not be downloaded. Check your connection and try again." >&2
  exit 1
fi

printf 'Waiting for the app'
for _ in $(seq 1 60); do
  if curl -fs "$URL/api/health" >/dev/null 2>&1; then
    echo
    echo "Ready: $URL"
    (command -v open >/dev/null 2>&1 && open "$URL") || (command -v xdg-open >/dev/null 2>&1 && xdg-open "$URL") || true
    exit 0
  fi
  printf '.'
  sleep 2
done
echo
echo "The app did not start. Run 'docker compose logs' in $ROOT." >&2
exit 1
