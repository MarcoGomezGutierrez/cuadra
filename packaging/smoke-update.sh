#!/usr/bin/env bash
# Smoke test of the updater on Linux and macOS: installs a built bundle, updates it to a "new" copy of itself and checks the
# new version answers, nothing in data/ was lost and a backup was made; then updates to a broken copy and checks the old
# version came back. Usage: smoke-update.sh <cuadra-linux-x64.tar.gz | cuadra-macos-arm64.tar.gz>
set -euo pipefail

BUNDLE="$(cd "$(dirname "${1:?bundle}")" && pwd)/$(basename "$1")"
PORT=18737
ROOT="$(mktemp -d)"
APP="$ROOT/app"; DATA="$ROOT/data"; LOG="$DATA/update.log"
export CUADRA_PORT="$PORT" CUADRA_NO_OPEN=1

cleanup() { bash "$APP/scripts/cuadra.sh" stop >/dev/null 2>&1 || true; rm -rf "$ROOT"; }
trap cleanup EXIT

version() { curl -fs --max-time 3 "http://127.0.0.1:$PORT/api/health" 2>/dev/null | sed -n 's/.*"version":"\([^"]*\)".*/\1/p' || true; }
check() { if eval "$2"; then echo "ok: $1"; else echo "FAILED: $1" >&2; exit 1; fi; }

# A new copy of the installed app, as the app would leave it in app.new.
candidate() {
  rm -rf "$ROOT/app.new"
  cp -a "$APP" "$ROOT/app.new"
  echo "$1" > "$ROOT/app.new/VERSION"
  [ "${2:-}" = broken ] && echo 'this is not python (' > "$ROOT/app.new/backend/app/main.py"
  return 0
}

# The updater runs from a private copy, like the app does.
run_updater() {
  mkdir -p "$ROOT/private"
  cp "$APP/scripts/update.sh" "$ROOT/private/update.sh"
  bash "$ROOT/private/update.sh" "$ROOT" "$1" "$PORT"
}

mkdir -p "$APP"
tar -xzf "$BUNDLE" -C "$APP"
echo "0.0.1" > "$APP/VERSION"   # bundles built on a pull request carry no valid version
bash "$APP/scripts/cuadra.sh" start
check "the installed version answers as 0.0.1" '[ "$(version)" = "0.0.1" ]'
echo "my data" > "$DATA/keep.txt"

candidate 0.0.2
run_updater 0.0.2
check "the new version answers as 0.0.2" '[ "$(version)" = "0.0.2" ]'
check "app.old is gone" '[ ! -e "$ROOT/app.old" ]'
check "app.new is gone" '[ ! -e "$ROOT/app.new" ]'
check "data was not touched" '[ "$(cat "$DATA/keep.txt")" = "my data" ]'
check "a backup of the database was made" '[ -n "$(ls -A "$DATA/backups" 2>/dev/null)" ]'
check "the log says it worked" 'tail -n 1 "$LOG" | grep -q "RESULT ok 0.0.2$"'

candidate 0.0.3 broken
run_updater 0.0.3 || true
check "a broken update goes back to the old version" '[ "$(version)" = "0.0.2" ]'
check "app.old is gone after the rollback" '[ ! -e "$ROOT/app.old" ]'
check "the broken files are gone" '[ ! -e "$ROOT/app.new" ]'
check "data was not touched by the failed update" '[ "$(cat "$DATA/keep.txt")" = "my data" ]'
check "the log says it failed" 'tail -n 1 "$LOG" | grep -q "RESULT failed 0.0.3 "'
echo "Update smoke test passed."
