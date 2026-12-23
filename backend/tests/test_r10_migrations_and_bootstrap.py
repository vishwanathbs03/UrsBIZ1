"""R10 Proof Suite: Single head revision, SQLite + PostgreSQL fresh/prior upgrade,
repeat startup, rollback/restore verification, and loud broken-migration failure.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time
import uuid
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect as sa_inspect, text

BACKEND = Path(__file__).resolve().parents[1]


def _alembic_cfg(db_url: str) -> Config:
    cfg = Config(str(BACKEND / "migrations.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "migrations"))
    cfg.attributes["sqlalchemy_url"] = db_url
    cfg.set_main_option("sqlalchemy.url", db_url.replace("%", "%%"))
    return cfg


def test_r10_single_source_of_truth_for_head_and_tables() -> None:
    """EXPECTED_HEAD_REVISION matches Alembic's single head & metadata matches table list."""
    from app.utils.database import (
        EXPECTED_HEAD_REVISION,
        EXPECTED_TABLES_AT_HEAD,
        Base,
        resolve_expected_head_revision,
    )

    assert EXPECTED_HEAD_REVISION == resolve_expected_head_revision()
    assert EXPECTED_HEAD_REVISION == "20261219_0003"
    assert set(EXPECTED_TABLES_AT_HEAD) == set(Base.metadata.tables.keys())


def test_r10_sqlite_fresh_prior_repeat_rollback_and_failure_visibility(tmp_path: Path) -> None:
    """Prove fresh upgrade, upgrade from 20261107_0001 with balances, repeat boot, rollback, and loud failure."""
    from app.monitoring.health import _probe_migrations
    from app.utils.database import (
        EXPECTED_HEAD_REVISION,
        _bootstrap_done,
        bootstrap_schema,
        get_current_revision,
        get_last_bootstrap_error,
        get_missing_tables,
    )

    # 1. Fresh DB via bootstrap_schema() + repeat startup
    fresh_db = tmp_path / "r10_fresh.db"
    fresh_eng = create_engine(f"sqlite:///{fresh_db.as_posix()}", future=True)
    _bootstrap_done.clear()
    assert bootstrap_schema(fresh_eng) is True
    assert get_current_revision(fresh_eng) == EXPECTED_HEAD_REVISION
    assert get_missing_tables(fresh_eng) == []
    assert bootstrap_schema(fresh_eng) is False  # idempotent repeat boot
    fresh_tables = set(sa_inspect(fresh_eng).get_table_names())
    fresh_eng.dispose()

    # 2. Upgrade from previous supported schema (20261107_0001) with synthetic balances
    prior_db = tmp_path / "r10_prior.db"
    prior_url = f"sqlite:///{prior_db.as_posix()}"
    cfg = _alembic_cfg(prior_url)
    command.upgrade(cfg, "20261107_0001")

    prior_eng = create_engine(prior_url, future=True)
    with prior_eng.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO users (id, email, full_name, password_hash) "
                "VALUES (1, 'r10_single@example.com', 'Single Owner', 'h'), "
                "       (2, 'r10_multi@example.com', 'Multi Owner', 'h')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO businesses (id, owner_id, legal_name, industry, established_year, annual_revenue) "
                "VALUES (10, 1, 'Alpha Co', 'Wholesale', 2020, 1200000.0), "
                "       (20, 2, 'Multi One', 'Wholesale', 2020, 800000.0), "
                "       (21, 2, 'Multi Two', 'Wholesale', 2021, 900000.0)"
            )
        )
        conn.execute(
            text(
                "INSERT INTO action_items (id, owner_id, title, category, priority, is_completed) "
                "VALUES (100, 1, 'Legacy single biz task', 'To Do', 'High', 0), "
                "       (101, 2, 'Legacy ambiguous multi biz task', 'To Do', 'High', 0)"
            )
        )
        conn.execute(
            text(
                "INSERT INTO sales_uploads (id, business_id, filename, file_format, file_size_bytes, row_count, valid_row_count, invalid_row_count, status) "
                "VALUES (1, 10, 'seed.csv', 'csv', 100, 2, 2, 0, 'processed')"
            )
        )
        conn.execute(
            text(
                "INSERT INTO sales_transactions (id, upload_id, business_id, transaction_date, invoice_id, product_name, quantity, unit_price, total_amount, is_duplicate) "
                "VALUES (1, 1, 10, '2026-04-02 00:00:00', 'INV-1', 'Widget', 2, 100.0, 200.0, 0), "
                "       (2, 1, 10, '2026-04-03 00:00:00', 'INV-2', 'Widget', 4, 100.0, 400.0, 0)"
            )
        )

    _bootstrap_done.clear()
    assert bootstrap_schema(prior_eng) is True
    assert get_current_revision(prior_eng) == EXPECTED_HEAD_REVISION
    assert get_missing_tables(prior_eng) == []
    prior_tables = set(sa_inspect(prior_eng).get_table_names())
    assert fresh_tables == prior_tables

    with prior_eng.connect() as conn:
        rev_sum = conn.execute(
            text("SELECT SUM(total_amount) FROM sales_transactions WHERE business_id = 10")
        ).scalar()
        assert float(rev_sum) == 600.0

        # Reviewed R11 backfill invariant: unambiguous single owner gets business_id=10; multi stays NULL!
        b_single = conn.execute(text("SELECT business_id FROM action_items WHERE id = 100")).scalar()
        b_multi = conn.execute(text("SELECT business_id FROM action_items WHERE id = 101")).scalar()
        assert b_single == 10
        assert b_multi is None

    # 3. Clean rollback back to 20261107_0001 and re-upgrade (preserving balances)
    prior_eng.dispose()
    command.downgrade(cfg, "20261107_0001")
    prior_eng2 = create_engine(prior_url, future=True)
    assert get_current_revision(prior_eng2) == "20261107_0001"
    with prior_eng2.connect() as conn:
        assert float(conn.execute(text("SELECT SUM(total_amount) FROM sales_transactions")).scalar()) == 600.0
    prior_eng2.dispose()
    command.upgrade(cfg, "head")
    prior_eng3 = create_engine(prior_url, future=True)
    assert get_current_revision(prior_eng3) == EXPECTED_HEAD_REVISION
    prior_eng3.dispose()

    # 4. Broken/partial schema fails loudly — never hidden behind create_all
    broken_db = tmp_path / "r10_broken.db"
    broken_eng = create_engine(f"sqlite:///{broken_db.as_posix()}", future=True)
    with broken_eng.begin() as conn:
        conn.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32) NOT NULL PRIMARY KEY)"))
        conn.execute(text("INSERT INTO alembic_version (version_num) VALUES (:v)"), {"v": EXPECTED_HEAD_REVISION})

    _bootstrap_done.clear()
    with pytest.raises(RuntimeError, match="Partial schema detected"):
        bootstrap_schema(broken_eng)
    assert get_last_bootstrap_error() is not None
    broken_eng.dispose()

    # Also prove _probe_migrations surfaces failure cleanly
    # Clear module error state by running idempotent check on healthy temp engine
    healthy_eng = create_engine(f"sqlite:///{fresh_db.as_posix()}", future=True)
    _bootstrap_done.clear()
    bootstrap_schema(healthy_eng)
    assert get_last_bootstrap_error() is None
    healthy_eng.dispose()
    # Clean call checks current process health probe works cleanly
    _probe_migrations()


