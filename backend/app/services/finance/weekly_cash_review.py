"""Deterministic Weekly Cash Review, Subledger Import, Allocation, Hold & Outcome Engine (R22-R30).

All monetary math uses integer paise converted via ``Decimal`` (ROUND_HALF_UP)
at the boundary. Floating-point equality is never used for settlement or balance
verification. External message sending is strictly disabled in pilot mode.
"""

from __future__ import annotations

from contextlib import contextmanager
from functools import wraps
from itertools import groupby
from app.services.finance.cash_inputs import input_day, input_paise
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import hashlib
import threading
from typing import Any, Optional

from sqlalchemy import func, select
from app.models.business import Business
from app.services.finance.cash_files import read_cash_rows
from app.services.finance.cash_safeguards import buyer_key, inspect_rows, opening_conflict, require_open
from sqlalchemy.orm import Session

from app.models.accounts_receivable import (
    ARInvoice,
    ARPaymentAllocation,
    CustomerPayment,
)
from app.models.action_item import ActionItem
from app.models.cash_review import (
    CashBuyerLink,
    CashImportBatch,
    CashObligation,
    CashOpeningBalance,
    FollowUpOutcomeEvent,
    InvoiceReviewState,
    PaymentPromise,
    ReceiptAllocationEvent,
)
from app.models.collaboration import ApprovalEntityType, ApprovalRequest, ApprovalStatus
from app.services.sales.parser import is_formula_text


CALCULATION_VERSION = "pilot-1"
PILOT_EXTERNAL_SENDING_ENABLED = False
_VALID_IMPORT_KINDS = ("OPENING_CASH", "OPEN_BILLS", "OBLIGATIONS", "CLEARED_ALLOCATIONS", "PROMISES")
_HOLD_STATES = {"DISPUTED", "PAID_CLAIM_UNMATCHED", "RECENTLY_CORRECTED"}
# SQLite ignores SELECT ... FOR UPDATE; serialize in-process writers per DB URL without altering schemas.
_SQLITE_LOCKS_GUARD = threading.Lock()
_SQLITE_LOCKS: dict[str, threading.RLock] = {}
_SQLITE_LOCK_DEPTH = threading.local()


