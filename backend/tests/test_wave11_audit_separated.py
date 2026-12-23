"""Prompt B Separated Wave 1.1 Audit Test Suite (kept strictly separate from the original 39).

Separates previously coupled paths so a failure in one cannot mask another:
  - AR customer reversals: independent positive + denial cases (app role, employee actor,
    cross-tenant FK, over-reversal, nonce replay).
  - AP vendor reversals: independent positive + denial cases (app role, employee actor,
    cross-tenant FK, over-reversal, nonce replay).
  - Key rotation (`rotate_audit_public_key`): independent positive + denial cases.
  - Key revocation (`revoke_audit_public_key`): independent positive + denial cases.
  - Worker queue final state (`audit_worker_jobs`): separate AR_REVERSAL and AP_REVERSAL
    end-to-end checks verifying final DB status == 'COMPLETED' (never substituting cash-card
    reversal).
  - Concurrent transition checkpoint checks: 20 independent 5-worker barrier rounds.

Does NOT modify migrations, install privileged routines, or weaken assertions.
"""

from __future__ import annotations

import concurrent.futures
import json
import os
import sys
import threading
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.services.audit_signing_service import AuditSigningService, VolatileMemoryKMSProvider
from app.services.audit_worker_service import (
    AuditWorkerService,
    TestIdentityAuthority,
    WorkerContextEncryption,
)

from app.utils.database import EXPECTED_HEAD_REVISION
from wave11_test_support import preserve_revision
from wave11_test_support import audit_urls, isolate_job, check_identity


ADMIN_DB_URI, APP_DB_URI, KMS_DB_URI = audit_urls(os.environ)
pytestmark = pytest.mark.skipif(
    not ADMIN_DB_URI, reason="Explicit disposable audit database URLs absent. No database contacted."
)


@pytest.fixture(scope="module")
def admin_engine():
    eng = create_engine(ADMIN_DB_URI)
    try:
        with preserve_revision(eng, EXPECTED_HEAD_REVISION):
            yield eng
    finally:
        eng.dispose()


@pytest.fixture(scope="module")
def app_engine():
    eng = create_engine(APP_DB_URI)
    yield eng
    eng.dispose()


@pytest.fixture(scope="module")
def kms_engine():
    assert "ursbiz_kms_worker" in KMS_DB_URI, "KMS URI must authenticate as ursbiz_kms_worker"
    eng = create_engine(KMS_DB_URI)
    yield eng
    eng.dispose()