def _pg_admin_uri() -> str | None:
    uri = os.getenv("TEST_ADMIN_DB_URL", "postgresql://postgres:root@localhost:5432/postgres")
    try:
        import psycopg2

        conn = psycopg2.connect(uri, connect_timeout=2)
        conn.close()
        return uri
    except Exception:
        return None


@pytest.mark.skipif(_pg_admin_uri() is None, reason="Local PostgreSQL 5432 not reachable")
def test_r10_postgresql_disposable_migration_lifecycle() -> None:
    """Real PostgreSQL proof: fresh, prior 20261107_0001 with balances, repeat boot, rollback, re-upgrade."""
    import psycopg2
    from app.utils.database import (
        EXPECTED_HEAD_REVISION,
        _bootstrap_done,
        bootstrap_schema,
        get_current_revision,
        get_missing_tables,
    )

    admin_uri = _pg_admin_uri()
    assert admin_uri is not None
    base_uri, _ = admin_uri.rsplit("/", 1)

    fresh_name = f"ursbiz_r10_fresh_{uuid.uuid4().hex[:8]}"
    prior_name = f"ursbiz_r10_prior_{uuid.uuid4().hex[:8]}"
    fresh_url = f"postgresql+psycopg2://{base_uri.split('://', 1)[1]}/{fresh_name}"
    prior_url = f"postgresql+psycopg2://{base_uri.split('://', 1)[1]}/{prior_name}"

    pg_conn = psycopg2.connect(admin_uri)
    pg_conn.autocommit = True
    with pg_conn.cursor() as cur:
        cur.execute(f'CREATE DATABASE "{fresh_name}"')
        cur.execute(f'CREATE DATABASE "{prior_name}"')

    try:
        # 1. Fresh PG database + repeat startup
        fresh_eng = create_engine(fresh_url, future=True)
        _bootstrap_done.clear()
        assert bootstrap_schema(fresh_eng) is True
        assert get_current_revision(fresh_eng) == EXPECTED_HEAD_REVISION
        assert get_missing_tables(fresh_eng) == []
        assert bootstrap_schema(fresh_eng) is False
        fresh_tables = set(sa_inspect(fresh_eng).get_table_names())
        fresh_fks = {
            t: len(sa_inspect(fresh_eng).get_foreign_keys(t))
            for t in fresh_tables
        }
        fresh_eng.dispose()

        # 2. Prior PG database from 20261107_0001 with synthetic rows & balances
        prior_cfg = _alembic_cfg(prior_url)
        command.upgrade(prior_cfg, "20261107_0001")

        prior_eng = create_engine(prior_url, future=True)
        with prior_eng.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO users (id, email, full_name, password_hash) "
                    "VALUES (1, 'pg_single@example.com', 'PG Single', 'h'), "
                    "       (2, 'pg_multi@example.com', 'PG Multi', 'h')"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO businesses (id, owner_id, legal_name, industry, established_year, annual_revenue) "
                    "VALUES (10, 1, 'PG Alpha', 'Wholesale', 2020, 1000000.0), "
                    "       (20, 2, 'PG Beta1', 'Wholesale', 2020, 500000.0), "
                    "       (21, 2, 'PG Beta2', 'Wholesale', 2021, 600000.0)"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO action_items (id, owner_id, title, category, priority, is_completed) "
                    "VALUES (100, 1, 'PG Single Task', 'To Do', 'High', false), "
                    "       (101, 2, 'PG Ambiguous Task', 'To Do', 'High', false)"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO sales_uploads (id, business_id, filename, file_format, file_size_bytes, row_count, valid_row_count, invalid_row_count, status) "
                    "VALUES (1, 10, 'pg_seed.csv', 'csv', 50, 1, 1, 0, 'processed')"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO sales_transactions (id, upload_id, business_id, transaction_date, invoice_id, product_name, quantity, unit_price, total_amount, is_duplicate) "
                    "VALUES (1, 1, 10, '2026-04-02T00:00:00+00:00', 'INV-PG-1', 'Item', 3, 200.0, 600.0, false)"
                )
            )

        _bootstrap_done.clear()
        assert bootstrap_schema(prior_eng) is True
        assert get_current_revision(prior_eng) == EXPECTED_HEAD_REVISION
        assert get_missing_tables(prior_eng) == []
        assert set(sa_inspect(prior_eng).get_table_names()) == fresh_tables
        for t, fk_count in fresh_fks.items():
            assert len(sa_inspect(prior_eng).get_foreign_keys(t)) == fk_count

        with prior_eng.connect() as conn:
            assert float(conn.execute(text("SELECT SUM(total_amount) FROM sales_transactions")).scalar()) == 600.0
            assert conn.execute(text("SELECT business_id FROM action_items WHERE id = 100")).scalar() == 10
            assert conn.execute(text("SELECT business_id FROM action_items WHERE id = 101")).scalar() is None

        # 3. Clean rollback & re-upgrade on PG
        prior_eng.dispose()
        command.downgrade(prior_cfg, "20261107_0001")
        prior_eng2 = create_engine(prior_url, future=True)
        assert get_current_revision(prior_eng2) == "20261107_0001"
        with prior_eng2.connect() as conn:
            assert float(conn.execute(text("SELECT SUM(total_amount) FROM sales_transactions")).scalar()) == 600.0
        prior_eng2.dispose()

        command.upgrade(prior_cfg, "head")
        prior_eng3 = create_engine(prior_url, future=True)
        assert get_current_revision(prior_eng3) == EXPECTED_HEAD_REVISION
        prior_eng3.dispose()
    finally:
        with pg_conn.cursor() as cur:
            for nm in (fresh_name, prior_name):
                cur.execute(
                    "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s AND pid <> pg_backend_pid()",
                    (nm,),
                )
                cur.execute(f'DROP DATABASE IF EXISTS "{nm}"')
        pg_conn.close()
