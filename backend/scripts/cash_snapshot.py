"""Back up a local UrsBiz SQLite test database and verify a separate restore.

Run with SOURCE DESTINATION. Never run against live accounts. This copies the
whole local database, including non-cash tables. It does not encrypt the copy.
"""
from __future__ import annotations

import argparse
from contextlib import closing
import hashlib
import os
from pathlib import Path
import sqlite3
import tempfile

TABLES = ("cash_opening_balances", "ar_invoices", "customer_payments",
          "cash_obligations", "cash_control_events", "cash_buyer_links")


def inspect(db: sqlite3.Connection) -> dict[str, int]:
    db.execute("PRAGMA trusted_schema=OFF")
    if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("Integrity check failed.")
    if db.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("Foreign key check failed.")
    names = {r[0] for r in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
    if not set(TABLES[:4]).issubset(names):
        raise ValueError("Select a migrated UrsBiz cash database.")
    return {table: db.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
            for table in TABLES if table in names}


def backup_and_check(source: Path, destination: Path) -> str:
    raw = source.resolve(strict=True)
    if not raw.is_file() or not raw.stat().st_size:
        raise ValueError("Provide a non-empty local SQLite file.")
    for suffix in ("-wal", "-shm", "-journal"):
        if os.path.lexists(str(destination) + suffix):
            raise ValueError("Choose a fresh filename without SQLite sidecars.")
    with closing(sqlite3.connect(raw.as_uri() + "?mode=ro", uri=True)) as original:
        original.execute("PRAGMA trusted_schema=OFF")
        original.execute("BEGIN")
        counts = inspect(original)
        # Exclusive creation keeps an earlier backup or the source intact.
        fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(fd)
        try:
            with closing(sqlite3.connect(destination)) as saved:
                original.backup(saved)
                if inspect(saved) != counts:
                    raise ValueError("Backup table counts differ.")
            with tempfile.TemporaryDirectory(prefix="ursbiz-restore-") as directory:
                restore = Path(directory) / "restored.db"
                with closing(sqlite3.connect(destination.resolve().as_uri() + "?mode=ro", uri=True)) as saved, \
                        closing(sqlite3.connect(restore)) as restored:
                    saved.backup(restored)
                    if inspect(restored) != counts:
                        raise ValueError("Restored table counts differ.")
            with destination.open("rb") as handle:
                return hashlib.file_digest(handle, "sha256").hexdigest()
        except BaseException:
            destination.unlink(missing_ok=True)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    try:
        digest = backup_and_check(args.source, args.destination)
    except (ValueError, OSError, sqlite3.Error) as exc:
        raise SystemExit(f"Backup stopped. {exc}") from exc
    print("Verified separate SQLite restore, integrity, foreign keys and cash table counts.")
    print("Backup SHA-256", digest)
