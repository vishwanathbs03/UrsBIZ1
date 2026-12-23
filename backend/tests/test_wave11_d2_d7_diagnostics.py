"""Prompt D diagnostic checks for D2 (owner identity) and D7 (real worker completion path).

STRICTLY SEPARATE from:
  - Original 39 tests: backend/tests/test_financial_audit_security.py
  - Separated 19 tests: backend/tests/test_wave11_audit_separated.py
  - Retry/lifecycle 12 tests: backend/tests/test_wave11_retry_and_lifecycle.py
  - Matrix runner 5 tests: backend/tests/test_wave11_matrix_runner.py

Modifies NO application code, NO migrations, NO grants, and NO queue logic.
Uses disposable local PostgreSQL 18 only.
"""

from __future__ import annotations

import json
import os
import sys
import threading
import uuid
from pathlib import Path
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.models.collaboration import BusinessMember, BusinessRole, MemberStatus
from app.models.user import User
from app.repositories.business_repository import BusinessRepository
from app.repositories.user_repository import UserRepository
from app.schemas.business import BusinessMinimalCreate
from app.services.audit_signing_service import AuditSigningService, VolatileMemoryKMSProvider
from app.services.audit_worker_service import (
    AuditWorkerService,
    SecurityViolation,
    TestIdentityAuthority,
    WorkerContextEncryption,
)
from app.services.auth_service import AuthService
from app.services.business_service import BusinessService
from app.services.rbac_service import RBACService

from app.utils.database import EXPECTED_HEAD_REVISION
from wave11_test_support import preserve_revision
from wave11_test_support import audit_urls, isolate_job, check_identity, completed


ADMIN_DB_URI, APP_DB_URI, KMS_DB_URI = audit_urls(os.environ)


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
def d7_fixture(pg_engines):
    adm, _app, _kms = pg_engines
    suffix = uuid.uuid4().hex[:8]
    key_id = f"d7_ed25519_{suffix}"
    priv_hex, pub_hex = AuditSigningService.generate_keypair()

    with adm.connect() as conn:
        with conn.begin():
            owner_id = conn.execute(
                text(
                    "INSERT INTO public.users (full_name, email, password_hash, is_active) "
                    "VALUES ('D7 Owner', :e, 'h', true) RETURNING id"
                ),
                {"e": f"d7_owner_{suffix}@example.com"},
            ).scalar_one()
            biz_id = conn.execute(
                text(
                    "INSERT INTO public.businesses (owner_id, legal_name, industry, established_year, "
                    "annual_revenue, revenue_currency) VALUES (:o, :n, 'Trade', 2022, 0, 'INR') RETURNING id"
                ),
                {"o": owner_id, "n": f"D7 Biz {suffix}"},
            ).scalar_one()
            conn.execute(
                text(
                    "INSERT INTO public.business_members (business_id, user_id, role, status) "
                    "VALUES (:b, :u, 'OWNER', 'ACTIVE')"
                ),
                {"b": biz_id, "u": owner_id},
            )
            ar_inv_id = conn.execute(
                text(
                    "INSERT INTO public.ar_invoices (business_id, invoice_number, invoice_date, due_date, "
                    "gross_amount, tax_amount, amount_paid, outstanding_balance, status) "
                    "VALUES (:b, :num, CURRENT_DATE, CURRENT_DATE, 10000.00, 0.00, 10000.00, 0.00, 'PAID') RETURNING id"
                ),
                {"b": biz_id, "num": f"D7-INV-{suffix}"},
            ).scalar_one()
            ar_pmt_id = conn.execute(
                text(
                    "INSERT INTO public.customer_payments (business_id, payment_reference, payment_date, amount, "
                    "payment_method, unallocated_balance, status) "
                    "VALUES (:b, :ref, CURRENT_DATE, 10000.00, 'NEFT', 0.00, 'SETTLED') RETURNING id"
                ),
                {"b": biz_id, "ref": f"D7-RCP-{suffix}"},
            ).scalar_one()
            ar_alloc_id = conn.execute(
                text(
                    "INSERT INTO public.ar_payment_allocations (business_id, invoice_id, payment_id, "
                    "allocated_amount, status) VALUES (:b, :i, :p, 10000.00, 'ALLOCATED') RETURNING id"
                ),
                {"b": biz_id, "i": ar_inv_id, "p": ar_pmt_id},
            ).scalar_one()
            ap_bill_id = conn.execute(
                text(
                    "INSERT INTO public.vendor_bills (business_id, vendor_name, bill_number, bill_date, due_date, "
                    "gross_amount, tax_amount, amount_paid, outstanding_balance, status) "
                    "VALUES (:b, 'D7 Vendor', :num, CURRENT_DATE, CURRENT_DATE, 8000.00, 0.00, 8000.00, 0.00, 'PAID') RETURNING id"
                ),
                {"b": biz_id, "num": f"D7-BILL-{suffix}"},
            ).scalar_one()
            ap_pmt_id = conn.execute(
                text(
                    "INSERT INTO public.vendor_payments (business_id, payment_reference, payment_date, amount, "
                    "payment_method, unallocated_balance, status) "
                    "VALUES (:b, :ref, CURRENT_DATE, 8000.00, 'RTGS', 0.00, 'SETTLED') RETURNING id"
                ),
                {"b": biz_id, "ref": f"D7-VPMT-{suffix}"},
            ).scalar_one()
            ap_alloc_id = conn.execute(
                text(
                    "INSERT INTO public.vendor_payment_allocations (business_id, bill_id, payment_id, "
                    "allocated_amount, status) VALUES (:b, :bl, :pm, 8000.00, 'ALLOCATED') RETURNING id"
                ),
                {"b": biz_id, "bl": ap_bill_id, "pm": ap_pmt_id},
            ).scalar_one()
            conn.execute(
                text(
                    "INSERT INTO public.audit_signing_public_keys (key_id, public_key, algorithm, status) "
                    "VALUES (:k, :p, 'ED25519', 'ACTIVE')"
                ),
                {"k": key_id, "p": pub_hex},
            )
            conn.execute(
                text(
                    "INSERT INTO public.business_audit_chains "
                    "(business_id, chain_head_digest, reversal_count) "
                    "VALUES (:b, repeat('0', 64), 0)"
                ),
                {"b": biz_id},
            )
            conn.execute(
                text("SELECT set_config('app.testing', 'on', false)")
            )

    kms_provider = VolatileMemoryKMSProvider(key_id=key_id, private_key_hex=priv_hex)
    return {
        "suffix": suffix,
        "owner_id": owner_id,
        "biz_id": biz_id,
        "ar_alloc_id": ar_alloc_id,
        "ap_alloc_id": ap_alloc_id,
        "key_id": key_id,
        "kms_provider": kms_provider,
    }