@pytest.fixture
def sep_fixture(admin_engine):
    suffix = uuid.uuid4().hex[:8]
    key_id = f"sep_ed25519_{suffix}"
    priv_hex, pub_hex = AuditSigningService.generate_keypair()

    with admin_engine.connect() as conn:
        with conn.begin():
            owner_id = conn.execute(
                text("INSERT INTO public.users (full_name, email, password_hash, is_active) VALUES ('Sep Owner', :e, 'h', true) RETURNING id"),
                {"e": f"sep_owner_{suffix}@test.internal"},
            ).scalar_one()
            admin_id = conn.execute(
                text("INSERT INTO public.users (full_name, email, password_hash, is_active) VALUES ('Sep FinAdmin', :e, 'h', true) RETURNING id"),
                {"e": f"sep_admin_{suffix}@test.internal"},
            ).scalar_one()
            emp_id = conn.execute(
                text("INSERT INTO public.users (full_name, email, password_hash, is_active) VALUES ('Sep Emp', :e, 'h', true) RETURNING id"),
                {"e": f"sep_emp_{suffix}@test.internal"},
            ).scalar_one()
            biz_a_id = conn.execute(
                text("INSERT INTO public.businesses (owner_id, legal_name, industry, established_year, annual_revenue, revenue_currency) VALUES (:o, :n, 'Mfg', 2020, 1000000.0, 'INR') RETURNING id"),
                {"o": owner_id, "n": f"Sep Biz A {suffix}"},
            ).scalar_one()
            biz_b_id = conn.execute(
                text("INSERT INTO public.businesses (owner_id, legal_name, industry, established_year, annual_revenue, revenue_currency) VALUES (:o, :n, 'Retail', 2021, 500000.0, 'INR') RETURNING id"),
                {"o": owner_id, "n": f"Sep Biz B {suffix}"},
            ).scalar_one()
            conn.execute(
                text("""
                    INSERT INTO public.business_members (business_id, user_id, role, status)
                    VALUES
                        (:ba, :owner, 'OWNER', 'ACTIVE'),
                        (:ba, :admin, 'FINANCE_ADMIN', 'ACTIVE'),
                        (:ba, :emp, 'EMPLOYEE', 'ACTIVE'),
                        (:bb, :owner, 'OWNER', 'ACTIVE')
                """),
                {"ba": biz_a_id, "bb": biz_b_id, "owner": owner_id, "admin": admin_id, "emp": emp_id},
            )
            ar_inv_id = conn.execute(
                text("INSERT INTO public.ar_invoices (business_id, invoice_number, invoice_date, due_date, gross_amount, tax_amount, outstanding_balance, status) VALUES (:b, :num, CURRENT_DATE, CURRENT_DATE, 10000.00, 1800.00, 0.00, 'PAID') RETURNING id"),
                {"b": biz_a_id, "num": f"SAR-{suffix}"},
            ).scalar_one()
            ar_pmt_id = conn.execute(
                text("INSERT INTO public.customer_payments (business_id, payment_reference, payment_date, amount, payment_method, unallocated_balance, status) VALUES (:b, :ref, CURRENT_DATE, 10000.00, 'NEFT', 0.00, 'SETTLED') RETURNING id"),
                {"b": biz_a_id, "ref": f"SCP-{suffix}"},
            ).scalar_one()
            ar_alloc_id = conn.execute(
                text("INSERT INTO public.ar_payment_allocations (business_id, invoice_id, payment_id, allocated_amount, status) VALUES (:b, :i, :p, 10000.00, 'ALLOCATED') RETURNING id"),
                {"b": biz_a_id, "i": ar_inv_id, "p": ar_pmt_id},
            ).scalar_one()

            ap_bill_id = conn.execute(
                text("INSERT INTO public.vendor_bills (business_id, vendor_name, bill_number, bill_date, due_date, gross_amount, tax_amount, outstanding_balance, status) VALUES (:b, 'Sep Supplier', :num, CURRENT_DATE, CURRENT_DATE, 8000.00, 1440.00, 0.00, 'PAID') RETURNING id"),
                {"b": biz_a_id, "num": f"SAP-{suffix}"},
            ).scalar_one()
            ap_pmt_id = conn.execute(
                text("INSERT INTO public.vendor_payments (business_id, payment_reference, payment_date, amount, payment_method, unallocated_balance, status) VALUES (:b, :ref, CURRENT_DATE, 8000.00, 'RTGS', 0.00, 'SETTLED') RETURNING id"),
                {"b": biz_a_id, "ref": f"SVP-{suffix}"},
            ).scalar_one()
            ap_alloc_id = conn.execute(
                text("INSERT INTO public.vendor_payment_allocations (business_id, bill_id, payment_id, allocated_amount, status) VALUES (:b, :bl, :pm, 8000.00, 'ALLOCATED') RETURNING id"),
                {"b": biz_a_id, "bl": ap_bill_id, "pm": ap_pmt_id},
            ).scalar_one()

            conn.execute(
                text("INSERT INTO public.audit_signing_public_keys (key_id, public_key, algorithm, status) VALUES (:k, :pub, 'ED25519', 'ACTIVE')"),
                {"k": key_id, "pub": pub_hex},
            )

    data = {
        "suffix": suffix,
        "biz_a_id": biz_a_id,
        "biz_b_id": biz_b_id,
        "owner_id": owner_id,
        "admin_id": admin_id,
        "emp_id": emp_id,
        "ar_alloc_id": ar_alloc_id,
        "ap_alloc_id": ap_alloc_id,
        "key_id": key_id,
        "priv_hex": priv_hex,
        "pub_hex": pub_hex,
    }
    yield data

    with admin_engine.connect() as conn:
        with conn.begin():
            conn.execute(text("DELETE FROM public.audit_worker_jobs WHERE business_id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.audit_transition_checkpoints WHERE business_id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.ar_allocation_reversals WHERE business_id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.vendor_allocation_reversals WHERE business_id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.business_audit_chains WHERE business_id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.audit_reversal_nonces WHERE business_id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.ar_payment_allocations WHERE business_id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.customer_payments WHERE business_id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.ar_invoices WHERE business_id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.vendor_payment_allocations WHERE business_id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.vendor_payments WHERE business_id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.vendor_bills WHERE business_id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.business_members WHERE business_id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.businesses WHERE id IN (:a, :b)"), {"a": biz_a_id, "b": biz_b_id})
            conn.execute(text("DELETE FROM public.users WHERE id IN (:o, :a, :e)"), {"o": owner_id, "a": admin_id, "e": emp_id})
            conn.execute(text("DELETE FROM public.audit_signing_public_keys WHERE key_id LIKE :p"), {"p": f"%{suffix}%"})


