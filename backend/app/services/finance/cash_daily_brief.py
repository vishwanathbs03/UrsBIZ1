"""Read-only cash priorities for the active business as of the current day in India."""
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.accounts_receivable import ARInvoice
from app.models.cash_review import CashObligation, InvoiceReviewState, PaymentPromise
from app.services.finance.weekly_cash_review import CashReviewService, paise_to_str, to_paise

IST = timezone(timedelta(hours=5, minutes=30))
LIMIT = 3


def _group(rows):
    """Amounts use all eligible rows. Only the three earliest references leave the service."""
    rows.sort(key=lambda item: (item[0], item[1], item[2]))
    return {
        "count": len(rows),
        "total_inr": paise_to_str(sum(row[3] for row in rows)),
        "items": [
            {"ref": ref, "due_date": day.isoformat(), "amount_inr": paise_to_str(paise)}
            for day, ref, _, paise in rows[:LIMIT]
        ],
    }


def daily_cash_brief(db: Session, business_id: int, *, now: datetime | None = None) -> dict:
    if now is not None and now.tzinfo is None:
        raise ValueError("Use a time with a timezone.")
    today: date = (now or datetime.now(IST)).astimezone(IST).date()
    with db.no_autoflush:
        return _build(db, business_id, today)


def _build(db: Session, business_id: int, today: date) -> dict:
    service = CashReviewService(db)
    opening = service._latest_confirmed_opening(business_id)
    close = gap = None
    if opening is None:
        basis = "missing"
    elif opening.as_of_date > today:
        basis = "future"
    elif (today - opening.as_of_date).days > 7:
        basis = "stale"
    else:
        forecast = service.compute_weekly_review(
            business_id=business_id, as_of_local=today.isoformat(), horizon_days=7)
        if forecast["status"] != "OK" or forecast["opening_as_of"] != opening.as_of_local:
            raise ValueError("Opening changed. Refresh the brief.")
        basis = "current"
        close = forecast["projected_close"][0]
        gap = forecast["first_gap"]

    due = db.execute(select(CashObligation.due_date, CashObligation.obligation_ref,
                            CashObligation.id, CashObligation.amount_paise).where(
        CashObligation.business_id == business_id, CashObligation.state == "CONFIRMED",
        CashObligation.amount_paise > 0, CashObligation.due_date <= today,
    )).all()
    # Promises are a flag for internal review, never an inflow or an extra invoice.
    promises = set(db.scalars(select(PaymentPromise.ar_invoice_id).where(
        PaymentPromise.business_id == business_id,
        PaymentPromise.status.in_(("OPEN", "REPROMISED")),
    )))
    invoice = ARInvoice
    review = InvoiceReviewState
    rows = db.execute(select(invoice.id, invoice.due_date, invoice.invoice_number, invoice.outstanding_balance,
                             invoice.status, review.review_state)
        .outerjoin(review, (review.ar_invoice_id == invoice.id) & (review.business_id == invoice.business_id))
        .where(invoice.business_id == business_id, invoice.invoice_date <= today, invoice.due_date <= today,
               invoice.outstanding_balance > 0))
    checks, holds = [], []
    for key, due_date, ref, amount, status, state in rows:
        # Unknown review states, payment claims, promises and disputes stay out of the general list.
        normal = (status in ("UNPAID", "PARTIALLY_PAID") and state in (None, "OPEN", "RESOLVED")
                  and key not in promises)
        (checks if normal else holds).append((due_date, ref, key, to_paise(amount)))
    return {
        "business_id": business_id, "as_of": today.isoformat(), "zone": "Asia/Kolkata",
        "opening_status": basis, "opening_date": opening.as_of_date.isoformat() if opening else None,
        "closing_inr": close, "first_gap": gap, "payments": _group(list(due)),
        "invoices": _group(checks), "review": _group(holds),
    }
