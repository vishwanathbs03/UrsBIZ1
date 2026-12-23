"""One read-only invoice queue. All joins and aggregates stay in one business."""
from datetime import date, datetime

from sqlalchemy import String, cast, func, select
from sqlalchemy.orm import Session

from app.models.accounts_receivable import ARInvoice
from app.models.cash_review import CashBuyerLink, FollowUpOutcomeEvent, InvoiceReviewState, PaymentPromise
from app.models.collaboration import ApprovalEntityType, ApprovalRequest, ApprovalStatus
from app.services.finance.cash_daily_brief import IST
from app.services.finance.weekly_cash_review import paise_to_str, to_paise


def invoice_statement(business_id: int, day: date):
    inv, rev, buyer = ARInvoice, InvoiceReviewState, CashBuyerLink
    event, promise, approval = FollowUpOutcomeEvent, PaymentPromise, ApprovalRequest
    # Aggregate each one-to-many relationship before joining to avoid double counting.
    promised = select(
        promise.ar_invoice_id.label("invoice"), func.min(promise.promised_date).label("promised")
    ).where(promise.business_id == business_id, promise.status.in_(("OPEN", "REPROMISED"))
            ).group_by(promise.ar_invoice_id).subquery()
    checked = select(
        event.ar_invoice_id.label("invoice"), func.max(event.event_date).label("checked")
    ).where(event.business_id == business_id, event.event_type == "CHECK_COMPLETED", event.event_date <= day
            ).group_by(event.ar_invoice_id).subquery()
    pending = select(
        event.ar_invoice_id.label("invoice"), func.max(approval.id).label("pending")
    ).join(approval, approval.entity_id == cast(event.task_id, String)).where(
        event.business_id == business_id, approval.business_id == business_id,
        event.event_type == "ASSIGNED", approval.entity_type == ApprovalEntityType.ACTION_ITEM.value,
        approval.status == ApprovalStatus.PENDING.value,
    ).group_by(event.ar_invoice_id).subquery()
    statement = (
        select(inv.id, inv.invoice_number, inv.due_date, inv.outstanding_balance, inv.status,
               rev.review_state, buyer.buyer_code, promised.c.promised, checked.c.checked, pending.c.pending)
        .outerjoin(rev, (rev.ar_invoice_id == inv.id) & (rev.business_id == business_id))
        .outerjoin(buyer, (buyer.invoice_id == inv.id) & (buyer.business_id == business_id))
        .outerjoin(promised, promised.c.invoice == inv.id)
        .outerjoin(checked, checked.c.invoice == inv.id)
        .outerjoin(pending, pending.c.invoice == inv.id)
        .where(inv.business_id == business_id, inv.invoice_date <= day, inv.outstanding_balance > 0)
        .order_by(inv.due_date, inv.invoice_number, inv.id)
    )
    return statement


def invoice_row(r, day, group):
    return dict(id=r.id, ref=r.invoice_number, buyer_code=r.buyer_code,
                     due=r.due_date.isoformat(), days_late=max(0, (day - r.due_date).days),
                     balance=paise_to_str(to_paise(r.outstanding_balance)), group=group,
                     review=r.review_state, pending=r.pending,
                     promise=r.promised.isoformat() if r.promised else None,
                     checked=r.checked.isoformat() if r.checked else None)


def follow_up_centre(db: Session, business_id: int, *, today: date | None = None) -> dict:
    day = today or datetime.now(IST).date()
    statement = invoice_statement(business_id, day)
    rows = []
    with db.no_autoflush:
        for r in db.execute(statement):
            if (r.status not in ("UNPAID", "PARTIALLY_PAID")
                    or r.review_state not in (None, "OPEN", "RESOLVED", "PROMISE_OPEN")):
                group = "hold"
            elif r.promised or r.review_state == "PROMISE_OPEN":
                group = "promise"
            elif r.pending:
                group = "pending"
            elif r.due_date > day:
                group = "later"
            else:
                group = "check"
            rows.append(invoice_row(r, day, group))
    return dict(business_id=business_id, as_of=day.isoformat(), rows=rows)
