#!/usr/bin/env bash
# Host-readable SQLite files only. Never guess the database used by a service.
set -euo pipefail
umask 077
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
: "${BACKUP_SRC:?Set BACKUP_SRC to the actual local SQLite file. PostgreSQL needs its own backup.}"
[[ $# -le 1 ]] || exit 2
base="${1:-${BACKUP_DEST:-./backups}}"
dest="${base}/$(date -u +%Y%m%dT%H%M%SZ)-$$"
"${PYTHON:-python3}" "$HERE/sqlite_recovery.py" snapshot "$BACKUP_SRC" "$dest"
printf 'Verified SQLite snapshot in %s\n' "$dest"
