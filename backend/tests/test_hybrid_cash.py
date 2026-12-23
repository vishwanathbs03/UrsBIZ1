"""Hybrid stage 1. Fictional fixtures only. No live correction callable."""
from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.accounts_receivable import ARInvoice, ARPaymentAllocation, CustomerPayment
from app.models.cash_review import CashObligation, InvoiceReviewState, ReceiptAllocationEvent
from app.services.finance.cash_daily_brief import daily_cash_brief
from app.services.finance.cash_trust import CashTrustService
from app.services.finance.weekly_cash_review import CashReviewService
from test_r22_to_r30_cash_review_suite import _mk_user_biz, _seed_kit_cash_example, cash_db
from test_r36_r37_acceptance import r36_env


def utc(day, hour=10, minute=0):
    return datetime(2026, 12, day, hour, minute, tzinfo=timezone.utc)


@pytest.fixture
def fixture(cash_db):
    user, biz = _mk_user_biz(cash_db, "brief")
    svc = _seed_kit_cash_example(cash_db, biz, user)
    return svc, user, biz


def test_brief_midnight_and_read_only(cash_db, fixture):
    _, _, biz = fixture
    driver = cash_db.connection().connection.driver_connection
    before = driver.total_changes
    a = daily_cash_brief(cash_db, biz.id, now=utc(15, 18, 29))
    b = daily_cash_brief(cash_db, biz.id, now=utc(15, 18, 30))
    assert a["as_of"] == "2026-12-15" and a["payments"]["count"] == 0 and a["closing_inr"] == "48000.00"
    assert b["as_of"] == "2026-12-16" and b["payments"]["total_inr"] == "45000.00"
    assert b["closing_inr"] == "3000.00" and b["first_gap"] == {"day":"2026-12-18", "amount":"22000.00"}
    assert b["invoices"]["count"] == 0
    assert b["review"]["total_inr"] == "92000.00"
    assert [row["ref"] for row in b["review"]["items"]] == ["C-103", "B-102", "A-101"]
    assert driver.total_changes == before


@pytest.mark.parametrize("day,basis", [(13, "future"), (14, "current"), (21, "current"), (22, "stale")])
def test_brief_opening_age(cash_db, fixture, day, basis):
    _, _, biz = fixture
    brief = daily_cash_brief(cash_db, biz.id, now=utc(day))
    assert brief["opening_status"] == basis
    assert (brief["closing_inr"] is None) == (basis != "current")
    if basis != "current":
        assert brief["first_gap"] is None
    if day >= 21:
        assert brief["payments"]["total_inr"] == "70000.00"


def test_brief_missing_and_cross_business(cash_db, fixture):
    _, biz = _mk_user_biz(cash_db, "elsewhere")
    brief = daily_cash_brief(cash_db, biz.id, now=utc(18))
    assert brief["opening_status"] == "missing"
    assert brief["first_gap"] is brief["closing_inr"] is None
    assert all(brief[k] == dict(count=0, total_inr="0.00", items=[]) for k in ("payments", "invoices", "review"))


def test_brief_exact_and_capped(cash_db, fixture):
    _, _, biz = fixture
    for i in (3, 4, 1, 2, 5, 6):
        cash_db.add(ARInvoice(business_id=biz.id, invoice_number=f"T{i}", customer_name="Hidden buyer",
            gross_amount=1.01, amount_paid=0, outstanding_balance=1.01 if i != 5 else 0,
            invoice_date=date(2026,12,1), due_date=date(2026,12,10+i)))
    cash_db.add(CashObligation(business_id=biz.id, obligation_ref="SETTLED", description="Hidden memo",
        due_date=date(2026,12,12), amount_inr=10, amount_paise=1000, state="SETTLED"))
    cash_db.commit()
    brief = daily_cash_brief(cash_db, biz.id, now=utc(15))
    assert brief["invoices"]["count"] == 4 and brief["invoices"]["total_inr"] == "4.04"
    assert [r["ref"] for r in brief["invoices"]["items"]] == ["T1", "T2", "T3"]
    assert brief["payments"]["count"] == 0
    assert "Hidden" not in str(brief)


def test_brief_open_promise_still_excluded(cash_db, fixture):
    _, _, biz = fixture
    cash_db.scalar(select(InvoiceReviewState).where(InvoiceReviewState.invoice_ref=="A-101")).review_state="OPEN"
    cash_db.commit()
    brief = daily_cash_brief(cash_db, biz.id, now=utc(17))
    assert brief["review"]["count"] == 3 and brief["invoices"]["count"] == 0
    assert brief["closing_inr"] == "3000.00"


