"""Add backward-compatible weekly cash review, hold, promise, import, and outcome tables (R22-R30).

Revision ID: 20261219_0001
Revises: 20261117_0001
Create Date: 2026-12-19
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa


revision = "20261219_0001"
down_revision = "20261117_0001"
branch_labels = None
depends_on = None


def _table_exists(name: str) -> bool:
    inspector = sa.inspect(op.get_bind())
    return name in inspector.get_table_names()


def upgrade() -> None:
    if not _table_exists("cash_opening_balances"):
        op.create_table(
            "cash_opening_balances",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("business_id", sa.Integer(), sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False),
            sa.Column("source_ref", sa.String(100), nullable=False),
            sa.Column("as_of_local", sa.String(64), nullable=False),
            sa.Column("as_of_date", sa.Date(), nullable=False),
            sa.Column("currency", sa.String(8), nullable=False, server_default="INR"),
            sa.Column("balance_paise", sa.BigInteger(), nullable=False),
            sa.Column("balance_inr", sa.Numeric(18, 2), nullable=False),
            sa.Column("basis", sa.Text(), nullable=False),
            sa.Column("includes_receipt_refs", sa.JSON(), nullable=False),
            sa.Column("status", sa.String(32), nullable=False, server_default="CONFIRMED"),
            sa.Column("confirmed_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("business_id", "source_ref", name="uq_cash_opening_biz_ref"),
            sa.CheckConstraint("currency = 'INR'", name="chk_cash_opening_inr"),
        )
        op.create_index("ix_cash_opening_balances_business_id", "cash_opening_balances", ["business_id"])
        op.create_index("ix_cash_opening_balances_as_of_date", "cash_opening_balances", ["as_of_date"])
        op.create_index("ix_cash_opening_balances_status", "cash_opening_balances", ["status"])

    if not _table_exists("cash_obligations"):
        op.create_table(
            "cash_obligations",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("business_id", sa.Integer(), sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False),
            sa.Column("obligation_ref", sa.String(100), nullable=False),
            sa.Column("description", sa.String(255), nullable=False),
            sa.Column("category", sa.String(50), nullable=False, server_default="GENERAL"),
            sa.Column("due_date", sa.Date(), nullable=False),
            sa.Column("amount_paise", sa.BigInteger(), nullable=False),
            sa.Column("amount_inr", sa.Numeric(18, 2), nullable=False),
            sa.Column("state", sa.String(32), nullable=False, server_default="CONFIRMED"),
            sa.Column("vendor_bill_id", sa.Integer(), sa.ForeignKey("vendor_bills.id", ondelete="SET NULL"), nullable=True),
            sa.Column("settled_date", sa.Date(), nullable=True),
            sa.Column("source_ref", sa.String(100), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("business_id", "obligation_ref", name="uq_cash_obligation_biz_ref"),
            sa.CheckConstraint("amount_paise >= 0", name="chk_cash_obligation_non_neg"),
        )
        op.create_index("ix_cash_obligations_business_id", "cash_obligations", ["business_id"])
        op.create_index("ix_cash_obligations_due_date", "cash_obligations", ["due_date"])
        op.create_index("ix_cash_obligations_state", "cash_obligations", ["state"])

    if not _table_exists("invoice_review_states"):
        op.create_table(
            "invoice_review_states",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("business_id", sa.Integer(), sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False),
            sa.Column("ar_invoice_id", sa.Integer(), sa.ForeignKey("ar_invoices.id", ondelete="CASCADE"), nullable=False, unique=True),
            sa.Column("invoice_ref", sa.String(100), nullable=False),
            sa.Column("buyer_alias", sa.String(255), nullable=True),
            sa.Column("review_state", sa.String(50), nullable=False, server_default="OPEN"),
            sa.Column("hold_reason", sa.Text(), nullable=True),
            sa.Column("next_step", sa.String(255), nullable=True),
            sa.Column("source_ref", sa.String(100), nullable=True),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("business_id", "invoice_ref", name="uq_inv_review_biz_ref"),
        )
        op.create_index("ix_invoice_review_states_business_id", "invoice_review_states", ["business_id"])
        op.create_index("ix_invoice_review_states_invoice_ref", "invoice_review_states", ["invoice_ref"])
        op.create_index("ix_invoice_review_states_review_state", "invoice_review_states", ["review_state"])

    if not _table_exists("payment_promises"):
        op.create_table(
            "payment_promises",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("business_id", sa.Integer(), sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False),
            sa.Column("ar_invoice_id", sa.Integer(), sa.ForeignKey("ar_invoices.id", ondelete="CASCADE"), nullable=False),
            sa.Column("promise_ref", sa.String(100), nullable=False),
            sa.Column("promised_date", sa.Date(), nullable=False),
            sa.Column("promised_amount_paise", sa.BigInteger(), nullable=False),
            sa.Column("promised_amount_inr", sa.Numeric(18, 2), nullable=False),
            sa.Column("status", sa.String(32), nullable=False, server_default="OPEN"),
            sa.Column("evidence_note", sa.Text(), nullable=True),
            sa.Column("author_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("history_json", sa.JSON(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.UniqueConstraint("business_id", "promise_ref", name="uq_payment_promise_biz_ref"),
            sa.CheckConstraint("promised_amount_paise > 0", name="chk_promise_amount_pos"),
        )
        op.create_index("ix_payment_promises_business_id", "payment_promises", ["business_id"])
        op.create_index("ix_payment_promises_ar_invoice_id", "payment_promises", ["ar_invoice_id"])
        op.create_index("ix_payment_promises_promised_date", "payment_promises", ["promised_date"])
        op.create_index("ix_payment_promises_status", "payment_promises", ["status"])

    if not _table_exists("cash_import_batches"):
        op.create_table(
            "cash_import_batches",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("business_id", sa.Integer(), sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False),
            sa.Column("kind", sa.String(40), nullable=False),
            sa.Column("filename", sa.String(255), nullable=False),
            sa.Column("file_hash", sa.String(64), nullable=False),
            sa.Column("control_total_paise", sa.BigInteger(), nullable=True),
            sa.Column("computed_total_paise", sa.BigInteger(), nullable=False, server_default="0"),
            sa.Column("row_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("staged_rows_json", sa.JSON(), nullable=False),
            sa.Column("issues_json", sa.JSON(), nullable=False),
            sa.Column("status", sa.String(32), nullable=False, server_default="PREVIEWED"),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("idempotency_key", sa.String(128), nullable=True),
            sa.Column("created_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("approved_by_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_cash_import_batches_business_id", "cash_import_batches", ["business_id"])
        op.create_index("ix_cash_import_batches_file_hash", "cash_import_batches", ["file_hash"])
        op.create_index("ix_cash_import_batches_idempotency_key", "cash_import_batches", ["idempotency_key"])

    if not _table_exists("receipt_allocation_events"):
        op.create_table(
            "receipt_allocation_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("business_id", sa.Integer(), sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False),
            sa.Column("customer_payment_id", sa.Integer(), sa.ForeignKey("customer_payments.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("ar_invoice_id", sa.Integer(), sa.ForeignKey("ar_invoices.id", ondelete="RESTRICT"), nullable=False),
            sa.Column("allocation_id", sa.Integer(), sa.ForeignKey("ar_payment_allocations.id", ondelete="SET NULL"), nullable=True),
            sa.Column("event_type", sa.String(32), nullable=False),
            sa.Column("amount_paise", sa.BigInteger(), nullable=False),
            sa.Column("already_in_opening_balance", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("event_date", sa.Date(), nullable=False),
            sa.Column("reason", sa.Text(), nullable=True),
            sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("idempotency_key", sa.String(128), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index("ix_receipt_allocation_events_business_id", "receipt_allocation_events", ["business_id"])
        op.create_index("ix_receipt_allocation_events_customer_payment_id", "receipt_allocation_events", ["customer_payment_id"])
        op.create_index("ix_receipt_allocation_events_ar_invoice_id", "receipt_allocation_events", ["ar_invoice_id"])
        op.create_index("ix_receipt_allocation_events_idempotency_key", "receipt_allocation_events", ["idempotency_key"])

    if not _table_exists("follow_up_outcome_events"):
        op.create_table(
            "follow_up_outcome_events",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("business_id", sa.Integer(), sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False),
            sa.Column("ar_invoice_id", sa.Integer(), sa.ForeignKey("ar_invoices.id", ondelete="SET NULL"), nullable=True),
            sa.Column("invoice_ref", sa.String(100), nullable=True),
            sa.Column("task_id", sa.Integer(), sa.ForeignKey("action_items.id", ondelete="SET NULL"), nullable=True),
            sa.Column("event_type", sa.String(48), nullable=False),
            sa.Column("amount_paise", sa.BigInteger(), nullable=True),
            sa.Column("event_date", sa.Date(), nullable=False),
            sa.Column("note", sa.Text(), nullable=True),
            sa.Column("actor_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        )
        op.create_index("ix_follow_up_outcome_events_business_id", "follow_up_outcome_events", ["business_id"])
        op.create_index("ix_follow_up_outcome_events_invoice_ref", "follow_up_outcome_events", ["invoice_ref"])
        op.create_index("ix_follow_up_outcome_events_event_type", "follow_up_outcome_events", ["event_type"])


def downgrade() -> None:
    for table in (
        "follow_up_outcome_events",
        "receipt_allocation_events",
        "cash_import_batches",
        "payment_promises",
        "invoice_review_states",
        "cash_obligations",
        "cash_opening_balances",
    ):
        if _table_exists(table):
            op.drop_table(table)
