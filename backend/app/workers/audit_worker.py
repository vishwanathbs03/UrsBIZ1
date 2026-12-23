"""Standalone Privileged Audit Signing Worker Process.

Part of Wave 1.1.3 Remediation (Process Isolation & Credential Separation):
  - Runs as an independent process/container decoupled from FastAPI.
  - Holds dedicated database credentials (ursbiz_kms_worker).
  - Holds worker decryption private key (to unwrap auth context).
  - Holds IdP public key (to verify asymmetric RS256 JWTs).
  - Holds Cloud KMS signing identity.
  - FastAPI is strictly forbidden from running this entrypoint or reading these credentials.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

# Add backend to sys.path
BACKEND_DIR = Path(__file__).resolve().parents[2]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError

from app.services.audit_signing_service import (
    KMSProviderFactory,
    SecurityConfigurationError,
)
from app.services.audit_worker_service import AuditWorkerService


def validate_worker_url(value: str) -> None:
    """Check the explicit worker-only configuration without emitting its contents."""
    if not value.strip():
        raise SecurityConfigurationError("Set KMS_DATABASE_URL for the standalone worker.")
    try:
        url = make_url(value.strip())
        _ = url.port
    except (ArgumentError, ValueError, TypeError):
        raise SecurityConfigurationError("Invalid KMS_DATABASE_URL.") from None
    if url.username == "ursbiz_app":
        raise SecurityConfigurationError("Audit worker cannot run using 'ursbiz_app' credentials.")
    if (url.drivername not in {"postgresql", "postgresql+psycopg2"}
            or url.username != "ursbiz_kms_worker" or not url.database
            or {"user", "role", "service", "options", "dbname"}.intersection(k.lower() for k in url.query)):
        raise SecurityConfigurationError("Supply a PostgreSQL URL for the dedicated ursbiz_kms_worker role.")


def verify_worker_connection(connection) -> None:
    """Read-only prerequisites. This cannot authorize or install a missing routine."""
    role = connection.execute(text("""
        SELECT current_user AS effective, session_user AS login, rolsuper, rolbypassrls
        FROM pg_roles WHERE rolname = current_user
    """)).mappings().one()
    if (role["effective"] != "ursbiz_kms_worker" or role["login"] != role["effective"]
            or role["rolsuper"] or role["rolbypassrls"]):
        raise SecurityConfigurationError("Worker connection must use its dedicated, unprivileged login.")
    available = set(connection.scalars(text("""
        SELECT p.proname FROM pg_proc p JOIN pg_namespace n ON p.pronamespace=n.oid
        WHERE n.nspname='public' AND p.prokind='f' AND p.pronargs=12
          AND p.proname IN ('record_ar_allocation_reversal', 'record_ap_allocation_reversal')
          AND has_function_privilege(current_user,p.oid,'EXECUTE')
    """)))
    missing = {"record_ar_allocation_reversal", "record_ap_allocation_reversal"} - available
    if missing:
        raise SecurityConfigurationError("Reversal routines missing or unavailable: " + ", ".join(sorted(missing)))


def validate_worker_startup_environment(worker_db_url: str, idp_public_key_pem: str | None, worker_priv_key_pem: str | None) -> None:
    """Enforces strict process isolation and credential boundary startup checks."""
    validate_worker_url(worker_db_url)

    # 2. Key Presence Guard
    if not idp_public_key_pem or not idp_public_key_pem.strip():
        raise SecurityConfigurationError(
            "Worker startup failed: IDP public verification key (IDP_PUBLIC_KEY_PEM) must be configured."
        )

    if not worker_priv_key_pem or not worker_priv_key_pem.strip():
        raise SecurityConfigurationError(
            "Worker startup failed: Worker context decryption private key (WORKER_DECRYPTION_PRIVATE_KEY_PEM) must be configured."
        )

    # 3. Cloud KMS Provider Guard: Memory provider forbidden in staging/production
    settings = get_settings()
    env = getattr(settings, "app_env", "development").lower()
    if env in ("production", "staging") and getattr(settings, "kms_provider_type", "") == "memory":
        raise SecurityConfigurationError(
            f"VolatileMemoryKMSProvider is strictly prohibited in {env}."
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="UrsBiz Standalone Privileged Audit Worker")
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--run-once", action="store_true", help="Process at most one job after database checks")
    modes.add_argument("--test-startup", action="store_true", help="Validate configuration without connecting")
    modes.add_argument("--check-db", action="store_true", help="Read-only worker login and routine check")
    parser.add_argument("--worker-id", default=f"worker-{os.getpid()}", help="Identifier for lease ownership")
    args = parser.parse_args()

    worker_db_url = os.getenv("KMS_DATABASE_URL", "").strip()
    idp_pub_key = os.getenv("IDP_PUBLIC_KEY_PEM")
    worker_priv_key = os.getenv("WORKER_DECRYPTION_PRIVATE_KEY_PEM")
    try:
        if args.check_db:
            validate_worker_url(worker_db_url)
        else:
            validate_worker_startup_environment(worker_db_url, idp_pub_key, worker_priv_key)
        if args.test_startup:
            print("[AUDIT WORKER] Configuration checks passed. Database was not checked.")
            return 0
        engine = create_engine(worker_db_url, pool_pre_ping=True, connect_args={"connect_timeout": 5})
        with engine.begin() as conn:
            conn.execute(text("SET TRANSACTION READ ONLY"))
            verify_worker_connection(conn)
        if args.check_db:
            print("[AUDIT WORKER] Login and reversal routine checks passed. No jobs claimed.")
            return 0
    except SecurityConfigurationError as exc:
        print(f"[AUDIT WORKER] Startup blocked. {exc}", file=sys.stderr)
        return 1
    except (SQLAlchemyError, ValueError, TypeError):
        print("[AUDIT WORKER] Database check failed. Check worker configuration and access.", file=sys.stderr)
        return 1

    kms_provider = KMSProviderFactory.get_provider()

    print(f"[AUDIT WORKER] Worker '{args.worker_id}' connected to database. Checking one job.")

    if args.run_once:
        res = AuditWorkerService.claim_and_process_job(
            worker_engine=engine,
            worker_private_key_pem=worker_priv_key,  # type: ignore
            idp_public_key_pem=idp_pub_key,          # type: ignore
            kms_provider=kms_provider,
            lease_owner=args.worker_id,
        )
        if res and res["status"] == "RECONCILIATION_REQUIRED":
            print(f"[AUDIT WORKER] Review job {res['job_id']} before retrying. Outcome unknown.", file=sys.stderr)
            return 2
        if res and res["status"] == "STALE_CLAIM":
            print(f"[AUDIT WORKER] Job {res['job_id']} was reclaimed. Late result ignored.")
            return 0
        if res:
            print(f"[AUDIT WORKER] Processed job {res.get('job_id')}: status={res.get('status')}")
            if res.get("status") != "COMPLETED":
                return 1
        else:
            print("[AUDIT WORKER] No pending jobs found.")
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
