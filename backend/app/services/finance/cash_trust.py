"""Business-scoped controls for the weekly cash workspace. No external service calls."""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
import re
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.accounts_receivable import ARInvoice, ARPaymentAllocation, CustomerPayment
from app.models.cash_review import (
    CashBuyerLink, CashControlEvent as Event, CashImportBatch, CashObligation,
    FollowUpOutcomeEvent, ReceiptAllocationEvent,
)
from app.services.finance.cash_files import read_cash_rows
from app.services.finance.cash_safeguards import latest_period, require_open
from app.services.finance.weekly_cash_review import (
    CashReviewService, paise_to_decimal, paise_to_str, to_paise,
)
from app.services.rbac_service import BusinessContext, Permission, RBACService


def exact_money(raw: str) -> int:
    if not re.fullmatch(r"-?[0-9]{1,15}(?:[.][0-9]{1,2})?", raw.strip()):
        raise ValueError("Enter a rupee amount with at most two decimal places and no separators.")
    return to_paise(raw.strip())


class CashTrustService:
    def __init__(self, db: Session, ctx: BusinessContext):
        self.db, self.ctx = db, ctx
        self.biz, self.actor = ctx.business.id, ctx.user.id
        self.cash = CashReviewService(db)
        self.is_owner = ctx.business.owner_id == self.actor
        self.can_review = ctx.has_permission(Permission.FINANCIAL_APPROVE)
        self.can_request = ctx.has_permission(Permission.FINANCIAL_REQUEST)

    def _events(self):
        return select(Event).where(Event.business_id == self.biz).order_by(Event.id.desc())

    def _version(self) -> int:
        return self.db.scalar(select(func.max(Event.id)).where(Event.business_id == self.biz)) or 0

    def _pending(self) -> list[Event]:
        decisions = select(Event.request_id).where(Event.business_id == self.biz, Event.request_id.is_not(None))
        return list(self.db.scalars(self._events().where(Event.action == "REQUESTED", Event.id.not_in(decisions))))

    def _start(self, business_id: int, version: int, reason: str) -> str:
        if business_id != self.biz:
            raise RuntimeError("The active business changed. Reload the workspace.")
        self.cash._lock_business(self.biz)
        if version != self._version():
            raise RuntimeError("The review changed. Refresh before submitting.")
        note = reason.strip()
        if not 5 <= len(note) <= 240:
            raise ValueError("Explain the change in 5 to 240 characters.")
        return note

    def _save(self, action: str, reason: str, **details) -> dict[str, Any]:
        event = Event(action=action, business_id=self.biz, actor_id=self.actor, reason=reason, **details)
        self.db.add(event)
        self.db.flush()
        result = {"version": event.id, "action": action}
        self.db.commit()
        return result

    def request(self, *, opening_id: int, previous_inr: str, amount_inr: str, **context) -> dict[str, Any]:
        RBACService.check_permission(self.ctx.role, Permission.FINANCIAL_REQUEST)
        note = self._start(**context)
        opening = self.cash._latest_confirmed_opening(self.biz)
        if not opening or opening.id != opening_id or opening.balance_paise != exact_money(previous_inr):
            raise RuntimeError("The opening changed. Refresh and review the current balance.")
        require_open(self.db, self.biz, opening.as_of_date)
        after = exact_money(amount_inr)
        if opening.balance_paise == after:
            raise ValueError("The amount is unchanged.")
        if any(e.opening_id == opening.id for e in self._pending()):
            raise RuntimeError("This opening already has a pending request.")
        return self._save("REQUESTED", note, opening_id=opening.id, source_ref=opening.source_ref,
                          before_paise=opening.balance_paise, after_paise=after)

    def decide(self, *, request_id: int, action: str, **context) -> dict[str, Any]:
        note = self._start(**context)
        req = next((e for e in self._pending() if e.id == request_id), None)
        if not req:
            raise LookupError("No pending request found in the active business.")
        if action == "WITHDRAWN":
            if self.actor != req.actor_id:
                raise PermissionError("Only the requester can withdraw this change.")
        elif action in {"APPROVED", "DECLINED"}:
            RBACService.check_permission(self.ctx.role, Permission.FINANCIAL_APPROVE)
            if self.actor == req.actor_id:
                raise PermissionError("A different authorized reviewer must decide this request.")
        else:
            raise ValueError("Invalid review action.")
        if action == "APPROVED":
            opening = self.cash._latest_confirmed_opening(self.biz)
            if (not opening or opening.id != req.opening_id or opening.balance_paise != req.before_paise
                    or opening.source_ref != req.source_ref or req.after_paise is None):
                raise RuntimeError("The opening has changed. Decline or withdraw the old request.")
            require_open(self.db, self.biz, opening.as_of_date)
            opening.balance_paise = req.after_paise
            opening.balance_inr = paise_to_decimal(req.after_paise)
            opening.confirmed_by_user_id = self.actor
        return self._save(action, note, request_id=req.id, opening_id=req.opening_id,
                          source_ref=req.source_ref, before_paise=req.before_paise, after_paise=req.after_paise)

    def period(self, *, through_date: date | None, **context) -> dict[str, Any]:
        if not self.is_owner:
            raise PermissionError("Only the business owner can change closed periods.")
        note = self._start(**context)
        last = latest_period(self.db, self.biz)
        current = last.through_date if last else None
        if through_date is None:
            if current is None:
                raise ValueError("There is no closed period to reopen.")
            return self._save("REOPENED", note, source_ref=current.isoformat())
        if current and through_date <= current:
            raise ValueError("Choose a later date or explicitly reopen the previous period.")
        if through_date >= datetime.now(timezone(timedelta(hours=5, minutes=30))).date():
            raise ValueError("Only completed India calendar days can be closed.")
        if self._pending():
            raise RuntimeError("Resolve outstanding opening requests before closing a period.")
        return self._save("CLOSED", note, through_date=through_date, source_ref=through_date.isoformat())

    def _describe(self, event: Event) -> dict[str, Any]:
        return {
            "id": event.id, "action": event.action, "when": event.created_at.isoformat(),
            "actor": event.actor_id, "mine": self.actor == event.actor_id,
            "reason": event.reason, "ref": event.source_ref, "request_id": event.request_id,
            "before": paise_to_str(event.before_paise) if event.before_paise is not None else None,
            "after": paise_to_str(event.after_paise) if event.after_paise is not None else None,
        }

    def _records(self) -> dict[str, Any]:
        """Cross-check invoice math and customer credit. No claim of bank verification."""
        problems = []
        invoices = list(self.db.scalars(select(ARInvoice).where(ARInvoice.business_id == self.biz)))
        payments = list(self.db.scalars(select(CustomerPayment).where(CustomerPayment.business_id == self.biz)))
        allocations = self.db.scalars(select(ARPaymentAllocation).where(
            ARPaymentAllocation.business_id == self.biz, ARPaymentAllocation.status == "ALLOCATED"))
        by_payment: dict[int, int] = defaultdict(int)
        by_invoice: dict[int, int] = defaultdict(int)
        invoice_ids = {inv.id for inv in invoices}
        settled_ids = {pay.id for pay in payments if pay.status == "SETTLED"}
        for row in allocations:
            if (row.payment_id not in settled_ids or row.invoice_id not in invoice_ids
                    or to_paise(row.allocated_amount) <= 0):
                problems.append({"kind": "Allocation needs review", "ref": str(row.id)})
            by_payment[row.payment_id] += to_paise(row.allocated_amount)
            by_invoice[row.invoice_id] += to_paise(row.allocated_amount)
        for record in invoices:
            paid = to_paise(record.amount_paid)
            outstanding = to_paise(record.outstanding_balance)
            if paid < 0 or outstanding < 0 or paid + outstanding != to_paise(record.gross_amount):
                problems.append({"kind": "Invoice balance", "ref": record.invoice_number})
            if paid != by_invoice[record.id]:
                problems.append({"kind": "Paid amount vs allocations", "ref": record.invoice_number})
        unapplied = 0
        for pay in payments:
            credit = to_paise(pay.unallocated_balance)
            if pay.status == "SETTLED":
                unapplied += credit
                if credit < 0 or credit + by_payment[pay.id] != to_paise(pay.amount):
                    problems.append({"kind": "Receipt vs credit", "ref": pay.payment_reference})
        for kind, counts in (
            ("Repeated invoice reference", Counter(i.invoice_number for i in invoices)),
            ("Repeated receipt reference", Counter(p.payment_reference for p in payments)),
        ):
            problems.extend({"kind": kind, "ref": key} for key, count in counts.items() if count > 1)
        coded = set(self.db.scalars(select(CashBuyerLink.invoice_id).where(CashBuyerLink.business_id == self.biz)))
        return {"invoice_count": len(invoices), "receipt_count": len(payments),
                "alias_only": sum(i.id not in coded for i in invoices),
                "unallocated": paise_to_str(unapplied), "issue_count": len(problems), "issues": problems[:50]}

    def _timeline(self) -> list[dict[str, Any]]:
        changes = [self._describe(e) for e in self.db.scalars(self._events().limit(30))]
        for batch in self.db.scalars(select(CashImportBatch).where(
                CashImportBatch.business_id == self.biz,
                CashImportBatch.status.in_(("APPROVED_POSTED", "NO_CHANGE"))
        ).order_by(CashImportBatch.approved_at.desc()).limit(30)):
            changes.append({"id": batch.id, "action": batch.status, "actor": batch.approved_by_user_id,
                            "when": (batch.approved_at or batch.created_at).isoformat(),
                            "ref": f"{batch.kind} #{batch.id}", "reason": f"{batch.row_count} rows",
                            "after": paise_to_str(batch.computed_total_paise) if batch.status != "NO_CHANGE" else None})
        for event, payment, invoice in self.db.execute(select(ReceiptAllocationEvent,
                CustomerPayment.payment_reference, ARInvoice.invoice_number)
                .join(CustomerPayment, CustomerPayment.id == ReceiptAllocationEvent.customer_payment_id)
                .join(ARInvoice, ARInvoice.id == ReceiptAllocationEvent.ar_invoice_id)
                .where(ReceiptAllocationEvent.business_id == self.biz, CustomerPayment.business_id == self.biz,
                       ARInvoice.business_id == self.biz).order_by(ReceiptAllocationEvent.id.desc()).limit(30)):
            changes.append({"id": event.id, "action": event.event_type, "actor": event.actor_user_id,
                            "when": event.created_at.isoformat(), "ref": f"{payment} / {invoice}",
                            "reason": event.reason, "after": paise_to_str(event.amount_paise)})
        for item in self.db.scalars(select(FollowUpOutcomeEvent).where(
                FollowUpOutcomeEvent.business_id == self.biz, FollowUpOutcomeEvent.event_type == "REVIEW_CHANGED"
        ).order_by(FollowUpOutcomeEvent.id.desc()).limit(30)):
            changes.append({"id": item.id, "action": item.event_type, "actor": item.actor_user_id,
                            "when": item.created_at.isoformat(), "ref": item.invoice_ref, "reason": item.note})
        return sorted(changes, key=lambda e: (e["when"], e["id"]), reverse=True)[:30]

    def overview(self) -> dict[str, Any]:
        RBACService.check_permission(self.ctx.role, Permission.DATA_VIEW)
        opening = self.cash._latest_confirmed_opening(self.biz)
        period = latest_period(self.db, self.biz)
        week = self.cash.compute_weekly_review(business_id=self.biz)
        can_see_details = self.can_request or self.can_review
        checked = self._records()
        evidence = []
        if opening:
            end = opening.as_of_date + timedelta(days=7)
            evidence = [{"ref": ref, "day": day.isoformat(), "inr": paise_to_str(to_paise(value))}
                        for _, ref, day, value in self.db.execute(
                            select(CustomerPayment.id, CustomerPayment.payment_reference, CustomerPayment.payment_date,
                                   CustomerPayment.amount).join(ReceiptAllocationEvent,
                                   ReceiptAllocationEvent.customer_payment_id == CustomerPayment.id).where(
                                CustomerPayment.business_id == self.biz, CustomerPayment.status == "SETTLED",
                                CustomerPayment.payment_date >= opening.as_of_date, CustomerPayment.payment_date < end,
                                ReceiptAllocationEvent.business_id == self.biz,
                                ReceiptAllocationEvent.event_type == "ALLOCATED",
                                ReceiptAllocationEvent.already_in_opening_balance.is_(False)
                            ).distinct().order_by(CustomerPayment.payment_date, CustomerPayment.id))]
        return {
            "business_id": self.biz, "version": self._version(),
            "can_request": self.can_request, "can_review": self.can_review, "owner": self.is_owner,
            "can_download": self.ctx.has_permission(Permission.REPORTS_DOWNLOAD),
            "opening_id": opening.id if opening else None,
            "closed_through": period.through_date.isoformat() if period and period.through_date else None,
            "pending": [self._describe(e) for e in self._pending()] if can_see_details else [],
            "history": self._timeline() if can_see_details else [], "checks": checked,
            "week": week, "cleared_receipts": evidence,
            "next_bills": [{"ref": b.obligation_ref, "day": b.due_date.isoformat(),
                            "inr": paise_to_str(b.amount_paise)} for b in self.db.scalars(
                                select(CashObligation).where(CashObligation.business_id == self.biz,
                                CashObligation.state == "CONFIRMED").order_by(CashObligation.due_date, CashObligation.id).limit(5))],
        }

    def compare(self, data: bytes, filename: str, start: date, end: date) -> dict[str, Any]:
        """Check an explicit range of cleared INR receipts. Never post or persist a file."""
        RBACService.check_permission(self.ctx.role, Permission.FINANCIAL_REQUEST)
        if start > end or (end - start).days >= 366:
            raise ValueError("Choose an inclusive range of 1 to 366 days.")
        rows = read_cash_rows(filename, data)
        if set(rows[0]) != {"receipt_ref", "received_date", "amount_inr"}:
            raise ValueError("Use only receipt_ref, received_date and amount_inr. Remove personal details.")
        observed = defaultdict(list)
        expected = defaultdict(list)
        for n, row in enumerate(rows, 2):
            ref = row["receipt_ref"]
            try:
                day = date.fromisoformat(row["received_date"])
                if day.isoformat() != row["received_date"]:
                    raise ValueError("Use YYYY-MM-DD.")
                paise = exact_money(row["amount_inr"])
            except ValueError as exc:
                raise ValueError(f"Check date and amount on row {n}. Use YYYY-MM-DD and decimal rupees.") from exc
            if not ref or len(ref) > 100 or any(ord(c) < 32 for c in ref) or not start <= day <= end or paise <= 0:
                raise ValueError(f"Check reference, date range and positive amount on row {n}.")
            observed[ref].append((day.isoformat(), paise))
        for pay in self.db.scalars(select(CustomerPayment).where(
            CustomerPayment.business_id == self.biz, CustomerPayment.status == "SETTLED",
            CustomerPayment.payment_date.between(start, end))):
            expected[pay.payment_reference].append((pay.payment_date.isoformat(), to_paise(pay.amount)))
        results = []
        for ref in sorted(expected.keys() | observed.keys()):
            left, right = expected[ref], observed[ref]
            if max(len(left), len(right)) > 1:
                status = "DUPLICATE"
            elif not left:
                status = "FILE_ONLY"
            elif not right:
                status = "RECORDS_ONLY"
            elif left[0][1] != right[0][1]:
                status = "AMOUNT_MISMATCH"
            elif left[0][0] != right[0][0]:
                status = "DATE_MISMATCH"
            else:
                status = "MATCHED"
            results.append({"ref": ref, "status": status,
                            "records": paise_to_str(sum(v for _, v in left)),
                            "file": paise_to_str(sum(v for _, v in right)),
                            "record_dates": [d for d, _ in left], "file_dates": [d for d, _ in right]})
        db_total = sum(v for values in expected.values() for _, v in values)
        file_total = sum(v for values in observed.values() for _, v in values)
        return {"rows": results, "business_id": self.biz, "records": paise_to_str(db_total),
                "file": paise_to_str(file_total), "difference": paise_to_str(file_total - db_total),
                "matched": sum(r["status"] == "MATCHED" for r in results)}
