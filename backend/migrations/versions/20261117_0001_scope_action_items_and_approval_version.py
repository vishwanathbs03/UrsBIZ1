"""scope action_items to businesses, add approval optimistic version, and sync missing tables (R10 + R11 + R12)

Revision ID: 20261117_0001
Revises: 20261116_0003
Create Date: 2026-11-17 09:00:00

Changes:
  1. Adds ``business_id``, ``task_scope``, and ``assigned_to_user_id`` to
     ``action_items``.
  2. Reviewed legacy backfill rule (R11):
       - For any existing ``action_items`` row whose ``owner_id`` owns STRICTLY
         ONE row in ``businesses``, assigns ``business_id`` deterministically.
       - For any existing ``action_items`` row whose ``owner_id`` owns 0 or >= 2
         businesses, leaves ``business_id`` NULL (ambiguous -> unassigned & private
         to ``owner_id`` only).
  3. Adds ``version`` column (``INTEGER NOT NULL DEFAULT 1``) to
     ``business_approval_requests`` for optimistic concurrency / stale-approval
     protection (R12).
  4. Reconciles ``recommendation_version_history`` and
     ``business_personalization_settings`` ORM tables (previously missing from
     historical migrations and masked by create_all fallback) so fresh
     Alembic upgrades match ``Base.metadata`` 100% without fallback DDL (R10).

Reversal plan:
  ``downgrade()`` removes indexes and newly added columns on ``action_items``
  and ``business_approval_requests`` without deleting any existing task or
  approval rows, and drops the reconciled helper tables only if downgrading.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "20261117_0001"
down_revision: Union[str, None] = "20261116_0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_BATCH_NAMING = {
    "pk": "pk_%(table_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "ix": "ix_%(table_name)s_%(column_0_name)s",
}


def upgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    # 1. Reconcile two historical Phase 5 ORM tables omitted from prior migrations
    if not insp.has_table("business_personalization_settings"):
        op.create_table(
            "business_personalization_settings",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "business_id",
                sa.Integer(),
                sa.ForeignKey("businesses.id", name="fk_bps_business_id", ondelete="CASCADE"),
                nullable=False,
                unique=True,
            ),
            sa.Column("goals", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("constraints", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("focus_areas", sa.Text(), nullable=False, server_default="[]"),
            sa.Column("preferred_effort_level", sa.String(length=20), nullable=False, server_default="Medium"),
            sa.Column("preferred_investment_level", sa.String(length=20), nullable=False, server_default="Low"),
            sa.Column("source", sa.String(length=50), nullable=False, server_default="OWNER_DECLARED"),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        )
        op.create_index(
            "ix_business_personalization_settings_business_id",
            "business_personalization_settings",
            ["business_id"],
            unique=True,
        )

    if not insp.has_table("recommendation_version_history"):
        op.create_table(
            "recommendation_version_history",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column(
                "business_id",
                sa.Integer(),
                sa.ForeignKey("businesses.id", name="fk_rvh_business_id", ondelete="CASCADE"),
                nullable=False,
            ),
            sa.Column("recommendation_id", sa.String(length=100), nullable=False),
            sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("title", sa.String(length=255), nullable=False),
            sa.Column("category", sa.String(length=100), nullable=False),
            sa.Column("priority", sa.String(length=50), nullable=False),
            sa.Column("priority_score", sa.Integer(), nullable=False),
            sa.Column("evidence_version", sa.String(length=100), nullable=True),
            sa.Column("evidence_summary", sa.Text(), nullable=True),
            sa.Column("event_type", sa.String(length=50), nullable=False),
            sa.Column("event_notes", sa.Text(), nullable=True),
            sa.Column("metrics_snapshot", sa.JSON(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        )
        op.create_index(
            "ix_recommendation_version_history_business_id",
            "recommendation_version_history",
            ["business_id"],
            unique=False,
        )
        op.create_index(
            "ix_recommendation_version_history_recommendation_id",
            "recommendation_version_history",
            ["recommendation_id"],
            unique=False,
        )
        op.create_index(
            "ix_recommendation_version_history_created_at",
            "recommendation_version_history",
            ["created_at"],
            unique=False,
        )

    # 2. Scope Action Board tasks to active businesses with team assignment support
    with op.batch_alter_table("action_items", naming_convention=_BATCH_NAMING) as batch_op:
        batch_op.add_column(
            sa.Column(
                "business_id",
                sa.Integer(),
                sa.ForeignKey("businesses.id", name="fk_action_items_business_id", ondelete="CASCADE"),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "task_scope",
                sa.String(length=24),
                nullable=False,
                server_default="general",
            )
        )
        batch_op.add_column(
            sa.Column(
                "assigned_to_user_id",
                sa.Integer(),
                sa.ForeignKey("users.id", name="fk_action_items_assigned_to_user_id", ondelete="SET NULL"),
                nullable=True,
            )
        )
        batch_op.create_index("ix_action_items_business_id", ["business_id"], unique=False)
        batch_op.create_index("ix_action_items_assigned_to_user_id", ["assigned_to_user_id"], unique=False)

    # Reviewed legacy backfill: bind ONLY unambiguous single-business owners;
    # owners with 0 or >=2 businesses retain business_id IS NULL (unassigned/private).
    bind.execute(
        sa.text(
            """
            UPDATE action_items
            SET business_id = (
                SELECT MIN(b.id)
                FROM businesses b
                WHERE b.owner_id = action_items.owner_id
            )
            WHERE action_items.business_id IS NULL
              AND (
                  SELECT COUNT(*)
                  FROM businesses b2
                  WHERE b2.owner_id = action_items.owner_id
              ) = 1
            """
        )
    )

    # 3. Optimistic lock version column on ApprovalRequest (R12)
    with op.batch_alter_table("business_approval_requests", naming_convention=_BATCH_NAMING) as batch_op:
        batch_op.add_column(
            sa.Column(
                "version",
                sa.Integer(),
                nullable=False,
                server_default="1",
            )
        )


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)

    with op.batch_alter_table("business_approval_requests", naming_convention=_BATCH_NAMING) as batch_op:
        batch_op.drop_column("version")

    with op.batch_alter_table("action_items", naming_convention=_BATCH_NAMING) as batch_op:
        batch_op.drop_index("ix_action_items_assigned_to_user_id")
        batch_op.drop_index("ix_action_items_business_id")
        batch_op.drop_column("assigned_to_user_id")
        batch_op.drop_column("task_scope")
        batch_op.drop_column("business_id")

    if insp.has_table("recommendation_version_history"):
        op.drop_table("recommendation_version_history")
    if insp.has_table("business_personalization_settings"):
        op.drop_table("business_personalization_settings")
