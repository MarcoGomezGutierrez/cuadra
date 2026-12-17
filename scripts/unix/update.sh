#!/usr/bin/env bash
# Replaces the installed app with the already verified files in app.new, and goes back to the old version if the new one
# does not answer. Usage: update.sh <install dir> <new version> <port>
# The app starts this from a private copy, because it replaces the folder it lives in. It never touches data/ except
# for the backup and the log. Everything it does goes to data/update.log; the last line says how it ended (RESULT ok|failed).
set -uo pipefail

DIR="${1:?install dir}"; VERSION="${2:?version}"; PORT="${3:-8737}"
APP="$DIR/app"; NEW="$DIR/app.new"; OLD="$DIR/app.old"; DATA="$DIR/data"; LOG="$DATA/update.log"
export CUADRA_PORT="$PORT" CUADRA_NO_OPEN=1
mkdir -p "$DATA"

log() { echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) $*" >> "$LOG"; }
health() { curl -fs --max-time 2 "http://127.0.0.1:$PORT/api/health" 2>/dev/null; }
running_version() { health | sed -n 's/.*"version":"\([^"]*\)".*/\1/p'; }
wait_stopped() { for _ in $(seq 1 30); do health >/dev/null || return 0; sleep 1; done; return 1; }
wait_version() { for _ in $(seq 1 30); do [ "$(running_version)" = "$1" ] && return 0; sleep 1; done; return 1; }

# Puts the old version back (when it was moved away) and starts it, then reports the failure.
abort() {
  log "$1"
  if [ -d "$OLD" ]; then
    bash "$APP/scripts/cuadra.sh" stop >> "$LOG" 2>&1 || true
    rm -rf "$APP"
    mv "$OLD" "$APP"
  fi
  rm -rf "$NEW"
  bash "$APP/scripts/cuadra.sh" start >> "$LOG" 2>&1 || true
  log "RESULT failed $VERSION $1"
  exit 1
}

log "updating to $VERSION"
[ -d "$NEW" ] || { log "RESULT failed $VERSION app.new is missing"; exit 1; }
sleep 2  # let the app finish answering the web page that asked for the update

bash "$APP/scripts/cuadra.sh" stop >> "$LOG" 2>&1
wait_stopped || abort "the running app did not stop"
bash "$APP/scripts/backup.sh" >> "$LOG" 2>&1 || abort "the backup of the database failed"

rm -rf "$OLD"
mv "$APP" "$OLD" || abort "could not move the old version away"
mv "$NEW" "$APP" || abort "could not put the new version in place"

bash "$APP/scripts/cuadra.sh" start >> "$LOG" 2>&1 || abort "the new version did not start"
wait_version "$VERSION" || abort "the new version did not answer as $VERSION"

rm -rf "$OLD"
log "RESULT ok $VERSION"
