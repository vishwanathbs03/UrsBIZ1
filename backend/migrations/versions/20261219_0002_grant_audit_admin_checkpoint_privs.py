"""grant least-privilege table access to ursbiz_audit_admin for record_transition_checkpoint

Revision ID: 20261219_0002
Revises: 20261219_0001
Create Date: 2026-12-19 02:50:00

Fixes a clean-install privilege gap in 20261116_0003:
  public.record_transition_checkpoint(...) is SECURITY DEFINER owned by ursbiz_audit_admin,
  so its internal SQL executes with ursbiz_audit_admin's privileges. On a fresh database
  migrated solely from source-controlled Alembic revisions, ursbiz_audit_admin was never
  granted access to:
    - schema extensions (for extensions.digest)
    - SELECT on public.audit_signing_public_keys
    - SELECT, INSERT, UPDATE on public.business_audit_chains

This migration does NOT create unauthored reversal or public-key lifecycle procedures
and does NOT widen privileges for ursbiz_app or ursbiz_kms_worker.
"""

from typing import Sequence, Union

from alembic import op


revision: str = "20261219_0002"
down_revision: Union[str, None] = "20261219_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "postgresql":
        return

    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ursbiz_audit_admin') THEN
                IF EXISTS (SELECT 1 FROM pg_namespace WHERE nspname = 'extensions') THEN
                    GRANT USAGE ON SCHEMA extensions TO ursbiz_audit_admin;
                    IF to_regprocedure('extensions.digest(bytea, text)') IS NOT NULL THEN
                        GRANT EXECUTE ON FUNCTION extensions.digest(bytea, text) TO ursbiz_audit_admin;
                    END IF;
                END IF;

                IF to_regclass('public.audit_signing_public_keys') IS NOT NULL THEN
                    GRANT SELECT ON public.audit_signing_public_keys TO ursbiz_audit_admin;
                END IF;

                IF to_regclass('public.business_audit_chains') IS NOT NULL THEN
                    GRANT SELECT, INSERT, UPDATE ON public.business_audit_chains TO ursbiz_audit_admin;
                END IF;
            END IF;
        END $$;
        """
    )


def downgrade() -> None:
    # Forward-only least-privilege grant migration.
    # Intentionally a no-op so environments that already held these grants
    # before 20261219_0002 do not lose record_transition_checkpoint executability.
    pass
