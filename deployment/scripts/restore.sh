#!/usr/bin/env bash
# Verify by default. Restore only to a new directory, never over a live DB.
set -euo pipefail
umask 077
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ $# -eq 1 || ( $# -eq 2 && "${2:-}" == "--dry-run" ) ]]; then
    exec "${PYTHON:-python3}" "$HERE/sqlite_recovery.py" verify "$1"
elif [[ $# -eq 3 && "$2" == "--confirm" ]]; then
    exec "${PYTHON:-python3}" "$HERE/sqlite_recovery.py" recover "$1" "$3"
fi
echo 'Usage: restore.sh BACKUP_DIR [--dry-run | --confirm NEW_DIRECTORY]' >&2
exit 2