def test_brief_access_and_cache(r36_env):
    e = r36_env
    client, headers = e["client"], e["headers"](e["viewer"])
    url = "/api/v1/finance/daily-brief"
    a, b = e["biz_a"].id, e["biz_b"].id
    assert client.get(url, params={"business_id":a}).status_code in (401,403)
    assert client.get(url, headers=headers).status_code == 422
    assert client.get(url, params={"business_id":b}, headers=headers).status_code == 409
    resp = client.get(url, params={"business_id":a}, headers=headers)
    assert resp.status_code == 200 and resp.json()["business_id"] == a
    assert "no-store" in resp.headers["cache-control"]
    assert client.post(url, params={"business_id":a}, headers=headers).status_code == 405


@pytest.mark.parametrize("interrupt", ["after_reverse", "after_reapply", "done"])
def test_reverse_and_reapply_in_disposable_outer_transaction(cash_db, fixture, interrupt):
    """Explore D1 using existing whole-line methods on SQLite only.

    External transaction is deliberately confined to this test. The live
    methods commit independently. No production command or permission is added.
    """
    svc, owner, biz = fixture
    assert cash_db.get_bind().dialect.name == "sqlite"
    bid, actor = biz.id, owner.id
    args = dict(business_id=bid, receipt_ref="HYB-01", received_date=date(2026,12,17),
                receipt_amount_paise=1000000, actor_user_id=actor)
    original = svc.allocate_receipt(**args, invoice_ref="A-101", allocated_amount_paise=1000000)
    cash_db.add(ARInvoice(business_id=bid, invoice_number="HYB-02", customer_name="Buyer A",
        gross_amount=2500, outstanding_balance=2500, invoice_date=date(2026,12,1), due_date=date(2026,12,15)))
    cash_db.commit()
    engine = cash_db.get_bind()

    class Interrupt(Exception):
        pass

    try:
        with engine.connect() as conn:
            # The SQLite lock uses the engine URL as its key even on a bound connection.
            conn.url = engine.url
            conn.exec_driver_sql("BEGIN IMMEDIATE")
            with Session(bind=conn, join_transaction_mode="rollback_only", autoflush=False) as inner:
                test_service = CashReviewService(inner)
                test_service.reverse_allocation(business_id=bid, actor_user_id=actor,
                    allocation_id=original["allocation_id"], reason="Demo only, incorrect invoice",
                    reversal_date=date(2026,12,17), expected_allocated_paise=1000000)
                if interrupt == "after_reverse":
                    raise Interrupt()
                test_service.allocate_receipt(**args, invoice_ref="A-101", allocated_amount_paise=750000,
                                              idempotency_key="demo-replacement")
                if interrupt == "after_reapply":
                    raise Interrupt()
            conn.commit()
    except Interrupt:
        assert interrupt != "done"
    cash_db.expire_all()
    payment = cash_db.get(CustomerPayment, original["payment_id"])
    ctx = SimpleNamespace(business=biz, user=owner, has_permission=lambda _: False)
    balance = svc.get_outcomes_reconciliation(business_id=bid)["receipt_breakdown"]
    assert balance["review_count"] == 0
    assert CashTrustService(cash_db, ctx)._records()["issue_count"] == 0
    assert payment.amount == 10000 and balance["new"]["received_inr"] == "10000.00"
    assert daily_cash_brief(cash_db,bid,now=utc(18))["closing_inr"] == "-12000.00"
    log = cash_db.query(ReceiptAllocationEvent).filter_by(customer_payment_id=payment.id)
    if interrupt != "done":
        assert payment.unallocated_balance == 0 and log.count() == 1
        assert cash_db.get(ARPaymentAllocation, original["allocation_id"]).status == "ALLOCATED"
        assert balance["new"]["net_applied_inr"] == "10000.00"
        return
    assert log.count() == 3 and payment.unallocated_balance == 2500
    assert balance["new"]["net_applied_inr"] == "7500.00"
    # Gross event volume differs from the business correction. Preserve this evidence.
    assert (balance["new"]["applied_inr"], balance["new"]["reversed_inr"]) == ("17500.00","10000.00")
    result = svc.allocate_receipt(**args, invoice_ref="HYB-02", allocated_amount_paise=250000)
    assert result["payment_unallocated_inr"] == "0.00" and result["invoice_outstanding_inr"] == "0.00"
    assert payment.amount == 10000
    after = svc.get_outcomes_reconciliation(business_id=bid)["receipt_breakdown"]
    assert after["review_count"] == 0 and after["new"]["net_applied_inr"] == "10000.00"
    assert CashTrustService(cash_db, ctx)._records()["issue_count"] == 0
    assert daily_cash_brief(cash_db,bid,now=utc(18))["closing_inr"] == "-12000.00"
