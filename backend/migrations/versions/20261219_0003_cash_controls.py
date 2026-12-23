"""Add review history and optional external buyer code mappings. No ledger changes."""

from alembic import op
import sqlalchemy as sa

revision = "20261219_0003"
down_revision = "20261219_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "cash_control_events",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("business_id", sa.Integer, sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("action", sa.String(32), nullable=False),
        sa.Column("actor_id", sa.Integer, sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("reason", sa.String(240), nullable=False),
        sa.Column("opening_id", sa.Integer, sa.ForeignKey("cash_opening_balances.id", ondelete="SET NULL")),
        sa.Column("source_ref", sa.String(100)),
        sa.Column("before_paise", sa.BigInteger),
        sa.Column("after_paise", sa.BigInteger),
        sa.Column("request_id", sa.Integer, sa.ForeignKey("cash_control_events.id"), unique=True),
        sa.Column("through_date", sa.Date),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_cash_control_events_business_id", "cash_control_events", ["business_id"])
    op.create_table(
        "cash_buyer_links",
        sa.Column("invoice_id", sa.Integer, sa.ForeignKey("ar_invoices.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("business_id", sa.Integer, sa.ForeignKey("businesses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("buyer_code", sa.String(80), nullable=False),
    )
    op.create_index("ix_cash_buyer_links_business_id", "cash_buyer_links", ["business_id"])


def downgrade() -> None:
    # Refuse to discard approvals, closed periods or buyer mappings silently.
    for table in ("cash_control_events", "cash_buyer_links"):
        if op.get_bind().execute(sa.text(f"SELECT 1 FROM {table} LIMIT 1")).first():
            raise RuntimeError("Cash control data exists. Restore a verified pre-upgrade backup instead.")
    op.drop_table("cash_buyer_links")
    op.drop_table("cash_control_events")
