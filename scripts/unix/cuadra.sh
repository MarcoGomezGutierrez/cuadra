#!/usr/bin/env bash
# Starts Cuadra (if it is not running) and opens it. Usage: cuadra.sh [start|stop]
set -uo pipefail

APP="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"  # app/: Python, code and web (replaced on update)
DATA="$(dirname "$APP")/data"                           # data/: database, key and backups (never touched)
PORT="${CUADRA_PORT:-8737}"
URL="http://127.0.0.1:$PORT"  # not "localhost": it can be slow or fail over IPv6 on some machines

# 0 = this version of Cuadra answers; 1 = nothing answers; 2 = something else uses the port.
status() {
  local reply
  reply="$(curl -fs --max-time 2 "$URL/api/health" 2>/dev/null)" || return 1
  case "$reply" in *'"schema"'*) return 0 ;; *) return 2 ;; esac
}

start() {
  status; case $? in
    0) return 0 ;;
    2) echo "Port $PORT is used by another Cuadra version (the Docker one). Stop it with 'docker compose down' in its folder." >&2; exit 1 ;;
  esac
  mkdir -p "$DATA"
  DATA_DIR="$DATA" WEB_DIR="$APP/web" nohup "$APP/python/bin/python3" -m uvicorn app.main:app \
    --host 127.0.0.1 --port "$PORT" --app-dir "$APP/backend" >> "$DATA/cuadra.log" 2>&1 &
  echo $! > "$DATA/cuadra.pid"
  for _ in $(seq 1 60); do
    status && return 0
    sleep 1
  done
  echo "The app did not start. Check $DATA/cuadra.log" >&2
  exit 1
}

stop() {
  if [ -f "$DATA/cuadra.pid" ]; then
    kill "$(cat "$DATA/cuadra.pid")" 2>/dev/null || true
    rm -f "$DATA/cuadra.pid"
  fi
  echo "Cuadra stopped."
}

open_app() {
  [ -n "${CUADRA_NO_OPEN:-}" ] && return 0
  if [ "$(uname -s)" = "Darwin" ]; then
    open "$URL"
  else
    for browser in google-chrome chromium chromium-browser microsoft-edge; do
      if command -v "$browser" >/dev/null 2>&1; then "$browser" "--app=$URL" >/dev/null 2>&1 & return 0; fi
    done
    xdg-open "$URL" >/dev/null 2>&1 || true
  fi
}

case "${1:-start}" in
  start) start; open_app ;;
  stop) stop ;;
  *) echo "Usage: cuadra.sh [start|stop]" >&2; exit 1 ;;
esac