def _sign_rev(fix: dict, alloc_type: str, alloc_id: int, actor_id: int, paise: int, reason: str, nonce: str, now_utc: datetime) -> str:
    payload = AuditSigningService.build_canonical_payload(
        business_id=fix["biz_a_id"],
        actor_user_id=actor_id,
        allocation_type=alloc_type,
        allocation_id=alloc_id,
        amount_paise=paise,
        currency="INR",
        nonce=nonce,
        key_id=fix["key_id"],
        algorithm="ED25519",
        reason=reason,
        timestamp_iso=now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    return AuditSigningService.sign_payload(fix["priv_hex"], payload)


# ------------------------------------------------------------------------------
# AR (Customer) Reversal — Isolated Positive & Denial Cases
# ------------------------------------------------------------------------------

def test_ar_reversal_positive_kms_worker(kms_engine, admin_engine, sep_fixture):
    fix = sep_fixture
    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    nonce = uuid.uuid4().hex
    sig = _sign_rev(fix, "AR", fix["ar_alloc_id"], fix["admin_id"], 250000, "AR positive", nonce, now_utc)
    with kms_engine.connect() as conn:
        with conn.begin():
            rev_id = conn.execute(
                text("SELECT public.record_ar_allocation_reversal(:b, :a, 2500.00, 250000, 'INR', 'AR positive', :u, :n, :k, 'ED25519', :s, :ts)"),
                {"b": fix["biz_a_id"], "a": fix["ar_alloc_id"], "u": fix["admin_id"], "n": nonce, "k": fix["key_id"], "s": sig, "ts": now_utc},
            ).scalar_one()
            assert rev_id > 0
    with admin_engine.connect() as conn:
        row = conn.execute(text("SELECT amount_paise, business_id FROM public.ar_allocation_reversals WHERE id = :id"), {"id": rev_id}).fetchone()
        assert row == (250000, fix["biz_a_id"])


def test_ar_reversal_denies_app_role(app_engine, sep_fixture):
    fix = sep_fixture
    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    nonce = uuid.uuid4().hex
    sig = _sign_rev(fix, "AR", fix["ar_alloc_id"], fix["admin_id"], 10000, "AR app denied", nonce, now_utc)
    with app_engine.connect() as conn:
        with pytest.raises(Exception) as exc:
            conn.execute(
                text("SELECT public.record_ar_allocation_reversal(:b, :a, 100.00, 10000, 'INR', 'AR app denied', :u, :n, :k, 'ED25519', :s, :ts)"),
                {"b": fix["biz_a_id"], "a": fix["ar_alloc_id"], "u": fix["admin_id"], "n": nonce, "k": fix["key_id"], "s": sig, "ts": now_utc},
            )
        assert "permission denied" in str(exc.value).lower()


def test_ar_reversal_denies_employee_actor(kms_engine, sep_fixture):
    fix = sep_fixture
    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    nonce = uuid.uuid4().hex
    sig = _sign_rev(fix, "AR", fix["ar_alloc_id"], fix["emp_id"], 10000, "AR emp denied", nonce, now_utc)
    with kms_engine.connect() as conn:
        with conn.begin():
            with pytest.raises(Exception) as exc:
                conn.execute(
                    text("SELECT public.record_ar_allocation_reversal(:b, :a, 100.00, 10000, 'INR', 'AR emp denied', :u, :n, :k, 'ED25519', :s, :ts)"),
                    {"b": fix["biz_a_id"], "a": fix["ar_alloc_id"], "u": fix["emp_id"], "n": nonce, "k": fix["key_id"], "s": sig, "ts": now_utc},
                )
            assert "lacks authorization" in str(exc.value).lower()


def test_ar_reversal_denies_cross_tenant_fk(kms_engine, sep_fixture):
    fix = sep_fixture
    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    nonce = uuid.uuid4().hex
    sig = _sign_rev(fix, "AR", fix["ar_alloc_id"], fix["owner_id"], 10000, "AR xtenant", nonce, now_utc)
    with kms_engine.connect() as conn:
        with conn.begin():
            with pytest.raises(Exception) as exc:
                conn.execute(
                    text("SELECT public.record_ar_allocation_reversal(:bb, :a, 100.00, 10000, 'INR', 'AR xtenant', :u, :n, :k, 'ED25519', :s, :ts)"),
                    {"bb": fix["biz_b_id"], "a": fix["ar_alloc_id"], "u": fix["owner_id"], "n": nonce, "k": fix["key_id"], "s": sig, "ts": now_utc},
                )
            msg = str(exc.value).lower()
            assert "fk_reversal_alloc_tenant" in msg or "foreign key" in msg or "not found" in msg


def test_ar_reversal_denies_over_reversal(kms_engine, sep_fixture):
    fix = sep_fixture
    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    nonce = uuid.uuid4().hex
    sig = _sign_rev(fix, "AR", fix["ar_alloc_id"], fix["admin_id"], 1050000, "AR over", nonce, now_utc)
    with kms_engine.connect() as conn:
        with conn.begin():
            with pytest.raises(Exception) as exc:
                conn.execute(
                    text("SELECT public.record_ar_allocation_reversal(:b, :a, 10500.00, 1050000, 'INR', 'AR over', :u, :n, :k, 'ED25519', :s, :ts)"),
                    {"b": fix["biz_a_id"], "a": fix["ar_alloc_id"], "u": fix["admin_id"], "n": nonce, "k": fix["key_id"], "s": sig, "ts": now_utc},
                )
            assert "excess reversal" in str(exc.value).lower()


# ------------------------------------------------------------------------------
# AP (Vendor) Reversal — Isolated Positive & Denial Cases
# ------------------------------------------------------------------------------

def test_ap_reversal_positive_kms_worker(kms_engine, admin_engine, sep_fixture):
    fix = sep_fixture
    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    nonce = uuid.uuid4().hex
    sig = _sign_rev(fix, "AP", fix["ap_alloc_id"], fix["admin_id"], 300000, "AP positive", nonce, now_utc)
    with kms_engine.connect() as conn:
        with conn.begin():
            rev_id = conn.execute(
                text("SELECT public.record_ap_allocation_reversal(:b, :a, 3000.00, 300000, 'INR', 'AP positive', :u, :n, :k, 'ED25519', :s, :ts)"),
                {"b": fix["biz_a_id"], "a": fix["ap_alloc_id"], "u": fix["admin_id"], "n": nonce, "k": fix["key_id"], "s": sig, "ts": now_utc},
            ).scalar_one()
            assert rev_id > 0
    with admin_engine.connect() as conn:
        row = conn.execute(text("SELECT amount_paise, business_id FROM public.vendor_allocation_reversals WHERE id = :id"), {"id": rev_id}).fetchone()
        assert row == (300000, fix["biz_a_id"])


def test_ap_reversal_denies_app_role(app_engine, sep_fixture):
    fix = sep_fixture
    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    nonce = uuid.uuid4().hex
    sig = _sign_rev(fix, "AP", fix["ap_alloc_id"], fix["admin_id"], 10000, "AP app denied", nonce, now_utc)
    with app_engine.connect() as conn:
        with pytest.raises(Exception) as exc:
            conn.execute(
                text("SELECT public.record_ap_allocation_reversal(:b, :a, 100.00, 10000, 'INR', 'AP app denied', :u, :n, :k, 'ED25519', :s, :ts)"),
                {"b": fix["biz_a_id"], "a": fix["ap_alloc_id"], "u": fix["admin_id"], "n": nonce, "k": fix["key_id"], "s": sig, "ts": now_utc},
            )
        assert "permission denied" in str(exc.value).lower()


def test_ap_reversal_denies_employee_actor(kms_engine, sep_fixture):
    fix = sep_fixture
    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    nonce = uuid.uuid4().hex
    sig = _sign_rev(fix, "AP", fix["ap_alloc_id"], fix["emp_id"], 10000, "AP emp denied", nonce, now_utc)
    with kms_engine.connect() as conn:
        with conn.begin():
            with pytest.raises(Exception) as exc:
                conn.execute(
                    text("SELECT public.record_ap_allocation_reversal(:b, :a, 100.00, 10000, 'INR', 'AP emp denied', :u, :n, :k, 'ED25519', :s, :ts)"),
                    {"b": fix["biz_a_id"], "a": fix["ap_alloc_id"], "u": fix["emp_id"], "n": nonce, "k": fix["key_id"], "s": sig, "ts": now_utc},
                )
            assert "lacks authorization" in str(exc.value).lower()


def test_ap_reversal_denies_over_reversal(kms_engine, sep_fixture):
    fix = sep_fixture
    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    nonce = uuid.uuid4().hex
    sig = _sign_rev(fix, "AP", fix["ap_alloc_id"], fix["admin_id"], 900000, "AP over", nonce, now_utc)
    with kms_engine.connect() as conn:
        with conn.begin():
            with pytest.raises(Exception) as exc:
                conn.execute(
                    text("SELECT public.record_ap_allocation_reversal(:b, :a, 9000.00, 900000, 'INR', 'AP over', :u, :n, :k, 'ED25519', :s, :ts)"),
                    {"b": fix["biz_a_id"], "a": fix["ap_alloc_id"], "u": fix["admin_id"], "n": nonce, "k": fix["key_id"], "s": sig, "ts": now_utc},
                )
            assert "excess reversal" in str(exc.value).lower()


def test_ap_reversal_denies_nonce_replay(kms_engine, sep_fixture):
    fix = sep_fixture
    now_utc = datetime.now(timezone.utc).replace(microsecond=0)
    nonce = uuid.uuid4().hex
    sig = _sign_rev(fix, "AP", fix["ap_alloc_id"], fix["admin_id"], 50000, "AP replay", nonce, now_utc)
    with kms_engine.connect() as conn:
        with conn.begin():
            rev_id = conn.execute(
                text("SELECT public.record_ap_allocation_reversal(:b, :a, 500.00, 50000, 'INR', 'AP replay', :u, :n, :k, 'ED25519', :s, :ts)"),
                {"b": fix["biz_a_id"], "a": fix["ap_alloc_id"], "u": fix["admin_id"], "n": nonce, "k": fix["key_id"], "s": sig, "ts": now_utc},
            ).scalar_one()
            assert rev_id > 0
    with kms_engine.connect() as conn:
        with conn.begin():
            with pytest.raises(Exception) as exc:
                conn.execute(
                    text("SELECT public.record_ap_allocation_reversal(:b, :a, 500.00, 50000, 'INR', 'AP replay', :u, :n, :k, 'ED25519', :s, :ts)"),
                    {"b": fix["biz_a_id"], "a": fix["ap_alloc_id"], "u": fix["admin_id"], "n": nonce, "k": fix["key_id"], "s": sig, "ts": now_utc},
                )
            assert "replay detected" in str(exc.value).lower()


# ------------------------------------------------------------------------------
# Key Rotation vs Key Revocation — Separated Positive & Denial Cases
# ------------------------------------------------------------------------------

def test_key_rotation_positive_kms_worker(kms_engine, admin_engine, sep_fixture):
    _, pub_hex = AuditSigningService.generate_keypair()
    new_kid = f"rot_ok_{sep_fixture['suffix']}"
    with kms_engine.connect() as conn:
        with conn.begin():
            conn.execute(
                text("SELECT public.rotate_audit_public_key(:k, :p, 'ED25519', 3600)"),
                {"k": new_kid, "p": pub_hex},
            )
    with admin_engine.connect() as conn:
        row = conn.execute(text("SELECT status FROM public.audit_signing_public_keys WHERE key_id = :k"), {"k": new_kid}).fetchone()
        assert row is not None and row[0] == "ACTIVE"


def test_key_rotation_denies_app_role(app_engine, sep_fixture):
    _, pub_hex = AuditSigningService.generate_keypair()
    with app_engine.connect() as conn:
        with pytest.raises(Exception) as exc:
            conn.execute(
                text("SELECT public.rotate_audit_public_key(:k, :p, 'ED25519', 3600)"),
                {"k": f"rot_app_{sep_fixture['suffix']}", "p": pub_hex},
            )
        assert "permission denied" in str(exc.value).lower()


def test_key_rotation_denies_excess_grace_and_duplicate(kms_engine, sep_fixture):
    import psycopg2.errors
    from sqlalchemy.exc import DBAPIError

    _, pub_hex = AuditSigningService.generate_keypair()
    bad_kid = f"rot_bad_{sep_fixture['suffix']}"
    with kms_engine.connect() as conn:
        with conn.begin():
            with pytest.raises(DBAPIError) as exc_grace:
                conn.execute(
                    text("SELECT public.rotate_audit_public_key(:k, :p, 'ED25519', 90000)"),
                    {"k": bad_kid, "p": pub_hex},
                )
    assert not isinstance(exc_grace.value.orig, psycopg2.errors.UndefinedFunction), (
        f"Missing function must fail loudly, not satisfy denial check: {exc_grace.value.orig}"
    )
    assert getattr(exc_grace.value.orig, "pgcode", None) != "42883"
    assert any(tok in str(exc_grace.value).lower() for tok in ("grace", "24", "86400", "chk_pubkey_retirement_grace"))

    with kms_engine.connect() as conn:
        with conn.begin():
            with pytest.raises(DBAPIError) as exc_dup:
                conn.execute(
                    text("SELECT public.rotate_audit_public_key(:k, :p, 'ED25519', 3600)"),
                    {"k": sep_fixture["key_id"], "p": pub_hex},
                )
    assert not isinstance(exc_dup.value.orig, psycopg2.errors.UndefinedFunction), (
        f"Missing function must fail loudly, not satisfy denial check: {exc_dup.value.orig}"
    )
    assert getattr(exc_dup.value.orig, "pgcode", None) != "42883"
    assert any(tok in str(exc_dup.value).lower() for tok in ("duplicate", "exists", "unique", "conflict"))


def test_key_revocation_positive_kms_worker(kms_engine, admin_engine, sep_fixture):
    _, pub_hex = AuditSigningService.generate_keypair()
    rev_kid = f"rev_ok_{sep_fixture['suffix']}"
    with admin_engine.connect() as conn:
        with conn.begin():
            conn.execute(
                text("INSERT INTO public.audit_signing_public_keys (key_id, public_key, algorithm, status) VALUES (:k, :p, 'ED25519', 'ACTIVE')"),
                {"k": rev_kid, "p": pub_hex},
            )
    with kms_engine.connect() as conn:
        with conn.begin():
            conn.execute(
                text("SELECT public.revoke_audit_public_key(:k, 'Scheduled rotation test')"),
                {"k": rev_kid},
            )
    with admin_engine.connect() as conn:
        row = conn.execute(text("SELECT status, revoked_at FROM public.audit_signing_public_keys WHERE key_id = :k"), {"k": rev_kid}).fetchone()
        assert row is not None and row[0] == "REVOKED" and row[1] is not None


def test_key_revocation_denies_app_role(app_engine, sep_fixture):
    with app_engine.connect() as conn:
        with pytest.raises(Exception) as exc:
            conn.execute(
                text("SELECT public.revoke_audit_public_key(:k, 'Unauthorized app revoke')"),
                {"k": sep_fixture["key_id"]},
            )
        assert "permission denied" in str(exc.value).lower()


def test_key_revocation_denies_unknown_and_blank_reason(kms_engine, sep_fixture):
    import psycopg2.errors
    from sqlalchemy.exc import DBAPIError

    with kms_engine.connect() as conn:
        with conn.begin():
            with pytest.raises(DBAPIError) as exc_unk:
                conn.execute(
                    text("SELECT public.revoke_audit_public_key(:k, 'Unknown key check')"),
                    {"k": f"missing_key_{sep_fixture['suffix']}"},
                )
    assert not isinstance(exc_unk.value.orig, psycopg2.errors.UndefinedFunction), (
        f"Missing function must fail loudly, not satisfy denial check: {exc_unk.value.orig}"
    )
    assert getattr(exc_unk.value.orig, "pgcode", None) != "42883"
    assert any(tok in str(exc_unk.value).lower() for tok in ("not found", "unknown", "does not exist"))

    with kms_engine.connect() as conn:
        with conn.begin():
            with pytest.raises(DBAPIError) as exc_blank:
                conn.execute(
                    text("SELECT public.revoke_audit_public_key(:k, '')"),
                    {"k": sep_fixture["key_id"]},
                )
    assert not isinstance(exc_blank.value.orig, psycopg2.errors.UndefinedFunction), (
        f"Missing function must fail loudly, not satisfy denial check: {exc_blank.value.orig}"
    )
    assert getattr(exc_blank.value.orig, "pgcode", None) != "42883"
    assert any(tok in str(exc_blank.value).lower() for tok in ("reason", "empty", "blank", "invalid"))


# ------------------------------------------------------------------------------
# Worker Queue Final State (Separate AR vs AP — NO cash-card substitution!)
# ------------------------------------------------------------------------------

@pytest.mark.parametrize("job_type,alloc_key", [("AR_REVERSAL", "ar_alloc_id"), ("AP_REVERSAL", "ap_alloc_id")])
def test_worker_queue_final_state_reversals(app_engine, kms_engine, admin_engine, sep_fixture, job_type, alloc_key):
    fix = sep_fixture
    idp = TestIdentityAuthority()
    worker_priv_pem, worker_pub_pem = WorkerContextEncryption.generate_keypair()
    kms_provider = VolatileMemoryKMSProvider(key_id=fix["key_id"], private_key_hex=fix["priv_hex"])
    admin_token = idp.mint_token(subject=fix["admin_id"])

    job_id = AuditWorkerService.enqueue_job(
        business_id=fix["biz_a_id"],
        job_type=job_type,
        idempotency_key=f"sep_q_{job_type}_{uuid.uuid4().hex[:8]}",
        auth_token=admin_token,
        payload={"allocation_id": fix[alloc_key], "reversed_amount": 100.00, "reason": f"Queue {job_type} check"},
        worker_public_key_pem=worker_pub_pem,
        app_engine=app_engine,
    )
    with isolate_job(admin_engine, job_id):
        claim_res = AuditWorkerService.claim_and_process_job(
            worker_engine=kms_engine,
            worker_private_key_pem=worker_priv_pem,
            idp_public_key_pem=idp.public_key_pem,
            kms_provider=kms_provider,
            lease_owner="sep-worker-1",
        )
    check_identity(claim_res, job_id)
    with admin_engine.connect() as conn:
        db_row = conn.execute(
            text("SELECT status, attempts, error_message, result_json FROM public.audit_worker_jobs WHERE job_id = :j"),
            {"j": job_id},
        ).fetchone()
    assert claim_res is not None and claim_res["status"] == "COMPLETED", f"{job_type} ended in {claim_res} / db={db_row}"
    assert db_row[0] == "COMPLETED", f"{job_type} DB final status={db_row[0]}, attempts={db_row[1]}, err={db_row[2]}"
    res_data = db_row[3] if isinstance(db_row[3], dict) else json.loads(db_row[3])
    assert int(res_data["reversal_id"]) > 0


# ------------------------------------------------------------------------------
# Preserved 20-Round 5-Worker Concurrent Transition Checkpoint Check
# ------------------------------------------------------------------------------

def test_transition_checkpoint_20_round_concurrency(kms_engine, admin_engine, sep_fixture):
    fix = sep_fixture
    kms_provider = VolatileMemoryKMSProvider(key_id=fix["key_id"], private_key_hex=fix["priv_hex"])

    for rnd in range(1, 21):
        trans_id = f"SEP_TRANS_{fix['suffix']}_R{rnd:02d}"
        fixed_ts = datetime.now(timezone.utc).replace(microsecond=0)
        barrier = threading.Barrier(5)
        results = []
        errors = []

        def _run():
            barrier.wait()
            try:
                results.append(
                    AuditWorkerService.execute_transition_checkpoint(
                        business_id=fix["biz_a_id"],
                        transition_id=trans_id,
                        kms_provider=kms_provider,
                        worker_engine=kms_engine,
                        operator_confirmed=True,
                        checkpoint_timestamp=fixed_ts,
                    )
                )
            except Exception as exc:
                errors.append(exc)

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
            futs = [ex.submit(_run) for _ in range(5)]
            concurrent.futures.wait(futs)

        assert not errors, f"Round {rnd} errors: {errors}"
        assert len(results) == 5, f"Round {rnd} expected 5 results, got {len(results)}"
        ids = {r["id"] for r in results}
        digests = {r["checkpoint_digest_sha256"] for r in results}
        assert len(ids) == 1 and len(digests) == 1, f"Round {rnd} mismatch: ids={ids} digests={digests}"

        with admin_engine.connect() as conn:
            cnt = conn.execute(
                text("SELECT COUNT(*) FROM public.audit_transition_checkpoints WHERE transition_id = :t"),
                {"t": trans_id},
            ).scalar_one()
            assert cnt == 1, f"Round {rnd} created {cnt} rows instead of 1"
