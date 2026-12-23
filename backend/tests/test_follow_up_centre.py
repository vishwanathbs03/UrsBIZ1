"""Phase 2. Isolated synthetic invoices, no external service."""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.models.accounts_receivable import ARInvoice
from app.models.cash_review import CashBuyerLink, FollowUpOutcomeEvent, InvoiceReviewState, PaymentPromise
from app.models.collaboration import ApprovalRequest
from app.services.finance.follow_up_centre import follow_up_centre
from app.services.finance.weekly_cash_review import CashReviewService
from test_r22_to_r30_cash_review_suite import cash_db, _mk_user_biz
from test_r36_r37_acceptance import r36_env

DAY = date(2026, 12, 20)


@pytest.fixture
def shop(cash_db):
    owner, biz = _mk_user_biz(cash_db, "centre")
    return owner.id, biz.id


def invoice(db, bid, ref="P-1", due=0, issued=-30, amount="31.07", state=None, status="UNPAID"):
    row = ARInvoice(business_id=bid, invoice_number=ref, customer_name="Private name",
                    invoice_date=DAY + timedelta(days=issued), due_date=DAY + timedelta(days=due),
                    gross_amount=100, outstanding_balance=Decimal(amount), status=status)
    db.add(row)
    db.flush()
    if state:
        db.add(InvoiceReviewState(business_id=bid, ar_invoice_id=row.id, invoice_ref=ref,
                                  review_state=state, hold_reason="Private memo"))
    db.commit()
    return row.id


def read(db, bid):
    return follow_up_centre(db, bid, today=DAY)["rows"]


def test_centre_dates_codes_totals_and_privacy(cash_db, shop):
    _, bid = shop
    _, other = _mk_user_biz(cash_db, "othercompany")
    invoice(cash_db, other.id, "P-1", due=-8)
    invoice(cash_db, bid, "P-4", due=4)
    invoice(cash_db, bid, "P-5", due=6, issued=2)
    invoice(cash_db, bid, "P-6", amount="0", status="PAID")
    invoice(cash_db, bid, "P-2", state="RESOLVED")
    key = invoice(cash_db, bid, due=-2, amount="0.01", status="PARTIALLY_PAID")
    cash_db.add(CashBuyerLink(invoice_id=key, business_id=bid, buyer_code="S01"))
    cash_db.commit()
    driver = cash_db.connection().connection.driver_connection
    before = driver.total_changes
    rows = read(cash_db, bid)
    assert [(r["ref"], r["group"], r["days_late"]) for r in rows] == [
        ("P-1", "check", 2), ("P-2", "check", 0), ("P-4", "later", 0)]
    assert rows[0]["balance"] == "0.01" and rows[0]["buyer_code"] == "S01"
    assert "Private" not in str(rows) and driver.total_changes == before


@pytest.mark.parametrize("state,group", [
    ("PAID_CLAIM_UNMATCHED", "hold"), ("DISPUTED", "hold"), ("RECENTLY_CORRECTED", "hold"),
    ("UNKNOWN", "hold"), ("PROMISE_OPEN", "promise"), ("OPEN", "check")])
def test_centre_review(cash_db, shop, state, group):
    _, bid = shop
    invoice(cash_db, bid, state=state)
    assert read(cash_db, bid)[0]["group"] == group


def test_centre_draft_and_hold_precedence(cash_db, shop):
    owner, bid = shop
    key = invoice(cash_db, bid)
    service = CashReviewService(cash_db)
    args = dict(business_id=bid, invoice_ref="P-1", assignee_user_id=None,
                requester_user_id=owner, draft_message="Private draft")
    first = service.propose_follow_up_task(**args)["approval_id"]
    last = service.propose_follow_up_task(**args)["approval_id"]
    row, = read(cash_db, bid)
    assert row["group"] == "pending" and row["pending"] == last
    cash_db.get(ApprovalRequest, last).status = "CANCELLED"
    cash_db.commit()
    assert read(cash_db, bid)[0]["pending"] == first
    for i, status in enumerate(("OPEN", "REPROMISED", "CANCELLED")):
        cash_db.add(PaymentPromise(business_id=bid, ar_invoice_id=key, promise_ref=str(i),
            status=status, promised_date=DAY - timedelta(days=i), promised_amount_paise=125,
            promised_amount_inr=Decimal("1.25"), evidence_note="Private promise"))
    for i in (-2, -1, 1):
        cash_db.add(FollowUpOutcomeEvent(business_id=bid, ar_invoice_id=key,
            event_type="CHECK_COMPLETED", event_date=DAY+timedelta(days=i), note="Private note"))
    cash_db.commit()
    row, = read(cash_db, bid)
    assert row["group"] == "promise" and row["promise"] == row["checked"] == "2026-12-19"
    assert row["pending"] == first and row["balance"] == "31.07" and "Private" not in str(row)
    cash_db.add(InvoiceReviewState(business_id=bid, ar_invoice_id=key,
                                 invoice_ref="P-1", review_state="DISPUTED"))
    cash_db.commit()
    row, = read(cash_db, bid)
    assert row["group"] == "hold" and row["pending"] == first


def test_centre_access(r36_env):
    e = r36_env
    client, headers = e["client"], e["headers"](e["viewer"])
    url = "/api/v1/finance/follow-ups/centre"
    params = {"business_id": e["biz_a"].id}
    assert client.get(url, params=params).status_code in (401, 403)
    assert client.get(url, headers=headers).status_code == 422
    assert client.get(url, params={"business_id": e["biz_b"].id}, headers=headers).status_code == 409
    resp = client.get(url, params=params, headers=headers)
    assert resp.status_code == 200 and resp.json()["business_id"] == params["business_id"]
    assert "no-store" in resp.headers["cache-control"]
    assert client.post(url, params=params, headers=headers).status_code == 405
