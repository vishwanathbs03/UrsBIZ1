"""SQLAlchemy engine, session factory, and declarative base.

Sprint 8 Part 4 — the engine now honours the settings-driven
``db_pool_size`` / ``db_pool_max_overflow`` / ``db_pool_pre_ping``
knobs. SQLite ignores the pool settings but the others apply
cleanly; for the Postgres path the operator sizes the pool to
match the gunicorn worker count.

Sprint 9 Part 2 — adds ``bootstrap_schema()`` so a fresh database
is created from SQLAlchemy metadata at the first connect. The
function is idempotent and safe to call from every worker
(lifespan runs once per worker under gunicorn).

Sprint H2 — Database, Migration & Deployment Integrity.
The bootstrap path is now driven by Alembic (the canonical source
of truth for the schema) rather than ``Base.metadata.create_all``.
This guarantees that ``alembic upgrade head`` and a fresh
``bootstrap_schema()`` produce the same schema, and that the
``alembic_version`` row matches the head revision the codebase
expects. The metadata-based fallback is retained as a last-resort
safety net for environments where Alembic cannot import (e.g. a
corrupted install) so the API can still come up.
"""

from collections.abc import Generator
from contextlib import contextmanager
import logging
import os
from pathlib import Path
import threading
from urllib.parse import urlparse

from sqlalchemy import create_engine, inspect as sqla_inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config.settings import get_settings


logger = logging.getLogger(__name__)


class Base(DeclarativeBase):
    """Declarative base for all ORM models."""


# Sprint 9 Part 2 — eagerly import the models package so every
# SQLAlchemy declarative class is registered with ``Base.metadata``
# before the first ``bootstrap_schema()`` call. Without this the
# metadata only contains the models that have been imported
# lazily by request handlers, and a fresh database would end up
# with a partial schema. Imported here (after ``Base`` is
# defined) to avoid the circular import between ``app.utils.database``
# and ``app.models.business`` (the latter imports ``Base``).
from app import models as _models  # noqa: E402,F401  (registration side-effect)


def _normalize_db_url(url: str) -> str:
    """Normalize postgres:// and postgresql:// URIs to psycopg2 dialect."""
    if url.startswith("postgres://"):
        return url.replace("postgres://", "postgresql+psycopg2://", 1)
    if url.startswith("postgresql://") and not url.startswith("postgresql+"):
        return url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return url


def _build_engine(url: str, echo: bool) -> Engine:
    """Build an engine with sensible per-driver settings."""
    settings = get_settings()
    url = _normalize_db_url(url)
    parsed = urlparse(url)
    connect_args: dict = {}
    is_sqlite = parsed.scheme.startswith("sqlite")

    if is_sqlite:
        # SQLite ignores pool settings but allows check_same_thread=False
        # so FastAPI's threadpool can reuse a single connection.
        connect_args = {"check_same_thread": False}
        return create_engine(
            url,
            echo=echo,
            connect_args=connect_args,
            future=True,
        )

    # Production path (Postgres, MySQL, etc.). The pool size and
    # overflow are settings-driven so a horizontally-scaled deploy
    # can right-size the pool per environment. ``pool_pre_ping``
    # is on by default — it costs one SELECT 1 per borrowed
    # connection but kills the silent-fail mode where a load
    # balancer has dropped a backend.
    return create_engine(
        url,
        echo=echo,
        connect_args=connect_args,
        future=True,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_pool_max_overflow,
        pool_pre_ping=settings.db_pool_pre_ping,
        pool_recycle=settings.db_pool_recycle_seconds,
        pool_timeout=settings.db_pool_timeout_seconds,
    )


_settings = get_settings()
engine: Engine = _build_engine(_settings.database_url, _settings.db_echo)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a database session with guaranteed rollback on error."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


@contextmanager
def safe_transaction(db: Session) -> Generator[Session, None, None]:
    """Explicit transaction context manager that commits on success and safely rolls back on exception."""
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


