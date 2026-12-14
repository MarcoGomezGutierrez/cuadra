#!/usr/bin/env bash
# Backup of the database in data/backups.
set -euo pipefail
APP="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$APP/backend"
DATA_DIR="$(dirname "$APP")/data" "$APP/python/bin/python3" -m app.database.backup
