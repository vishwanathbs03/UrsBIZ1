"""Test helpers only. No application imports, database probes or implicit connections."""
from __future__ import annotations

from contextlib import contextmanager
from decimal import Decimal
import re
from urllib.parse import urlsplit


def audit_urls(env):
    """An ordinary test discovery must never connect to a developer database."""
    urls = tuple(env.get(f"TEST_{role}_DB_URL", "") for role in ("ADMIN", "APP", "KMS"))
    if not any(urls):
        return urls
    message = ("Audit fixtures require three explicit role URLs for the same disposable "
               "loopback database on a non-default port. Check the test environment.")
    endpoints = set()
    for url, role in zip(urls, ("postgres", "ursbiz_app", "ursbiz_kms_worker")):
        try:
            parsed = urlsplit(url)
            port = parsed.port
        except ValueError:
            raise ValueError(message) from None
        if (not url or parsed.scheme not in {"postgresql", "postgresql+psycopg2"}
                or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
                or parsed.username != role or port in (None, 0, 5432)
                or parsed.query or parsed.fragment or url.count("@") != 1
                or not re.fullmatch(r"/ursbiz(?:_[A-Za-z0-9_]+)?", parsed.path)):
            raise ValueError(message)
        endpoints.add((parsed.hostname, port, parsed.path))
    if len(endpoints) != 1:
        raise ValueError(message)
    return urls


@contextmanager
def isolate_job(admin, job_id):
    """Keep competing rows locked while a separate SKIP LOCKED worker claims the target.

    Only for a dedicated, single-runner disposable PostgreSQL instance. A lock conflict
    aborts the check. New jobs enqueued by the test itself remain visible.
    """
    with admin.connect() as connection:
        with connection.begin():
            connection.exec_driver_sql(
                "SELECT id FROM public.audit_worker_jobs "
                "WHERE job_id <> %s AND status IN ('PENDING', 'CLAIMED') "
                "ORDER BY id FOR UPDATE NOWAIT", (job_id,),
            ).fetchall()
            yield


def check_identity(result, expected):
    if not isinstance(result, dict) or result.get("job_id") != expected:
        raise AssertionError("Worker selected a different job or no job. Check queue isolation.")
    return result


def completed(result, expected, side):
    check_identity(result, expected)
    if result.get("status") != "COMPLETED":
        reason = str(result.get("error", ""))
        procedure = "record_ar_allocation_reversal" if side == "AR" else "record_ap_allocation_reversal"
        if "UndefinedFunction" in reason and procedure in reason:
            raise AssertionError(f"Missing database routine public.{procedure}. Job did not complete.")
        raise AssertionError(f"{side} job did not complete. Inspect its recorded status in the isolated run.")
    detail = result.get("result")
    if not isinstance(detail, dict) or detail.get("status") != "COMMITTED":
        raise AssertionError("A completed job must include a committed result.")
    reversal_id = detail.get("reversal_id")
    if type(reversal_id) is not int or reversal_id <= 0:
        raise AssertionError("Expected a positive reversal ID.")
    return reversal_id


def verify_retry(*, side, job_id, key, first, second, nonces, expected_nonce,
                 job_row, current, original, amount):
    """One deliberate timeout before signing, followed by a real retry with no mock success."""
    check_identity(first, job_id)
    check_identity(second, job_id)
    if (first.get("status"), first.get("error")) != ("PENDING", "TimeoutError"):
        raise AssertionError("Expected a controlled transient failure on the first attempt.")
    status, attempts, error, stored_key = job_row
    if stored_key != key or attempts != 2:
        raise AssertionError("The intended job must record two attempts under its original key.")
    if list(nonces) != [expected_nonce, expected_nonce]:
        raise AssertionError("Expected the same operation nonce for both attempts.")
    if status != second.get("status") or error != second.get("error"):
        raise AssertionError("Stored job status or error differs from the claim result.")
    if status != "COMPLETED":
        if current != (Decimal("0.00"), original, Decimal("0.00"), 0):
            raise AssertionError("A blocked correction changed balances or reversal history.")
        completed(second, job_id, side)  # Always fails. A missing function is never a pass.
    reversal_id = completed(second, job_id, side)
    if error is not None:
        raise AssertionError("Successful retry retained an error.")
    if current != (amount, original - amount, amount, 1):
        raise AssertionError("Expected the proposed corrected balance and exactly one reversal.")
    return reversal_id


def require_revision(connection, expected):
    """Validate a single real head without stamping or repairing the test database."""
    if not isinstance(expected, str) or not expected.strip():
        raise ValueError("The expected Alembic head is unknown.")
    rows = connection.exec_driver_sql(
        "SELECT version_num FROM public.alembic_version ORDER BY version_num"
    ).scalars().all()
    if rows != [expected]:
        raise AssertionError(
            f"Expected exactly one revision at {expected!r}, observed {rows!r}. "
            "Stop this run and inspect the isolated database. No repair was attempted."
        )
    return rows[0]


@contextmanager
def preserve_revision(engine, expected):
    """Check committed state on entry and exit, including failed test bodies."""
    with engine.connect() as conn:
        original = require_revision(conn, expected)
    try:
        yield
    finally:
        with engine.connect() as conn:
            require_revision(conn, original)
