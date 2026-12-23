"""Independent Wave 1.1 retry, idempotency, crash-recovery, and stale-worker regressions.

Strictly separated from:
  - Original 39 tests: backend/tests/test_financial_audit_security.py
  - Separated 19 tests: backend/tests/test_wave11_audit_separated.py

Explicit separation inside this module:
  1. REAL POSTGRESQL TESTS (``TestRealPostgresReversalBoundaryAndQueue``):
     - Exercise real tables, constraints, CashReviewService, and AuditWorkerService
       against explicitly configured disposable PostgreSQL 18.
     - Install NO temporary success routines! Where Wave 1.1 procedures are missing,
       tests fail openly. A transient failure is injected before the first signature.
       The second attempt uses the real execution path and must commit once.
  2. SIMULATED WORKER CONTRACT TESTS (``TestSimulatedWorkerRetryContract``):
     - Pure Python in-memory reference model (NO PostgreSQL stubs) demonstrating the
       exact target balance, idempotency, crash-after-commit, and lease-fencing
       invariants for AR (INR 10,000 receipt / INR 2,500 correction -> INR 7,500
       applied, INR 2,500 unapplied) and AP (INR 8,000 payment / INR 3,000
       correction -> INR 5,000 applied, INR 3,000 unapplied).
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import uuid
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.services.audit_signing_service import AuditSigningService, VolatileMemoryKMSProvider
from app.services.audit_worker_service import (
    AuditWorkerService,
    TestIdentityAuthority,
    WorkerContextEncryption,
)
from app.services.finance.weekly_cash_review import CashReviewService

from app.utils.database import EXPECTED_HEAD_REVISION
from wave11_test_support import preserve_revision
from wave11_test_support import audit_urls, isolate_job, check_identity, verify_retry


ADMIN_DB_URI, APP_DB_URI, KMS_DB_URI = audit_urls(os.environ)


def _deterministic_nonce_from_idem(idempotency_key: str) -> str:
    """Reference target rule: derive a stable 32-hex nonce from persisted idempotency_key."""
    return hashlib.sha256(f"URSBIZ_OP:{idempotency_key}".encode("utf-8")).hexdigest()[:32]


# ==============================================================================
# PART 1: REAL POSTGRESQL BEHAVIOUR TESTS (NO TEMP SUCCESS ROUTINES!)
# ==============================================================================

@pytest.fixture(scope="module")
def pg_engines():
    if not ADMIN_DB_URI:
        pytest.skip("Explicit disposable audit database URLs absent. No database contacted.")
    adm = create_engine(ADMIN_DB_URI)
    app = create_engine(APP_DB_URI)
    kms = create_engine(KMS_DB_URI)
    try:
        with preserve_revision(adm, EXPECTED_HEAD_REVISION):
            yield adm, app, kms
    finally:
        adm.dispose()
        app.dispose()
        kms.dispose()


@pytest.fixture
def real_pg_fixture(pg_engines):
    adm, _app, _kms = pg_engines
    suffix = uuid.uuid4().hex[:8]
    key_id = f"rl_ed25519_{suffix}"
    priv_hex, pub_hex = AuditSigningService.generate_keypair()

    with adm.connect() as conn:
        with conn.begin():
            owner_id = conn.execute(
                text("INSERT INTO public.users (full_name, email, password_hash, is_active) VALUES ('RL Owner', :e, 'h', true) RETURNING id"),
                {"e": f"rl_owner_{suffix}@test.internal"},
            ).scalar_one()
            biz_id = conn.execute(
                text("INSERT INTO public.businesses (owner_id, legal_name, industry, established_year, annual_revenue, revenue_currency) VALUES (:o, :n, 'Trade', 2021, 0, 'INR') RETURNING id"),
                {"o": owner_id, "n": f"RL Biz {suffix}"},
            ).scalar_one()
            conn.execute(
                text("INSERT INTO public.business_members (business_id, user_id, role, status) VALUES (:b, :u, 'OWNER', 'ACTIVE')"),
                {"b": biz_id, "u": owner_id},
            )
            # AR: INR 10,000 invoice fully paid & allocated (0 outstanding, 0 unallocated)
            ar_inv_id = conn.execute(
                text("INSERT INTO public.ar_invoices (business_id, invoice_number, invoice_date, due_date, gross_amount, tax_amount, amount_paid, outstanding_balance, status) VALUES (:b, :num, CURRENT_DATE, CURRENT_DATE, 10000.00, 0.00, 10000.00, 0.00, 'PAID') RETURNING id"),
                {"b": biz_id, "num": f"RL-INV-{suffix}"},
            ).scalar_one()
            ar_pmt_id = conn.execute(
                text("INSERT INTO public.customer_payments (business_id, payment_reference, payment_date, amount, payment_method, unallocated_balance, status) VALUES (:b, :ref, CURRENT_DATE, 10000.00, 'NEFT', 0.00, 'SETTLED') RETURNING id"),
                {"b": biz_id, "ref": f"RL-RCP-{suffix}"},
            ).scalar_one()
            ar_alloc_id = conn.execute(
                text("INSERT INTO public.ar_payment_allocations (business_id, invoice_id, payment_id, allocated_amount, status) VALUES (:b, :i, :p, 10000.00, 'ALLOCATED') RETURNING id"),
                {"b": biz_id, "i": ar_inv_id, "p": ar_pmt_id},
            ).scalar_one()
            # AP: INR 8,000 bill fully paid & allocated (0 outstanding, 0 unallocated)
            ap_bill_id = conn.execute(
                text("INSERT INTO public.vendor_bills (business_id, vendor_name, bill_number, bill_date, due_date, gross_amount, tax_amount, amount_paid, outstanding_balance, status) VALUES (:b, 'RL Vendor', :num, CURRENT_DATE, CURRENT_DATE, 8000.00, 0.00, 8000.00, 0.00, 'PAID') RETURNING id"),
                {"b": biz_id, "num": f"RL-BILL-{suffix}"},
            ).scalar_one()
            ap_pmt_id = conn.execute(
                text("INSERT INTO public.vendor_payments (business_id, payment_reference, payment_date, amount, payment_method, unallocated_balance, status) VALUES (:b, :ref, CURRENT_DATE, 8000.00, 'RTGS', 0.00, 'SETTLED') RETURNING id"),
                {"b": biz_id, "ref": f"RL-VPMT-{suffix}"},
            ).scalar_one()
            ap_alloc_id = conn.execute(
                text("INSERT INTO public.vendor_payment_allocations (business_id, bill_id, payment_id, allocated_amount, status) VALUES (:b, :bl, :pm, 8000.00, 'ALLOCATED') RETURNING id"),
                {"b": biz_id, "bl": ap_bill_id, "pm": ap_pmt_id},
            ).scalar_one()
            conn.execute(
                text("INSERT INTO public.audit_signing_public_keys (key_id, public_key, algorithm, status) VALUES (:k, :p, 'ED25519', 'ACTIVE')"),
                {"k": key_id, "p": pub_hex},
            )

    fix = {
        "suffix": suffix,
        "biz_id": biz_id,
        "owner_id": owner_id,
        "ar_inv_id": ar_inv_id,
        "ar_pmt_id": ar_pmt_id,
        "ar_alloc_id": ar_alloc_id,
        "ap_bill_id": ap_bill_id,
        "ap_pmt_id": ap_pmt_id,
        "ap_alloc_id": ap_alloc_id,
        "key_id": key_id,
        "priv_hex": priv_hex,
        "pub_hex": pub_hex,
    }
    yield fix

    with adm.connect() as conn:
        with conn.begin():
            conn.execute(text("DELETE FROM public.audit_worker_jobs WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.receipt_allocation_events WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.follow_up_outcome_events WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.ar_allocation_reversals WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.vendor_allocation_reversals WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.business_audit_chains WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.audit_reversal_nonces WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.ar_payment_allocations WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.customer_payments WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.ar_invoices WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.vendor_payment_allocations WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.vendor_payments WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.vendor_bills WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.business_members WHERE business_id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.businesses WHERE id = :b"), {"b": biz_id})
            conn.execute(text("DELETE FROM public.users WHERE id = :u"), {"u": owner_id})
            conn.execute(text("DELETE FROM public.audit_signing_public_keys WHERE key_id = :k"), {"k": key_id})


class TestRealPostgresReversalBoundaryAndQueue:
    """Real PostgreSQL tests — NO temporary success routines; missing SPs stay visibly FAILED."""

    def test_real_pg_ar_10000_receipt_2500_correction_traces_missing_nonce_and_blocked_sp(
        self, pg_engines, real_pg_fixture
    ) -> None:
        adm, app, kms = pg_engines
        fix = real_pg_fixture
        idp = TestIdentityAuthority()
        w_priv, w_pub = WorkerContextEncryption.generate_keypair()
        kms_p = VolatileMemoryKMSProvider(key_id=fix["key_id"], private_key_hex=fix["priv_hex"])
        token = idp.mint_token(subject=fix["owner_id"])
        idem_key = f"rl_ar_idem_{fix['suffix']}"

        # 1. Enqueue AR_REVERSAL of INR 2,500 WITHOUT payload nonce.
        job_id = AuditWorkerService.enqueue_job(
            business_id=fix["biz_id"],
            job_type="AR_REVERSAL",
            idempotency_key=idem_key,
            auth_token=token,
            payload={"allocation_id": fix["ar_alloc_id"], "reversed_amount": 2500.00, "reason": "AR partial 2500"},
            worker_public_key_pem=w_pub,
            app_engine=app,
        )

        # Duplicate enqueue with identical idempotency_key MUST fail at DB UNIQUE constraint.
        with pytest.raises(IntegrityError):
            AuditWorkerService.enqueue_job(
                business_id=fix["biz_id"],
                job_type="AR_REVERSAL",
                idempotency_key=idem_key,
                auth_token=token,
                payload={"allocation_id": fix["ar_alloc_id"], "reversed_amount": 2500.00, "reason": "AR dup"},
                worker_public_key_pem=w_pub,
                app_engine=app,
            )

        # 2. Trace nonces generated across 2 real claim/process retries WITHOUT payload nonce.
        seen_nonces: list[str] = []
        orig_build = AuditSigningService.build_canonical_payload

        def _spy_build(*args, **kwargs):
            seen_nonces.append(kwargs["nonce"])
            if len(seen_nonces) == 1:
                # Deterministic interruption before any signature or financial SQL.
                raise TimeoutError("test interruption before signing")
            return orig_build(*args, **kwargs)

        with isolate_job(adm, job_id), patch.object(
            AuditSigningService, "build_canonical_payload", side_effect=_spy_build
        ):
            res1 = AuditWorkerService.claim_and_process_job(
                worker_engine=kms, worker_private_key_pem=w_priv, idp_public_key_pem=idp.public_key_pem,
                kms_provider=kms_p, lease_owner="w-ar-1",
            )
            check_identity(res1, job_id)
            assert res1["status"] == "PENDING" and res1.get("error") == "TimeoutError"
            res2 = AuditWorkerService.claim_and_process_job(
                worker_engine=kms, worker_private_key_pem=w_priv, idp_public_key_pem=idp.public_key_pem,
                kms_provider=kms_p, lease_owner="w-ar-2",
            )

        with adm.connect() as conn:
            job_row = conn.execute(
                text("SELECT status, attempts, error_message, idempotency_key FROM public.audit_worker_jobs WHERE job_id = :j"),
                {"j": job_id},
            ).fetchone()
            inv_out, inv_paid = conn.execute(
                text("SELECT outstanding_balance, amount_paid FROM public.ar_invoices WHERE id = :i"),
                {"i": fix["ar_inv_id"]},
            ).fetchone()
            pmt_unalloc = conn.execute(
                text("SELECT unallocated_balance FROM public.customer_payments WHERE id = :p"),
                {"p": fix["ar_pmt_id"]},
            ).scalar_one()
            rev_cnt = conn.execute(
                text("SELECT COUNT(*) FROM public.ar_allocation_reversals WHERE business_id = :b"),
                {"b": fix["biz_id"]},
            ).scalar_one()

        # Verify unchanged balances on error or the proposed partial result on success.
        reversal_id = verify_retry(
            side="AR", job_id=job_id, key=idem_key, first=res1, second=res2,
            nonces=seen_nonces, expected_nonce=_deterministic_nonce_from_idem(idem_key),
            job_row=job_row, current=(inv_out, inv_paid, pmt_unalloc, rev_cnt),
            original=Decimal("10000.00"), amount=Decimal("2500.00"),
        )

        with adm.connect() as conn:
            saved = conn.execute(
                text("SELECT result_json FROM public.audit_worker_jobs WHERE job_id=:j AND business_id=:b"),
                {"j": job_id, "b": fix["biz_id"]},
            ).scalar_one()
            saved = saved if isinstance(saved, dict) else json.loads(saved)
            assert saved == res2["result"]
            ledger = conn.execute(
                text("SELECT id, original_allocation_id, reversed_amount FROM public.ar_allocation_reversals "
                     "WHERE business_id=:b"), {"b": fix["biz_id"]},
            ).one()
            assert tuple(ledger) == (reversal_id, fix["ar_alloc_id"], Decimal("2500.00"))

    def test_real_pg_ap_8000_payment_3000_correction_traces_missing_nonce_and_blocked_sp(
        self, pg_engines, real_pg_fixture
    ) -> None:
        adm, app, kms = pg_engines
        fix = real_pg_fixture
        idp = TestIdentityAuthority()
        w_priv, w_pub = WorkerContextEncryption.generate_keypair()
        kms_p = VolatileMemoryKMSProvider(key_id=fix["key_id"], private_key_hex=fix["priv_hex"])
        token = idp.mint_token(subject=fix["owner_id"])
        idem_key = f"rl_ap_idem_{fix['suffix']}"

        job_id = AuditWorkerService.enqueue_job(
            business_id=fix["biz_id"],
            job_type="AP_REVERSAL",
            idempotency_key=idem_key,
            auth_token=token,
            payload={"allocation_id": fix["ap_alloc_id"], "reversed_amount": 3000.00, "reason": "AP partial 3000"},
            worker_public_key_pem=w_pub,
            app_engine=app,
        )

        seen_nonces: list[str] = []
        orig_build = AuditSigningService.build_canonical_payload

        def _spy_build(*args, **kwargs):
            seen_nonces.append(kwargs["nonce"])
            if len(seen_nonces) == 1:
                # Deterministic interruption before any signature or financial SQL.
                raise TimeoutError("test interruption before signing")
            return orig_build(*args, **kwargs)

        with isolate_job(adm, job_id), patch.object(
            AuditSigningService, "build_canonical_payload", side_effect=_spy_build
        ):
            res1 = AuditWorkerService.claim_and_process_job(
                worker_engine=kms, worker_private_key_pem=w_priv, idp_public_key_pem=idp.public_key_pem,
                kms_provider=kms_p, lease_owner="w-ap-1",
            )
            check_identity(res1, job_id)
            assert res1["status"] == "PENDING" and res1.get("error") == "TimeoutError"
            res2 = AuditWorkerService.claim_and_process_job(
                worker_engine=kms, worker_private_key_pem=w_priv, idp_public_key_pem=idp.public_key_pem,
                kms_provider=kms_p, lease_owner="w-ap-2",
            )

        with adm.connect() as conn:
            job_row = conn.execute(
                text("SELECT status, attempts, error_message, idempotency_key FROM public.audit_worker_jobs WHERE job_id = :j"),
                {"j": job_id},
            ).fetchone()
            bill_out, bill_paid = conn.execute(
                text("SELECT outstanding_balance, amount_paid FROM public.vendor_bills WHERE id = :i"),
                {"i": fix["ap_bill_id"]},
            ).fetchone()
            pmt_unalloc = conn.execute(
                text("SELECT unallocated_balance FROM public.vendor_payments WHERE id = :p"),
                {"p": fix["ap_pmt_id"]},
            ).scalar_one()
            rev_cnt = conn.execute(
                text("SELECT COUNT(*) FROM public.vendor_allocation_reversals WHERE business_id = :b"),
                {"b": fix["biz_id"]},
            ).scalar_one()

        reversal_id = verify_retry(
            side="AP", job_id=job_id, key=idem_key, first=res1, second=res2,
            nonces=seen_nonces, expected_nonce=_deterministic_nonce_from_idem(idem_key),
            job_row=job_row, current=(bill_out, bill_paid, pmt_unalloc, rev_cnt),
            original=Decimal("8000.00"), amount=Decimal("3000.00"),
        )

        with adm.connect() as conn:
            saved = conn.execute(
                text("SELECT result_json FROM public.audit_worker_jobs WHERE job_id=:j AND business_id=:b"),
                {"j": job_id, "b": fix["biz_id"]},
            ).scalar_one()
            saved = saved if isinstance(saved, dict) else json.loads(saved)
            assert saved == res2["result"]
            ledger = conn.execute(
                text("SELECT id, vendor_allocation_id, reversed_amount FROM public.vendor_allocation_reversals "
                     "WHERE business_id=:b"), {"b": fix["biz_id"]},
            ).one()
            assert tuple(ledger) == (reversal_id, fix["ap_alloc_id"], Decimal("3000.00"))

    def test_real_pg_stale_worker_ack_must_not_overwrite_replacement_claim(
        self, pg_engines, real_pg_fixture
    ) -> None:
        """Real PostgreSQL proof: checks whether stale worker-1 ACK is fenced when worker-2 holds lease.

        Calls the same acknowledgement method used on success and failure.
        """
        adm, app, kms = pg_engines
        fix = real_pg_fixture
        idp = TestIdentityAuthority()
        w_priv, w_pub = WorkerContextEncryption.generate_keypair()
        token = idp.mint_token(subject=fix["owner_id"])
        job_id = AuditWorkerService.enqueue_job(
            business_id=fix["biz_id"],
            job_type="AR_REVERSAL",
            idempotency_key=f"rl_stale_{fix['suffix']}",
            auth_token=token,
            payload={"allocation_id": fix["ar_alloc_id"], "reversed_amount": 2500.00, "reason": "stale lease test"},
            worker_public_key_pem=w_pub,
            app_engine=app,
        )
        # Simulate worker-1 claimed job, lease expired, and worker-2 reclaimed it (now lease_owner='worker-2', attempts=2).
        with adm.connect() as conn:
            with conn.begin():
                job_db_id = conn.execute(
                    text("""
                        UPDATE public.audit_worker_jobs
                        SET status = 'CLAIMED',
                            lease_owner = 'worker-2',
                            attempts = 2,
                            lease_expires_at = NOW() + INTERVAL '60 seconds'
                        WHERE job_id = :j
                        RETURNING id
                    """),
                    {"j": job_id},
                ).scalar_one()

        affected = AuditWorkerService._finish_claim(
            kms, row_id=job_db_id, job_id=job_id, owner="worker-1", attempt=1,
            status="COMPLETED", result={"reversal_id": 999, "writer": "stale-worker-1"},
        )

        with adm.connect() as conn:
            status_after, owner_after = conn.execute(
                text("SELECT status, lease_owner FROM public.audit_worker_jobs WHERE id = :id"),
                {"id": job_db_id},
            ).fetchone()

        assert affected == 0 and status_after == "CLAIMED" and owner_after == "worker-2", (
            f"DEFECT CONFIRMED (real PG): stale worker UPDATE affected {affected} row(s) without lease fencing; "
            f"status={status_after}, lease_owner={owner_after} (audit_worker_service.py:771 lacks lease_owner/attempts guard)."
        )

    def test_real_pg_cash_review_reverse_is_separate_from_audit_chain_ledger(
        self, pg_engines, real_pg_fixture
    ) -> None:
        """Proves CashReviewService.reverse_allocation writes operational/cash-review tables ONLY
        and never touches ar_allocation_reversals or business_audit_chains (no shared boundary)."""
        adm, _app, _kms = pg_engines
        fix = real_pg_fixture
        SL = sessionmaker(bind=adm, autoflush=False, autocommit=False)
        db = SL()
        try:
            svc = CashReviewService(db)
            out1 = svc.reverse_allocation(
                business_id=fix["biz_id"],
                allocation_id=fix["ar_alloc_id"],
                reason="Cash review full reversal boundary check",
                actor_user_id=fix["owner_id"],
                reversal_date=date(2026, 12, 19),
                idempotency_key=f"cr_rev_{fix['suffix']}",
            )
            assert out1["already_reversed"] is False
            assert out1["reversed_inr"] == "10000.00"
            assert out1["invoice_outstanding_inr"] == "10000.00"
            assert out1["payment_unallocated_inr"] == "10000.00"

            # Replaying CashReviewService full reversal is idempotent (0 extra movement).
            out2 = svc.reverse_allocation(
                business_id=fix["biz_id"],
                allocation_id=fix["ar_alloc_id"],
                reason="Replay should be no-op",
                actor_user_id=fix["owner_id"],
                reversal_date=date(2026, 12, 19),
                idempotency_key=f"cr_rev_{fix['suffix']}",
            )
            assert out2["already_reversed"] is True
            assert out2["invoice_outstanding_inr"] == "10000.00"
            assert out2["payment_unallocated_inr"] == "10000.00"
        finally:
            db.close()

        with adm.connect() as conn:
            ar_rev_rows = conn.execute(
                text("SELECT COUNT(*) FROM public.ar_allocation_reversals WHERE business_id = :b"),
                {"b": fix["biz_id"]},
            ).scalar_one()
            chain_rows = conn.execute(
                text("SELECT COUNT(*) FROM public.business_audit_chains WHERE business_id = :b"),
                {"b": fix["biz_id"]},
            ).scalar_one()
            evt_rows = conn.execute(
                text("SELECT COUNT(*) FROM public.receipt_allocation_events WHERE business_id = :b AND event_type = 'REVERSED'"),
                {"b": fix["biz_id"]},
            ).scalar_one()
        assert evt_rows == 1
        assert ar_rev_rows == 0
        assert chain_rows == 0


# ==============================================================================
# PART 2: SIMULATED WORKER CONTRACT TESTS (IN-MEMORY ONLY — NOT REAL PG!)
# ==============================================================================

@dataclass
class _SimJob:
    job_id: str
    idempotency_key: str
    alloc_type: str  # "AR" | "AP"
    alloc_id: int
    amount_paise: int
    payload_nonce: str | None = None
    status: str = "PENDING"
    lease_owner: str | None = None
    lease_epoch: int = 0
    result: dict[str, Any] | None = None


@dataclass
class _SimReversalStore:
    """In-memory target-contract simulator (strictly NOT a PostgreSQL routine!)."""

    alloc_total_paise: dict[tuple[str, int], int]
    payment_total_paise: dict[tuple[str, int], int]
    reversals: list[dict[str, Any]] = field(default_factory=list)
    by_idem: dict[str, dict[str, Any]] = field(default_factory=dict)
    nonces: set[str] = field(default_factory=set)
    jobs: dict[str, _SimJob] = field(default_factory=dict)

    def applied_paise(self, alloc_type: str, alloc_id: int) -> int:
        rev = sum(r["amount_paise"] for r in self.reversals if r["alloc_type"] == alloc_type and r["alloc_id"] == alloc_id)
        return self.alloc_total_paise[(alloc_type, alloc_id)] - rev

    def unapplied_paise(self, alloc_type: str, alloc_id: int) -> int:
        return self.payment_total_paise[(alloc_type, alloc_id)] - self.applied_paise(alloc_type, alloc_id)

    def claim(self, job_id: str, worker_id: str) -> tuple[int, str]:
        job = self.jobs[job_id]
        job.status = "CLAIMED"
        job.lease_owner = worker_id
        job.lease_epoch += 1
        op_nonce = job.payload_nonce or _deterministic_nonce_from_idem(job.idempotency_key)
        return job.lease_epoch, op_nonce

    def commit_reversal(self, job: _SimJob, op_nonce: str) -> dict[str, Any]:
        # Idempotency check BEFORE nonce or balance mutation
        existing = self.by_idem.get(job.idempotency_key)
        if existing is not None:
            if (
                existing["alloc_type"] != job.alloc_type
                or existing["alloc_id"] != job.alloc_id
                or existing["amount_paise"] != job.amount_paise
            ):
                raise ValueError(f"IDEMPOTENCY_CONFLICT for {job.idempotency_key}")
            return {"reversal_id": existing["reversal_id"], "replayed": True}

        if op_nonce in self.nonces:
            raise ValueError(f"REPLAY_DETECTED for nonce {op_nonce}")

        if job.amount_paise > self.applied_paise(job.alloc_type, job.alloc_id):
            raise ValueError("EXCESS_REVERSAL")

        rec = {
            "reversal_id": len(self.reversals) + 1,
            "idempotency_key": job.idempotency_key,
            "nonce": op_nonce,
            "alloc_type": job.alloc_type,
            "alloc_id": job.alloc_id,
            "amount_paise": job.amount_paise,
        }
        self.reversals.append(rec)
        self.by_idem[job.idempotency_key] = rec
        self.nonces.add(op_nonce)
        return {"reversal_id": rec["reversal_id"], "replayed": False}

    def ack_job_fenced(self, job_id: str, worker_id: str, lease_epoch: int, result: dict[str, Any]) -> bool:
        job = self.jobs[job_id]
        if job.status != "CLAIMED" or job.lease_owner != worker_id or job.lease_epoch != lease_epoch:
            return False
        job.status = "COMPLETED"
        job.result = result
        return True


def _mk_sim_store() -> _SimReversalStore:
    return _SimReversalStore(
        alloc_total_paise={("AR", 1): 1_000_000, ("AP", 1): 800_000},
        payment_total_paise={("AR", 1): 1_000_000, ("AP", 1): 800_000},
    )


class TestSimulatedWorkerRetryContract:
    """In-memory simulation ONLY (zero PostgreSQL calls; proves target contract independently)."""

    @pytest.mark.parametrize(
        "alloc_type,total_p,corr_p,exp_applied_p,exp_unapplied_p",
        [("AR", 1_000_000, 250_000, 750_000, 250_000), ("AP", 800_000, 300_000, 500_000, 300_000)],
    )
    def test_sim_identical_retry_leaves_exact_balance_and_single_row(
        self, alloc_type, total_p, corr_p, exp_applied_p, exp_unapplied_p
    ) -> None:
        st = _mk_sim_store()
        j = _SimJob("j1", f"idem-{alloc_type}-1", alloc_type, 1, corr_p, payload_nonce=None)
        st.jobs["j1"] = j
        ep1, n1 = st.claim("j1", "w1")
        r1 = st.commit_reversal(j, n1)
        assert st.ack_job_fenced("j1", "w1", ep1, r1) is True

        # Retry with identical idempotency_key + same amount (even after crash before ACK)
        r2 = st.commit_reversal(j, _deterministic_nonce_from_idem(j.idempotency_key))
        assert r2["replayed"] is True and r2["reversal_id"] == r1["reversal_id"]
        assert len(st.reversals) == 1
        assert st.applied_paise(alloc_type, 1) == exp_applied_p
        assert st.unapplied_paise(alloc_type, 1) == exp_unapplied_p
        assert st.payment_total_paise[(alloc_type, 1)] == total_p  # zero additional cash movement

    @pytest.mark.parametrize("alloc_type,corr_p", [("AR", 250_000), ("AP", 300_000)])
    def test_sim_same_identifier_changed_amount_rejected_without_mutation(self, alloc_type, corr_p) -> None:
        st = _mk_sim_store()
        j1 = _SimJob("j1", f"idem-{alloc_type}-mut", alloc_type, 1, corr_p)
        st.jobs["j1"] = j1
        ep1, n1 = st.claim("j1", "w1")
        st.commit_reversal(j1, n1)
        st.ack_job_fenced("j1", "w1", ep1, {"ok": True})

        j_changed = _SimJob("j2", f"idem-{alloc_type}-mut", alloc_type, 1, corr_p + 100)
        with pytest.raises(ValueError, match="IDEMPOTENCY_CONFLICT"):
            st.commit_reversal(j_changed, _deterministic_nonce_from_idem(j_changed.idempotency_key))
        assert len(st.reversals) == 1
        assert st.unapplied_paise(alloc_type, 1) == corr_p

    @pytest.mark.parametrize("alloc_type,total_p,corr_p", [("AR", 1_000_000, 250_000), ("AP", 800_000, 300_000)])
    def test_sim_two_distinct_equal_value_requests_both_apply(self, alloc_type, total_p, corr_p) -> None:
        st = _mk_sim_store()
        for idx in (1, 2):
            j = _SimJob(f"j{idx}", f"idem-{alloc_type}-eq-{idx}", alloc_type, 1, corr_p, payload_nonce=None)
            st.jobs[j.job_id] = j
            ep, n = st.claim(j.job_id, "w1")
            res = st.commit_reversal(j, n)
            assert st.ack_job_fenced(j.job_id, "w1", ep, res) is True
        assert len(st.reversals) == 2
        assert st.applied_paise(alloc_type, 1) == total_p - (2 * corr_p)
        assert st.unapplied_paise(alloc_type, 1) == 2 * corr_p
        assert st.payment_total_paise[(alloc_type, 1)] == total_p

    @pytest.mark.parametrize(
        "alloc_type,corr_p,exp_applied_p",
        [("AR", 250_000, 750_000), ("AP", 300_000, 500_000)],
    )
    def test_sim_worker_crash_after_commit_before_ack_and_stale_worker_after_replacement(
        self, alloc_type, corr_p, exp_applied_p
    ) -> None:
        st = _mk_sim_store()
        j = _SimJob("jc", f"idem-{alloc_type}-crash", alloc_type, 1, corr_p, payload_nonce=None)
        st.jobs["jc"] = j

        # Worker 1 claims, commits financial reversal, then stalls/crashes BEFORE ACK.
        ep1, n1 = st.claim("jc", "worker-1")
        r1 = st.commit_reversal(j, n1)
        assert j.status == "CLAIMED"
        assert len(st.reversals) == 1

        # Lease expires; replacement Worker 2 claims SAME job without payload nonce -> SAME op_nonce!
        ep2, n2 = st.claim("jc", "worker-2")
        assert ep2 == ep1 + 1
        assert n2 == n1
        r2 = st.commit_reversal(j, n2)
        assert r2["replayed"] is True and r2["reversal_id"] == r1["reversal_id"]
        assert st.ack_job_fenced("jc", "worker-2", ep2, r2) is True

        # Stale Worker 1 wakes up late and tries to overwrite job ACK -> MUST be rejected!
        assert st.ack_job_fenced("jc", "worker-1", ep1, {"reversal_id": 99999, "stale": True}) is False
        assert j.status == "COMPLETED"
        assert j.lease_owner == "worker-2"
        assert j.result == r2
        assert len(st.reversals) == 1
        assert st.applied_paise(alloc_type, 1) == exp_applied_p
        assert st.unapplied_paise(alloc_type, 1) == corr_p
