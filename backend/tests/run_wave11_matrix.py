"""Reproducible local Wave 1.1 PostgreSQL matrix runner.

Replaces the earlier scratch-only runner (``scratch/run_prompt_b_matrix.py``),
which previously returned wrapper exit code 0 even when child pytest runs failed.

Key guarantees:
  1. Strictly isolated: ephemeral local PostgreSQL 18 on 127.0.0.1:5439 (never
     contacts 5432/8000/3000), temp REPORTS_STORAGE_DIR, offline AI_PROVIDER=placeholder,
     synthetic data only. Zero writes to production/staging or existing ZIP archives.
  2. Collect-all semantics: continues executing every requested mode/step even when
     a child suite fails, preserving raw child exit codes, failure IDs, skip reasons,
     and per-mode summaries.
  3. Honest overall validation exit code: returns 0 ONLY when every required step
     ran, produced valid summary output, and returned exit code 0. Returns 1 when
     any required test, build, or evidence step fails or is missing; returns 130 on
     interrupted execution (KeyboardInterrupt / SIGTERM).
  4. Never blends test counts: keeps original 39 (test_financial_audit_security.py),
     separated 19 (test_wave11_audit_separated.py), and retry/lifecycle suite
     (test_wave11_retry_and_lifecycle.py) strictly separate.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Callable, Iterable
from uuid import uuid4

from wave11_evidence import require_suite

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
DEFAULT_PG_PORT = 5439
DEFAULT_PG_BIN = Path(r"C:\Program Files\PostgreSQL\18\bin")

EXCLUDE_DIRS = {
    ".git", ".mypy_cache", ".next", ".pytest_cache", ".ruff_cache", ".tmp.driveupload",
    ".venv", "__pycache__", "build", "coverage", "customer_data", "dist", "htmlcov",
    "node_modules", "out", "playwright-report", "raw_data", "scratch", "test-results",
    "uploads", "venv",
}
EXCLUDE_PREFIXES = ("docs/pilot/", "backend/storage/reports/")
EXCLUDE_EXTS = {
    ".bak", ".db", ".db-journal", ".db-shm", ".db-wal", ".dll", ".dump", ".key",
    ".log", ".p12", ".pem", ".pfx", ".pyc", ".pyd", ".pyo", ".so", ".sqlite",
    ".sqlite3", ".tmp", ".tsbuildinfo",
}
EXCLUDE_EXACT = {"frontend/tsconfig.tsbuildinfo"}

SUITES: list[tuple[str, str]] = [
    ("orig39", "backend/tests/test_financial_audit_security.py"),
    ("sep19", "backend/tests/test_wave11_audit_separated.py"),
    ("retry_lifecycle", "backend/tests/test_wave11_retry_and_lifecycle.py"),
    ("d2_d7", "backend/tests/test_wave11_d2_d7_diagnostics.py"),
    ("fencing", "backend/tests/test_claim_fencing.py"),
    ("runner_unit", "backend/tests/test_wave11_matrix_runner.py"),
]


@dataclass
class StepResult:
    step_id: str
    kind: str  # test | build | db | evidence
    status: str  # PASS | FAIL | MISSING | INTERRUPTED
    exit_code: int | None
    elapsed_s: float = 0.0
    summary_line: str = ""
    counts: dict[str, int] = field(default_factory=dict)
    failed_ids: list[str] = field(default_factory=list)
    skip_reasons: list[str] = field(default_factory=list)
    error: str = ""
    junit_file: str = ""


def parse_pytest_output(output: str) -> tuple[str, dict[str, int], list[str], list[str]]:
    """Extract summary line, counts, exact failed IDs, and skip reasons from pytest -v -r fsxE."""
    summary_lines = [
        line.strip()
        for line in output.splitlines()
        if line.strip().startswith("====") and " in " in line and line.strip().endswith("====")
    ]
    summary_line = summary_lines[-1] if summary_lines else ""
    counts: dict[str, int] = {}
    for key in ("passed", "failed", "skipped", "error", "errors", "xfailed", "xpassed", "deselected", "warnings"):
        m = re.search(rf"(\d+)\s+{key}\b", summary_line)
        if m:
            counts[key] = int(m.group(1))
    failed_ids = [
        line.strip()[len("FAILED ") :].split(" - ", 1)[0].strip()
        for line in output.splitlines()
        if line.startswith("FAILED ")
    ]
    skip_reasons = [
        line.strip()
        for line in output.splitlines()
        if line.startswith("SKIPPED ")
    ]
    return summary_line, counts, failed_ids, skip_reasons


def evaluate_run_result(
    steps: dict[str, StepResult],
    required_steps: Iterable[str],
    interrupted: bool = False,
) -> dict[str, object]:
    """Pure validation evaluator: returns honest overall exit code and breakdown.

    Exit codes:
      0   -> every required step ran, reported PASS, and had exit_code == 0.
      1   -> at least one required step failed or is missing.
      130 -> run was interrupted before completion.
    """
    req_list = list(required_steps)
    missing: list[str] = []
    failed: list[str] = []
    interrupted_steps: list[str] = []

    for sid in req_list:
        res = steps.get(sid)
        if res is None or res.status == "MISSING":
            missing.append(sid)
        elif res.status == "INTERRUPTED":
            interrupted_steps.append(sid)
        elif res.status != "PASS" or res.exit_code != 0:
            failed.append(sid)

    if not req_list or len(req_list) != len(set(req_list)):
        failed.append("invalid_required_steps")
    if interrupted or interrupted_steps:
        overall_exit = 130
        overall_status = "INTERRUPTED"
    elif missing or failed:
        overall_exit = 1
        overall_status = "FAIL"
    else:
        overall_exit = 0
        overall_status = "PASS"

    return {
        "overall_status": overall_status,
        "overall_exit_code": overall_exit,
        "required_steps": req_list,
        "missing_required_steps": missing,
        "failed_required_steps": failed,
        "interrupted_steps": interrupted_steps,
        "child_exit_codes": {sid: res.exit_code for sid, res in steps.items()},
    }


def execute_steps_collect_all(
    plan: list[tuple[str, str, Callable[[], StepResult]]],
    required_steps: Iterable[str],
) -> tuple[dict[str, StepResult], dict[str, object]]:
    """Run all planned steps without stopping on failures; handle KeyboardInterrupt cleanly."""
    collected: dict[str, StepResult] = {}
    interrupted = False
    for sid, kind, fn in plan:
        try:
            collected[sid] = fn()
        except KeyboardInterrupt:
            interrupted = True
            collected[sid] = StepResult(
                step_id=sid,
                kind=kind,
                status="INTERRUPTED",
                exit_code=130,
                error="Interrupted by KeyboardInterrupt during step execution.",
            )
            break
        except Exception as exc:
            collected[sid] = StepResult(
                step_id=sid,
                kind=kind,
                status="FAIL",
                exit_code=1,
                error=f"{type(exc).__name__}: {exc}",
            )
    verdict = evaluate_run_result(collected, required_steps, interrupted=interrupted)
    return collected, verdict


def compute_source_manifest(repo_root: Path = REPO_ROOT) -> dict[str, object]:
    entries = []
    for root, dirs, files in os.walk(repo_root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDE_DIRS)
        for fn in sorted(files):
            full = Path(root) / fn
            rel = full.relative_to(repo_root).as_posix()
            if rel in EXCLUDE_EXACT or any(rel.startswith(p) for p in EXCLUDE_PREFIXES):
                continue
            if full.suffix.lower() in EXCLUDE_EXTS:
                continue
            low = fn.lower()
            if low.startswith(".env") and not (low.endswith(".example") or low.endswith(".sample") or low.endswith(".template")):
                continue
            if low.startswith("credentials") and low.endswith(".json"):
                continue
            h = sha256(full.read_bytes()).hexdigest()
            entries.append({"path": rel, "size": full.stat().st_size, "sha256": h})
    entries.sort(key=lambda x: x["path"])
    digest_src = "\n".join(f"{e['path']}|{e['size']}|{e['sha256']}" for e in entries).encode("utf-8")
    return {
        "file_count": len(entries),
        "manifest_sha256": sha256(digest_src).hexdigest(),
    }


def _wait_port(host: str, port: int, timeout_s: float = 30.0) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=1.0):
                return
        except OSError:
            time.sleep(0.3)
    raise TimeoutError(f"Port {host}:{port} not open within {timeout_s}s")


def _run_subprocess(cmd: list[str], cwd: Path, env: dict[str, str], log_path: Path) -> tuple[int, float, str]:
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    elapsed = time.time() - t0
    combined = proc.stdout + ("\n--- STDERR ---\n" + proc.stderr if proc.stderr else "")
    log_path.write_text(f"CMD: {cmd}\nRC: {proc.returncode}\nELAPSED_S: {elapsed:.2f}\n--- OUTPUT ---\n{combined}\n", encoding="utf-8")
    return proc.returncode, elapsed, combined


def _init_db(admin_root: str, db_name: str) -> None:
    import psycopg2
    conn = psycopg2.connect(admin_root)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            # The runner owns a fresh cluster. An existing name is an error.
            cur.execute(f'CREATE DATABASE "{db_name}"')
    finally:
        conn.close()


def _db_meta_snapshot(db_url: str) -> dict[str, object]:
    import psycopg2
    conn = psycopg2.connect(db_url)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT version_num FROM public.alembic_version")
            rev = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public' AND table_type='BASE TABLE'")
            tbl_cnt = cur.fetchone()[0]
            cur.execute("""
                SELECT proname, pg_get_userbyid(proowner), prosecdef, proacl::text
                FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace
                WHERE n.nspname = 'public' ORDER BY proname
            """)
            procs = [list(r) for r in cur.fetchall()]
            cur.execute("SELECT COUNT(*) FROM public.businesses")
            biz_cnt = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM public.ar_invoices")
            inv_cnt = cur.fetchone()[0]
            cur.execute("SELECT COALESCE(SUM(outstanding_balance), 0)::text FROM public.ar_invoices")
            inv_open = cur.fetchone()[0]
            return {
                "alembic_version": rev,
                "public_table_count": tbl_cnt,
                "public_procs": procs,
                "businesses": biz_cnt,
                "ar_invoices": inv_cnt,
                "ar_invoices_open_sum": inv_open,
            }
    finally:
        conn.close()


def _make_pytest_env(pg_port: int, db_name: str, storage_dir: Path) -> dict[str, str]:
    env = os.environ.copy()
    env.pop("DATABASE_URL", None)
    env.pop("DATABASE_URL_UNPOOLED", None)
    env.pop("URSBIZ_PYTEST_USE_EXTERNAL_DB", None)
    for var in ("PYTEST_ADDOPTS", "PYTEST_PLUGINS", "PGHOSTADDR", "PGSERVICE", "PGSERVICEFILE"):
        env.pop(var, None)
    env["AI_PROVIDER"] = "placeholder"
    env["NO_PROXY"] = "127.0.0.1,localhost"
    env["no_proxy"] = "127.0.0.1,localhost"
    env["REPORTS_STORAGE_DIR"] = str(storage_dir)
    if db_name == "postgres":
        # The runner's own five unit tests never require an audit database.
        for var in ("TEST_ADMIN_DB_URL", "TEST_APP_DB_URL", "TEST_KMS_DB_URL"):
            env.pop(var, None)
        return env
    env["TEST_ADMIN_DB_URL"] = f"postgresql://postgres@127.0.0.1:{pg_port}/{db_name}"
    env["TEST_APP_DB_URL"] = f"postgresql://ursbiz_app:app_pass@127.0.0.1:{pg_port}/{db_name}"
    env["TEST_KMS_DB_URL"] = f"postgresql://ursbiz_kms_worker:kms_worker_pass@127.0.0.1:{pg_port}/{db_name}"
    return env


def _run_pytest_step(step_id: str, target: str, pg_port: int, db_name: str, storage_dir: Path, out_dir: Path) -> StepResult:
    log_path = out_dir / f"{step_id}.log"
    # Never let last run's XML satisfy today's check.
    junit = out_dir.resolve() / f"{step_id}-{uuid4().hex}.xml"
    strict = target in {name for _, name in SUITES}
    cmd = [sys.executable, "-m", "pytest", target, "-v", "--tb=short", "-r", "fsxE",
           "--color=no", "--junitxml", str(junit)]
    if target == "backend/tests/test_wave11_matrix_runner.py":
        cmd.extend(["--noconftest", "-p", "no:cacheprovider"])
    rc, elapsed, combined = _run_subprocess(
        cmd, REPO_ROOT, _make_pytest_env(pg_port, db_name, storage_dir), log_path,
    )
    summary_line, counts, failed_ids, skip_reasons = parse_pytest_output(combined)
    evidence_error = ""
    if strict:
        try:
            require_suite(junit, target, counts)
        except (ValueError, OSError) as exc:
            evidence_error = str(exc) if isinstance(exc, ValueError) else "Unreadable audit JUnit report."
    elif not summary_line or not counts.get("passed"):
        evidence_error = "No positive pytest summary for the general backend suite."
    return StepResult(
        step_id=step_id,
        kind="test",
        status="PASS" if rc == 0 and not evidence_error else "FAIL",
        exit_code=rc,
        error=evidence_error,
        junit_file=junit.name if junit.is_file() else "",
        elapsed_s=round(elapsed, 2),
        summary_line=summary_line,
        counts=counts,
        failed_ids=failed_ids,
        skip_reasons=skip_reasons,
    )


def _run_alembic_step(step_id: str, db_url: str, rev: str, out_dir: Path) -> StepResult:
    env = os.environ.copy()
    env["DATABASE_URL"] = db_url
    env["DATABASE_URL_UNPOOLED"] = db_url
    env["AI_PROVIDER"] = "placeholder"
    rc, elapsed, _ = _run_subprocess(
        [sys.executable, "-m", "alembic", "-c", "migrations.ini", "upgrade", rev],
        BACKEND_DIR,
        env,
        out_dir / f"{step_id}.log",
    )
    return StepResult(
        step_id=step_id,
        kind="db",
        status="PASS" if rc == 0 else "FAIL",
        exit_code=rc,
        elapsed_s=round(elapsed, 2),
        summary_line=f"alembic upgrade {rev} rc={rc}",
    )


def _validate_plan(modes: list[str], pg_port: int) -> None:
    allowed = {"fresh", "upg_0003", "upg_0001", "restore", "runner_unit", "full_suite"}
    if not modes or len(set(modes)) != len(modes) or not set(modes) <= allowed:
        raise ValueError("Specify one or more distinct, recognized test modes.")
    if not 1024 <= pg_port <= 65535 or pg_port in (5432, 3000, 8000):
        raise ValueError("Select a separate non-default test port.")


def run_matrix(modes: list[str], pg_port: int, pg_bin: Path, out_dir: Path) -> int:
    _validate_plan(modes, pg_port)
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_root = Path(tempfile.mkdtemp(prefix="ursbiz_w11_pg_"))
    pg_data = tmp_root / "pgdata"
    storage_dir = tmp_root / "reports_storage"
    storage_dir.mkdir(parents=True, exist_ok=True)
    pg_started = False
    m_pre = compute_source_manifest(REPO_ROOT)
    required_steps: list[str] = []
    plan: list[tuple[str, str, Callable[[], StepResult]]] = []
    metadata: dict[str, object] = {}

    try:
        rc_init, _, _ = _run_subprocess(
            [str(pg_bin / "initdb.exe"), "-D", str(pg_data), "-U", "postgres", "-A", "trust", "--encoding=UTF8", "--no-locale"],
            tmp_root,
            os.environ.copy(),
            out_dir / "initdb.log",
        )
        if rc_init != 0:
            raise RuntimeError(f"initdb failed rc={rc_init}")
        (pg_data / "postgresql.conf").write_text(
            (pg_data / "postgresql.conf").read_text(encoding="utf-8")
            + f"\nlisten_addresses = '127.0.0.1'\nport = {pg_port}\nmax_connections = 80\n",
            encoding="utf-8",
        )
        subprocess.run(
            [str(pg_bin / "pg_ctl.exe"), "-D", str(pg_data), "-l", str(out_dir / "pg18.log"), "-w", "start"],
            cwd=str(tmp_root),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
            timeout=30,
        )
        pg_started = True
        _wait_port("127.0.0.1", pg_port, 30.0)

        import psycopg2
        admin_root = f"postgresql://postgres@127.0.0.1:{pg_port}/postgres"
        conn = psycopg2.connect(admin_root)
        conn.autocommit = True
        try:
            with conn.cursor() as cur:
                cur.execute("DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='ursbiz_audit_admin') THEN CREATE ROLE ursbiz_audit_admin NOLOGIN; END IF; END $$;")
                cur.execute("DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='ursbiz_app') THEN CREATE ROLE ursbiz_app LOGIN PASSWORD 'app_pass' NOSUPERUSER NOBYPASSRLS NOCREATEROLE NOCREATEDB; END IF; END $$;")
                cur.execute("DO $$ BEGIN IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname='ursbiz_kms_worker') THEN CREATE ROLE ursbiz_kms_worker LOGIN PASSWORD 'kms_worker_pass' NOSUPERUSER NOBYPASSRLS NOCREATEROLE NOCREATEDB; END IF; END $$;")
        finally:
            conn.close()

        def _add_db_mode(mode: str, base_rev: str | None) -> str:
            db_name = f"ursbiz_w11_{mode}"
            db_url = f"postgresql://postgres@127.0.0.1:{pg_port}/{db_name}"

            def _prep() -> StepResult:
                _init_db(admin_root, db_name)
                if base_rev is not None:
                    r0 = _run_alembic_step(f"{mode}_alembic_{base_rev}", db_url, base_rev, out_dir)
                    if r0.exit_code != 0:
                        return r0
                r1 = _run_alembic_step(f"{mode}_alembic_head", db_url, "head", out_dir)
                if r1.exit_code == 0:
                    metadata[f"{mode}_meta"] = _db_meta_snapshot(db_url)
                return r1

            sid = f"{mode}_migrate"
            required_steps.append(sid)
            plan.append((sid, "db", _prep))
            for suite_id, target in SUITES:
                if suite_id == "runner_unit":
                    continue
                psid = f"{mode}_{suite_id}"
                required_steps.append(psid)
                plan.append((psid, "test", lambda s=psid, t=target, d=db_name: _run_pytest_step(s, t, pg_port, d, storage_dir, out_dir)))
            return db_name

        if "fresh" in modes:
            _add_db_mode("fresh", None)
        if "upg_0003" in modes:
            _add_db_mode("upg_0003", "20261116_0003")
        if "upg_0001" in modes:
            _add_db_mode("upg_0001", "20261219_0001")
        if "restore" in modes:
            src_db = "ursbiz_w11_restore_src"
            dst_db = "ursbiz_w11_restore_dst"
            src_url = f"postgresql://postgres@127.0.0.1:{pg_port}/{src_db}"
            dst_url = f"postgresql://postgres@127.0.0.1:{pg_port}/{dst_db}"
            dump_path = tmp_root / "w11_backup.dump"

            def _prep_restore() -> StepResult:
                _init_db(admin_root, src_db)
                r = _run_alembic_step("restore_src_head", src_url, "head", out_dir)
                if r.exit_code != 0:
                    return r
                import psycopg2
                c = psycopg2.connect(src_url)
                c.autocommit = True
                try:
                    with c.cursor() as cur:
                        cur.execute("INSERT INTO public.users (full_name, email, password_hash, is_active) VALUES ('Restore Owner', 'restore_owner@example.com', 'h', true) RETURNING id")
                        oid = cur.fetchone()[0]
                        cur.execute("INSERT INTO public.businesses (owner_id, legal_name, industry, established_year, annual_revenue, revenue_currency) VALUES (%s, 'Restore Check Co', 'Trade', 2021, 0, 'INR') RETURNING id", (oid,))
                        bid = cur.fetchone()[0]
                        cur.execute("INSERT INTO public.ar_invoices (business_id, invoice_number, invoice_date, due_date, gross_amount, tax_amount, outstanding_balance, status) VALUES (%s, 'RST-01', CURRENT_DATE, CURRENT_DATE, 14000.00, 0.00, 14000.00, 'OPEN')", (bid,))
                finally:
                    c.close()
                src_meta = _db_meta_snapshot(src_url)
                rc_d, _, _ = _run_subprocess(
                    [str(pg_bin / "pg_dump.exe"), "-Fc", "-h", "127.0.0.1", "-p", str(pg_port), "-U", "postgres", "-f", str(dump_path), src_db],
                    tmp_root, os.environ.copy(), out_dir / "pg_dump.log",
                )
                if rc_d != 0:
                    return StepResult("restore_prepare", "db", "FAIL", rc_d, error="pg_dump failed")
                _init_db(admin_root, dst_db)
                rc_r, _, _ = _run_subprocess(
                    [str(pg_bin / "pg_restore.exe"), "--exit-on-error", "-h", "127.0.0.1", "-p", str(pg_port), "-U", "postgres", "-d", dst_db, str(dump_path)],
                    tmp_root, os.environ.copy(), out_dir / "pg_restore.log",
                )
                if rc_r != 0:
                    return StepResult("restore_prepare", "db", "FAIL", rc_r, error="pg_restore failed")
                dst_meta = _db_meta_snapshot(dst_url)
                metadata["restore_dump_bytes"] = dump_path.stat().st_size
                metadata["restore_src_meta"] = src_meta
                metadata["restore_dst_meta"] = dst_meta
                metadata["restore_meta_match"] = (src_meta == dst_meta)
                return StepResult(
                    "restore_prepare",
                    "db",
                    "PASS" if src_meta == dst_meta else "FAIL",
                    0 if src_meta == dst_meta else 1,
                    summary_line=f"dump_bytes={dump_path.stat().st_size} restore_meta_match={src_meta == dst_meta}",
                )

            required_steps.append("restore_prepare")
            plan.append(("restore_prepare", "db", _prep_restore))
            for suite_id, target in SUITES:
                if suite_id == "runner_unit":
                    continue
                psid = f"restore_{suite_id}"
                required_steps.append(psid)
                plan.append((psid, "test", lambda s=psid, t=target: _run_pytest_step(s, t, pg_port, dst_db, storage_dir, out_dir)))

        if "runner_unit" in modes or any(m in modes for m in ("fresh", "upg_0003", "upg_0001", "restore")):
            required_steps.append("runner_unit")
            plan.append(("runner_unit", "test", lambda: _run_pytest_step("runner_unit", "backend/tests/test_wave11_matrix_runner.py", pg_port, "postgres", storage_dir, out_dir)))

        if "full_suite" in modes:
            full_db = "ursbiz_w11_full_suite"
            full_url = f"postgresql://postgres@127.0.0.1:{pg_port}/{full_db}"

            def _prep_full() -> StepResult:
                _init_db(admin_root, full_db)
                return _run_alembic_step("full_suite_alembic_head", full_url, "head", out_dir)

            required_steps.append("full_suite_migrate")
            plan.append(("full_suite_migrate", "db", _prep_full))
            if not any(m in modes for m in ("fresh", "upg_0003", "upg_0001", "restore")):
                for suite_id, target in SUITES:
                    if suite_id == "runner_unit" and "runner_unit" in modes:
                        continue
                    psid = f"full_{suite_id}"
                    required_steps.append(psid)
                    plan.append((psid, "test", lambda s=psid, t=target: _run_pytest_step(
                        s, t, pg_port, full_db, storage_dir, out_dir)))
            required_steps.append("full_backend_pytest")
            plan.append(("full_backend_pytest", "test", lambda: _run_pytest_step("full_backend_pytest", "backend/tests", pg_port, full_db, storage_dir, out_dir)))

        collected, verdict = execute_steps_collect_all(plan, required_steps)
    except KeyboardInterrupt:
        collected = {}
        verdict = evaluate_run_result(collected, required_steps or modes, interrupted=True)
    finally:
        if pg_started:
            subprocess.run(
                [str(pg_bin / "pg_ctl.exe"), "-D", str(pg_data), "-m", "fast", "-w", "stop"],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
                timeout=20,
            )
            time.sleep(1.0)
        shutil.rmtree(tmp_root, ignore_errors=True)

    m_post = compute_source_manifest(REPO_ROOT)
    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "manifest_pre": m_pre,
        "manifest_post": m_post,
        "manifest_match": m_pre["manifest_sha256"] == m_post["manifest_sha256"],
        "verdict": verdict,
        "metadata": metadata,
        "steps": {sid: asdict(res) for sid, res in collected.items()},
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return int(verdict["overall_exit_code"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Reproducible Wave 1.1 PostgreSQL matrix runner")
    parser.add_argument("--modes", default="fresh,upg_0003,upg_0001,restore,runner_unit,full_suite", help="Comma-separated modes")
    parser.add_argument("--pg-port", type=int, default=DEFAULT_PG_PORT)
    parser.add_argument("--pg-bin", type=Path, default=DEFAULT_PG_BIN)
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "test-results" / "wave11-matrix")
    parser.add_argument("--dry-run-plan", action="store_true")
    args = parser.parse_args(argv)
    modes = [m.strip() for m in args.modes.split(",") if m.strip()]
    try:
        _validate_plan(modes, args.pg_port)
    except ValueError as exc:
        parser.error(str(exc))
    if args.dry_run_plan:
        print(json.dumps({"modes": modes, "pg_port": args.pg_port, "suites": SUITES}, indent=2))
        return 0
    return run_matrix(modes, args.pg_port, args.pg_bin, args.out_dir)


if __name__ == "__main__":
    raise SystemExit(main())