def to_paise(raw_value: Any) -> int:
    """Convert INR string/Decimal/number strictly to integer paise with ROUND_HALF_UP."""
    if raw_value is None or raw_value == "":
        raise ValueError("Monetary amount is required.")
    if is_formula_text(str(raw_value)):
        raise ValueError("Formula strings are not permitted in monetary fields.")
    cleaned = str(raw_value).strip().replace("₹", "").replace(",", "").replace("INR", "").strip()
    try:
        dec = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"Invalid INR amount '{raw_value}'.") from exc
    if not dec.is_finite():
        raise ValueError(f"Non-finite INR amount '{raw_value}'.")
    if dec.copy_abs() >= Decimal("1e16"):
        raise ValueError("Amount exceeds the supported INR range.")
    return int((dec * Decimal("100")).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def paise_to_str(paise: int) -> str:
    """Format integer paise as exact decimal INR string (e.g. '-22000.00')."""
    dec = (Decimal(int(paise)) / Decimal("100")).quantize(Decimal("0.01"))
    return f"{dec:.2f}"


def paise_to_decimal(paise: int) -> Decimal:
    return (Decimal(int(paise)) / Decimal("100")).quantize(Decimal("0.01"))


def _parse_iso_date(raw: str) -> date:
    s = str(raw or "").strip()
    if not s:
        raise ValueError("Date is required.")
    return input_day(s)


def _serialized_write(method):
    """Share the same reentrant SQLite guard across direct and nested batch operations."""
    @wraps(method)
    def guarded(self, *args, **kwargs):
        with self._sqlite_write_guard():
            return method(self, *args, **kwargs)
    return guarded


class AllocationChangedError(ValueError):
    """The amount reviewed by the operator no longer matches the allocation."""


class CashReviewService:
    """Business-scoped deterministic cash review & subledger service."""

    def __init__(self, db: Session) -> None:
        self.db = db

    # ------------------------------------------------------------------
    # R22 / R23 — Staged Preview & Approval-Gated Import
    # ------------------------------------------------------------------

    def preview_import(
        self,
        *,
        business_id: int,
        kind: str,
        filename: str,
        file_bytes: bytes,
        actor_user_id: int | None = None,
        control_total_inr: str | None = None,
    ) -> CashImportBatch:
        norm_kind = (kind or "").strip().upper()
        if norm_kind not in _VALID_IMPORT_KINDS:
            raise ValueError(f"Unsupported import kind '{kind}'. Must be one of {list(_VALID_IMPORT_KINDS)}.")

        rows = read_cash_rows(filename, file_bytes)
        file_hash = hashlib.sha256(file_bytes).hexdigest()
        issues: list[dict[str, Any]] = []
        staged: list[dict[str, Any]] = []
        computed_paise = 0

        # Reject mixed imports (e.g. sales lines mixed with opening cash or obligations)
        headers = set(rows[0].keys())
        if norm_kind == "OPENING_CASH" and ("invoice_id" in headers or "gross_inr" in headers or "product_name" in headers):
            raise ValueError("Mixed import rejected: opening_cash cannot include invoice or sales line columns.")
        if norm_kind == "OPEN_BILLS" and ("balance" in headers or "already_in_opening_balance" in headers):
            raise ValueError("Mixed import rejected: open_bills cannot mix opening cash balances or cleared receipts.")
        if norm_kind == "OBLIGATIONS" and ("invoice_id" in headers or "product_name" in headers):
            raise ValueError("Mixed import rejected: obligations cannot mix customer invoices or sales lines.")

        if norm_kind == "OPENING_CASH" and len(rows) != 1:
            raise ValueError("Upload one confirmed opening balance at a time.")
        seen = set()
        for idx, r in enumerate(rows, start=1):
            try:
                key = {
                    "OPENING_CASH": r.get("source_ref"),
                    "OPEN_BILLS": r.get("invoice_id") or r.get("invoice_number"),
                    "OBLIGATIONS": r.get("id") or r.get("obligation_ref"),
                    "CLEARED_ALLOCATIONS": (r.get("receipt_id"), r.get("invoice_id")),
                    "PROMISES": r.get("promise_id"),
                }[norm_kind]
                if key and key in seen:
                    raise ValueError("Duplicate reference in this file. Combine or correct the rows first.")
                seen.add(key)
                if norm_kind == "OPENING_CASH":
                    bal_p = input_paise(r.get("balance") or r.get("balance_inr"))
                    as_of_local = r.get("as_of_local") or ""
                    if len(as_of_local) > 64 or len(as_of_local) < 10:
                        raise ValueError("Supply an ISO opening date or local timestamp.")
                    as_of_dt = input_day(as_of_local)
                    if not as_of_local.startswith(as_of_dt.isoformat()):
                        raise ValueError("Use YYYY-MM-DD for the opening date.")
                    src_ref = r.get("source_ref") or f"OPEN-{idx:02d}"
                    if len(src_ref) > 100:
                        raise ValueError("Use an opening reference up to 100 characters.")
                    currency = (r.get("currency") or "INR").upper()
                    if currency != "INR":
                        raise ValueError(f"Unsupported currency '{currency}'; pilot requires INR.")
                    staged.append(
                        {
                            "row": idx,
                            "source_ref": src_ref,
                            "as_of_local": as_of_local,
                            "as_of_date": as_of_dt.isoformat(),
                            "currency": currency,
                            "balance_paise": bal_p,
                            "basis": r.get("basis") or "Owner confirmed",
                        }
                    )
                    computed_paise += bal_p

                elif norm_kind == "OPEN_BILLS":
                    inv_ref = r.get("invoice_id") or r.get("invoice_number") or ""
                    if not inv_ref:
                        raise ValueError("Missing invoice_id.")
                    if (r.get("review_state") or "OPEN").upper() not in _HOLD_STATES | {"OPEN", "PROMISE_OPEN", "RESOLVED"}:
                        raise ValueError("Unrecognized invoice review state.")
                    buyer_code = (r.get("buyer_id") or "").strip()
                    if len(r.get("buyer_alias") or r.get("customer_name") or "") > 255 or len(r.get("next_step", "")) > 255:
                        raise ValueError("Use up to 255 characters for the buyer name and next step.")
                    if len(buyer_code) > 80 or len(inv_ref) > 100:
                        raise ValueError("Use up to 80 characters for buyer_id and 100 for invoice_id.")
                    gross_p = input_paise(r.get("gross_inr") or r.get("gross_amount"))
                    if gross_p <= 0:
                        raise ValueError("Gross invoice amount must be positive.")
                    inv_dt = _parse_iso_date(r.get("invoice_date") or "")
                    due_dt = _parse_iso_date(r.get("due_date") or "")
                    staged.append(
                        {
                            "row": idx,
                            "invoice_id": inv_ref,
                            "buyer_id": buyer_code,
                            "buyer_alias": r.get("buyer_alias") or r.get("customer_name") or "Unknown Buyer",
                            "invoice_date": inv_dt.isoformat(),
                            "due_date": due_dt.isoformat(),
                            "gross_paise": gross_p,
                            "review_state": (r.get("review_state") or "OPEN").upper(),
                            "next_step": r.get("next_step") or "",
                        }
                    )
                    computed_paise += gross_p

                elif norm_kind == "OBLIGATIONS":
                    ob_ref = r.get("id") or r.get("obligation_ref") or ""
                    if not ob_ref:
                        raise ValueError("Missing obligation id.")
                    amt_p = input_paise(r.get("amount_inr") or r.get("amount"))
                    if amt_p < 0:
                        raise ValueError("Obligation amount cannot be negative.")
                    due_dt = _parse_iso_date(r.get("due_date") or "")
                    desc = r.get("description") or ob_ref
                    if len(ob_ref) > 100 or len(desc) > 255 or len(r.get("state", "")) > 32:
                        raise ValueError("Shorten the obligation reference, description or state.")
                    # Avoid storing staff personal identifiers inside payroll totals
                    cat = "PAYROLL_TOTAL" if "payroll" in desc.lower() else "SUPPLIER_BILL"
                    staged.append(
                        {
                            "row": idx,
                            "obligation_ref": ob_ref,
                            "description": desc,
                            "category": cat,
                            "due_date": due_dt.isoformat(),
                            "amount_paise": amt_p,
                            "state": (r.get("state") or "CONFIRMED").upper(),
                        }
                    )
                    if (r.get("state") or "CONFIRMED").upper() == "CONFIRMED":
                        computed_paise += amt_p

                elif norm_kind == "CLEARED_ALLOCATIONS":
                    rcpt_id = r.get("receipt_id") or ""
                    inv_ref = r.get("invoice_id") or ""
                    if not rcpt_id or not inv_ref:
                        raise ValueError("Missing receipt_id or invoice_id.")
                    alloc_p = input_paise(r.get("allocated_inr") or r.get("amount"))
                    if alloc_p <= 0:
                        raise ValueError("Allocated receipt amount must be positive.")
                    rcpt_dt = _parse_iso_date(r.get("received_date") or "")
                    if (r.get("already_in_opening_balance") or "").upper() not in {"YES", "NO", "TRUE", "FALSE", "0", "1"}:
                        raise ValueError("Specify YES or NO for already_in_opening_balance.")
                    already_in_open = (r.get("already_in_opening_balance") or "NO").strip().upper() in (
                        "YES",
                        "TRUE",
                        "1",
                    )
                    staged.append(
                        {
                            "row": idx,
                            "receipt_id": rcpt_id,
                            "invoice_id": inv_ref,
                            "received_date": rcpt_dt.isoformat(),
                            "allocated_paise": alloc_p,
                            "already_in_opening_balance": already_in_open,
                        }
                    )
                    computed_paise += alloc_p

                elif norm_kind == "PROMISES":
                    prom_id = r.get("promise_id") or ""
                    inv_ref = r.get("invoice_id") or ""
                    if not prom_id or not inv_ref:
                        raise ValueError("Missing promise_id or invoice_id.")
                    amt_p = input_paise(r.get("promised_inr") or r.get("amount"))
                    if amt_p <= 0:
                        raise ValueError("Enter a positive promise amount.")
                    prom_dt = _parse_iso_date(r.get("promised_date") or "")
                    staged.append(
                        {
                            "row": idx,
                            "promise_id": prom_id,
                            "invoice_id": inv_ref,
                            "promised_date": prom_dt.isoformat(),
                            "promised_paise": amt_p,
                            "status": (r.get("status") or "OPEN").upper(),
                        }
                    )
                    computed_paise += amt_p
            except Exception as exc:
                issues.append({"row": idx, "error": str(exc)})

        control_paise = input_paise(control_total_inr) if control_total_inr is not None and control_total_inr != "" else None
        if control_paise is not None and control_paise != computed_paise:
            issues.append(
                {
                    "row": 0,
                    "error": (
                        f"Control total mismatch: expected INR {paise_to_str(control_paise)}, "
                        f"computed INR {paise_to_str(computed_paise)}."
                    ),
                }
            )

        issues.extend(inspect_rows(self.db, business_id, norm_kind, staged))
        if abs(computed_paise) >= 2**63:
            raise ValueError("Combined amount exceeds the supported import total.")
        batch = CashImportBatch(
            business_id=business_id,
            kind=norm_kind,
            filename=filename,
            file_hash=file_hash,
            control_total_paise=control_paise,
            computed_total_paise=computed_paise,
            row_count=len(rows),
            staged_rows_json=staged,
            issues_json=issues,
            status="PREVIEWED",
            version=1,
            created_by_user_id=actor_user_id,
        )
        self.db.add(batch)
        self.db.commit()
        self.db.refresh(batch)
        return batch

    @_serialized_write
    def confirm_import(
        self,
        *,
        business_id: int,
        batch_id: int,
        expected_version: int,
        approver_user_id: int,
        idempotency_key: str | None = None,
    ) -> CashImportBatch:
        """Atomically post an approved staged cash import batch exactly once."""
        self._lock_business(business_id)
        if idempotency_key:
            existing_by_key = self.db.scalar(
                select(CashImportBatch).where(
                    CashImportBatch.business_id == business_id,
                    CashImportBatch.idempotency_key == idempotency_key,
                    CashImportBatch.status.in_(("APPROVED_POSTED", "NO_CHANGE")),
                )
            )
            if existing_by_key:
                if existing_by_key.id != batch_id:
                    raise ValueError("Import key was used with another batch.")
                return existing_by_key

        batch = self.db.scalar(
            select(CashImportBatch).where(
                CashImportBatch.id == batch_id,
                CashImportBatch.business_id == business_id,
            ).execution_options(populate_existing=True)
        )
        if not batch:
            raise LookupError(f"Cash import batch {batch_id} not found.")
        if batch.status in ("APPROVED_POSTED", "NO_CHANGE"):
            # Repeated confirmation of identical batch is idempotent
            return batch
        if batch.version != expected_version:
            raise RuntimeError(
                f"Version conflict on batch {batch_id}: expected v{expected_version}, current v{batch.version}."
            )
        if batch.issues_json:
            raise ValueError(f"Batch {batch_id} has unresolved issues and cannot be posted: {batch.issues_json}")

        # Recheck current data under the business lock, including legacy staged
        # batches and byte-identical uploads following an approved correction.
        issues = inspect_rows(self.db, business_id, batch.kind, batch.staged_rows_json)
        if issues:
            raise RuntimeError(issues[0]["error"])
        same_opening = (batch.kind == "OPENING_CASH" and
                        opening_conflict(self.db, business_id, batch.staged_rows_json[0])[0] is not None)
        # Prevent posting duplicate file content for same business & kind
        dup_posted = self.db.scalar(
            select(CashImportBatch).where(
                CashImportBatch.business_id == business_id,
                CashImportBatch.kind == batch.kind,
                CashImportBatch.file_hash == batch.file_hash,
                CashImportBatch.status == "APPROVED_POSTED",
            )
        )
        if same_opening or (dup_posted and batch.kind != "OPENING_CASH"):
            batch.status = "NO_CHANGE"
            batch.idempotency_key = idempotency_key or batch.idempotency_key
            batch.approved_by_user_id = approver_user_id
            batch.approved_at = datetime.now(timezone.utc)
            batch.version += 1
            self.db.commit()
            return batch

        try:
            totals: dict[str, int] = {}
            if batch.kind == "CLEARED_ALLOCATIONS":
                invoice_pairs = set()
                for line in batch.staged_rows_json:
                    ref = line["receipt_id"]
                    pair = (ref, line["invoice_id"])
                    if pair in invoice_pairs:
                        raise ValueError("Duplicate receipt and invoice pair. Combine the rows first.")
                    invoice_pairs.add(pair)
                    totals[ref] = totals.get(ref, 0) + int(line["allocated_paise"])
            added = False
            for item in batch.staged_rows_json:
                if batch.kind == "OPENING_CASH":
                    bal_p = int(item["balance_paise"])
                    self.db.add(
                        CashOpeningBalance(
                            business_id=business_id,
                            source_ref=item["source_ref"],
                            as_of_local=item["as_of_local"],
                            as_of_date=date.fromisoformat(item["as_of_date"]),
                            currency=item["currency"],
                            balance_paise=bal_p,
                            balance_inr=paise_to_decimal(bal_p),
                            basis=item["basis"],
                            status="CONFIRMED",
                            confirmed_by_user_id=approver_user_id,
                        )
                    )

                elif batch.kind == "OPEN_BILLS":
                    inv = self.db.scalar(
                        select(ARInvoice).where(
                            ARInvoice.business_id == business_id,
                            ARInvoice.invoice_number == item["invoice_id"],
                        )
                    )
                    if inv and (to_paise(inv.gross_amount) != int(item["gross_paise"]) or
                                inv.invoice_date.isoformat() != item["invoice_date"] or
                                inv.due_date.isoformat() != item["due_date"] or
                                inv.customer_name != item["buyer_alias"]):
                        raise ValueError(f"Invoice {item['invoice_id']} conflicts with an existing bill.")
                    if inv and item.get("buyer_id") and buyer_key(self.db, inv) != ("code", item["buyer_id"]):
                        raise ValueError("This invoice already has a different or missing buyer ID. Review the original bill.")
                    if not inv:
                        added = True
                        gross_p = int(item["gross_paise"])
                        inv = ARInvoice(
                            business_id=business_id,
                            customer_name=item["buyer_alias"],
                            invoice_number=item["invoice_id"],
                            gross_amount=paise_to_decimal(gross_p),
                            tax_amount=Decimal("0.00"),
                            amount_paid=Decimal("0.00"),
                            outstanding_balance=paise_to_decimal(gross_p),
                            status="UNPAID",
                            invoice_date=date.fromisoformat(item["invoice_date"]),
                            due_date=date.fromisoformat(item["due_date"]),
                        )
                        self.db.add(inv)
                        self.db.flush()
                        if item.get("buyer_id"):
                            self.db.add(CashBuyerLink(invoice_id=inv.id, business_id=business_id,
                                                      buyer_code=item["buyer_id"]))

                    rev = self.db.scalar(
                        select(InvoiceReviewState).where(
                            InvoiceReviewState.business_id == business_id,
                            InvoiceReviewState.ar_invoice_id == inv.id,
                        )
                    )
                    if not rev:
                        added = True
                        self.db.add(
                            InvoiceReviewState(
                                business_id=business_id,
                                ar_invoice_id=inv.id,
                                invoice_ref=item["invoice_id"],
                                buyer_alias=item["buyer_alias"],
                                review_state=item["review_state"],
                                hold_reason=item["next_step"] if item["review_state"] in _HOLD_STATES else None,
                                next_step=item["next_step"],
                                source_ref=batch.filename,
                                version=1,
                            )
                        )

                elif batch.kind == "OBLIGATIONS":
                    ob = self.db.scalar(
                        select(CashObligation).where(
                            CashObligation.business_id == business_id,
                            CashObligation.obligation_ref == item["obligation_ref"],
                        )
                    )
                    if not ob:
                        added = True
                        amt_p = int(item["amount_paise"])
                        self.db.add(
                            CashObligation(
                                business_id=business_id,
                                obligation_ref=item["obligation_ref"],
                                description=item["description"],
                                category=item["category"],
                                due_date=date.fromisoformat(item["due_date"]),
                                amount_paise=amt_p,
                                amount_inr=paise_to_decimal(amt_p),
                                state=item["state"],
                                source_ref=batch.filename,
                            )
                        )

                elif batch.kind == "CLEARED_ALLOCATIONS":
                    rcpt_id = item["receipt_id"]
                    inv_ref = item["invoice_id"]
                    alloc_p = int(item["allocated_paise"])
                    rcpt_dt = date.fromisoformat(item["received_date"])
                    already_in_open = bool(item["already_in_opening_balance"])

                    # Reject if receipt date >= opening cash cutoff AND flagged already_in_opening_balance
                    opening = self._latest_confirmed_opening(business_id)
                    if already_in_open and opening is not None and rcpt_dt >= opening.as_of_date:
                        raise ValueError(
                            f"Mixed/conflicting receipt '{rcpt_id}' dated {rcpt_dt.isoformat()} cannot be marked "
                            f"already_in_opening_balance=YES for opening cutoff {opening.as_of_date.isoformat()}."
                        )

                    self.allocate_receipt(
                        business_id=business_id,
                        receipt_ref=rcpt_id,
                        invoice_ref=inv_ref,
                        received_date=rcpt_dt,
                        receipt_amount_paise=totals[rcpt_id],
                        allocated_amount_paise=alloc_p,
                        already_in_opening_balance=already_in_open,
                        actor_user_id=approver_user_id,
                        idempotency_key=f"batch:{batch.id}:{rcpt_id}:{inv_ref}",
                        commit=False,
                    )

                elif batch.kind == "PROMISES":
                    self.record_promise(
                        business_id=business_id,
                        promise_ref=item["promise_id"],
                        invoice_ref=item["invoice_id"],
                        promised_date=date.fromisoformat(item["promised_date"]),
                        promised_amount_paise=int(item["promised_paise"]),
                        author_user_id=approver_user_id,
                        evidence_note=f"Imported from {batch.filename}",
                        status=item["status"],
                        commit=False,
                    )

            no_new_rows = batch.kind in ("OPEN_BILLS", "OBLIGATIONS") and not added
            batch.status = "NO_CHANGE" if no_new_rows else "APPROVED_POSTED"
            batch.idempotency_key = idempotency_key
            batch.approved_by_user_id = approver_user_id
            batch.approved_at = datetime.now(timezone.utc)
            batch.version += 1
            self.db.commit()
            self.db.refresh(batch)
            return batch
        except Exception:
            self.db.rollback()
            raise

    # ------------------------------------------------------------------
    # R24 — Atomic Receipt Allocation & Reasoned Reversal
    # ------------------------------------------------------------------

    @contextmanager
    def _sqlite_write_guard(self):
        """Serialize in-process SQLite writes without changing DB schemas or PG behavior."""
        bind = self.db.get_bind()
        if bind.dialect.name != "sqlite":
            yield
            return
        key = str(bind.url)
        with _SQLITE_LOCKS_GUARD:
            lock = _SQLITE_LOCKS.setdefault(key, threading.RLock())
        with lock:
            depth = getattr(_SQLITE_LOCK_DEPTH, "value", 0)
            _SQLITE_LOCK_DEPTH.value = depth + 1
            if depth == 0:
                self.db.expire_all()
            try:
                yield
            except Exception:
                if depth == 0:
                    self.db.rollback()
                raise
            finally:
                _SQLITE_LOCK_DEPTH.value = depth

    def _lock_business(self, business_id: int) -> None:
        # SQLite ignores FOR UPDATE. Start its writer transaction before the
        # read-modify-write sequence if the driver has not started one yet.
        connection = self.db.connection()
        if connection.dialect.name == "sqlite" and not connection.connection.driver_connection.in_transaction:
            connection.exec_driver_sql("BEGIN IMMEDIATE")
        # Serialize the lookup + insert path too, where no payment row exists yet.
        if self.db.scalar(select(Business.id).where(Business.id == business_id).with_for_update()) is None:
            raise LookupError("Business not found.")

    def update_invoice_review(
        self, *, business_id: int, invoice_ref: str, state: str,
        reason: str, expected_version: int, actor_user_id: int,
    ) -> dict[str, Any]:
        """Change contact eligibility without recording a payment or contacting buyers."""
        with self._sqlite_write_guard():
            return self._update_invoice_review_impl(
                business_id=business_id, invoice_ref=invoice_ref, state=state,
                reason=reason, expected_version=expected_version, actor_user_id=actor_user_id,
            )

    def _update_invoice_review_impl(
        self, *, business_id: int, invoice_ref: str, state: str,
        reason: str, expected_version: int, actor_user_id: int,
    ) -> dict[str, Any]:
        self._lock_business(business_id)
        reason = reason.strip()
        if state not in {"OPEN", "DISPUTED", "PAID_CLAIM_UNMATCHED", "RESOLVED"} or not 3 <= len(reason) <= 240:
            raise ValueError("Select a valid state and give a reason of 3 to 240 characters.")
        inv = self.db.scalar(select(ARInvoice).where(
            ARInvoice.business_id == business_id, ARInvoice.invoice_number == invoice_ref
        ).with_for_update().execution_options(populate_existing=True))
        if not inv:
            raise LookupError("Invoice not found for this business.")
        if to_paise(inv.outstanding_balance) <= 0:
            raise ValueError("Settled invoices cannot be placed on review.")
        review = self.db.scalar(select(InvoiceReviewState).where(
            InvoiceReviewState.business_id == business_id,
            InvoiceReviewState.ar_invoice_id == inv.id,
        ).with_for_update().execution_options(populate_existing=True))
        if review is None:
            review = InvoiceReviewState(business_id=business_id, ar_invoice_id=inv.id,
                invoice_ref=invoice_ref, version=1, review_state="OPEN")
        if expected_version != review.version:
            raise RuntimeError("The invoice changed. Reload its latest status before saving.")
        previous = review.review_state
        if state == previous:
            raise ValueError("Choose a different review state.")
        if previous in _HOLD_STATES and state == "OPEN":
            raise ValueError("Record how the hold was resolved first.")
        if state == "RESOLVED" and previous not in _HOLD_STATES:
            raise ValueError("Only a held invoice can be resolved.")
        review.review_state = state
        review.hold_reason = reason if state in _HOLD_STATES else None
        review.next_step = reason
        review.version += 1
        self.db.add(review)
        self.db.add(FollowUpOutcomeEvent(
            business_id=business_id, ar_invoice_id=inv.id, invoice_ref=invoice_ref,
            event_type="REVIEW_CHANGED", actor_user_id=actor_user_id,
            event_date=datetime.now(timezone.utc).date(), note=f"{previous} → {state} | {reason}",
        ))
        response = {"invoice_ref": invoice_ref, "review_state": state, "version": review.version,
                    "contact_held": state in _HOLD_STATES, "external_sent": False}
        self.db.commit()
        return response

    def split_receipt(
        self, *, business_id: int, receipt_ref: str, received_date: date,
        total_paise: int, lines: list[tuple[str, int]], already_in_opening_balance: bool,
        actor_user_id: int, request_key: str,
    ) -> dict[str, Any]:
        """Post the entire split in one transaction, including retries."""
        with self._sqlite_write_guard():
            return self._split_receipt_impl(
                business_id=business_id, receipt_ref=receipt_ref, received_date=received_date,
                total_paise=total_paise, lines=lines, already_in_opening_balance=already_in_opening_balance,
                actor_user_id=actor_user_id, request_key=request_key,
            )

    def _split_receipt_impl(
        self, *, business_id: int, receipt_ref: str, received_date: date,
        total_paise: int, lines: list[tuple[str, int]], already_in_opening_balance: bool,
        actor_user_id: int, request_key: str,
    ) -> dict[str, Any]:
        if not 2 <= len(lines) <= 20 or len({r for r, _ in lines}) != len(lines):
            raise ValueError("Select 2 to 20 different invoices.")
        if any(not r or amount <= 0 for r, amount in lines) or sum(v for _, v in lines) != total_paise:
            raise ValueError("Positive invoice amounts must add up to the receipt total.")
        if not request_key.strip() or not receipt_ref.strip():
            raise ValueError("Receipt reference and operation key are required.")
        self._lock_business(business_id)
        prefix = "split:" + hashlib.sha256(request_key.encode()).hexdigest() + ":"
        try:
            existing = self.db.scalars(select(ReceiptAllocationEvent).where(
                ReceiptAllocationEvent.business_id == business_id,
                ReceiptAllocationEvent.idempotency_key.startswith(prefix),
            )).all()
            if existing and len(existing) != len(lines):
                raise ValueError("Split request conflicts with an existing allocation.")
            buyers = set()
            results = []
            for index, (invoice_ref, amount) in enumerate(sorted(lines)):
                inv = self.db.scalar(select(ARInvoice).where(
                    ARInvoice.business_id == business_id, ARInvoice.invoice_number == invoice_ref
                ).with_for_update().execution_options(populate_existing=True))
                if inv is None:
                    raise LookupError("Invoice not found for this business.")
                buyers.add(buyer_key(self.db, inv))
                if len(buyers) > 1 or buyers.intersection({("alias", ""), ("alias", "unknown buyer")}):
                    raise ValueError("Use invoices for a single identified buyer.")
                if not existing and amount > to_paise(inv.outstanding_balance):
                    raise ValueError(f"Allocation exceeds the open balance on {invoice_ref}.")
                results.append(self.allocate_receipt(
                    business_id=business_id, receipt_ref=receipt_ref, invoice_ref=invoice_ref,
                    received_date=received_date, receipt_amount_paise=total_paise,
                    allocated_amount_paise=amount, already_in_opening_balance=already_in_opening_balance,
                    actor_user_id=actor_user_id, idempotency_key=prefix + str(index), commit=False,
                ))
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return {"receipt_ref": receipt_ref, "total_inr": paise_to_str(total_paise),
                "allocations": results, "idempotent_replay": bool(existing)}

    def _check_receipt(self, pay: CustomerPayment) -> None:
        self.db.flush()
        applied = self.db.scalar(select(func.sum(ARPaymentAllocation.allocated_amount)).where(
            ARPaymentAllocation.business_id == pay.business_id, ARPaymentAllocation.payment_id == pay.id,
            ARPaymentAllocation.status == "ALLOCATED",
        ))
        if to_paise(applied or 0) + to_paise(pay.unallocated_balance) != to_paise(pay.amount):
            self.db.rollback()
            raise ValueError("Receipt does not reconcile. Review its previous allocations before continuing.")

    def allocate_receipt(
        self,
        *,
        business_id: int,
        receipt_ref: str,
        invoice_ref: str,
        received_date: date,
        receipt_amount_paise: int,
        allocated_amount_paise: int,
        already_in_opening_balance: bool = False,
        actor_user_id: int | None = None,
        idempotency_key: str | None = None,
        reason: str | None = None,
        commit: bool = True,
    ) -> dict[str, Any]:
        """Atomically allocate cleared receipt funds (supports partial, split, overpayment)."""
        with self._sqlite_write_guard():
            return self._allocate_receipt_impl(
                business_id=business_id, receipt_ref=receipt_ref, invoice_ref=invoice_ref,
                received_date=received_date, receipt_amount_paise=receipt_amount_paise,
                allocated_amount_paise=allocated_amount_paise,
                already_in_opening_balance=already_in_opening_balance,
                actor_user_id=actor_user_id, idempotency_key=idempotency_key,
                reason=reason, commit=commit,
            )

    def _allocate_receipt_impl(
        self,
        *,
        business_id: int,
        receipt_ref: str,
        invoice_ref: str,
        received_date: date,
        receipt_amount_paise: int,
        allocated_amount_paise: int,
        already_in_opening_balance: bool = False,
        actor_user_id: int | None = None,
        idempotency_key: str | None = None,
        reason: str | None = None,
        commit: bool = True,
    ) -> dict[str, Any]:
        receipt_ref, invoice_ref = receipt_ref.strip(), invoice_ref.strip()
        if not receipt_ref or not invoice_ref or len(receipt_ref) > 100 or len(invoice_ref) > 100:
            raise ValueError("Use invoice and receipt references of 1 to 100 characters.")
        if receipt_amount_paise <= 0 or allocated_amount_paise <= 0:
            raise ValueError("Receipt and allocated amounts must be positive.")

        self._lock_business(business_id)
        if idempotency_key:
            # A capped overpayment stores the applied amount. Preserve the requested
            # amount in the operation key as well, so only the same request replays.
            is_split = not commit and idempotency_key.startswith("split:")
            prefix = "alloc:" + hashlib.sha256(idempotency_key.encode()).hexdigest() + ":"
            stored_key = idempotency_key if is_split else prefix + str(allocated_amount_paise)
            lookup = ReceiptAllocationEvent.idempotency_key == idempotency_key
            if not is_split:
                if idempotency_key.startswith(("split:", "alloc:")):
                    raise ValueError("This key prefix is reserved.")
                lookup = lookup | ReceiptAllocationEvent.idempotency_key.startswith(prefix)
            dup_evt = self.db.scalar(
                select(ReceiptAllocationEvent).where(
                    ReceiptAllocationEvent.business_id == business_id,
                    lookup,
                    ReceiptAllocationEvent.event_type == "ALLOCATED",
                )
            )
            if dup_evt:
                inv = self.db.scalar(
                    select(ARInvoice).where(ARInvoice.id == dup_evt.ar_invoice_id)
                )
                pay = self.db.scalar(
                    select(CustomerPayment).where(CustomerPayment.id == dup_evt.customer_payment_id)
                )
                if (not inv or not pay or inv.invoice_number != invoice_ref or
                        pay.payment_reference != receipt_ref or pay.payment_date != received_date or
                        to_paise(pay.amount) != receipt_amount_paise or
                        bool(dup_evt.already_in_opening_balance) != already_in_opening_balance or
                        (dup_evt.idempotency_key.startswith("alloc:") and dup_evt.idempotency_key != stored_key) or
                        (not dup_evt.idempotency_key.startswith("alloc:") and dup_evt.amount_paise != allocated_amount_paise)):

                    raise ValueError("Allocation request conflicts with a prior use of this key.")
                return {
                    "idempotent_replay": True,
                    "allocation_id": dup_evt.allocation_id,
                    "payment_id": dup_evt.customer_payment_id,
                    "invoice_ref": invoice_ref,
                    "invoice_outstanding_inr": paise_to_str(to_paise(inv.outstanding_balance)) if inv else "0.00",
                    "payment_unallocated_inr": paise_to_str(to_paise(pay.unallocated_balance)) if pay else "0.00",
                }

        require_open(self.db, business_id, received_date)
        cutoff = self._latest_confirmed_opening(business_id)
        if cutoff and (received_date < cutoff.as_of_date) != already_in_opening_balance:
            raise ValueError("Check the opening cutoff. Only earlier receipts may be marked included in the opening.")
        matches = self.db.scalars(select(ARInvoice).where(
            ARInvoice.business_id == business_id, ARInvoice.invoice_number == invoice_ref
        ).execution_options(populate_existing=True).limit(2)).all()
        if not matches:
            raise LookupError(f"Invoice '{invoice_ref}' not found for business {business_id}.")
        if len(matches) != 1:
            raise ValueError("Multiple invoices share this reference. Reconcile them first.")
        inv = matches[0]
        payments = self.db.scalars(select(CustomerPayment).where(
            CustomerPayment.business_id == business_id, CustomerPayment.payment_reference == receipt_ref
        ).execution_options(populate_existing=True).limit(2)).all()
        if len(payments) > 1:
            raise ValueError("Multiple receipts share this reference. Reconcile them first.")
        pay = payments[0] if payments else None
        if not pay:
            pay = CustomerPayment(
                business_id=business_id,
                customer_name=inv.customer_name,
                payment_reference=receipt_ref,
                payment_date=received_date,
                amount=paise_to_decimal(receipt_amount_paise),
                unallocated_balance=paise_to_decimal(receipt_amount_paise),
                status="SETTLED",
            )
            self.db.add(pay)
            self.db.flush()

        else:
            if (pay.status != "SETTLED" or to_paise(pay.amount) != receipt_amount_paise
                    or pay.payment_date != received_date):
                raise ValueError("Existing receipt has a different amount, status or payment date.")
            original = self.db.scalar(select(ReceiptAllocationEvent).where(
                ReceiptAllocationEvent.business_id == business_id,
                ReceiptAllocationEvent.customer_payment_id == pay.id,
                ReceiptAllocationEvent.event_type == "ALLOCATED",
            ))
            if original:
                first_invoice = self.db.scalar(select(ARInvoice).where(
                    ARInvoice.business_id == business_id, ARInvoice.id == original.ar_invoice_id))
                if not first_invoice or buyer_key(self.db, first_invoice) != buyer_key(self.db, inv):
                    raise ValueError("The receipt and invoice do not have the same buyer identity.")
            elif buyer_key(self.db, inv) != ("alias", (pay.customer_name or "").strip().casefold()):
                raise ValueError("Cannot verify the buyer for this existing receipt.")
            if original and bool(original.already_in_opening_balance) != already_in_opening_balance:
                raise ValueError("Receipt opening-balance treatment must match the original entry.")

        pay_unalloc_p = to_paise(pay.unallocated_balance)
        inv_paid_p = to_paise(inv.amount_paid)
        inv_gross_p = to_paise(inv.gross_amount)
        inv_out_p = inv_gross_p - inv_paid_p

        if allocated_amount_paise > pay_unalloc_p:
            raise ValueError(
                f"Cannot allocate {paise_to_str(allocated_amount_paise)}: receipt '{receipt_ref}' only has "
                f"{paise_to_str(pay_unalloc_p)} unallocated."
            )

        # Cap invoice application at outstanding balance; excess remains unallocated on CustomerPayment (overpayment)
        applied_to_inv_p = min(allocated_amount_paise, max(0, inv_out_p))
        if applied_to_inv_p == 0:
            raise ValueError(f"Invoice '{invoice_ref}' is already fully settled.")

        alloc = ARPaymentAllocation(
            business_id=business_id,
            invoice_id=inv.id,
            payment_id=pay.id,
            allocated_amount=paise_to_decimal(applied_to_inv_p),
            status="ALLOCATED",
        )
        self.db.add(alloc)
        self.db.flush()

        new_paid_p = inv_paid_p + applied_to_inv_p
        new_out_p = inv_gross_p - new_paid_p
        inv.amount_paid = paise_to_decimal(new_paid_p)
        inv.outstanding_balance = paise_to_decimal(new_out_p)
        inv.status = "PAID" if new_out_p == 0 else "PARTIALLY_PAID"

        new_unalloc_p = pay_unalloc_p - applied_to_inv_p
        pay.unallocated_balance = paise_to_decimal(new_unalloc_p)

        # Bump review state version to invalidate stale follow-up approvals (R29)
        rev = self.db.scalar(
            select(InvoiceReviewState).where(
                InvoiceReviewState.business_id == business_id,
                InvoiceReviewState.ar_invoice_id == inv.id,
            )
        )
        if rev:
            rev.version += 1
            if new_out_p == 0:
                rev.review_state = "SETTLED"
                rev.hold_reason = None

        self.db.add(
            ReceiptAllocationEvent(
                business_id=business_id,
                customer_payment_id=pay.id,
                ar_invoice_id=inv.id,
                allocation_id=alloc.id,
                event_type="ALLOCATED",
                amount_paise=applied_to_inv_p,
                already_in_opening_balance=already_in_opening_balance,
                event_date=received_date,
                reason=reason or "Cleared receipt allocation",
                actor_user_id=actor_user_id,
                idempotency_key=stored_key if idempotency_key else None,
            )
        )

        # Keep opening cash receipt linkage accurate if already included
        if already_in_opening_balance:
            opening = self._latest_confirmed_opening(business_id)
            if opening is not None and receipt_ref not in (opening.includes_receipt_refs or []):
                opening.includes_receipt_refs = [*list(opening.includes_receipt_refs or []), receipt_ref]

        # Record outcome event distinctly (R30)
        if not already_in_opening_balance:
            self.db.add(
                FollowUpOutcomeEvent(
                    business_id=business_id,
                    ar_invoice_id=inv.id,
                    invoice_ref=invoice_ref,
                    event_type="RECEIPT_CLEARED",
                    amount_paise=applied_to_inv_p,
                    event_date=received_date,
                    note=f"Receipt {receipt_ref} allocated",
                    actor_user_id=actor_user_id,
                )
            )
            if new_out_p == 0:
                self.db.add(
                    FollowUpOutcomeEvent(
                        business_id=business_id,
                        ar_invoice_id=inv.id,
                        invoice_ref=invoice_ref,
                        event_type="BALANCE_SETTLED",
                        amount_paise=inv_gross_p,
                        event_date=received_date,
                        note=f"Invoice {invoice_ref} fully settled",
                        actor_user_id=actor_user_id,
                    )
                )

        self._check_receipt(pay)
        if commit:
            self.db.commit()

        return {
            "idempotent_replay": False,
            "allocation_id": alloc.id,
            "payment_id": pay.id,
            "invoice_ref": invoice_ref,
            "applied_inr": paise_to_str(applied_to_inv_p),
            "invoice_outstanding_inr": paise_to_str(new_out_p),
            "payment_unallocated_inr": paise_to_str(new_unalloc_p),
            "overpayment_unallocated_inr": paise_to_str(max(0, allocated_amount_paise - applied_to_inv_p)),
            "reconciliation_ok": True,
        }

    def _reversal_records(self, business_id, allocation_id, expected_allocated_paise):
        alloc = self.db.scalar(
            select(ARPaymentAllocation).where(
                ARPaymentAllocation.id == allocation_id,
                ARPaymentAllocation.business_id == business_id,
            ).execution_options(populate_existing=True)
        )
        if not alloc:
            raise LookupError(f"Allocation {allocation_id} not found for business {business_id}.")
        # This is a precondition on a full allocation. Never treat it as a partial amount.
        if expected_allocated_paise is not None and to_paise(alloc.allocated_amount) != expected_allocated_paise:
            raise AllocationChangedError("Allocation amount differs. Refresh and review the full allocation.")
        inv = self.db.scalar(
            select(ARInvoice).where(
                ARInvoice.id == alloc.invoice_id, ARInvoice.business_id == business_id
            ).execution_options(populate_existing=True)
        )
        pay = self.db.scalar(
            select(CustomerPayment).where(
                CustomerPayment.id == alloc.payment_id, CustomerPayment.business_id == business_id
            ).execution_options(populate_existing=True)
        )
        if not inv or not pay:
            raise LookupError("Associated invoice or payment missing.")
        return alloc, inv, pay

    def _reversal_impact(self, business_id, alloc, inv, pay, reversal_date):
        from hashlib import sha256

        eff_date = reversal_date or datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
        require_open(self.db, business_id, pay.payment_date, eff_date)
        rev_p = to_paise(alloc.allocated_amount)
        orig_evt = self.db.scalar(
            select(ReceiptAllocationEvent).where(
                ReceiptAllocationEvent.business_id == business_id,
                ReceiptAllocationEvent.allocation_id == alloc.id,
                ReceiptAllocationEvent.event_type == "ALLOCATED",
            )
        )

        paid = to_paise(inv.amount_paid)
        credit = to_paise(pay.unallocated_balance)
        if (alloc.status != "ALLOCATED" or rev_p <= 0 or paid < rev_p or credit < 0
                or credit + rev_p > to_paise(pay.amount)
                or to_paise(inv.outstanding_balance) < 0
                or paid + to_paise(inv.outstanding_balance) != to_paise(inv.gross_amount)):
            raise ValueError("Inconsistent balances. Review the invoice and receipt before reversing.")
        outstanding = to_paise(inv.outstanding_balance)
        # A precondition for the UI, never an authorization token.
        marker = (business_id, alloc.id, inv.id, pay.id, inv.invoice_number, pay.payment_reference,
                  rev_p, paid, outstanding, credit, to_paise(pay.amount), pay.payment_date, eff_date)
        return {
            "snapshot": sha256(repr(marker).encode()).hexdigest(),
            "invoice_before": paise_to_str(outstanding),
            "invoice_after": paise_to_str(outstanding + rev_p),
            "credit_before": paise_to_str(credit),
            "credit_after": paise_to_str(credit + rev_p),
            "receipt_total": paise_to_str(to_paise(pay.amount)),
            "receipt_ref": pay.payment_reference,
            "invoice_ref": inv.invoice_number,
        }, eff_date, orig_evt

    def reversal_preview(self, business_id: int, allocation_id: int, expected: int):
        alloc, inv, pay = self._reversal_records(business_id, allocation_id, expected)
        if alloc.status != "ALLOCATED":
            raise AllocationChangedError("This allocation is no longer active.")
        return self._reversal_impact(business_id, alloc, inv, pay, None)[0]

    @_serialized_write
    def reverse_allocation(
        self,
        *,
        business_id: int,
        allocation_id: int,
        reason: str,
        actor_user_id: int,
        reversal_date: date | None = None,
        idempotency_key: str | None = None,
        expected_snapshot: str | None = None,
        expected_allocated_paise: int | None = None,
    ) -> dict[str, Any]:
        """Reverse an existing allocation exactly once with mandatory reason & audit trail."""
        self._lock_business(business_id)
        clean_reason = (reason or "").strip()
        if len(clean_reason) < 3:
            raise ValueError("A clear reversal reason (at least 3 characters) is required.")

        alloc, inv, pay = self._reversal_records(business_id, allocation_id, expected_allocated_paise)
        if alloc.status == "REVERSED":
            return {
                "already_reversed": True,
                "allocation_id": alloc.id,
                "invoice_outstanding_inr": paise_to_str(to_paise(inv.outstanding_balance)),
                "payment_unallocated_inr": paise_to_str(to_paise(pay.unallocated_balance)),
            }
        impact, eff_date, orig_evt = self._reversal_impact(business_id, alloc, inv, pay, reversal_date)
        if expected_snapshot is not None and impact["snapshot"] != expected_snapshot:
            raise AllocationChangedError("Balances changed. Refresh and review the reversal again.")
        paid, credit, rev_p = to_paise(inv.amount_paid), to_paise(pay.unallocated_balance), to_paise(alloc.allocated_amount)
        alloc.status = "REVERSED"
        new_paid_p = paid - rev_p
        new_out_p = to_paise(inv.gross_amount) - new_paid_p
        inv.amount_paid = paise_to_decimal(new_paid_p)
        inv.outstanding_balance = paise_to_decimal(new_out_p)
        inv.status = "UNPAID" if new_paid_p == 0 else "PARTIALLY_PAID"

        new_unalloc_p = credit + rev_p
        pay.unallocated_balance = paise_to_decimal(new_unalloc_p)

        rev_state = self.db.scalar(
            select(InvoiceReviewState).where(
                InvoiceReviewState.business_id == business_id,
                InvoiceReviewState.ar_invoice_id == inv.id,
            )
        )
        if rev_state:
            rev_state.version += 1
            if rev_state.review_state == "SETTLED":
                rev_state.review_state = "RECENTLY_CORRECTED"
                rev_state.hold_reason = f"Allocation reversed: {clean_reason}"

        self.db.add(
            ReceiptAllocationEvent(
                business_id=business_id,
                customer_payment_id=pay.id,
                ar_invoice_id=inv.id,
                allocation_id=alloc.id,
                event_type="REVERSED",
                amount_paise=rev_p,
                already_in_opening_balance=bool(orig_evt.already_in_opening_balance) if orig_evt else False,
                event_date=eff_date,
                reason=clean_reason,
                actor_user_id=actor_user_id,
                idempotency_key=idempotency_key,
            )
        )
        self.db.add(
            FollowUpOutcomeEvent(
                business_id=business_id,
                ar_invoice_id=inv.id,
                invoice_ref=inv.invoice_number,
                event_type="REVERSAL",
                amount_paise=rev_p,
                event_date=eff_date,
                note=clean_reason,
                actor_user_id=actor_user_id,
            )
        )
        self._check_receipt(pay)
        self.db.commit()

        return {
            "already_reversed": False,
            "allocation_id": alloc.id,
            "reversed_inr": paise_to_str(rev_p),
            "invoice_outstanding_inr": paise_to_str(new_out_p),
            "payment_unallocated_inr": paise_to_str(new_unalloc_p),
        }

    # ------------------------------------------------------------------
    # R25 & R26 — Daily Running Cash Balance & What-If Comparison
    # ------------------------------------------------------------------

    def _latest_confirmed_opening(self, business_id: int) -> CashOpeningBalance | None:
        return self.db.scalar(
            select(CashOpeningBalance)
            .where(
                CashOpeningBalance.business_id == business_id,
                CashOpeningBalance.status == "CONFIRMED",
            )
            .order_by(CashOpeningBalance.as_of_date.desc(), CashOpeningBalance.id.desc())
            .execution_options(populate_existing=True)
        )

    def compute_weekly_review(
        self,
        *,
        business_id: int,
        as_of_local: str | None = None,
        horizon_days: int = 7,
        hypothetical_receipt: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Compute exact deterministic daily cash balances (end-of-day only) with ZERO ledger writes."""
        horizon_days = max(1, min(14, int(horizon_days)))
        opening = self._latest_confirmed_opening(business_id)
        obligations = list(
            self.db.scalars(
                select(CashObligation)
                .where(
                    CashObligation.business_id == business_id,
                    CashObligation.state == "CONFIRMED",
                )
                .order_by(CashObligation.due_date.asc(), CashObligation.obligation_ref.asc())
            ).all()
        )
        review_states = list(
            self.db.scalars(
                select(InvoiceReviewState).join(ARInvoice, InvoiceReviewState.ar_invoice_id == ARInvoice.id)
                .where(InvoiceReviewState.business_id == business_id, ARInvoice.business_id == business_id)
                .order_by(ARInvoice.due_date, ARInvoice.invoice_number)
            ).all()
        )
        invoices_by_id = {
            inv.id: inv
            for inv in self.db.scalars(
                select(ARInvoice).where(ARInvoice.business_id == business_id)
            ).all()
        }
        promises = list(
            self.db.scalars(
                select(PaymentPromise)
                .where(
                    PaymentPromise.business_id == business_id,
                    PaymentPromise.status.in_(("OPEN", "REPROMISED")),
                )
                .order_by(PaymentPromise.promised_date.asc())
            ).all()
        )

        contact_holds: list[dict[str, Any]] = []
        check_invoice: str | None = None
        for rs in review_states:
            inv = invoices_by_id.get(rs.ar_invoice_id)
            if inv is None or to_paise(inv.outstanding_balance) <= 0:
                continue
            if rs.review_state in _HOLD_STATES:
                reason = rs.hold_reason or (
                    "Quantity dispute under internal review — do not send reminder."
                    if rs.review_state == "DISPUTED"
                    else "Claimed payment unmatched — verify bank receipt before contact."
                )
                contact_holds.append(
                    {
                        "invoice_ref": rs.invoice_ref,
                        "buyer_alias": rs.buyer_alias,
                        "review_state": rs.review_state,
                        "outstanding_inr": paise_to_str(to_paise(inv.outstanding_balance)),
                        "reason": reason,
                        "next_step": rs.next_step or "Internal review required before contacting buyer.",
                    }
                )
            elif rs.review_state in ("OPEN", "PROMISE_OPEN", "RESOLVED") and check_invoice is None:
                check_invoice = rs.invoice_ref

        if opening is None:
            return {
                "status": "MISSING_OPENING_BALANCE",
                "as_of": as_of_local,
                "currency": "INR",
                "scenario": "HYPOTHETICAL" if hypothetical_receipt else "BASE",
                "scope": "LISTED_OBLIGATIONS_ONLY",
                "timing_basis": "end-of-day only",
                "opening": None,
                "projected_close": None,
                "daily_schedule": [],
                "first_gap": None,
                "known_obligations": [
                    {
                        "obligation_ref": ob.obligation_ref,
                        "description": ob.description,
                        "due_date": ob.due_date.isoformat(),
                        "amount_inr": paise_to_str(ob.amount_paise),
                        "state": ob.state,
                    }
                    for ob in obligations
                ],
                "source_refs": [ob.obligation_ref for ob in obligations],
                "promises_excluded": [p.promise_ref for p in promises],
                "check_invoice": check_invoice,
                "contact_holds": [h["invoice_ref"] for h in contact_holds],
                "contact_hold_details": contact_holds,
                "calculation_version": CALCULATION_VERSION,
                "reason": "Owner-confirmed opening cash balance and local cutoff timestamp are required before projecting daily cash.",
            }

        start_date = _parse_iso_date(as_of_local) if as_of_local else opening.as_of_date
        if start_date < opening.as_of_date:
            raise ValueError("The selected date precedes the confirmed opening balance.")
        effective_as_of = as_of_local or opening.as_of_local

        # Payment is cash. Applying it to another invoice or undoing the
        # allocation moves credit, not cash. Count a cleared receipt once.
        receipts = self.db.execute(
            select(CustomerPayment.id, CustomerPayment.payment_date, CustomerPayment.amount)
            .join(ReceiptAllocationEvent, ReceiptAllocationEvent.customer_payment_id == CustomerPayment.id)
            .where(CustomerPayment.business_id == business_id, CustomerPayment.status == "SETTLED",
                   CustomerPayment.payment_date >= opening.as_of_date,
                   CustomerPayment.payment_date < start_date + timedelta(days=horizon_days),
                   ReceiptAllocationEvent.business_id == business_id,
                   ReceiptAllocationEvent.event_type == "ALLOCATED",
                   ReceiptAllocationEvent.already_in_opening_balance.is_(False)).distinct()
        ).all()
        net_by_alloc_date: dict[date, int] = {}
        for _, paid_on, paid_amount in receipts:
            net_by_alloc_date[paid_on] = net_by_alloc_date.get(paid_on, 0) + to_paise(paid_amount)

        hyp_date: date | None = None
        hyp_paise = 0
        hyp_inv_ref: str | None = None
        if hypothetical_receipt:
            if hypothetical_receipt.get("receipt_on"):
                hyp_date = _parse_iso_date(str(hypothetical_receipt["receipt_on"]))
            hyp_paise = input_paise(hypothetical_receipt.get("amount_inr", "0"))
            if hyp_paise < 0:
                raise ValueError("A hypothetical receipt cannot be negative.")
            hyp_inv_ref = hypothetical_receipt.get("invoice_ref")

        running_paise = int(opening.balance_paise) + sum(
            amount for day, amount in net_by_alloc_date.items() if day < start_date
        )
        projected_close: list[str] = []
        daily_schedule: list[dict[str, Any]] = []
        first_gap: dict[str, str] | None = None
        source_refs = [opening.source_ref]

        # Roll past-due unpaid confirmed obligations onto day 1 once, labeled overdue
        overdue_obligations = [ob for ob in obligations if ob.due_date < start_date]

        for day_offset in range(horizon_days):
            cur_day = start_date + timedelta(days=day_offset)
            movements: list[dict[str, Any]] = []
            day_delta = 0

            if day_offset == 0:
                for ob in overdue_obligations:
                    amt = int(ob.amount_paise)
                    day_delta -= amt
                    source_refs.append(ob.obligation_ref)
                    movements.append(
                        {
                            "ref": ob.obligation_ref,
                            "kind": "OVERDUE_OBLIGATION",
                            "description": f"{ob.description} (overdue from {ob.due_date.isoformat()})",
                            "amount_inr": paise_to_str(-amt),
                        }
                    )

            for ob in obligations:
                if ob.due_date == cur_day:
                    amt = int(ob.amount_paise)
                    day_delta -= amt
                    source_refs.append(ob.obligation_ref)
                    movements.append(
                        {
                            "ref": ob.obligation_ref,
                            "kind": "OBLIGATION",
                            "description": ob.description,
                            "amount_inr": paise_to_str(-amt),
                        }
                    )

            cleared_net = net_by_alloc_date.get(cur_day, 0)
            if cleared_net != 0:
                day_delta += cleared_net
                movements.append(
                    {
                        "ref": f"CLEARED-{cur_day.isoformat()}",
                        "kind": "CLEARED_RECEIPT_NET",
                        "description": "Cleared receipts counted once per payment",
                        "amount_inr": paise_to_str(cleared_net),
                    }
                )

            if hyp_date == cur_day and hyp_paise > 0:
                day_delta += hyp_paise
                movements.append(
                    {
                        "ref": f"HYP-{hyp_inv_ref or 'RECEIPT'}",
                        "kind": "HYPOTHETICAL_RECEIPT",
                        "description": f"Hypothetical receipt for {hyp_inv_ref or 'invoice'} (not posted)",
                        "amount_inr": paise_to_str(hyp_paise),
                    }
                )

            running_paise += day_delta
            close_str = paise_to_str(running_paise)
            projected_close.append(close_str)
            is_weekend = cur_day.weekday() >= 5
            daily_schedule.append(
                {
                    "date": cur_day.isoformat(),
                    "day_name": cur_day.strftime("%A"),
                    "is_weekend": is_weekend,
                    "basis": "ACTUAL_OPENING" if day_offset == 0 and day_delta == 0 else "PROJECTED",
                    "closing_balance_inr": close_str,
                    "gap_inr": paise_to_str(max(0, -running_paise)),
                    "movements": movements,
                }
            )
            if first_gap is None and running_paise < 0:
                first_gap = {"day": cur_day.isoformat(), "amount": paise_to_str(-running_paise)}

        # Compute hypothetical invoice balance preview without mutating DB
        inv_preview_bal = None
        if hyp_inv_ref:
            inv_row = self.db.scalar(
                select(ARInvoice).where(
                    ARInvoice.business_id == business_id,
                    ARInvoice.invoice_number == hyp_inv_ref,
                )
            )
            if inv_row:
                inv_preview_bal = paise_to_str(max(0, to_paise(inv_row.outstanding_balance) - hyp_paise))

        # Staleness notice (does not hide data; informs user clearly)
        ref_today = start_date if as_of_local else datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
        opening_age_days = max(0, (ref_today - opening.as_of_date).days)
        is_stale = opening_age_days > 7

        return {
            "status": "STALE_OPENING_BALANCE" if is_stale else "OK",
            "as_of": effective_as_of,
            "opening_as_of": opening.as_of_local,
            "record_basis": "LATEST_RECORDED",
            "latest_receipt_date": max(net_by_alloc_date).isoformat() if net_by_alloc_date else None,
            "forecast_start": start_date.isoformat(),
            "currency": "INR",
            "scenario": "HYPOTHETICAL" if hypothetical_receipt else "BASE",
            "scope": "LISTED_OBLIGATIONS_ONLY",
            "timing_basis": "end-of-day only",
            "opening": paise_to_str(int(opening.balance_paise)),
            "opening_source_ref": opening.source_ref,
            "opening_includes_receipts": list(opening.includes_receipt_refs or []),
            "projected_close": projected_close,
            "daily_schedule": daily_schedule,
            "first_gap": first_gap,
            "hypothetical_invoice_balance_after": inv_preview_bal,
            "source_refs": list(dict.fromkeys(source_refs)),
            "promises_excluded": [p.promise_ref for p in promises],
            "check_invoice": check_invoice,
            "contact_holds": [h["invoice_ref"] for h in contact_holds],
            "contact_hold_details": contact_holds,
            "calculation_version": CALCULATION_VERSION,
            "is_stale": is_stale,
            "opening_age_days": opening_age_days,
            "disclaimer": "Projection covers listed obligations only (end-of-day basis). Promises and disputed invoices are excluded from base cash.",
        }

    # ------------------------------------------------------------------
    # R28 — Promises & Exception Holds
    # ------------------------------------------------------------------

    @_serialized_write
    def record_promise(
        self,
        *,
        business_id: int,
        promise_ref: str,
        invoice_ref: str,
        promised_date: date,
        promised_amount_paise: int,
        author_user_id: int | None = None,
        evidence_note: str = "",
        status: str = "OPEN",
        commit: bool = True,
    ) -> PaymentPromise:
        self._lock_business(business_id)
        if promised_amount_paise <= 0:
            raise ValueError("Enter a positive promise amount.")
        inv = self.db.scalar(
            select(ARInvoice).where(
                ARInvoice.business_id == business_id,
                ARInvoice.invoice_number == invoice_ref,
            )
        )
        if not inv:
            raise LookupError(f"Invoice '{invoice_ref}' not found.")

        existing = self.db.scalar(
            select(PaymentPromise).where(
                PaymentPromise.business_id == business_id,
                PaymentPromise.promise_ref == promise_ref,
            ).execution_options(populate_existing=True)
        )
        if existing and existing.ar_invoice_id != inv.id:
            raise ValueError("This promise already belongs to a different invoice.")
        hist_entry = {
            "at": datetime.now(timezone.utc).isoformat(),
            "status": status.upper(),
            "promised_date": promised_date.isoformat(),
            "promised_inr": paise_to_str(promised_amount_paise),
            "note": evidence_note,
            "author_user_id": author_user_id,
        }
        if existing:
            existing.promised_date = promised_date
            existing.promised_amount_paise = promised_amount_paise
            existing.promised_amount_inr = paise_to_decimal(promised_amount_paise)
            existing.status = status.upper()
            existing.evidence_note = evidence_note
            existing.history_json = [*list(existing.history_json or []), hist_entry]
            prom = existing
        else:
            prom = PaymentPromise(
                business_id=business_id,
                ar_invoice_id=inv.id,
                promise_ref=promise_ref,
                promised_date=promised_date,
                promised_amount_paise=promised_amount_paise,
                promised_amount_inr=paise_to_decimal(promised_amount_paise),
                status=status.upper(),
                evidence_note=evidence_note,
                author_user_id=author_user_id,
                history_json=[hist_entry],
            )
            self.db.add(prom)

        self.db.add(
            FollowUpOutcomeEvent(
                business_id=business_id,
                ar_invoice_id=inv.id,
                invoice_ref=invoice_ref,
                event_type="PROMISE_RECORDED",
                amount_paise=promised_amount_paise,
                event_date=promised_date,
                note=f"{promise_ref} ({status.upper()}): {evidence_note}",
                actor_user_id=author_user_id,
            )
        )

        if commit:
            self.db.commit()
            self.db.refresh(prom)
        else:
            self.db.flush()
        return prom

    # ------------------------------------------------------------------
    # R29 — Draft-Only Review Gated Follow-up Proposals (Zero Sending)
    # ------------------------------------------------------------------

    def propose_follow_up_task(
        self,
        *,
        business_id: int,
        invoice_ref: str,
        assignee_user_id: int | None,
        requester_user_id: int,
        draft_message: str,
    ) -> dict[str, Any]:
        inv = self.db.scalar(
            select(ARInvoice).where(
                ARInvoice.business_id == business_id,
                ARInvoice.invoice_number == invoice_ref,
            )
        )
        if not inv:
            raise LookupError(f"Invoice '{invoice_ref}' not found.")
        rev = self.db.scalar(
            select(InvoiceReviewState).where(
                InvoiceReviewState.business_id == business_id,
                InvoiceReviewState.ar_invoice_id == inv.id,
            )
        )
        if rev and rev.review_state in _HOLD_STATES:
            raise ValueError(
                f"Cannot propose buyer follow-up on held invoice '{invoice_ref}' ({rev.review_state}): {rev.hold_reason}"
            )
        if to_paise(inv.outstanding_balance) <= 0:
            raise ValueError(f"Invoice '{invoice_ref}' is already settled; no buyer follow-up allowed.")

        import json as _json

        source_ver = rev.version if rev else 1
        out_paise = to_paise(inv.outstanding_balance)
        task = ActionItem(
            business_id=business_id,
            owner_id=requester_user_id,
            assigned_to_user_id=assignee_user_id,
            task_scope="financial",
            title=f"Check invoice {invoice_ref} before any reminder (draft only)",
            description=(
                f"DRAFT ONLY (pilot sending disabled). Outstanding: INR {paise_to_str(out_paise)}. "
                f"{draft_message}"
            )[:1000],
            category="Cash Flow",
            priority="High",
            is_completed=False,
        )
        self.db.add(task)
        self.db.flush()

        payload_obj = {
            "invoice_ref": invoice_ref,
            "source_version": source_ver,
            "outstanding_paise": out_paise,
            "draft_message": draft_message,
            "external_sending_enabled": PILOT_EXTERNAL_SENDING_ENABLED,
        }
        approval = ApprovalRequest(
            business_id=business_id,
            entity_type=ApprovalEntityType.ACTION_ITEM.value,
            entity_id=str(task.id),
            title=f"Draft-only follow-up review for {invoice_ref}",
            description=_json.dumps(payload_obj),
            financial_impact_amount=float(paise_to_decimal(out_paise)),
            requester_user_id=requester_user_id,
            status=ApprovalStatus.PENDING.value,
            version=1,
        )
        self.db.add(approval)
        self.db.add(
            FollowUpOutcomeEvent(
                business_id=business_id,
                ar_invoice_id=inv.id,
                invoice_ref=invoice_ref,
                task_id=task.id,
                event_type="ASSIGNED",
                amount_paise=out_paise,
                event_date=datetime.now(timezone.utc).date(),
                note=f"Draft-only task assigned to user {assignee_user_id}",
                actor_user_id=requester_user_id,
            )
        )
        self.db.commit()
        self.db.refresh(approval)
        return {
            "approval_id": approval.id,
            "task_id": task.id,
            "invoice_ref": invoice_ref,
            "source_version": source_ver,
            "status": approval.status,
            "external_sending_enabled": False,
        }

    def transition_follow_up_approval(
        self,
        *,
        business_id: int,
        approval_id: int,
        action: str,  # approve | decline | cancel
        actor_user_id: int,
        reason: str = "",
    ) -> dict[str, Any]:
        """Transition follow-up approval strictly invalidating stale approvals after payment/dispute changes."""
        import json as _json

        approval = self.db.scalar(
            select(ApprovalRequest).where(
                ApprovalRequest.id == approval_id,
                ApprovalRequest.business_id == business_id,
            )
        )
        if not approval:
            raise LookupError(f"Approval {approval_id} not found.")
        try:
            payload = _json.loads(approval.description or "{}")
        except Exception:
            payload = {}
        invoice_ref = str(payload.get("invoice_ref") or "")
        expected_ver = int(payload.get("source_version") or 1)
        expected_out_p = int(payload.get("outstanding_paise") or 0)

        norm_action = (action or "").strip().lower()
        if norm_action == "approve" and approval.status == ApprovalStatus.APPROVED.value:
            return {"approval_id": approval.id, "status": approval.status, "idempotent": True, "external_sent": False}
        if norm_action == "cancel":
            approval.status = ApprovalStatus.CANCELLED.value if hasattr(ApprovalStatus, "CANCELLED") else "CANCELLED"
            approval.approver_user_id = actor_user_id
            approval.decision_notes = reason or "Cancelled by owner"
            approval.reviewed_at = datetime.now(timezone.utc)
            approval.version += 1
            self.db.commit()
            return {"approval_id": approval.id, "status": approval.status, "external_sent": False}
        if norm_action == "decline":
            approval.status = ApprovalStatus.REJECTED.value
            approval.approver_user_id = actor_user_id
            approval.decision_notes = reason or "Declined by owner"
            approval.reviewed_at = datetime.now(timezone.utc)
            approval.version += 1
            self.db.commit()
            return {"approval_id": approval.id, "status": approval.status, "external_sent": False}
        if norm_action != "approve":
            raise ValueError(f"Unsupported transition action '{action}'.")

        # Stale evidence check: payment arrived or dispute status changed during review!
        inv = self.db.scalar(
            select(ARInvoice).where(
                ARInvoice.business_id == business_id,
                ARInvoice.invoice_number == invoice_ref,
            )
        )
        rev = self.db.scalar(
            select(InvoiceReviewState).where(
                InvoiceReviewState.business_id == business_id,
                InvoiceReviewState.ar_invoice_id == inv.id,
            )
        ) if inv else None

        if (
            inv is None
            or to_paise(inv.outstanding_balance) != expected_out_p
            or (rev is not None and rev.version != expected_ver)
            or (rev is not None and rev.review_state in _HOLD_STATES)
        ):
            approval.status = "INVALIDATED_STALE_EVIDENCE"
            approval.decision_notes = (
                "Invoice balance or review/dispute state changed during review; "
                "approval invalidated to prevent stale buyer contact."
            )
            approval.reviewed_at = datetime.now(timezone.utc)
            approval.version += 1
            self.db.commit()
            raise RuntimeError(approval.decision_notes)

        approval.status = ApprovalStatus.APPROVED.value
        approval.approver_user_id = actor_user_id
        approval.decision_notes = reason or "Approved for draft-only owner wording (pilot sending disabled)"
        approval.reviewed_at = datetime.now(timezone.utc)
        approval.version += 1
        self.db.commit()
        return {
            "approval_id": approval.id,
            "status": approval.status,
            "draft_message": payload.get("draft_message", ""),
            "external_sent": False,
            "pilot_sending_disabled": True,
        }

    # ------------------------------------------------------------------
    # R30 — Separate Outcome Measurement Reconciliation
    # ------------------------------------------------------------------

    def _receipt_breakdown(self, business_id: int) -> dict[str, Any]:
        """All-time settled workspace receipts, grouped by the original opening flag.

        Read a receipt and its history together. A reversal always belongs to
        the original line, even if the reversal was recorded in a later week.
        No date, invoice alias or human-readable receipt reference is a join key.
        """
        event, pay, line = ReceiptAllocationEvent, CustomerPayment, ARPaymentAllocation
        rows = self.db.execute(
            select(pay.id.label("receipt_id"), pay.payment_reference, pay.amount, pay.unallocated_balance,
                   event.event_type, event.amount_paise, event.already_in_opening_balance,
                   event.allocation_id, line.status, line.allocated_amount)
            .select_from(pay)
            .join(event, (event.customer_payment_id == pay.id) & (event.business_id == pay.business_id))
            .outerjoin(line, (line.id == event.allocation_id) & (line.business_id == pay.business_id)
                       & (line.payment_id == pay.id) & (line.invoice_id == event.ar_invoice_id))
            .where(pay.business_id == business_id, pay.status == "SETTLED")
            .order_by(pay.id, event.id)
        )
        groups = {key: dict(count=0, amount=0, applied=0, reversed=0, credit=0)
                  for key in ("new", "opening")}
        review_count = 0
        review_refs: list[str] = []
        received_p = 0
        for _, entries in groupby(rows, key=lambda row: row.receipt_id):
            history = list(entries)
            first = history[0]
            amount, credit = to_paise(first.amount), to_paise(first.unallocated_balance)
            if any(row.event_type == "ALLOCATED" and not row.already_in_opening_balance for row in history):
                received_p += amount
            applied = reversed_p = 0
            states: dict[int, str] = {}
            valid = True
            for row in history:
                key = row.allocation_id
                if (row.already_in_opening_balance != first.already_in_opening_balance
                        or key is None or row.allocated_amount is None or row.amount_paise <= 0
                        or row.amount_paise != to_paise(row.allocated_amount)):
                    valid = False
                    break
                if row.event_type == "ALLOCATED" and key not in states:
                    states[key] = "ALLOCATED"
                    applied += row.amount_paise
                elif row.event_type == "REVERSED" and states.get(key) == "ALLOCATED":
                    states[key] = "REVERSED"
                    reversed_p += row.amount_paise
                else:
                    valid = False
                    break
            if (not valid or not 0 <= credit <= amount or applied - reversed_p + credit != amount
                    or any(states.get(row.allocation_id) != row.status for row in history)):
                # Never let opposite errors on two receipts cancel each other out.
                review_count += 1
                if len(review_refs) < 5:
                    review_refs.append(first.payment_reference)
                continue
            bucket = groups["opening" if first.already_in_opening_balance else "new"]
            bucket["count"] += 1
            bucket["amount"] += amount
            bucket["credit"] += credit
            bucket["applied"] += applied
            bucket["reversed"] += reversed_p
        return {
            "review_count": review_count,
            "review_refs": review_refs,
            "recorded_new_cash_inr": paise_to_str(received_p),
            **{key: {
                "receipt_count": group["count"],
                "received_inr": paise_to_str(group["amount"]),
                "applied_inr": paise_to_str(group["applied"]),
                "reversed_inr": paise_to_str(group["reversed"]),
                "net_applied_inr": paise_to_str(group["applied"] - group["reversed"]),
                "credit_inr": paise_to_str(group["credit"]),
            } for key, group in groups.items()},
        }

    def get_outcomes_reconciliation(self, *, business_id: int) -> dict[str, Any]:
        """Reconcile task completion, promises, cleared receipts, and reversals distinctly."""
        events = list(
            self.db.scalars(
                select(FollowUpOutcomeEvent)
                .where(FollowUpOutcomeEvent.business_id == business_id)
                .order_by(FollowUpOutcomeEvent.event_date.asc(), FollowUpOutcomeEvent.id.asc())
            ).all()
        )
        promises = list(
            self.db.scalars(
                select(PaymentPromise).where(PaymentPromise.business_id == business_id)
            ).all()
        )

        cleared_total_p = sum(int(e.amount_paise or 0) for e in events if e.event_type == "RECEIPT_CLEARED")
        reversed_total_p = sum(int(e.amount_paise or 0) for e in events if e.event_type == "REVERSAL")
        # Follow-up events omit opening allocations but include their reversals.
        # Keep their historical counters for clients reading activity. They cannot
        # be subtracted to calculate the remaining balance on new receipts.
        breakdown = self._receipt_breakdown(business_id)
        new = breakdown["new"]

        due_resolved_promises = [p for p in promises if p.status in ("FULFILLED", "BROKEN")]
        kept_promises = [p for p in due_resolved_promises if p.status == "FULFILLED"]
        unresolved_promises = [p for p in promises if p.status in ("OPEN", "REPROMISED")]

        kept_rate_pct: float | None = None
        if len(due_resolved_promises) > 0:
            kept_rate_pct = round((len(kept_promises) / len(due_resolved_promises)) * 100.0, 1)

        completed_checks = sum(1 for e in events if e.event_type == "CHECK_COMPLETED")
        return {
            "business_id": business_id,
            "completed_checks_count": completed_checks,
            "receipt_breakdown": breakdown,
            "receipt_cash_inr": breakdown["recorded_new_cash_inr"],
            "net_applied_inr": new["net_applied_inr"],
            "cleared_receipts_inr": paise_to_str(cleared_total_p),
            "reversals_inr": paise_to_str(reversed_total_p),
            "net_new_cash_inr": new["net_applied_inr"],
            "promises_due_resolved_count": len(due_resolved_promises),
            "promises_kept_count": len(kept_promises),
            "promises_unresolved_excluded_count": len(unresolved_promises),
            "promise_kept_rate_pct": kept_rate_pct,  # None when denominator is zero!
            "promise_kept_rate_status": "AVAILABLE" if kept_rate_pct is not None else "UNAVAILABLE_ZERO_DENOMINATOR",
            "note": (
                ("Partial totals. Some receipts require review. " if breakdown["review_count"] else "")
                + "All-time settled workspace receipts, grouped by their original opening flag. "
                "Completed checks alone represent zero cash collected. Receipt cash counts each new payment once. "
                "Use receipt_breakdown for matched totals. Historical reversal activity covers both groups. "
                "Allocation reversals change net applied credit and do not record a refund. "
                "All changes reflect observed ledger events, not causal proof."
            ),
            "events": [
                {
                    "id": e.id,
                    "invoice_ref": e.invoice_ref,
                    "event_type": e.event_type,
                    "amount_inr": paise_to_str(e.amount_paise) if e.amount_paise is not None else None,
                    "event_date": e.event_date.isoformat(),
                    "note": e.note,
                }
                for e in events
            ],
        }

    # ------------------------------------------------------------------
    # R36 — Weekly Handover Comparison (two compatible dated snapshots)
    # ------------------------------------------------------------------

    @staticmethod
    def _batch_row_ref_and_paise(row: dict[str, Any]) -> tuple[str, int]:
        ref = str(
            row.get("invoice_id")
            or row.get("invoice_ref")
            or row.get("obligation_ref")
            or row.get("id")
            or row.get("source_ref")
            or row.get("receipt_id")
            or row.get("receipt_ref")
            or row.get("promise_id")
            or row.get("promise_ref")
            or ""
        ).strip()
        for pk in (
            "gross_paise",
            "amount_paise",
            "gross_amount_paise",
            "balance_paise",
            "outstanding_paise",
            "allocated_paise",
            "promised_paise",
        ):
            if isinstance(row.get(pk), int):
                return ref, int(row[pk])
        for dk in ("gross_amount", "gross_inr", "amount_inr", "amount", "balance_inr", "outstanding_inr"):
            if row.get(dk) is not None:
                try:
                    return ref, int(to_paise(str(row[dk])))
                except Exception:
                    pass
        return ref, 0

    def compute_handover_report(
        self,
        *,
        business_id: int,
        start_date: date | None = None,
        end_date: date | None = None,
        kind: str | None = None,
        prior_batch_id: int | None = None,
        latest_batch_id: int | None = None,
        as_of_local: str | None = None,
        horizon_days: int = 7,
    ) -> dict[str, Any]:
        """Compute deterministic R36 weekly handover comparing two compatible dated snapshots.

        Shows changed obligations, partial receipts (with exact before/after invoice & Friday
        shortfall reconciliation), newly overdue invoices, resolved vs active holds, earliest
        projected shortfall, sources, and exclusions. Returns ``has_comparison: False`` with
        zero invented comparison numbers when only one snapshot exists.
        """
        horizon_days = max(1, min(14, int(horizon_days)))
        review = self.compute_weekly_review(
            business_id=business_id,
            as_of_local=as_of_local,
            horizon_days=horizon_days,
        )
        opening = self._latest_confirmed_opening(business_id)

        stmt = select(CashImportBatch).where(
            CashImportBatch.business_id == business_id,
            CashImportBatch.status.in_(("APPROVED_POSTED", "CONFIRMED")),
        )
        if kind:
            stmt = stmt.where(CashImportBatch.kind == kind.upper())
        confirmed_batches = list(self.db.scalars(stmt.order_by(CashImportBatch.id.desc())).all())

        # Optional explicit snapshot pair validation (same business & compatible kind)
        explicit_pair: tuple[CashImportBatch, CashImportBatch] | None = None
        if prior_batch_id is not None or latest_batch_id is not None:
            if prior_batch_id is None or latest_batch_id is None:
                raise ValueError("Both prior_batch_id and latest_batch_id are required for explicit comparison.")
            p_b = self.db.scalar(
                select(CashImportBatch).where(
                    CashImportBatch.id == int(prior_batch_id),
                    CashImportBatch.business_id == business_id,
                    CashImportBatch.status.in_(("APPROVED_POSTED", "CONFIRMED")),
                )
            )
            l_b = self.db.scalar(
                select(CashImportBatch).where(
                    CashImportBatch.id == int(latest_batch_id),
                    CashImportBatch.business_id == business_id,
                    CashImportBatch.status.in_(("APPROVED_POSTED", "CONFIRMED")),
                )
            )
            if p_b is None or l_b is None:
                raise ValueError("Requested snapshot batch not found or inaccessible for active business.")
            if p_b.kind != l_b.kind:
                raise ValueError(
                    f"Incompatible snapshot kinds: cannot compare '{p_b.kind}' with '{l_b.kind}'."
                )
            explicit_pair = (p_b, l_b)

        by_kind: dict[str, list[CashImportBatch]] = {}
        for b in confirmed_batches:
            by_kind.setdefault(b.kind, []).append(b)

        pairs_to_compare: list[tuple[CashImportBatch, CashImportBatch]] = []
        if explicit_pair is not None:
            pairs_to_compare.append(explicit_pair)
        else:
            ordered_kinds = (
                [kind.upper()]
                if kind
                else ["OBLIGATIONS", "OPEN_BILLS", "OPENING_CASH", "CLEARED_ALLOCATIONS", "PROMISES"]
            )
            for k in ordered_kinds:
                grp = by_kind.get(k, [])
                if len(grp) >= 2:
                    pairs_to_compare.append((grp[1], grp[0]))  # (prior, latest)

        changed_entries: list[dict[str, Any]] = []
        changed_obligations: list[dict[str, Any]] = []
        corrected_prior_entries: list[dict[str, Any]] = []
        snapshot_pairs_meta: list[dict[str, Any]] = []
        prior_cutoff_date: date | None = None

        for prior_b, latest_b in pairs_to_compare:
            prior_dt = prior_b.approved_at or prior_b.created_at
            latest_dt = latest_b.approved_at or latest_b.created_at
            if prior_dt is not None:
                p_date = prior_dt.date()
                if prior_cutoff_date is None or p_date < prior_cutoff_date:
                    prior_cutoff_date = p_date
            prior_map = dict(
                self._batch_row_ref_and_paise(r)
                for r in (prior_b.staged_rows_json or [])
                if isinstance(r, dict)
            )
            latest_map = dict(
                self._batch_row_ref_and_paise(r)
                for r in (latest_b.staged_rows_json or [])
                if isinstance(r, dict)
            )
            all_refs = sorted(r for r in (set(prior_map) | set(latest_map)) if r)
            for ref in all_refs:
                p_val = prior_map.get(ref)
                l_val = latest_map.get(ref)
                if p_val != l_val:
                    change_type = (
                        "ADDED"
                        if p_val is None
                        else ("REMOVED" if l_val is None else "CORRECTED_OR_CHANGED")
                    )
                    entry = {
                        "kind": latest_b.kind,
                        "ref": ref,
                        "change_type": change_type,
                        "prior_batch_id": prior_b.id,
                        "latest_batch_id": latest_b.id,
                        "prior_inr": paise_to_str(p_val) if p_val is not None else None,
                        "latest_inr": paise_to_str(l_val) if l_val is not None else None,
                        "delta_inr": paise_to_str((l_val or 0) - (p_val or 0)),
                    }
                    changed_entries.append(entry)
                    if latest_b.kind == "OBLIGATIONS":
                        changed_obligations.append(entry)
                    if change_type == "CORRECTED_OR_CHANGED":
                        corrected_prior_entries.append(entry)
            snapshot_pairs_meta.append(
                {
                    "kind": latest_b.kind,
                    "prior_batch_id": prior_b.id,
                    "prior_filename": prior_b.filename,
                    "prior_total_inr": paise_to_str(int(prior_b.computed_total_paise)),
                    "prior_at": prior_dt.isoformat() if prior_dt else None,
                    "latest_batch_id": latest_b.id,
                    "latest_filename": latest_b.filename,
                    "latest_total_inr": paise_to_str(int(latest_b.computed_total_paise)),
                    "latest_at": latest_dt.isoformat() if latest_dt else None,
                }
            )

        # Primary comparison meta (backward-compatible shape with prior handover-diff API)
        comparison_meta = snapshot_pairs_meta[0] if snapshot_pairs_meta else None

        # Invoice, hold, and receipt-event reconciliation
        ref_date_raw = (end_date.isoformat() if end_date else None) or (review.get("as_of") or "")[:10]
        try:
            ref_date = date.fromisoformat(ref_date_raw) if ref_date_raw else date.today()
        except ValueError:
            ref_date = date.today()

        invoices = list(
            self.db.scalars(
                select(ARInvoice)
                .where(ARInvoice.business_id == business_id)
                .order_by(ARInvoice.due_date.asc(), ARInvoice.invoice_number.asc())
            ).all()
        )
        inv_by_id = {inv.id: inv for inv in invoices}
        states = {
            s.ar_invoice_id: s
            for s in self.db.scalars(
                select(InvoiceReviewState).where(InvoiceReviewState.business_id == business_id)
            ).all()
        }

        alloc_events = list(
            self.db.scalars(
                select(ReceiptAllocationEvent)
                .where(ReceiptAllocationEvent.business_id == business_id)
                .order_by(ReceiptAllocationEvent.event_date.asc(), ReceiptAllocationEvent.id.asc())
            ).all()
        )

        # Separate post-cutoff cleared receipts/reversals for exact before/after gap reconciliation
        post_cutoff_events = [
            e
            for e in alloc_events
            if (not e.already_in_opening_balance)
            and (opening is None or e.event_date >= opening.as_of_date)
            and (end_date is None or e.event_date <= end_date)
        ]

        net_alloc_by_inv: dict[int, int] = {}
        for ev in post_cutoff_events:
            sign = 1 if ev.event_type == "ALLOCATED" else (-1 if ev.event_type == "REVERSED" else 0)
            net_alloc_by_inv[ev.ar_invoice_id] = net_alloc_by_inv.get(ev.ar_invoice_id, 0) + (sign * int(ev.amount_paise))

        receipt_impact_comparison: list[dict[str, Any]] = []
        prior_first_gap: dict[str, str] | None = None
        latest_first_gap: dict[str, str] | None = review.get("first_gap")
        gap_delta_inr: str | None = None
        # An allocation reversal can leave all invoice deltas at zero while
        # the cleared payment still changes the projected cash position.
        if opening is not None and post_cutoff_events and review.get("latest_receipt_date"):
            # Reconstruct pre-receipt daily schedule deterministically without mutating DB
            obligations = list(
                self.db.scalars(
                    select(CashObligation)
                    .where(
                        CashObligation.business_id == business_id,
                        CashObligation.state == "CONFIRMED",
                    )
                    .order_by(CashObligation.due_date.asc(), CashObligation.obligation_ref.asc())
                ).all()
            )
            sched_start = input_day(as_of_local) if as_of_local else opening.as_of_date
            run_p = int(opening.balance_paise)
            overdue_obs = [ob for ob in obligations if ob.due_date < sched_start]
            for d_off in range(horizon_days):
                cur_d = sched_start + timedelta(days=d_off)
                if d_off == 0:
                    for ob in overdue_obs:
                        run_p -= int(ob.amount_paise)
                for ob in obligations:
                    if ob.due_date == cur_d:
                        run_p -= int(ob.amount_paise)
                if prior_first_gap is None and run_p < 0:
                    prior_first_gap = {"day": cur_d.isoformat(), "amount": paise_to_str(-run_p)}
            prior_gap_p = to_paise(prior_first_gap["amount"]) if prior_first_gap else 0
            latest_gap_p = to_paise(latest_first_gap["amount"]) if latest_first_gap else 0
            gap_delta_inr = paise_to_str(latest_gap_p - prior_gap_p)

            for inv_id, net_p in sorted(net_alloc_by_inv.items()):
                inv_obj = inv_by_id.get(inv_id)
                if inv_obj is None:
                    continue
                cur_open_p = to_paise(inv_obj.outstanding_balance)
                prior_open_p = cur_open_p + net_p
                receipt_impact_comparison.append(
                    {
                        "invoice_ref": inv_obj.invoice_number,
                        "prior_open_inr": paise_to_str(prior_open_p),
                        "latest_open_inr": paise_to_str(cur_open_p),
                        "net_receipt_inr": paise_to_str(net_p),
                        "prior_first_gap_day": prior_first_gap["day"] if prior_first_gap else None,
                        "prior_first_gap_inr": prior_first_gap["amount"] if prior_first_gap else "0.00",
                        "latest_first_gap_day": latest_first_gap["day"] if latest_first_gap else None,
                        "latest_first_gap_inr": latest_first_gap["amount"] if latest_first_gap else "0.00",
                        "gap_delta_inr": gap_delta_inr,
                    }
                )

        has_comparison = bool(pairs_to_compare) or bool(receipt_impact_comparison)
        overdue_balances = []
        newly_overdue_invoices = []
        for inv in invoices:
            if inv.due_date and inv.due_date <= ref_date and float(inv.outstanding_balance or 0) > 0:
                item = {
                    "invoice_ref": inv.invoice_number,
                    "due_date": inv.due_date.isoformat(),
                    "outstanding_inr": paise_to_str(to_paise(inv.outstanding_balance)),
                    "review_state": states[inv.id].review_state if inv.id in states else "OPEN",
                    "newly_overdue": bool(
                        start_date is not None and start_date <= inv.due_date <= ref_date
                    )
                    if has_comparison
                    else False,
                }
                if prior_cutoff_date is not None and prior_cutoff_date < inv.due_date <= ref_date:
                    item["newly_overdue"] = True
                overdue_balances.append(item)
                if item["newly_overdue"]:
                    newly_overdue_invoices.append(item)

        resolved_holds = [
            {
                "invoice_ref": s.invoice_ref,
                "review_state": s.review_state,
                "resolution_note": s.hold_reason or "",
            }
            for s in states.values()
            if s.review_state in ("RESOLVED", "SETTLED", "RECENTLY_CORRECTED")
        ]
        resolved_or_open_states = [
            {
                "invoice_ref": s.invoice_ref,
                "review_state": s.review_state,
            }
            for s in states.values()
            if s.review_state in ("OPEN", "RESOLVED", "SETTLED", "RECENTLY_CORRECTED")
        ]

        already_in_opening_receipts = [
            {
                "event_id": e.id,
                "invoice_ref": inv_by_id[e.ar_invoice_id].invoice_number if e.ar_invoice_id in inv_by_id else None,
                "amount_inr": paise_to_str(int(e.amount_paise)),
                "event_date": e.event_date.isoformat(),
                "exclusion_reason": "Already included in confirmed opening cash balance (not double-counted)",
            }
            for e in alloc_events
            if e.already_in_opening_balance
        ]

        partial_receipts = [
            {
                "event_id": e.id,
                "invoice_ref": inv_by_id[e.ar_invoice_id].invoice_number if e.ar_invoice_id in inv_by_id else None,
                "event_type": e.event_type,
                "amount_inr": paise_to_str(int(e.amount_paise)),
                "already_in_opening_balance": bool(e.already_in_opening_balance),
                "event_date": e.event_date.isoformat(),
                "reason": e.reason,
            }
            for e in sorted(alloc_events, key=lambda x: x.id, reverse=True)
        ]

        if pairs_to_compare and receipt_impact_comparison:
            msg = "Compatible dated snapshots and post-cutoff receipt movements compared deterministically."
        elif pairs_to_compare:
            msg = "Two compatible confirmed snapshots compared deterministically."
        elif receipt_impact_comparison:
            msg = "Pre-receipt vs post-receipt cash position compared from confirmed opening balance and cleared receipt events."
        else:
            msg = "Single-period view only — upload a second dated snapshot or record a cleared receipt to generate a comparison. No comparison values were invented."

        return {
            "business_id": business_id,
            "calculation_version": CALCULATION_VERSION,
            "ai_used": False,
            "has_comparison": has_comparison,
            "comparison_mode": "TWO_SNAPSHOT_COMPARISON" if has_comparison else "SINGLE_PERIOD",
            "message": msg,
            "comparison": comparison_meta,
            "snapshot_pairs": snapshot_pairs_meta,
            "changed_entries": changed_entries,
            "changed_obligations": changed_obligations,
            "corrected_prior_entries": corrected_prior_entries,
            "receipt_impact_comparison": receipt_impact_comparison,
            "prior_first_gap": prior_first_gap,
            "latest_first_gap": latest_first_gap,
            "gap_delta_inr": gap_delta_inr,
            "overdue_balances": overdue_balances,
            "newly_overdue_invoices": newly_overdue_invoices,
            "partial_receipts_and_reversals": partial_receipts,
            "already_in_opening_receipts": already_in_opening_receipts,
            "active_holds": review.get("contact_holds", []),
            "active_hold_details": review.get("contact_hold_details", []),
            "resolved_holds": resolved_holds,
            "resolved_or_open_states": resolved_or_open_states,
            "reconciled_dashboard_summary": {
                "as_of": review.get("as_of"),
                "opening_as_of": review.get("opening_as_of"),
                "latest_receipt_date": review.get("latest_receipt_date"),
                "record_basis": "LATEST_RECORDED",
                "opening": review.get("opening"),
                "first_gap": review.get("first_gap"),
                "source_refs": review.get("source_refs", []),
                "promises_excluded": review.get("promises_excluded", []),
                "scope": review.get("scope"),
                "status": review.get("status"),
            },
            "available_confirmed_counts_by_kind": {k: len(v) for k, v in by_kind.items()},
        }