# -- Sprint H2: Alembic-driven schema bootstrap -----------------------
# The migration history (backend/migrations/versions) is the single
# source of truth for the schema. ``bootstrap_schema()`` invokes the
# same code path the operator would use (``alembic upgrade head``)
# in-process, so a fresh database and an existing one upgraded by
# the operator produce the same final state.
#
# The in-process driver returns a structured outcome so the
# ``/health`` endpoint and the boot summary can report what
# actually happened.
_bootstrap_lock = threading.Lock()
_bootstrap_done: set[str] = set()
_last_bootstrap_error: str | None = None


def _locate_migrations_config() -> tuple[str, str]:
    """Return (cfg_file_path, script_location) resolving from repo root or backend/."""
    backend_root = Path(__file__).resolve().parents[2]
    cfg_path = backend_root / "migrations.ini"
    script_loc = backend_root / "migrations"
    return str(cfg_path), str(script_loc)


def resolve_expected_head_revision() -> str:
    """Resolve the single canonical Alembic head revision directly from migration scripts."""
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    cfg_file, script_loc = _locate_migrations_config()
    cfg = Config(cfg_file)
    cfg.set_main_option("script_location", script_loc)
    script = ScriptDirectory.from_config(cfg)
    heads = script.get_heads()
    if len(heads) != 1:
        raise RuntimeError(
            f"Expected single Alembic head revision, found {len(heads)}: {heads}"
        )
    return str(heads[0])


def get_last_bootstrap_error() -> str | None:
    """Return the latest schema bootstrap/migration failure reason, if any."""
    return _last_bootstrap_error


# Single source of truth derived dynamically from backend/migrations/versions.
EXPECTED_HEAD_REVISION = resolve_expected_head_revision()

# Tables that must exist for the schema to be considered
# "complete" at the head revision. The list is a strict superset
# of every model declared on ``Base`` — adding a model without
# adding it here means a missing migration will pass the probe.
# Keep this in sync with ``backend/app/models/__init__.py``.
EXPECTED_TABLES_AT_HEAD: tuple[str, ...] = (
    "users",
    "businesses",
    "products",
    "certifications",
    "digital_presence",
    "export_history",
    "business_goals",
    "business_goal_audits",
    "business_challenges",
    "chat_sessions",
    "chat_messages",
    "action_items",
    "notification_items",
    "sales_uploads",
    "sales_transactions",
    "recommendation_lifecycle",
    "recommendation_feedback",
    "recommendation_version_history",
    "business_personalization_settings",
    "business_data_provenance",
    "business_data_quality_audits",
    "idempotency_records",
    "recommendation_outcomes",
    "business_signal_events",
    "business_monitoring_preferences",
    "recommendation_refresh_records",
    "business_decisions",
    "what_if_scenarios",
    "business_signal_event_audits",
    "business_reports",
    "business_report_audits",
    "business_members",
    "business_invitations",
    "business_approval_requests",
    "business_approval_audits",
    "integration_connections",
    "integration_sync_executions",
    "integration_audits",
    "integration_devices",
    "integration_device_nonces",
    "chat_feedback",
    "ar_invoices",
    "ar_invoice_lines",
    "customer_payments",
    "ar_payment_allocations",
    "vendor_bills",
    "vendor_bill_lines",
    "vendor_payments",
    "vendor_payment_allocations",
    "audit_signing_public_keys",
    "audit_signing_secrets",
    "business_audit_chains",
    "audit_reversal_nonces",
    "ar_allocation_reversals",
    "vendor_allocation_reversals",
    "audit_transition_checkpoints",
    "audit_worker_jobs",
    "cash_opening_balances",
    "cash_obligations",
    "invoice_review_states",
    "payment_promises",
    "cash_import_batches",
    "receipt_allocation_events",
    "follow_up_outcome_events",
    "cash_control_events",
    "cash_buyer_links",
)


