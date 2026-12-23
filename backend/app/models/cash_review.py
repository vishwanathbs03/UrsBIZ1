"""SQLAlchemy ORM models for Weekly Cash Review, Holds, Promises, and Cash Imports (R22-R30).

Reuses Wave 1 ARInvoice, CustomerPayment, ARPaymentAllocation, and VendorBill
tables without creating a parallel subledger. Monetary columns store exact
integer paise alongside Numeric(18, 2) INR mirrors so settlement math never
depends on floating-point equality.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.utils.database import Base


class CashOpeningBalance(Base):
    """Owner-confirmed dated opening cash balance kept separate from invoices and sales."""

    __tablename__ = "cash_opening_balances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_ref: Mapped[str] = mapped_column(String(100), nullable=False)
    as_of_local: Mapped[str] = mapped_column(String(64), nullable=False)
    as_of_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="INR", server_default="INR")
    balance_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    balance_inr: Mapped[float] = mapped_column(Numeric(18, 2), nullable=False)
    basis: Mapped[str] = mapped_column(Text, nullable=False, default="Owner confirmed")
    includes_receipt_refs: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="CONFIRMED", server_default="CONFIRMED", index=True
    )
    confirmed_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("business_id", "source_ref", name="uq_cash_opening_biz_ref"),
        CheckConstraint("currency = 'INR'", name="chk_cash_opening_inr"),
    )


class CashObligation(Base):
    """Confirmed near-term cash obligation (supplier bill, payroll total without staff PII, rent, tax)."""

    __tablename__ = "cash_obligations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    obligation_ref: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(
        String(50), nullable=False, default="GENERAL", server_default="GENERAL"
    )
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    amount_inr: Mapped[float] = mapped_column(Numeric(18, 2), nullable=False)
    state: Mapped[str] = mapped_column(
        String(32), nullable=False, default="CONFIRMED", server_default="CONFIRMED", index=True
    )
    vendor_bill_id: Mapped[int | None] = mapped_column(
        ForeignKey("vendor_bills.id", ondelete="SET NULL"), nullable=True
    )
    settled_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("business_id", "obligation_ref", name="uq_cash_obligation_biz_ref"),
        CheckConstraint("amount_paise >= 0", name="chk_cash_obligation_non_neg"),
    )


class InvoiceReviewState(Base):
    """Independent review, dispute, and follow-up hold metadata attached to an ARInvoice."""

    __tablename__ = "invoice_review_states"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ar_invoice_id: Mapped[int] = mapped_column(
        ForeignKey("ar_invoices.id", ondelete="CASCADE"), nullable=False, unique=True, index=True
    )
    invoice_ref: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    buyer_alias: Mapped[str | None] = mapped_column(String(255), nullable=True)
    review_state: Mapped[str] = mapped_column(
        String(50), nullable=False, default="OPEN", server_default="OPEN", index=True
    )
    hold_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    next_step: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source_ref: Mapped[str | None] = mapped_column(String(100), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint("business_id", "invoice_ref", name="uq_inv_review_biz_ref"),
    )


class PaymentPromise(Base):
    """Payment promise logged against a specific open invoice — never counted as cleared cash."""

    __tablename__ = "payment_promises"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ar_invoice_id: Mapped[int] = mapped_column(
        ForeignKey("ar_invoices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    promise_ref: Mapped[str] = mapped_column(String(100), nullable=False)
    promised_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    promised_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    promised_amount_inr: Mapped[float] = mapped_column(Numeric(18, 2), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="OPEN", server_default="OPEN", index=True
    )
    evidence_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    author_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    history_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint("business_id", "promise_ref", name="uq_payment_promise_biz_ref"),
        CheckConstraint("promised_amount_paise > 0", name="chk_promise_amount_pos"),
    )


class CashImportBatch(Base):
    """Preview/staging/approval record for open bills, obligations, opening cash, and cleared receipts."""

    __tablename__ = "cash_import_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    kind: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    control_total_paise: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    computed_total_paise: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    row_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    staged_rows_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    issues_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PREVIEWED", server_default="PREVIEWED", index=True
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    approved_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ReceiptAllocationEvent(Base):
    """Append-only event log of receipt allocations and reasoned reversals (R24)."""

    __tablename__ = "receipt_allocation_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    customer_payment_id: Mapped[int] = mapped_column(
        ForeignKey("customer_payments.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    ar_invoice_id: Mapped[int] = mapped_column(
        ForeignKey("ar_invoices.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    allocation_id: Mapped[int | None] = mapped_column(
        ForeignKey("ar_payment_allocations.id", ondelete="SET NULL"), nullable=True
    )
    event_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)  # ALLOCATED | REVERSED
    amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    already_in_opening_balance: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default="false"
    )
    event_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class FollowUpOutcomeEvent(Base):
    """Separate tracking of task assignment, completed check, promises, receipts, settlements, reversals (R30)."""

    __tablename__ = "follow_up_outcome_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    business_id: Mapped[int] = mapped_column(
        ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True
    )
    ar_invoice_id: Mapped[int | None] = mapped_column(
        ForeignKey("ar_invoices.id", ondelete="SET NULL"), nullable=True, index=True
    )
    invoice_ref: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    task_id: Mapped[int | None] = mapped_column(
        ForeignKey("action_items.id", ondelete="SET NULL"), nullable=True
    )
    event_type: Mapped[str] = mapped_column(String(48), nullable=False, index=True)
    # ASSIGNED | CHECK_COMPLETED | PROMISE_RECORDED | RECEIPT_CLEARED | BALANCE_SETTLED | REVERSAL
    amount_paise: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    event_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class CashControlEvent(Base):
    """Cash-workspace history. A decision appends a row linked to its request."""

    __tablename__ = "cash_control_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    action: Mapped[str] = mapped_column(String(32), nullable=False)
    actor_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    reason: Mapped[str] = mapped_column(String(240), nullable=False)
    opening_id: Mapped[int | None] = mapped_column(ForeignKey("cash_opening_balances.id", ondelete="SET NULL"))
    source_ref: Mapped[str | None] = mapped_column(String(100))
    before_paise: Mapped[int | None] = mapped_column(BigInteger)
    after_paise: Mapped[int | None] = mapped_column(BigInteger)
    request_id: Mapped[int | None] = mapped_column(ForeignKey("cash_control_events.id"), unique=True)
    through_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class CashBuyerLink(Base):
    """An optional external buyer code for an imported invoice, scoped to a business."""

    __tablename__ = "cash_buyer_links"

    invoice_id: Mapped[int] = mapped_column(ForeignKey("ar_invoices.id", ondelete="CASCADE"), primary_key=True)
    business_id: Mapped[int] = mapped_column(ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False, index=True)
    buyer_code: Mapped[str] = mapped_column(String(80), nullable=False)