def _claim_specific_job_with_real_worker_path(
    *,
    worker_engine,
    worker_private_key_pem: str,
    idp_public_key_pem: str,
    kms_provider,
    lease_owner: str,
    lease_seconds: int = 30,
):
    """Call real AuditWorkerService.claim_and_process_job directly (no copied UPDATE SQL)."""
    return AuditWorkerService.claim_and_process_job(
        worker_engine=worker_engine,
        worker_private_key_pem=worker_private_key_pem,
        idp_public_key_pem=idp_public_key_pem,
        kms_provider=kms_provider,
        lease_owner=lease_owner,
        lease_seconds=lease_seconds,
    )


class TestD2OwnerIdentityDiagnostics:
    """Test-only diagnostic facts for D2 — leaves permissions and role enums unchanged."""

    def test_d2_normal_business_creation_owner_vs_worker_and_fks(self, pg_engines) -> None:
        adm, _app, kms = pg_engines
        suffix = uuid.uuid4().hex[:8]
        SL = sessionmaker(bind=adm, autoflush=False, autocommit=False)
        db = SL()
        try:
            owner = User(
                full_name="D2 Primary Owner",
                email=f"d2_owner_{suffix}@example.com",
                password_hash="synthetic_hash",
                is_active=True,
            )
            admin_user = User(
                full_name="D2 Invited Admin",
                email=f"d2_admin_{suffix}@example.com",
                password_hash="synthetic_hash",
                is_active=True,
            )
            revoked_user = User(
                full_name="D2 Revoked Owner Row",
                email=f"d2_revoked_{suffix}@example.com",
                password_hash="synthetic_hash",
                is_active=True,
            )
            db.add_all([owner, admin_user, revoked_user])
            db.commit()
            db.refresh(owner)
            db.refresh(admin_user)
            db.refresh(revoked_user)

            # Normal local app creation path (NO artificial business_members insert!)
            svc = BusinessService(
                repo=BusinessRepository(db),
                auth_service=AuthService(
                    user_repo=UserRepository(db),
                    business_repo=BusinessRepository(db),
                ),
            )
            created = svc.create_minimal(
                owner,
                BusinessMinimalCreate(
                    legal_name=f"D2 Normal Setup {suffix}",
                    industry="Manufacturing",
                    established_year=2020,
                    employee_count=12,
                    annual_revenue=5000000.0,
                    revenue_currency="INR",
                ),
            )
            biz_id = created.business.id

            # 1. Raw table inspection BEFORE any manual business_members row
            owner_col = db.execute(
                text("SELECT owner_id FROM public.businesses WHERE id = :b"),
                {"b": biz_id},
            ).scalar_one()
            initial_members = db.execute(
                text("SELECT user_id, role, status FROM public.business_members WHERE business_id = :b"),
                {"b": biz_id},
            ).fetchall()

            # 2. App RBAC owner resolution (implicit owner_id check)
            from app.models.business import Business

            biz_row = db.get(Business, biz_id)
            rbac_owner_role = RBACService.get_user_business_role(db, owner.id, biz_row)

            # 3. Worker membership check for that implicit primary owner
            idp = TestIdentityAuthority()
            owner_tok = idp.mint_token(subject=owner.id)
            with pytest.raises(SecurityViolation) as owner_worker_exc:
                AuditWorkerService.verify_actor_and_bind(
                    auth_token=owner_tok,
                    business_id=biz_id,
                    worker_engine=kms,
                    idp_public_key_pem=idp.public_key_pem,
                )

            # 4. Comparison: invited Administrator & REVOKED member
            db.add(
                BusinessMember(
                    business_id=biz_id,
                    user_id=admin_user.id,
                    role=BusinessRole.ADMINISTRATOR.value,
                    status=MemberStatus.ACTIVE.value,
                )
            )
            db.add(
                BusinessMember(
                    business_id=biz_id,
                    user_id=revoked_user.id,
                    role="OWNER",
                    status=MemberStatus.REVOKED.value,
                )
            )
            db.commit()

            rbac_admin_role = RBACService.get_user_business_role(db, admin_user.id, biz_row)
            rbac_revoked_role = RBACService.get_user_business_role(db, revoked_user.id, biz_row)

            admin_tok = idp.mint_token(subject=admin_user.id)
            with pytest.raises(SecurityViolation) as admin_worker_exc:
                AuditWorkerService.verify_actor_and_bind(
                    auth_token=admin_tok,
                    business_id=biz_id,
                    worker_engine=kms,
                    idp_public_key_pem=idp.public_key_pem,
                )

            revoked_tok = idp.mint_token(subject=revoked_user.id)
            with pytest.raises(SecurityViolation) as revoked_worker_exc:
                AuditWorkerService.verify_actor_and_bind(
                    auth_token=revoked_tok,
                    business_id=biz_id,
                    worker_engine=kms,
                    idp_public_key_pem=idp.public_key_pem,
                )

            # 5. Inspect real AR/AP reversal actor FK constraints in PostgreSQL catalog
            fk_rows = db.execute(
                text(
                    """
                    SELECT conname, conrelid::regclass::text AS table_name,
                           pg_get_constraintdef(oid) AS def
                    FROM pg_constraint
                    WHERE conname IN ('fk_reversal_actor_tenant', 'fk_ap_reversal_actor_tenant')
                    ORDER BY conname
                    """
                )
            ).fetchall()

            # Observed diagnostic facts (conflicts flagged explicitly, nothing changed!)
            assert owner_col == owner.id
            assert initial_members == [], "Unexpected: normal BusinessService.create_minimal inserted business_members"
            assert rbac_owner_role == BusinessRole.OWNER
            assert "not a member" in str(owner_worker_exc.value).lower()
            assert rbac_admin_role == BusinessRole.ADMINISTRATOR
            assert "requires one of" in str(admin_worker_exc.value).lower()
            assert rbac_revoked_role is None
            assert "revoked" in str(revoked_worker_exc.value).lower()
            assert len(fk_rows) == 2
            for conname, tbl, condef in fk_rows:
                assert "business_members" in condef, f"{conname} on {tbl} did not reference business_members: {condef}"

            print(
                "\nD2_EVIDENCE="
                + json.dumps(
                    {
                        "business_id": biz_id,
                        "businesses_owner_id": owner_col,
                        "initial_business_members_count": len(initial_members),
                        "rbac_primary_owner_role": rbac_owner_role.value,
                        "worker_primary_owner_error": str(owner_worker_exc.value),
                        "business_role_enum_values": [r.value for r in BusinessRole],
                        "rbac_invited_admin_role": rbac_admin_role.value,
                        "worker_invited_admin_error": str(admin_worker_exc.value),
                        "rbac_revoked_role": rbac_revoked_role,
                        "worker_revoked_error": str(revoked_worker_exc.value),
                        "reversal_actor_fks": [
                            {"name": r[0], "table": r[1], "definition": r[2]} for r in fk_rows
                        ],
                    }
                )
            )
        finally:
            db.close()

    def test_d2_remaining_app_roles_and_unrelated_business_comparison(self, pg_engines) -> None:
        """Test-only D2 comparison for Manager, Analyst, Viewer, and an unrelated business.

        Leaves permissions, enums, and worker role allowlist completely unchanged.
        """
        adm, _app, kms = pg_engines
        suffix = uuid.uuid4().hex[:8]
        SL = sessionmaker(bind=adm, autoflush=False, autocommit=False)
        db = SL()
        try:
            from app.models.business import Business

            owner = User(full_name="D2R Owner", email=f"d2r_owner_{suffix}@example.com", password_hash="h", is_active=True)
            mgr = User(full_name="D2R Manager", email=f"d2r_mgr_{suffix}@example.com", password_hash="h", is_active=True)
            analyst = User(full_name="D2R Analyst", email=f"d2r_an_{suffix}@example.com", password_hash="h", is_active=True)
            viewer = User(full_name="D2R Viewer", email=f"d2r_vw_{suffix}@example.com", password_hash="h", is_active=True)
            other_owner = User(full_name="D2R Other Owner", email=f"d2r_oth_{suffix}@example.com", password_hash="h", is_active=True)
            db.add_all([owner, mgr, analyst, viewer, other_owner])
            db.commit()
            for u in (owner, mgr, analyst, viewer, other_owner):
                db.refresh(u)

            svc = BusinessService(
                repo=BusinessRepository(db),
                auth_service=AuthService(user_repo=UserRepository(db), business_repo=BusinessRepository(db)),
            )
            biz_a_id = svc.create_minimal(
                owner,
                BusinessMinimalCreate(
                    legal_name=f"D2R BizA {suffix}", industry="Trade",
                    established_year=2021, employee_count=5, annual_revenue=100000.0, revenue_currency="INR",
                ),
            ).business.id
            biz_b_id = svc.create_minimal(
                other_owner,
                BusinessMinimalCreate(
                    legal_name=f"D2R BizB {suffix}", industry="Trade",
                    established_year=2021, employee_count=5, annual_revenue=100000.0, revenue_currency="INR",
                ),
            ).business.id

            for usr, role_val in (
                (mgr, BusinessRole.MANAGER.value),
                (analyst, BusinessRole.ANALYST.value),
                (viewer, BusinessRole.VIEWER.value),
            ):
                db.add(BusinessMember(business_id=biz_a_id, user_id=usr.id, role=role_val, status=MemberStatus.ACTIVE.value))
            db.add(BusinessMember(business_id=biz_b_id, user_id=other_owner.id, role="OWNER", status=MemberStatus.ACTIVE.value))
            db.commit()

            biz_a = db.get(Business, biz_a_id)
            idp = TestIdentityAuthority()
            obs = {}
            from app.services.rbac_service import Permission
            for label, usr in (
                ("Manager", mgr),
                ("Analyst", analyst),
                ("Viewer", viewer),
                ("UnrelatedBusinessOwner", other_owner),
            ):
                r_role = RBACService.get_user_business_role(db, usr.id, biz_a)
                has_fin_approve = RBACService.has_permission(r_role, Permission.FINANCIAL_APPROVE) if r_role else False
                tok = idp.mint_token(subject=usr.id)
                with pytest.raises(SecurityViolation) as exc:
                    AuditWorkerService.verify_actor_and_bind(
                        auth_token=tok,
                        business_id=biz_a_id,
                        worker_engine=kms,
                        idp_public_key_pem=idp.public_key_pem,
                    )
                obs[label] = {
                    "rbac_role_in_biz_a": r_role.value if r_role else None,
                    "rbac_has_financial_approve": has_fin_approve,
                    "worker_error": str(exc.value),
                }

            assert obs["Manager"]["rbac_role_in_biz_a"] == "Manager"
            assert obs["Manager"]["rbac_has_financial_approve"] is True
            assert obs["Analyst"]["rbac_has_financial_approve"] is False
            assert obs["Viewer"]["rbac_has_financial_approve"] is False
            assert obs["UnrelatedBusinessOwner"]["rbac_role_in_biz_a"] is None
            assert "not a member" in obs["UnrelatedBusinessOwner"]["worker_error"].lower()
            print("\nD2_ROLES_EXTRA_EVIDENCE=" + json.dumps(obs))
        finally:
            db.close()