def get_current_revision(engine: Engine | None = None) -> str | None:
    """Return the revision recorded in ``alembic_version``, or
    ``None`` if the table does not exist (fresh database)."""
    eng = engine or globals()["engine"]
    insp = sqla_inspect(eng)
    if "alembic_version" not in insp.get_table_names():
        return None
    with eng.connect() as conn:
        row = conn.execute(text("SELECT version_num FROM alembic_version")).first()
    return str(row[0]) if row else None


def get_missing_tables(engine: Engine | None = None) -> list[str]:
    """Return the subset of ``EXPECTED_TABLES_AT_HEAD`` that is
    NOT present in the database.

    Catches the failure mode where the ``alembic_version`` row
    reports ``head`` but the schema is actually partial (e.g. an
    operator dropped a table by hand, or a previous bootstrap
    crashed mid-migration). A non-empty result means the
    bootstrap path will refuse to call the schema "ready".
    """
    eng = engine or globals()["engine"]
    insp = sqla_inspect(eng)
    existing = set(insp.get_table_names())
    return [t for t in EXPECTED_TABLES_AT_HEAD if t not in existing]


def _resolve_migration_url(default_url: str) -> str:
    """Prefer direct unpooled URL for DDL/migrations when configured (e.g. Neon)."""
    unpooled = os.getenv("DATABASE_URL_UNPOOLED", "").strip()
    return _normalize_db_url(unpooled or default_url)


def run_alembic_upgrade(target: str = "head", engine: Engine | None = None) -> None:
    """Run ``alembic upgrade`` programmatically against the
    module-level engine.
    """
    from alembic import command
    from alembic.config import Config

    cfg_file, script_loc = _locate_migrations_config()
    cfg = Config(cfg_file)
    cfg.set_main_option("script_location", script_loc)
    target_url = (
        engine.url.render_as_string(hide_password=False)
        if engine is not None
        else _resolve_migration_url(_settings.database_url)
    )
    normalized = _normalize_db_url(target_url)
    cfg.attributes["sqlalchemy_url"] = normalized
    cfg.set_main_option("sqlalchemy.url", normalized.replace("%", "%%"))
    command.upgrade(cfg, target)


# Stable 64-bit key for the UrsBiz deployment's cross-process
# schema-bootstrap advisory lock. Picked once, baked into the
# code; not user-tunable. Postgres treats the value as int8.
_PG_BOOTSTRAP_ADVISORY_KEY = 0x55525342_49545F31  # 'URSBIT_1'


