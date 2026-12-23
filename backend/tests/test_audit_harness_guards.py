"""Offline tests for the test harness. Run this file directly with Python 3.12."""
from __future__ import annotations

import ast
from contextlib import redirect_stdout
from decimal import Decimal
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import xml.etree.ElementTree as ET

import run_wave11_matrix as runner
from wave11_test_support import preserve_revision, require_revision
from wave11_evidence import read_report, reference, require_suite
from wave11_test_support import audit_urls, check_identity, completed, isolate_job, verify_retry

TESTS = Path(__file__).resolve().parent
TARGET = "backend/tests/test_wave11_matrix_runner.py"
ROWS = [k for k in reference() if k.startswith("tests/test_wave11_matrix_runner.py::")]


def report(path, ids, outcome="passed"):
    suite = ET.Element("testsuite", tests=str(len(ids)))
    for i, key in enumerate(ids):
        file, *classes, name = key.split("::")
        module = file.removesuffix(".py").replace("/", ".")
        klass = ".".join(["backend", module, *classes])
        case = ET.SubElement(suite, "testcase", classname=klass, name=name)
        if i == 0 and outcome != "passed":
            ET.SubElement(case, outcome)
    ET.ElementTree(suite).write(path, encoding="utf-8")


class Evidence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.path = self.folder / "example.xml"

    def child(self, ids, summary="==== 5 passed in 0.1s ====", rc=0, outcome="passed"):
        def fake(cmd, cwd, env, log):
            self.assertIn("--junitxml", cmd)
            if ids is not None:
                report(Path(cmd[cmd.index("--junitxml")+1]), ids, outcome)
            return rc, 0.1, summary
        with patch.object(runner, "_run_subprocess", side_effect=fake):
            return runner._run_pytest_step("unit", TARGET, 5439, "postgres", self.folder, self.folder)

    def test_complete_run(self):
        self.assertEqual(self.child(ROWS).status, "PASS")

    def test_zero_exit_skipped_child_is_failed(self):
        row = self.child(ROWS, "==== 4 passed, 1 skipped in 1s ====", outcome="skipped")
        verdict = runner.evaluate_run_result({"unit":row}, ["unit"])
        self.assertEqual(row.status, "FAIL")
        self.assertEqual(row.exit_code, 0)
        self.assertEqual(verdict["overall_exit_code"], 1)

    def test_missing_or_stale_xml(self):
        self.assertEqual(self.child(ROWS).status, "PASS")
        self.assertEqual(self.child(None).status, "FAIL")

    def test_malformed_or_empty_xml(self):
        for raw in ("", "<testsuite/>", "<testsuites>", "<!DOCTYPE testsuite><testsuite/>"):
            self.path.write_text(raw, encoding="utf-8")
            with self.assertRaises(ValueError):
                read_report(self.path)

    def test_missing_case_even_if_count_is_equal(self):
        self.assertEqual(self.child([*ROWS[1:],ROWS[0]+"_replacement"]).status, "FAIL")

    def test_duplicate_case(self):
        self.assertEqual(self.child([*ROWS[1:],ROWS[-1]]).status, "FAIL")

    def test_unexpected_module(self):
        row = self.child([*ROWS,"tests/other.py::test_new"], "==== 6 passed in 0.1s ====")
        self.assertEqual(row.status, "FAIL")

    def test_new_passing_case_does_not_erase_old_ids(self):
        self.assertEqual(self.child([*ROWS,ROWS[0]+"_new"], "==== 6 passed in 0.1s ====").status, "PASS")

    def test_bad_xml_outcome(self):
        for outcome in ("failure","error","skipped","unknown"):
            self.assertEqual(self.child(ROWS,outcome=outcome).status,"FAIL")

    def test_inconsistent_counts(self):
        report(self.path,ROWS)
        self.path.write_text(self.path.read_text().replace('tests="5"','tests="4"'))
        with self.assertRaises(ValueError):
            require_suite(self.path,TARGET,{"passed":5})

    def test_missing_or_incomplete_summary(self):
        for text in ("", "==== 1 passed in 0.1s ====", "==== 5 passed, 2 deselected in 0.1s ====",
                     "==== 5 passed, 1 xpassed in 0.1s ===="):
            self.assertEqual(self.child(ROWS,text).status,"FAIL")

    def test_child_failure_preserved(self):
        result = self.child(ROWS,rc=4)
        self.assertEqual((result.status,result.exit_code),("FAIL",4))

    def test_ids_are_still_represented(self):
        cases = reference()
        modules = {target.removeprefix("backend/") for _,target in runner.SUITES}
        self.assertEqual(modules,{k.split("::")[0] for k in cases})
        self.assertEqual(len(modules),6)
        self.assertEqual(len(cases),94)
        names = {}
        for name in modules:
            tree = ast.parse((TESTS.parent/name).read_bytes())
            names[name] = {x.name for x in ast.walk(tree) if isinstance(x,ast.FunctionDef)}
        for key in cases:
            module = key.split("::")[0]
            self.assertIn(key.split("::")[-1].split("[")[0], names[module])
        ids = (TESTS.parents[1]/"docs/pilot/worker-review/failures.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(set(ids), {key for key,value in cases.items() if value=="failure"})

    def test_no_empty_or_unknown_matrix(self):
        for modes,port in [([],5439),(["typo"],5439),(["fresh","fresh"],5439),(["fresh"],5432)]:
            with self.assertRaises(ValueError):
                runner._validate_plan(modes,port)
        self.assertEqual(runner.evaluate_run_result({},[])["overall_exit_code"],1)

    def test_dry_run_only_lists_all_suites(self):
        with patch.object(runner,"run_matrix",side_effect=AssertionError), redirect_stdout(io.StringIO()) as s:
            self.assertEqual(runner.main(["--dry-run-plan","--modes","fresh"]),0)
        self.assertEqual(len(json.loads(s.getvalue())["suites"]),6)


class Isolation(unittest.TestCase):
    def setUp(self):
        self.urls=runner._make_pytest_env(5439,"ursbiz_w11_fresh",Path("temp"))

    def test_missing_urls_do_not_probe(self):
        self.assertEqual(audit_urls({}), ("","",""))

    def test_same_disposable_loopback_triplet(self):
        self.assertEqual(len(set(audit_urls(self.urls))),3)

    def test_partial_remote_mismatched_or_wrong_role(self):
        for replacement in ("","postgresql://postgres@127.0.0.1:5439/ursbiz_w11_fresh",
                            "postgresql://ursbiz_app@127.0.0.1:5432/ursbiz_w11_fresh",
                            "postgresql://ursbiz_app@127.0.0.1:5440/ursbiz_w11_fresh",
                            "postgresql://ursbiz_app@127.0.0.1:5439/ursbiz_other",
                            "postgresql://ursbiz_app@127.0.0.1:5439/ursbiz_w11_fresh?host=other",
                            "postgresql://ursbiz_app:demo@remote.invalid:5439/ursbiz_w11_fresh"):
            with self.assertRaises(ValueError) as err:
                audit_urls({**self.urls,"TEST_APP_DB_URL":replacement})
            self.assertNotIn("demo", str(err.exception))

    def test_competing_rows_are_locked_without_rewrites(self):
        db=MagicMock()
        connection=db.connect.return_value.__enter__.return_value
        with self.assertRaisesRegex(RuntimeError,"interruption"):
            with isolate_job(db,"job-a"):
                raise RuntimeError("interruption")
        sql,args=connection.exec_driver_sql.call_args.args
        self.assertEqual(args,("job-a",))
        self.assertTrue(sql.startswith("SELECT id"))
        self.assertIn("FOR UPDATE NOWAIT",sql)
        self.assertNotIn("SET status",sql)
        connection.begin.return_value.__exit__.assert_called_once()
        db.connect.return_value.__exit__.assert_called_once()

    def test_lock_conflict_stops_body(self):
        db=MagicMock()
        db.connect.return_value.__enter__.return_value.exec_driver_sql.side_effect=RuntimeError
        with self.assertRaises(RuntimeError):
            with isolate_job(db,"job-a"):
                self.fail("Should never reach the claim")

    def test_wrong_or_missing_job(self):
        for value in (None,{},{"status":"COMPLETED","job_id":"other"}):
            with self.assertRaises(AssertionError):
                check_identity(value,"job-a")


class RetryEvidence(unittest.TestCase):
    def check(self, side="AR", **overrides):
        original, amount = (10000,2500) if side=="AR" else (8000,3000)
        args=dict(side=side,job_id="x",key="original",expected_nonce="same",nonces=["same","same"],
                  first=dict(job_id="x",status="PENDING",error="TimeoutError"),
                  second=dict(job_id="x",status="COMPLETED",result=dict(status="COMMITTED",reversal_id=91)),
                  job_row=("COMPLETED",2,None,"original"),
                  current=(amount,original-amount,amount,1),original=Decimal(original),amount=Decimal(amount))
        return verify_retry(**{**args,**overrides})

    def test_expected_customer_and_supplier_outcomes(self):
        for side in ("AR","AP"):
            self.assertEqual(self.check(side),91)

    def test_missing_routine_is_always_a_failure(self):
        for side,total in (("AR",10000),("AP",8000)):
            error="UndefinedFunction while calling record_"+side.lower()+"_allocation_reversal"
            with self.assertRaisesRegex(AssertionError,"Missing database routine"):
                self.check(side,second=dict(job_id="x",status="PENDING",error=error),
                           job_row=("PENDING",2,error,"original"),current=(0,total,0,0))

    def test_bad_failure_with_partial_change(self):
        with self.assertRaisesRegex(AssertionError,"changed balances"):
            self.check(second=dict(job_id="x",status="PENDING",error="TimeoutError"),
                       job_row=("PENDING",2,"TimeoutError","original"))

    def test_wrong_attempts_ids_amounts_or_nonce(self):
        for patch_data in (dict(nonces=[]),dict(nonces=["a","b"]),dict(nonces=["b","b"]),
                           dict(job_row=("COMPLETED",0,None,"original")),
                           dict(job_row=("COMPLETED",2,None,"different")),
                           dict(first={"status":"PENDING","job_id":"other"}),
                           dict(current=(0,10000,0,0)),dict(current=(2500,7500,2500,2))):
            with self.assertRaises(AssertionError):
                self.check(**patch_data)

    def test_result_must_identify_reversal(self):
        for bad in (None,True,-1,0,"1"):
            with self.assertRaises(AssertionError):
                completed(dict(job_id="x",status="COMPLETED",result=dict(status="COMMITTED",reversal_id=bad)),
                          "x","AP")


class RevisionChecks(unittest.TestCase):
    def connection(self, rows):
        conn = MagicMock()
        conn.exec_driver_sql.return_value.scalars.return_value.all.return_value = rows
        return conn

    def engine(self, *connections):
        engine = MagicMock()
        engine.connect.side_effect = [MagicMock(__enter__=MagicMock(return_value=c)) for c in connections]
        return engine

    def test_revision_read_only(self):
        conn = self.connection(["current"])
        self.assertEqual(require_revision(conn, "current"), "current")
        conn.exec_driver_sql.assert_called_once_with(
            "SELECT version_num FROM public.alembic_version ORDER BY version_num"
        )

    def test_revision_missing_unknown_or_multiple(self):
        for rows in ([], [None], ["wrong"], ["current", "other"], ["current", "current"]):
            with self.subTest(rows=rows), self.assertRaises(AssertionError):
                require_revision(self.connection(rows), "current")

    def test_unknown_expected_head(self):
        for expected in (None, "", " "):
            conn = self.connection([])
            with self.assertRaises(ValueError):
                require_revision(conn, expected)
            conn.exec_driver_sql.assert_not_called()

    def test_entry_mismatch_prevents_test_body(self):
        engine = self.engine(self.connection(["old"]))
        with self.assertRaises(AssertionError):
            with preserve_revision(engine, "current"):
                self.fail("The body must not be entered")
        self.assertEqual(engine.connect.call_count, 1)

    def test_changed_revision_detected_on_exit(self):
        engine = self.engine(self.connection(["current"]), self.connection(["old"]))
        with self.assertRaisesRegex(AssertionError, "observed"):
            with preserve_revision(engine, "current"):
                pass
        self.assertEqual(engine.connect.call_count, 2)

    def test_failed_body_still_checks_exit(self):
        engine = self.engine(self.connection(["current"]), self.connection(["current"]))
        with self.assertRaisesRegex(RuntimeError, "interrupted"):
            with preserve_revision(engine, "current"):
                raise RuntimeError("interrupted")
        self.assertEqual(engine.connect.call_count, 2)

    def test_passing_body_checks_fresh_connection(self):
        engine = self.engine(self.connection(["new"]), self.connection(["new"]))
        with preserve_revision(engine, "new"):
            pass
        self.assertEqual(engine.connect.call_count, 2)

    def test_no_version_stamp_in_audit_modules(self):
        import re
        for _, target in runner.SUITES:
            tree = ast.parse((TESTS.parent.parent / target).read_bytes())
            for part in ast.walk(tree):
                if isinstance(part, ast.Constant) and isinstance(part.value, str):
                    self.assertIsNone(re.search(
                        r"(?i)\b(?:update|delete\s+from|insert\s+into|truncate(?:\s+table)?)\s+"
                        r"(?:public\.)?alembic_version\b", part.value
                    ), target)


if __name__ == "__main__":
    unittest.main()
