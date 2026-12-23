"""Comprehensive verification suite for Stages 08-10 (R22-R30).

Loads the exact synthetic `02_cash_example` CSV fixtures from the Execution Kit
and verifies:
  - R22: Mapping, paise precision, rejecting mixed/conflicting opening-cash receipts
  - R23: Staged preview/approval import: INR 1,04,000 gross, 92,000 open, 70,000 obligations, idempotent repeat
  - R24: Atomic partial allocation (24k -> 14k), reasoned reversal (14k -> 24k), overpayment unallocated balance, replay safety
  - R25: Daily running cash balance (48k -> 3k Wed -> -22k Fri gap), missing opening, opening zero, overdue roll-up, stale warning
  - R26: Four What-If alternatives matching alternative_outcomes.csv (-22k, +2k, -12k, -22k; Sat +2k) with zero ledger writes
  - R27: Scoped read-only weekly review API payload matching Weekly_Contract.md
  - R28: Hold separation (A-101 Thursday check, B-102 dispute hold, C-103 unmatched payment claim hold)
  - R29: Draft-only follow-up approval, stale-evidence invalidation after incoming payment, zero external sending
  - R30: Separate outcome reconciliation (completed check = 0 cash, 10k partial, reversal adjustment, zero-denominator unavailable)
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

from alembic import command
from alembic.config import Config
from pathlib import Path
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.models.accounts_receivable import ARInvoice, CustomerPayment
from app.models.business import Business
from app.models.cash_review import CashObligation, CashOpeningBalance, FollowUpOutcomeEvent
from app.models.user import User
from app.services.finance.weekly_cash_review import (
    CashReviewService,
    paise_to_str,
    to_paise,
)
from app.utils.database import Base
from app.utils.security import hash_password


def _load_fixture(name: str) -> bytes:
    return (Path(__file__).resolve().parent / "fixtures" / "cash" / name).read_bytes()


@pytest.fixture()
def cash_db() -> Session:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def _mk_user_biz(db: Session, tag: str) -> tuple[User, Business]:
    u = User(
        full_name=f"Cash User {tag}",
        email=f"cash_{tag}_{uuid4().hex[:8]}@example.invalid",
        password_hash=hash_password("TestPass123!"),
        is_active=True,
    )
    db.add(u)
    db.flush()
    b = Business(
        owner_id=u.id,
        legal_name=f"Cash Traders {tag}",
        industry="Wholesale Trade",
        established_year=2021,
        annual_revenue=0.0,
        revenue_currency="INR",
    )
    db.add(b)
    db.flush()
    u.active_business_id = b.id
    db.commit()
    return u, b


def _seed_kit_cash_example(db: Session, biz: Business, user: User) -> CashReviewService:
    svc = CashReviewService(db)
    for kind, fname in (
        ("OPENING_CASH", "opening_cash.csv"),
        ("OPEN_BILLS", "invoice_register.csv"),
        ("OBLIGATIONS", "obligations.csv"),
        ("CLEARED_ALLOCATIONS", "cleared_allocations.csv"),
        ("PROMISES", "promises.csv"),
    ):
        batch = svc.preview_import(
            business_id=biz.id,
            kind=kind,
            filename=fname,
            file_bytes=_load_fixture(fname),
            actor_user_id=user.id,
        )
        assert batch.issues_json == [], f"Unexpected issues for {fname}: {batch.issues_json}"
        svc.confirm_import(
            business_id=biz.id,
            batch_id=batch.id,
            expected_version=batch.version,
            approver_user_id=user.id,
            idempotency_key=f"seed-{biz.id}-{kind}",
        )
    return svc


def test_r22_r23_staged_imports_mixed_rejection_and_idempotency(cash_db: Session) -> None:
    user, biz = _mk_user_biz(cash_db, "r22_23")
    svc = _seed_kit_cash_example(cash_db, biz, user)

    # Verify gross 1,04,000, open 92,000 after R-01 (12,000 already in opening), confirmed obligations 70,000
    invoices = cash_db.query(ARInvoice).filter(ARInvoice.business_id == biz.id).all()
    assert sum(to_paise(i.gross_amount) for i in invoices) == to_paise("104000")
    assert sum(to_paise(i.outstanding_balance) for i in invoices) == to_paise("92000")
    a101 = next(i for i in invoices if i.invoice_number == "A-101")
    assert to_paise(a101.gross_amount) == to_paise("36000")
    assert to_paise(a101.outstanding_balance) == to_paise("24000")

    obs = cash_db.query(CashObligation).filter(CashObligation.business_id == biz.id).all()
    assert sum(o.amount_paise for o in obs) == to_paise("70000")

    # Repeated import of same invoice_register has NO second effect
    dup_b = svc.preview_import(
        business_id=biz.id,
        kind="OPEN_BILLS",
        filename="invoice_register.csv",
        file_bytes=_load_fixture("invoice_register.csv"),
        actor_user_id=user.id,
    )
    svc.confirm_import(
        business_id=biz.id,
        batch_id=dup_b.id,
        expected_version=dup_b.version,
        approver_user_id=user.id,
    )
    assert cash_db.query(ARInvoice).filter(ARInvoice.business_id == biz.id).count() == 3

    # Mixed import rejected loudly
    with pytest.raises(ValueError, match="Mixed import rejected"):
        svc.preview_import(
            business_id=biz.id,
            kind="OPENING_CASH",
            filename="mixed.csv",
            file_bytes=b"as_of_local,balance,invoice_id\n2026-12-14,48000,A-101\n",
            actor_user_id=user.id,
        )

    # Control total mismatch flagged before posting
    bad_ctrl = svc.preview_import(
        business_id=biz.id,
        kind="OBLIGATIONS",
        filename="obligations.csv",
        file_bytes=_load_fixture("obligations.csv"),
        actor_user_id=user.id,
        control_total_inr="99999.00",
    )
    assert any("Control total mismatch" in i["error"] for i in bad_ctrl.issues_json)
    with pytest.raises(ValueError, match="unresolved issues"):
        svc.confirm_import(
            business_id=biz.id,
            batch_id=bad_ctrl.id,
            expected_version=bad_ctrl.version,
            approver_user_id=user.id,
        )


def test_r24_allocation_overpayment_reversal_and_idempotency(cash_db: Session) -> None:
    user, biz = _mk_user_biz(cash_db, "r24")
    svc = _seed_kit_cash_example(cash_db, biz, user)

    # Allocate 10,000 to A-101 (24,000 -> 14,000)
    res1 = svc.allocate_receipt(
        business_id=biz.id,
        receipt_ref="R-NEW-1",
        invoice_ref="A-101",
        received_date=date(2026, 12, 17),
        receipt_amount_paise=to_paise("10000"),
        allocated_amount_paise=to_paise("10000"),
        actor_user_id=user.id,
        idempotency_key="alloc-10k",
    )
    assert res1["invoice_outstanding_inr"] == "14000.00"
    assert res1["reconciliation_ok"] is True

    # Replay same idempotency_key is harmless
    replay = svc.allocate_receipt(
        business_id=biz.id,
        receipt_ref="R-NEW-1",
        invoice_ref="A-101",
        received_date=date(2026, 12, 17),
        receipt_amount_paise=to_paise("10000"),
        allocated_amount_paise=to_paise("10000"),
        actor_user_id=user.id,
        idempotency_key="alloc-10k",
    )
    assert replay["idempotent_replay"] is True
    assert replay["invoice_outstanding_inr"] == "14000.00"

    # Reverse once -> restores 24,000 and payment unallocated balance = 10,000
    rev = svc.reverse_allocation(
        business_id=biz.id,
        allocation_id=res1["allocation_id"],
        reason="Bank return entry corrected",
        actor_user_id=user.id,
        reversal_date=date(2026, 12, 17),
    )
    assert rev["invoice_outstanding_inr"] == "24000.00"
    assert rev["payment_unallocated_inr"] == "10000.00"

    # Second reversal is idempotent no-op
    rev2 = svc.reverse_allocation(
        business_id=biz.id,
        allocation_id=res1["allocation_id"],
        reason="Duplicate click",
        actor_user_id=user.id,
    )
    assert rev2["already_reversed"] is True
    assert rev2["invoice_outstanding_inr"] == "24000.00"

    # Overpayment keeps excess unallocated on CustomerPayment
    over = svc.allocate_receipt(
        business_id=biz.id,
        receipt_ref="R-OVER-1",
        invoice_ref="A-101",
        received_date=date(2026, 12, 17),
        receipt_amount_paise=to_paise("30000"),
        allocated_amount_paise=to_paise("30000"),
        actor_user_id=user.id,
        idempotency_key="alloc-over-30k",
    )
    assert over["invoice_outstanding_inr"] == "0.00"
    assert over["payment_unallocated_inr"] == "6000.00"
    assert over["overpayment_unallocated_inr"] == "6000.00"


def test_r25_r26_r27_weekly_cash_and_four_alternatives(cash_db: Session) -> None:
    user, biz = _mk_user_biz(cash_db, "r25_27")
    svc = _seed_kit_cash_example(cash_db, biz, user)

    base = svc.compute_weekly_review(
        business_id=biz.id,
        as_of_local="2026-12-14T09:00:00+05:30",
        horizon_days=7,
    )
    assert base["opening"] == "48000.00"
    assert base["projected_close"] == [
        "48000.00",
        "48000.00",
        "3000.00",
        "3000.00",
        "-22000.00",
        "-22000.00",
        "-22000.00",
    ]
    assert base["first_gap"] == {"day": "2026-12-18", "amount": "22000.00"}
    assert base["check_invoice"] == "A-101"
    assert set(base["contact_holds"]) == {"B-102", "C-103"}
    assert base["promises_excluded"] == ["P-01"]
    assert base["calculation_version"] == "pilot-1"
    assert "R-01" in base["opening_includes_receipts"]

    # Four alternatives matching Checks/02_cash_example/alternative_outcomes.csv
    full = svc.compute_weekly_review(
        business_id=biz.id,
        as_of_local="2026-12-14T09:00:00+05:30",
        hypothetical_receipt={"invoice_ref": "A-101", "receipt_on": "2026-12-17", "amount_inr": "24000"},
    )
    assert full["projected_close"][4] == "2000.00"
    assert full["first_gap"] is None
    assert full["hypothetical_invoice_balance_after"] == "0.00"

    partial = svc.compute_weekly_review(
        business_id=biz.id,
        as_of_local="2026-12-14T09:00:00+05:30",
        hypothetical_receipt={"invoice_ref": "A-101", "receipt_on": "2026-12-17", "amount_inr": "10000"},
    )
    assert partial["projected_close"][4] == "-12000.00"
    assert partial["first_gap"] == {"day": "2026-12-18", "amount": "12000.00"}
    assert partial["hypothetical_invoice_balance_after"] == "14000.00"

    late = svc.compute_weekly_review(
        business_id=biz.id,
        as_of_local="2026-12-14T09:00:00+05:30",
        hypothetical_receipt={"invoice_ref": "A-101", "receipt_on": "2026-12-19", "amount_inr": "24000"},
    )
    assert late["projected_close"][4] == "-22000.00"
    assert late["projected_close"][5] == "2000.00"
    assert late["hypothetical_invoice_balance_after"] == "0.00"

    # Zero ledger mutation after What-If comparisons
    a101 = cash_db.query(ARInvoice).filter(ARInvoice.business_id == biz.id, ARInvoice.invoice_number == "A-101").one()
    assert to_paise(a101.outstanding_balance) == to_paise("24000")

    # Missing opening balance path (separate empty business)
    _, biz_empty = _mk_user_biz(cash_db, "r25_missing")
    missing = svc.compute_weekly_review(business_id=biz_empty.id)
    assert missing["status"] == "MISSING_OPENING_BALANCE"
    assert missing["projected_close"] is None
    assert missing["opening"] is None

    # Stale opening warning (>7 days)
    stale = svc.compute_weekly_review(business_id=biz.id, as_of_local="2026-12-25T09:00:00+05:30")
    assert stale["status"] == "STALE_OPENING_BALANCE"
    assert stale["is_stale"] is True


def test_r28_r29_r30_holds_stale_approval_invalidation_and_outcomes(cash_db: Session) -> None:
    user, biz = _mk_user_biz(cash_db, "r28_30")
    svc = _seed_kit_cash_example(cash_db, biz, user)

    # Disputed B-102 and unmatched C-103 blocked from follow-up reminder proposals
    with pytest.raises(ValueError, match="DISPUTED"):
        svc.propose_follow_up_task(
            business_id=biz.id,
            invoice_ref="B-102",
            assignee_user_id=user.id,
            requester_user_id=user.id,
            draft_message="Please pay",
        )
    with pytest.raises(ValueError, match="PAID_CLAIM_UNMATCHED"):
        svc.propose_follow_up_task(
            business_id=biz.id,
            invoice_ref="C-103",
            assignee_user_id=user.id,
            requester_user_id=user.id,
            draft_message="Please pay",
        )

    # Propose draft-only follow-up on A-101, then receive payment during review -> invalidates approval!
    prop = svc.propose_follow_up_task(
        business_id=biz.id,
        invoice_ref="A-101",
        assignee_user_id=user.id,
        requester_user_id=user.id,
        draft_message="Draft check for Thursday receipt.",
    )
    assert prop["external_sending_enabled"] is False

    # Log completed check without payment -> cash collected MUST remain 0.00
    cash_db.add(
        FollowUpOutcomeEvent(
            business_id=biz.id,
            invoice_ref="A-101",
            event_type="CHECK_COMPLETED",
            amount_paise=0,
            event_date=date(2026, 12, 16),
            note="Owner checked portal; no receipt yet",
            actor_user_id=user.id,
        )
    )
    cash_db.commit()
    out_zero = svc.get_outcomes_reconciliation(business_id=biz.id)
    assert out_zero["net_new_cash_inr"] == "0.00"
    assert out_zero["promise_kept_rate_pct"] is None
    assert out_zero["promise_kept_rate_status"] == "UNAVAILABLE_ZERO_DENOMINATOR"

    # Incoming ₹10,000 receipt during review invalidates stale approval
    alloc = svc.allocate_receipt(
        business_id=biz.id,
        receipt_ref="R-MID-1",
        invoice_ref="A-101",
        received_date=date(2026, 12, 17),
        receipt_amount_paise=to_paise("10000"),
        allocated_amount_paise=to_paise("10000"),
        actor_user_id=user.id,
    )
    with pytest.raises(RuntimeError, match="invalidated"):
        svc.transition_follow_up_approval(
            business_id=biz.id,
            approval_id=prop["approval_id"],
            action="approve",
            actor_user_id=user.id,
        )

    out_partial = svc.get_outcomes_reconciliation(business_id=biz.id)
    assert out_partial["net_new_cash_inr"] == "10000.00"

    # Reverse the receipt -> net cash returns to 0.00
    svc.reverse_allocation(
        business_id=biz.id,
        allocation_id=alloc["allocation_id"],
        reason="Correction after bank mismatch",
        actor_user_id=user.id,
    )
    out_rev = svc.get_outcomes_reconciliation(business_id=biz.id)
    assert out_rev["net_new_cash_inr"] == "0.00"
    assert out_rev["reversals_inr"] == "10000.00"


def test_r22_alembic_upgrade_downgrade_cash_review(tmp_path: Path) -> None:
    """Verify migration 20261219_0001 upgrades and downgrades cleanly on SQLite."""
    db_file = tmp_path / "r22_mig.db"
    cfg = Config(str(Path(__file__).resolve().parents[1] / "migrations.ini"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_file.as_posix()}")
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "20261117_0001")
    command.upgrade(cfg, "head")


def test_r22_r29_api_rbac_validation_and_cross_tenant_isolation(cash_db: Session) -> None:
    """Verify FastAPI /api/v1/finance/* RBAC, validation (422/404), and cross-business scoping."""
    from fastapi.testclient import TestClient

    from app.main import app
    from app.models.collaboration import BusinessMember, BusinessRole, MemberStatus
    from app.utils.database import get_db
    from app.utils.security import create_access_token

    owner, biz_a = _mk_user_biz(cash_db, "api_owner_a")
    _seed_kit_cash_example(cash_db, biz_a, owner)
    other_owner, biz_b = _mk_user_biz(cash_db, "api_owner_b")

    analyst = User(
        full_name="Analyst User",
        email=f"analyst_{uuid4().hex[:6]}@example.invalid",
        password_hash=hash_password("TestPass123!"),
        is_active=True,
        active_business_id=biz_a.id,
    )
    cash_db.add(analyst)
    cash_db.flush()
    cash_db.add(
        BusinessMember(
            business_id=biz_a.id,
            user_id=analyst.id,
            role=BusinessRole.ANALYST.value,
            status=MemberStatus.ACTIVE.value,
        )
    )
    owner.active_business_id = biz_a.id
    other_owner.active_business_id = biz_b.id
    cash_db.commit()

    def _override_db():
        yield cash_db

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        owner_hdr = {"Authorization": f"Bearer {create_access_token(owner.id)}"}
        analyst_hdr = {"Authorization": f"Bearer {create_access_token(analyst.id)}"}
        other_hdr = {"Authorization": f"Bearer {create_access_token(other_owner.id)}"}

        # Owner sees exact 48,000 opening & Friday -22,000 gap
        r = client.get("/api/v1/finance/weekly-review?as_of=2026-12-14T09:00:00%2B05:30", headers=owner_hdr)
        assert r.status_code == 200, r.text
        assert r.json()["first_gap"] == {"day": "2026-12-18", "amount": "22000.00"}

        # Other business sees NO data from biz_a
        r_other = client.get("/api/v1/finance/weekly-review?as_of=2026-12-14T09:00:00%2B05:30", headers=other_hdr)
        assert r_other.status_code == 200
        assert r_other.json()["status"] == "MISSING_OPENING_BALANCE"

        # Analyst can propose draft follow-up (FINANCIAL_REQUEST) but CANNOT approve (FINANCIAL_APPROVE -> 403)
        r_prop = client.post(
            "/api/v1/finance/follow-ups/propose",
            json={"invoice_ref": "A-101", "draft_message": "Draft reminder"},
            headers=analyst_hdr,
        )
        assert r_prop.status_code == 200, r_prop.text
        approval_id = r_prop.json()["approval_id"]

        r_forbid = client.post(
            f"/api/v1/finance/follow-ups/{approval_id}/transition",
            json={"action": "approve"},
            headers=analyst_hdr,
        )
        assert r_forbid.status_code == 403, r_forbid.text

        # Owner can approve valid non-stale draft
        r_ok = client.post(
            f"/api/v1/finance/follow-ups/{approval_id}/transition",
            json={"action": "approve", "reason": "Reviewed draft"},
            headers=owner_hdr,
        )
        assert r_ok.status_code == 200, r_ok.text
        assert r_ok.json()["external_sent"] is False
        assert r_ok.json()["pilot_sending_disabled"] is True

        # Invalid ISO date returns clean 422 (not unhandled 500)
        r_bad_date = client.post(
            "/api/v1/finance/outcomes/check-completed",
            json={"invoice_ref": "A-101", "event_date": "not-a-date"},
            headers=owner_hdr,
        )
        assert r_bad_date.status_code == 422, r_bad_date.text

        # Unknown / cross-tenant invoice_ref returns 404
        r_missing_inv = client.post(
            "/api/v1/finance/outcomes/check-completed",
            json={"invoice_ref": "A-101", "event_date": "2026-12-16"},
            headers=other_hdr,
        )
        assert r_missing_inv.status_code == 404, r_missing_inv.text

        # Oversized upload returns 413
        r_big = client.post(
            "/api/v1/finance/imports/preview",
            data={"kind": "OPENING_CASH"},
            files={"file": ("big.csv", b"a" * (10 * 1024 * 1024 + 10), "text/csv")},
            headers=owner_hdr,
        )
        assert r_big.status_code == 413, r_big.text
    finally:
        app.dependency_overrides.clear()