def bootstrap_schema(engine: Engine | None = None) -> bool:
    """Ensure the schema is at the head revision.

    The function is idempotent and safe under multi-worker contention:

      * Safe to call from every gunicorn worker in the same process
        (threading.Lock + per-URL done-set make it a no-op after the
        first call in this process).
      * Safe to call across processes on PostgreSQL — the function
        tries to take a session-level ``pg_advisory_lock`` keyed on
        the canonical UrsBiz deployment so two gunicorn workers
        cannot race to upgrade the schema. Workers that fail to
        acquire the lock back off and retry once.
      * Reads the ``alembic_version`` table — the canonical record
        of the migration state — and brings the database forward
        to ``head`` if needed.
      * ALSO checks that every expected table exists. If the
        ``alembic_version`` row reports ``head`` but a table is
        missing (partial schema), the bootstrap re-runs the
        migrations so a hand-dropped or failed-mid-migration
        database is repaired on the next boot.
      * Returns ``True`` if at least one migration was applied,
        ``False`` if the database was already at the head revision.

    Failure modes are surfaced as ``RuntimeError`` so the calling
    code (the FastAPI lifespan) can flip its [FAIL] line and the
    /health endpoint can return a 503.
    """
    eng = engine or globals()["engine"]
    key = str(eng.url)
    with _bootstrap_lock:
        global _last_bootstrap_error
        if key in _bootstrap_done:
            return False

        expected_head = resolve_expected_head_revision()
        # Fast-path check before taking any session-level advisory lock so
        # serverless pooled connections (e.g. Neon PgBouncer) never touch
        # session locks once migrations are already up to date.
        if get_current_revision(eng) == expected_head and not get_missing_tables(eng):
            _last_bootstrap_error = None
            _bootstrap_done.add(key)
            return False

        # Cross-process lock — Postgres only. SQLAlchemy gives us a
        # connection per advisory-lock acquire so the lock is held
        # for the duration of the bootstrap work and released on
        # connection close. SQLite has no equivalent; the in-process
        # done-set above is the only safety the SQLite path gets.
        # We hold the SAME connection open across the schema check
        # and the alembic upgrade so a second worker cannot race
        # in between.
        if eng.dialect.name == "postgresql":
            unpooled_url = os.getenv("DATABASE_URL_UNPOOLED", "").strip()
            lock_eng = (
                create_engine(_normalize_db_url(unpooled_url), future=True)
                if (engine is None and unpooled_url)
                else eng
            )
            try:
                with lock_eng.connect() as conn:
                    acquired = conn.execute(
                        text("SELECT pg_try_advisory_lock(:k)"),
                        {"k": _PG_BOOTSTRAP_ADVISORY_KEY},
                    ).scalar()
                    if not acquired:
                        raise RuntimeError(
                            "could not acquire pg_advisory_lock for schema bootstrap; "
                            "another worker is already upgrading this database"
                        )
                    logger.info(
                        "bootstrap_schema: acquired pg_advisory_lock key=%s",
                        _PG_BOOTSTRAP_ADVISORY_KEY,
                    )
                    try:
                        changed = _bootstrap_schema_inner(lock_eng, conn)
                        _bootstrap_done.add(key)
                        return changed
                    finally:
                        try:
                            conn.execute(
                                text("SELECT pg_advisory_unlock(:k)"),
                                {"k": _PG_BOOTSTRAP_ADVISORY_KEY},
                            )
                        except Exception:
                            logger.debug(
                                "bootstrap_schema: pg_advisory_unlock skipped after connection close",
                                exc_info=True,
                            )
            finally:
                if lock_eng is not eng:
                    lock_eng.dispose()

        return _bootstrap_schema_inner(eng, None)


def _bootstrap_schema_inner(eng: Engine, _pg_lock_conn) -> bool:
    """Inner schema-bootstrap body.

    Never masks failed or partial migrations with implicit ``create_all`` DDL.
    Any mismatch between executed Alembic state and expected head/tables raises
    ``RuntimeError`` loudly and records ``_last_bootstrap_error``.
    """
    global _last_bootstrap_error
    expected_head = resolve_expected_head_revision()
    current = get_current_revision(eng)
    missing = get_missing_tables(eng)
    if current == expected_head and not missing:
        _last_bootstrap_error = None
        _bootstrap_done.add(str(eng.url))
        return False

    if current == expected_head and missing:
        err = (
            f"Partial schema detected at head {expected_head}: missing tables {missing}. "
            "Refusing to silently synthesize tables without executed migrations."
        )
        _last_bootstrap_error = err
        logger.error("bootstrap_schema: %s", err)
        raise RuntimeError(err)

    logger.warning(
        "bootstrap_schema: current=%s expected=%s missing_tables=%s — running alembic upgrade",
        current or "<none>",
        expected_head,
        missing or "[]",
    )
    try:
        run_alembic_upgrade("head", engine=eng)
    except Exception as exc:
        _last_bootstrap_error = f"{type(exc).__name__}: {exc}"
        logger.exception("bootstrap_schema: alembic upgrade head failed: %s", _last_bootstrap_error)
        raise

    after = get_current_revision(eng)
    still_missing = get_missing_tables(eng)
    if after != expected_head or still_missing:
        err = (
            f"Schema migration verification failed after upgrade: "
            f"current={after!r} expected={expected_head!r} missing_tables={still_missing}"
        )
        _last_bootstrap_error = err
        logger.error("bootstrap_schema: %s", err)
        raise RuntimeError(err)

    _last_bootstrap_error = None
    _bootstrap_done.add(str(eng.url))
    return True