class TestD7RealWorkerCompletionPathDiagnostics:
    """Calls actual AuditWorkerService.claim_and_process_job (NOT copied UPDATE SQL)."""

    def test_d7_real_claim_and_process_job_late_success_overwrites_replacement_claim(
        self, pg_engines, d7_fixture
    ) -> None:
        adm, app, kms = pg_engines
        fix = d7_fixture
        idp = TestIdentityAuthority()
        w_priv, w_pub = WorkerContextEncryption.generate_keypair()
        token = idp.mint_token(subject=fix["owner_id"])

        job_id = AuditWorkerService.enqueue_job(
            business_id=fix["biz_id"],
            job_type="TRANSITION_CHECKPOINT",
            idempotency_key=f"d7_succ_{fix['suffix']}",
            auth_token=token,
            payload={"transition_id": f"d7_trans_succ_{fix['suffix']}"},
            worker_public_key_pem=w_pub,
            app_engine=app,
        )
        with isolate_job(adm, job_id):
            real_exec = AuditWorkerService.execute_transition_checkpoint
            w1_entered = threading.Event()
            release_w1 = threading.Event()
            w1_out: dict = {}

            def paused_exec(**kwargs):
                if kwargs.get("transition_id") == f"d7_trans_succ_{fix['suffix']}":
                    if not w1_entered.is_set():
                        # Worker 1 pauses after claim, before acknowledging completion.
                        w1_entered.set()
                        release_w1.wait(timeout=10)
                        return {"status": "STALE_W1_RETURN", "writer": "stale-worker-1"}
                return real_exec(**kwargs)

            with patch.object(AuditWorkerService, "execute_transition_checkpoint", side_effect=paused_exec):
                t1 = threading.Thread(
                    target=lambda: w1_out.update(
                        result=_claim_specific_job_with_real_worker_path(
                            worker_engine=kms,
                            worker_private_key_pem=w_priv,
                            idp_public_key_pem=idp.public_key_pem,
                            kms_provider=fix["kms_provider"],
                            lease_owner="worker-1",
                            lease_seconds=1,
                        )
                    )
                )
                t1.start()
                assert w1_entered.wait(timeout=5), "Worker 1 never reached processing stage"

                # Expire Worker 1's lease so replacement Worker 2 legitimately claims the job.
                with adm.connect() as conn:
                    with conn.begin():
                        conn.execute(
                            text(
                                "UPDATE public.audit_worker_jobs "
                                "SET lease_expires_at = NOW() - INTERVAL '5 seconds' "
                                "WHERE job_id = :j"
                            ),
                            {"j": job_id},
                        )

                # Replacement Worker 2 runs through the real worker path and finishes first!
                w2_res = _claim_specific_job_with_real_worker_path(
                    worker_engine=kms,
                    worker_private_key_pem=w_priv,
                    idp_public_key_pem=idp.public_key_pem,
                    kms_provider=fix["kms_provider"],
                    lease_owner="worker-2",
                    lease_seconds=60,
                )
                assert w2_res is not None and w2_res["status"] == "COMPLETED", f"Unexpected W2 result: {w2_res}"

                with adm.connect() as conn:
                    before = conn.execute(
                        text(
                            "SELECT status, lease_owner, attempts, result_json, error_message "
                            "FROM public.audit_worker_jobs WHERE job_id = :j"
                        ),
                        {"j": job_id},
                    ).fetchone()

                # Release stale Worker 1 so its real UPDATE (lines 769-778) runs.
                release_w1.set()
                t1.join(timeout=5)

                with adm.connect() as conn:
                    after = conn.execute(
                        text(
                            "SELECT status, lease_owner, attempts, result_json, error_message "
                            "FROM public.audit_worker_jobs WHERE job_id = :j"
                        ),
                        {"j": job_id},
                    ).fetchone()

            before_res = before[3] if isinstance(before[3], dict) else json.loads(before[3] or "{}")
            after_res = after[3] if isinstance(after[3], dict) else json.loads(after[3] or "{}")
            assert after_res == before_res and after[0] == before[0] and after[1] == before[1] and after[2] == before[2], (
                "DEFECT CONFIRMED (real AuditWorkerService.claim_and_process_job late success): "
                f"before=(status={before[0]}, owner={before[1]}, attempts={before[2]}, result={before_res}) -> "
                f"after=(status={after[0]}, owner={after[1]}, attempts={after[2]}, result={after_res}); "
                f"w1_return={w1_out}"
            )

    def test_d7_real_claim_and_process_job_late_failure_overwrites_replacement_claim(
        self, pg_engines, d7_fixture
    ) -> None:
        adm, app, kms = pg_engines
        fix = d7_fixture
        idp = TestIdentityAuthority()
        w_priv, w_pub = WorkerContextEncryption.generate_keypair()
        token = idp.mint_token(subject=fix["owner_id"])

        job_id = AuditWorkerService.enqueue_job(
            business_id=fix["biz_id"],
            job_type="TRANSITION_CHECKPOINT",
            idempotency_key=f"d7_fail_{fix['suffix']}",
            auth_token=token,
            payload={"transition_id": f"d7_trans_fail_{fix['suffix']}"},
            worker_public_key_pem=w_pub,
            app_engine=app,
        )
        with isolate_job(adm, job_id):
            real_exec = AuditWorkerService.execute_transition_checkpoint
            w1_entered = threading.Event()
            release_w1 = threading.Event()
            w1_out: dict = {}

            def paused_then_fail(**kwargs):
                if kwargs.get("transition_id") == f"d7_trans_fail_{fix['suffix']}":
                    if not w1_entered.is_set():
                        w1_entered.set()
                        release_w1.wait(timeout=10)
                        raise RuntimeError("stale-worker-1 late failure")
                return real_exec(**kwargs)

            with patch.object(AuditWorkerService, "execute_transition_checkpoint", side_effect=paused_then_fail):
                t1 = threading.Thread(
                    target=lambda: w1_out.update(
                        result=_claim_specific_job_with_real_worker_path(
                            worker_engine=kms,
                            worker_private_key_pem=w_priv,
                            idp_public_key_pem=idp.public_key_pem,
                            kms_provider=fix["kms_provider"],
                            lease_owner="worker-1",
                            lease_seconds=1,
                        )
                    )
                )
                t1.start()
                assert w1_entered.wait(timeout=5)

                with adm.connect() as conn:
                    with conn.begin():
                        conn.execute(
                            text(
                                "UPDATE public.audit_worker_jobs "
                                "SET lease_expires_at = NOW() - INTERVAL '5 seconds' "
                                "WHERE job_id = :j"
                            ),
                            {"j": job_id},
                        )

                w2_res = _claim_specific_job_with_real_worker_path(
                    worker_engine=kms,
                    worker_private_key_pem=w_priv,
                    idp_public_key_pem=idp.public_key_pem,
                    kms_provider=fix["kms_provider"],
                    lease_owner="worker-2",
                    lease_seconds=60,
                )
                assert w2_res is not None and w2_res["status"] == "COMPLETED"

                with adm.connect() as conn:
                    before = conn.execute(
                        text(
                            "SELECT status, lease_owner, attempts, result_json, error_message "
                            "FROM public.audit_worker_jobs WHERE job_id = :j"
                        ),
                        {"j": job_id},
                    ).fetchone()

                release_w1.set()
                t1.join(timeout=5)

                with adm.connect() as conn:
                    after = conn.execute(
                        text(
                            "SELECT status, lease_owner, attempts, result_json, error_message "
                            "FROM public.audit_worker_jobs WHERE job_id = :j"
                        ),
                        {"j": job_id},
                    ).fetchone()

            assert after[0] == before[0] and after[4] == before[4], (
                "DEFECT CONFIRMED (real AuditWorkerService.claim_and_process_job late failure): "
                f"before=(status={before[0]}, owner={before[1]}, attempts={before[2]}, error={before[4]}) -> "
                f"after=(status={after[0]}, owner={after[1]}, attempts={after[2]}, error={after[4]}); "
                f"w1_return={w1_out}"
            )

    def test_d7_real_claim_and_process_job_reused_worker_name_overwrites_replacement_claim(
        self, pg_engines, d7_fixture
    ) -> None:
        adm, app, kms = pg_engines
        fix = d7_fixture
        idp = TestIdentityAuthority()
        w_priv, w_pub = WorkerContextEncryption.generate_keypair()
        token = idp.mint_token(subject=fix["owner_id"])

        job_id = AuditWorkerService.enqueue_job(
            business_id=fix["biz_id"],
            job_type="TRANSITION_CHECKPOINT",
            idempotency_key=f"d7_reuse_{fix['suffix']}",
            auth_token=token,
            payload={"transition_id": f"d7_trans_reuse_{fix['suffix']}"},
            worker_public_key_pem=w_pub,
            app_engine=app,
        )
        with isolate_job(adm, job_id):
            real_exec = AuditWorkerService.execute_transition_checkpoint
            w1_entered = threading.Event()
            release_w1 = threading.Event()

            def paused_then_fail(**kwargs):
                if kwargs.get("transition_id") == f"d7_trans_reuse_{fix['suffix']}":
                    if not w1_entered.is_set():
                        w1_entered.set()
                        release_w1.wait(timeout=10)
                        raise RuntimeError("stale-worker-attempt-1-same-name")
                return real_exec(**kwargs)

            with patch.object(AuditWorkerService, "execute_transition_checkpoint", side_effect=paused_then_fail):
                t1 = threading.Thread(
                    target=lambda: _claim_specific_job_with_real_worker_path(
                        worker_engine=kms,
                        worker_private_key_pem=w_priv,
                        idp_public_key_pem=idp.public_key_pem,
                        kms_provider=fix["kms_provider"],
                        lease_owner="worker-1",
                        lease_seconds=1,
                    )
                )
                t1.start()
                assert w1_entered.wait(timeout=5)

                with adm.connect() as conn:
                    with conn.begin():
                        conn.execute(
                            text(
                                "UPDATE public.audit_worker_jobs "
                                "SET lease_expires_at = NOW() - INTERVAL '5 seconds' "
                                "WHERE job_id = :j"
                            ),
                            {"j": job_id},
                        )

                # Replacement ALSO uses lease_owner='worker-1' (attempts advances 1 -> 2).
                w2_res = _claim_specific_job_with_real_worker_path(
                    worker_engine=kms,
                    worker_private_key_pem=w_priv,
                    idp_public_key_pem=idp.public_key_pem,
                    kms_provider=fix["kms_provider"],
                    lease_owner="worker-1",
                    lease_seconds=60,
                )
                assert w2_res is not None and w2_res["status"] == "COMPLETED"

                release_w1.set()
                t1.join(timeout=5)

                with adm.connect() as conn:
                    after = conn.execute(
                        text(
                            "SELECT status, lease_owner, attempts, error_message "
                            "FROM public.audit_worker_jobs WHERE job_id = :j"
                        ),
                        {"j": job_id},
                    ).fetchone()

            assert after[0] == "COMPLETED" and after[3] is None, (
                "DEFECT CONFIRMED (reused worker name 'worker-1', attempts=2): "
                f"attempt-1 stale failure clobbered attempt-2 replacement -> status={after[0]}, "
                f"lease_owner={after[1]}, attempts={after[2]}, error={after[3]}"
            )

    def test_d7_ar_ap_reversal_worker_path_blocked_by_missing_procedures(
        self, pg_engines, d7_fixture
    ) -> None:
        """Attempts real claim_and_process_job for AR_REVERSAL & AP_REVERSAL and records exact stop point."""
        adm, app, kms = pg_engines
        fix = d7_fixture
        idp = TestIdentityAuthority()
        w_priv, w_pub = WorkerContextEncryption.generate_keypair()
        token = idp.mint_token(subject=fix["owner_id"])

        ar_job = AuditWorkerService.enqueue_job(
            business_id=fix["biz_id"],
            job_type="AR_REVERSAL",
            idempotency_key=f"d7_ar_blk_{fix['suffix']}",
            auth_token=token,
            payload={"allocation_id": fix["ar_alloc_id"], "reversed_amount": 2500.0, "reason": "d7 block check"},
            worker_public_key_pem=w_pub,
            app_engine=app,
        )
        ap_job = AuditWorkerService.enqueue_job(
            business_id=fix["biz_id"],
            job_type="AP_REVERSAL",
            idempotency_key=f"d7_ap_blk_{fix['suffix']}",
            auth_token=token,
            payload={"allocation_id": fix["ap_alloc_id"], "reversed_amount": 3000.0, "reason": "d7 block check"},
            worker_public_key_pem=w_pub,
            app_engine=app,
        )
        # Prevent the first pending retry from masking the supplier job.
        results = []
        for target in (ar_job, ap_job):
            with isolate_job(adm, target):
                result = _claim_specific_job_with_real_worker_path(
                    worker_engine=kms, worker_private_key_pem=w_priv,
                    idp_public_key_pem=idp.public_key_pem, kms_provider=fix["kms_provider"],
                    lease_owner="worker-d7-blk",
                )
                results.append(check_identity(result, target))
        issues = []
        for result, target, side in zip(results, (ar_job, ap_job), ("AR", "AP")):
            try:
                completed(result, target, side)
            except AssertionError as exc:
                issues.append(str(exc))
        assert not issues, " | ".join(issues)

    def test_d7_ap_reversal_isolated_worker_path_blocked_by_missing_procedure(
        self, pg_engines, d7_fixture
    ) -> None:
        """Isolated real claim_and_process_job probe for AP_REVERSAL (never masked behind AR_REVERSAL)."""
        adm, app, kms = pg_engines
        fix = d7_fixture
        idp = TestIdentityAuthority()
        w_priv, w_pub = WorkerContextEncryption.generate_keypair()
        token = idp.mint_token(subject=fix["owner_id"])

        ap_job = AuditWorkerService.enqueue_job(
            business_id=fix["biz_id"],
            job_type="AP_REVERSAL",
            idempotency_key=f"d7_ap_iso_{fix['suffix']}",
            auth_token=token,
            payload={"allocation_id": fix["ap_alloc_id"], "reversed_amount": 3000.0, "reason": "d7 isolated ap check"},
            worker_public_key_pem=w_pub,
            app_engine=app,
        )
        with isolate_job(adm, ap_job):
            first = _claim_specific_job_with_real_worker_path(
                worker_engine=kms, worker_private_key_pem=w_priv,
                idp_public_key_pem=idp.public_key_pem, kms_provider=fix["kms_provider"],
                lease_owner="worker-d7-ap-1",
            )
            reversal_id = completed(first, ap_job, "AP")
            # A completed job is ineligible. A separate abandoned job may generate
            # a reconciliation notice, but must not be executed by this test.
            second = _claim_specific_job_with_real_worker_path(
                worker_engine=kms, worker_private_key_pem=w_priv,
                idp_public_key_pem=idp.public_key_pem, kms_provider=fix["kms_provider"],
                lease_owner="worker-d7-ap-2",
            )
            assert second is None or (second["job_id"] != ap_job and
                                      second["status"] == "RECONCILIATION_REQUIRED")
            with adm.connect() as conn:
                status, attempts, saved = conn.execute(
                    text("SELECT status, attempts, result_json FROM public.audit_worker_jobs "
                         "WHERE job_id=:job AND business_id=:business"),
                    {"job": ap_job, "business": fix["biz_id"]},
                ).one()
                assert status == "COMPLETED" and attempts == 1
                payload = saved if isinstance(saved, dict) else json.loads(saved)
                assert payload["reversal_id"] == reversal_id
                assert conn.execute(
                    text("SELECT COUNT(*) FROM public.vendor_allocation_reversals WHERE business_id=:b"),
                    {"b": fix["biz_id"]},
                ).scalar_one() == 1
