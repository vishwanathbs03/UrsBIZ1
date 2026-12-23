"""SQLite only. Make a consistent snapshot or recover into a NEW directory."""
from __future__ import annotations

import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import time

HEAD = "20261219_0003"
TABLES = ("businesses", "ar_invoices", "customer_payments", "ar_payment_allocations",
          "cash_obligations", "cash_opening_balances", "receipt_allocation_events",
          "cash_control_events", "payment_promises")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def regular(path):
    require(not path.is_symlink() and path.is_file() and path.stat().st_size > 0, "Expected a nonempty file.")


def read_only(path, immutable=False):
    regular(path)
    suffix = "?mode=ro&immutable=1" if immutable else "?mode=ro"
    db = sqlite3.connect(path.resolve().as_uri() + suffix, uri=True, timeout=5)
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA query_only=ON")
    return db


def fingerprint(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inspect(path):
    regular(path)
    for ext in ("-wal", "-shm", "-journal"):
        require(not os.path.lexists(str(path) + ext), "Backup must be a standalone database.")
    with closing(read_only(path, True)) as db:
        require(db.execute("PRAGMA integrity_check").fetchall() == [("ok",)], "Integrity check failed.")
        require(db.execute("PRAGMA foreign_key_check").fetchone() is None, "Broken references.")
        require(db.execute("SELECT version_num FROM alembic_version").fetchall() == [(HEAD,)],
                "Review the schema revision before recovery.")
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        require(set(TABLES) <= tables, "Missing core cash tables.")
        counts = {name: db.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0] for name in TABLES}
    return dict(format="ursbiz-sqlite-v1", revision=HEAD, counts=counts,
                bytes=path.stat().st_size, sha256=fingerprint(path))


def snapshot(source, dest):
    # Freeze an online SQLite snapshot, including committed WAL frames.
    regular(source)
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    dbfile = dest / "ursbiz.db"
    deadline = time.monotonic() + 120

    def progress(*_):
        if time.monotonic() > deadline:
            raise TimeoutError("Database busy")

    with closing(read_only(source)) as db, closing(sqlite3.connect(dbfile)) as out:
        db.backup(out, pages=256, progress=progress)
        require(out.execute("PRAGMA journal_mode=DELETE").fetchone()[0] == "delete", "Snapshot incomplete.")
    report = inspect(dbfile)
    with (dest / "MANIFEST.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())
    verify(dest)
    return report


def verify(folder):
    require(folder.is_dir() and not folder.is_symlink(), "Invalid backup directory.")
    manifest = folder / "MANIFEST.json"
    regular(manifest)
    require(manifest.stat().st_size <= 65536, "Invalid manifest.")
    report = json.loads(manifest.read_text(encoding="utf-8"))
    dbfile = folder / "ursbiz.db"
    regular(dbfile)
    require(isinstance(report, dict) and report.get("sha256") == fingerprint(dbfile),
            "Backup checksum mismatch.")
    require(report == inspect(dbfile), "Backup metadata mismatch.")
    return report


def recover(source, dest):
    report = verify(source)
    require(not dest.resolve().is_relative_to(source.resolve()), "Choose a separate destination.")
    dest.mkdir(mode=0o700, parents=True, exist_ok=False)
    target = dest / "ursbiz.db"
    with tempfile.NamedTemporaryFile(dir=dest, delete=False) as tmp:
        staged = Path(tmp.name)
        with (source / "ursbiz.db").open("rb") as stream:
            while chunk := stream.read(1024 * 1024):
                tmp.write(chunk)
        tmp.flush()
        os.fsync(tmp.fileno())
    try:
        require(inspect(staged) == report, "Recovered copy differs.")
        os.link(staged, target)  # atomic publication, fails if target exists
    finally:
        staged.unlink(missing_ok=True)
    require(inspect(target) == report, "Post-recovery check failed.")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("snapshot", "verify", "recover"))
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path, nargs="?")
    args = parser.parse_args()
    if (args.operation == "verify") != (args.destination is None):
        parser.error("snapshot and recover require a new directory. verify takes only a source.")
    try:
        if args.operation == "verify":
            result = verify(args.source)
        else:
            result = (snapshot if args.operation == "snapshot" else recover)(args.source, args.destination)
    except (ValueError, OSError, sqlite3.Error, RecursionError):
        print("Recovery check failed. Check source, manifest, revision, integrity and destination. "
              "Do not use an incomplete output.", file=sys.stderr)
        return 1
    print(args.operation, "verified", result["revision"], result["bytes"], "bytes", result["sha256"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
