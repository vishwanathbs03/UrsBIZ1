"""Shared write guards for previews, posting and controlled opening corrections."""
from __future__ import annotations

from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.accounts_receivable import ARInvoice
from app.models.cash_review import (
    CashBuyerLink, CashControlEvent, CashObligation, CashOpeningBalance, PaymentPromise,
)


def latest_period(db: Session, business_id: int) -> CashControlEvent | None:
    return db.scalar(select(CashControlEvent).where(
        CashControlEvent.business_id == business_id,
        CashControlEvent.action.in_(("CLOSED", "REOPENED")),
    ).order_by(CashControlEvent.id.desc()).limit(1))


def require_open(db: Session, business_id: int, *dates: date) -> None:
    last = latest_period(db, business_id)
    if last and last.action == "CLOSED" and last.through_date is None:
        raise ValueError("Closed period has no cutoff. Review the period before posting.")
    if last and last.through_date and any(d <= last.through_date for d in dates):
        raise ValueError(f"Cash records are closed through {last.through_date}. Ask the owner to review the period.")


def buyer_key(db: Session, invoice: ARInvoice) -> tuple[str, str]:
    code = db.scalar(select(CashBuyerLink.buyer_code).where(
        CashBuyerLink.invoice_id == invoice.id, CashBuyerLink.business_id == invoice.business_id))
    return ("code", code) if code else ("alias", (invoice.customer_name or "").strip().casefold())


def opening_conflict(db: Session, business_id: int, item: dict[str, Any]) -> tuple[CashOpeningBalance | None, str | None]:
    """A source never silently changes amount, time, or documented basis."""
    ref = item["source_ref"]
    original = db.scalar(select(CashOpeningBalance).where(
        CashOpeningBalance.business_id == business_id, CashOpeningBalance.source_ref == ref
    ).execution_options(populate_existing=True))
    if original is not None:
        if (original.balance_paise != item["balance_paise"] or original.as_of_local != item["as_of_local"]
                or original.basis != item["basis"] or original.currency != item["currency"]):
            return original, (f"Opening {ref} already exists with different details. Nothing was posted. "
                              "Use Trust Centre to request an amount correction. Check the original cutoff and basis.")
        return original, None
    day = date.fromisoformat(item["as_of_date"])
    same_day = db.scalar(select(CashOpeningBalance.source_ref).where(
        CashOpeningBalance.business_id == business_id, CashOpeningBalance.as_of_date == day,
        CashOpeningBalance.status == "CONFIRMED"))
    if same_day:
        return None, f"An opening already exists for this day ({same_day}). Review the original reference."
    return None, None


def inspect_rows(db: Session, business_id: int, kind: str, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Check staged values against current records both before and under the posting lock."""
    issues = []
    if not rows:
        return issues
    last = latest_period(db, business_id)
    closed = last.through_date if last else None
    date_field = {"OPENING_CASH": "as_of_date", "OPEN_BILLS": "invoice_date",
                  "OBLIGATIONS": "due_date", "CLEARED_ALLOCATIONS": "received_date"}.get(kind)
    if closed and date_field:
        for row in rows:
            if date.fromisoformat(row[date_field]) <= closed:
                issues.append({"row": row["row"], "error": f"Cash records are closed through {closed}."})
    if kind == "OPENING_CASH":
        if len(rows) != 1:
            return [{"row": 0, "error": "Supply exactly one opening."}]
        original, error = opening_conflict(db, business_id, rows[0])
        if error:
            issues.append({"row": 1, "error": error, "code": "OPENING_CONFLICT",
                           "existing_ref": original.source_ref if original else None})
        return issues
    if kind == "OPEN_BILLS":
        known = {}
        for ref, code, name, issued, due, gross in db.execute(
            select(ARInvoice.invoice_number, CashBuyerLink.buyer_code, ARInvoice.customer_name,
                   ARInvoice.invoice_date, ARInvoice.due_date, ARInvoice.gross_amount)
            .outerjoin(CashBuyerLink, (CashBuyerLink.business_id == business_id) &
                       (CashBuyerLink.invoice_id == ARInvoice.id))
            .where(ARInvoice.business_id == business_id,
                   ARInvoice.invoice_number.in_([row["invoice_id"] for row in rows]))
        ):
            values = (code, name, issued.isoformat(), due.isoformat() if due else None, int(gross * 100))
            known[ref] = None if ref in known else values
        for row in rows:
            ref = row["invoice_id"]
            if ref not in known:
                continue
            prior = known[ref]
            if not prior or (row.get("buyer_id") and row["buyer_id"] != prior[0]) or prior[1:] != (
                row["buyer_alias"], row["invoice_date"], row["due_date"], row["gross_paise"]
            ):
                issues.append({"row": row["row"], "error": f"Invoice {ref} conflicts with an existing bill."})
    if kind == "OBLIGATIONS":
        current = {o.obligation_ref: o for o in db.scalars(select(CashObligation).where(
            CashObligation.business_id == business_id,
            CashObligation.obligation_ref.in_([row["obligation_ref"] for row in rows])))}
        for row in rows:
            ob = current.get(row["obligation_ref"])
            if ob and (ob.amount_paise != row["amount_paise"] or ob.due_date.isoformat() != row["due_date"]
                       or ob.description != row["description"] or ob.state != row["state"]):
                issues.append({"row": row["row"], "error": "Existing obligation differs. Check amount, date and state."})
    if kind == "CLEARED_ALLOCATIONS":
        metadata = {}
        for row in rows:
            data = (row["received_date"], row["already_in_opening_balance"])
            if metadata.setdefault(row["receipt_id"], data) != data:
                issues.append({"row": row["row"], "error": "One receipt cannot have different dates or opening flags."})
    if kind == "PROMISES":
        refs = dict(db.execute(select(PaymentPromise.promise_ref, ARInvoice.invoice_number)
            .join(ARInvoice, PaymentPromise.ar_invoice_id == ARInvoice.id)
            .where(PaymentPromise.business_id == business_id, ARInvoice.business_id == business_id,
                   PaymentPromise.promise_ref.in_([row["promise_id"] for row in rows]))).all())
        for row in rows:
            if row["promise_id"] in refs and refs[row["promise_id"]] != row["invoice_id"]:
                issues.append({"row": row["row"], "error": "This promise already belongs to a different invoice."})
    return issues
