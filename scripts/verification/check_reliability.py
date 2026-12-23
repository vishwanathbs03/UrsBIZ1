"""Portable isolated checks. Temporary synthetic DB, mocked responses, no server or Docker."""
from contextlib import closing, redirect_stdout
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "deployment/scripts"))
import sqlite_recovery as recovery
import healthcheck


class Recovery(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix="UrsBiz recovery ")
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.source = self.root / "synthetic file.db"
        self.dest = self.root / "backup"
        self.db = sqlite3.connect(self.source)
        self.addCleanup(self.db.close)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA wal_autocheckpoint=0")
        self.db.execute("create table alembic_version (version_num text)")
        self.db.execute("insert into alembic_version values (?)", (recovery.HEAD,))
        for name in recovery.TABLES:
            self.db.execute(f"create table {name} (id integer primary key)")
        self.db.commit()
        self.db.execute("insert into businesses values (1)")
        self.db.commit()

    def snapshot(self):
        return recovery.snapshot(self.source, self.dest)

    def test_wal_included_and_uncommitted_excluded(self):
        self.db.execute("insert into businesses values (2)")
        self.assertEqual(self.snapshot()["counts"]["businesses"], 1)
        self.db.rollback()
        self.assertEqual(self.db.execute("select count(*) from businesses").fetchone(), (1,))

    def test_verified_copy(self):
        report = self.snapshot()
        self.assertEqual(recovery.verify(self.dest), report)
        new = self.root / "restored db"
        self.assertEqual(recovery.recover(self.dest, new), report)
        with closing(sqlite3.connect(new/"ursbiz.db")) as db:
            self.assertEqual(db.execute("select id from businesses").fetchall(), [(1,)])

    def test_existing_backup(self):
        self.snapshot()
        with self.assertRaises(FileExistsError):
            self.snapshot()

    def test_existing_destination_is_untouched(self):
        self.snapshot()
        folder = self.root / "existing"
        folder.mkdir()
        (folder/"ursbiz.db").write_bytes(b"original")
        with self.assertRaises(FileExistsError):
            recovery.recover(self.dest, folder)
        self.assertEqual((folder/"ursbiz.db").read_bytes(), b"original")

    def test_missing_source(self):
        path = self.root/"missing.db"
        with self.assertRaises(ValueError):
            recovery.snapshot(path, self.dest)
        self.assertFalse(path.exists())

    def test_corrupt_copy(self):
        self.snapshot()
        (self.dest/"ursbiz.db").write_bytes(b"incomplete")
        with self.assertRaises(ValueError):
            recovery.recover(self.dest, self.root/"other")
        self.assertFalse((self.root/"other").exists())

    def test_manifest_required(self):
        self.snapshot()
        (self.dest/"MANIFEST.json").unlink()
        with self.assertRaises(ValueError):
            recovery.verify(self.dest)

    def test_wrong_metadata(self):
        self.snapshot()
        path = self.dest/"MANIFEST.json"
        report = json.loads(path.read_text())
        report["counts"]["businesses"] = 2
        path.write_text(json.dumps(report))
        with self.assertRaises(ValueError):
            recovery.verify(self.dest)

    def test_stale_schema(self):
        self.db.execute("update alembic_version set version_num='old'")
        self.db.commit()
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_missing_table(self):
        self.db.execute("drop table cash_obligations")
        self.db.commit()
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_orphan_rows(self):
        self.db.execute("create table extra(b integer references businesses(id))")
        self.db.execute("insert into extra values(10)")
        self.db.commit()
        with self.assertRaises(ValueError):
            self.snapshot()

    def test_sidecars(self):
        self.snapshot()
        (self.dest/"ursbiz.db-wal").write_bytes(b"stale")
        with self.assertRaises(ValueError):
            recovery.verify(self.dest)

    def test_nested_destination(self):
        self.snapshot()
        with self.assertRaises(ValueError):
            recovery.recover(self.dest, self.dest/"nested")


class Health(unittest.TestCase):
    def run_case(self, *, code=200, change=None, raw=None, direct=False):
        ready = dict(ready=True, database=True, knowledge=True, ai=True, degraded=False,
                     migrations=True, expected_head="r1", current_revision="r1", missing_tables=[])
        ready.update(change or {})
        paths = []
        def response():
            path = paths[-1]
            obj = MagicMock()
            obj.status = code if path.endswith("ready") else 200
            obj.headers.get_content_type.return_value = "text/html" if path == "/" else "application/json"
            obj.read.return_value = (b"x" if path == "/" else b'{"status":"alive"}' if path.endswith("live")
                                     else raw if raw is not None else json.dumps(ready).encode())
            return obj
        out = io.StringIO()
        env = {"BACKEND_URL": "http://localhost:8001"} if direct else {}
        with patch.object(healthcheck.http.client, "HTTPConnection") as client, patch.dict(os.environ, env, clear=True), \
                patch.object(sys, "argv", ["healthcheck.py"]), redirect_stdout(out):
            client.return_value.request.side_effect = lambda method, path, **kw: paths.append(path)
            client.return_value.getresponse.side_effect = response
            result = healthcheck.main()
        self.assertEqual(paths.count("/health/ready"), 2 if direct else 1)
        self.assertNotIn("sensitive", out.getvalue())
        return result, out.getvalue()

    def test_healthy(self):
        self.assertEqual(self.run_case(direct=True)[0], 0)

    def test_degraded_ai_is_visible(self):
        result, text = self.run_case(change={"ai": False, "degraded": True})
        self.assertEqual(result, 0)
        self.assertIn("WARN", text)

    def test_down_database(self):
        self.assertEqual(self.run_case(change={"database":False})[0], 1)

    def test_pending_revision(self):
        self.assertEqual(self.run_case(change={"current_revision":"old"})[0], 1)

    def test_missing_tables(self):
        self.assertEqual(self.run_case(change={"missing_tables":["x"]})[0], 1)

    def test_error_body_hidden(self):
        self.assertEqual(self.run_case(code=503, raw=b"sensitive")[0], 1)

    def test_html_fallback(self):
        self.assertEqual(self.run_case(raw=b"<html>sensitive</html>")[0], 1)

    def test_partial_json(self):
        self.assertEqual(self.run_case(raw=b'{"ready":true}')[0], 1)

    def test_redirect(self):
        self.assertEqual(self.run_case(code=302)[0], 1)


if __name__ == "__main__":
    unittest.main()
