"""Pytest configuration and strict resource-isolation guards for UrsBiz backend tests.

Goal
----
1. **Never clobber developer or demo databases.** Earlier revisions deleted
   ``backend/atlas_ai.db`` and ``backend/hackathon_demo.db`` before collection.
   Instead, each pytest session allocates its own unique temporary workspace
   directory via ``tempfile.mkdtemp(prefix="ursbiz_pytest_")`` and binds SQLAlchemy
   to a fresh SQLite database inside that directory (unless the caller
   explicitly opts into an external database URL such as CI PostgreSQL via
   ``URSBIZ_PYTEST_USE_EXTERNAL_DB=1`` or passes ``sqlite:///:memory:``).

2. **Cleanup operates ONLY on newly created test resources.**
   ``_CREATED_TEMP_ROOTS`` records every temporary root created by this pytest
   session. ``cleanup_created_test_resources`` refuses to delete or modify any
   path outside ``_CREATED_TEMP_ROOTS``, ensuring pre-existing local databases
   (``atlas_ai.db``, ``hackathon_demo.db``, ``ursbiz.db``, etc.) remain untouched.

3. **Rate-limit isolation for in-process TestClient runs.**
   ``RATE_LIMIT_ENABLED=false`` defaults before importing ``app.main`` so
   high-volume synthetic API tests do not exhaust the loopback sliding window.
"""

from __future__ import annotations

import atexit
import os
import shutil
import tempfile
from pathlib import Path
from typing import Iterable

import pytest

# ---------------------------------------------------------------------------
# Pre-collection env & isolated temp workspace setup
# ---------------------------------------------------------------------------
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-32-bytes-long-key-12345")

# Track ONLY directories newly allocated by this pytest session.
_CREATED_TEMP_ROOTS: list[Path] = []
_SESSION_TEMP_ROOT = Path(tempfile.mkdtemp(prefix="ursbiz_pytest_")).resolve()
_CREATED_TEMP_ROOTS.append(_SESSION_TEMP_ROOT)
_SESSION_DB_PATH = _SESSION_TEMP_ROOT / "ursbiz_test.db"

_use_external = os.environ.get("URSBIZ_PYTEST_USE_EXTERNAL_DB") == "1"
_requested_db = os.environ.get("DATABASE_URL", "").strip()

if not _use_external and _requested_db != "sqlite:///:memory:":
    os.environ["DATABASE_URL"] = f"sqlite:///{_SESSION_DB_PATH.as_posix()}"

os.environ.setdefault("UPLOAD_STORAGE_DIR", str(_SESSION_TEMP_ROOT / "uploads"))


def is_created_test_resource(candidate: Path) -> bool:
    """Return True iff *candidate* is one of, or strictly inside, _CREATED_TEMP_ROOTS."""
    try:
        resolved = candidate.resolve()
    except OSError:
        return False
    for root in _CREATED_TEMP_ROOTS:
        try:
            root_resolved = root.resolve()
        except OSError:
            continue
        if resolved == root_resolved or root_resolved in resolved.parents:
            return True
    return False


def cleanup_created_test_resources(
    candidates: Iterable[Path] | None = None,
) -> dict[str, list[str]]:
    """Remove ONLY resources created during this pytest session.

    Any path outside ``_CREATED_TEMP_ROOTS`` (for example, pre-existing
    ``atlas_ai.db`` or ``hackathon_demo.db`` files) is intentionally skipped
    and reported under ``skipped_external`` rather than deleted or truncated.
    """
    removed: list[str] = []
    skipped_external: list[str] = []
    targets = list(candidates) if candidates is not None else list(_CREATED_TEMP_ROOTS)

    for target in targets:
        target_path = Path(target)
        if not is_created_test_resource(target_path):
            skipped_external.append(str(target_path))
            continue
        if not target_path.exists():
            continue
        try:
            if target_path.is_dir():
                shutil.rmtree(target_path, ignore_errors=False)
            else:
                target_path.unlink()
            removed.append(str(target_path))
        except OSError:
            # Windows SQLite handles may remain until engine.dispose() runs;
            # ignore_errors cleanup tries once more best-effort.
            if target_path.is_dir():
                shutil.rmtree(target_path, ignore_errors=True)
                if not target_path.exists():
                    removed.append(str(target_path))

    return {"removed": removed, "skipped_external": skipped_external}


def _backend_root() -> Path:
    """Return the backend package root (parent of ``tests/``)."""
    return Path(__file__).resolve().parent.parent


# Bind settings + SQLAlchemy engine early to the isolated session DB so
# any module importing ``app.utils.database`` afterwards inherits it cleanly.
from app.config.settings import get_settings  # noqa: E402

get_settings.cache_clear()
from app.utils.database import EXPECTED_HEAD_REVISION, Base, engine  # noqa: E402
import app.models  # noqa: E402,F401  (register all ORM models)

Base.metadata.create_all(bind=engine)


def pytest_unconfigure(config: pytest.Config) -> None:
    """Close ORM sessions, dispose pools, and clean ONLY session-created temp dirs."""
    try:
        import gc
        from sqlalchemy.orm import close_all_sessions

        close_all_sessions()
        engine.dispose()
        gc.collect()
    except Exception:
        pass
    cleanup_created_test_resources()


atexit.register(cleanup_created_test_resources)


@pytest.fixture(autouse=True)
def _restore_logging_state():
    """Preserve root/named logger state across tests so in-process Alembic or lifespan calls
    cannot disable loggers or evict pytest's caplog handler for later tests."""
    import logging

    root = logging.getLogger()
    saved_root_level = root.level
    saved_root_handlers = list(root.handlers)
    saved_manager_disable = logging.root.manager.disable
    saved_loggers = {
        name: (obj.level, obj.disabled, obj.propagate)
        for name, obj in list(logging.root.manager.loggerDict.items())
        if isinstance(obj, logging.Logger)
    }
    try:
        yield
    finally:
        logging.disable(saved_manager_disable)
        root.setLevel(saved_root_level)
        for handler in list(root.handlers):
            if handler not in saved_root_handlers:
                root.removeHandler(handler)
        for handler in saved_root_handlers:
            if handler not in root.handlers:
                root.addHandler(handler)
        for name, (lvl, dis, prop) in saved_loggers.items():
            obj = logging.root.manager.loggerDict.get(name)
            if isinstance(obj, logging.Logger):
                obj.setLevel(lvl)
                obj.disabled = dis
                obj.propagate = prop


@pytest.fixture(autouse=True)
def _ensure_alembic_version():
    """Ensure active test engine schema and alembic_version head marker exist."""
    from sqlalchemy import text

    try:
        Base.metadata.create_all(bind=engine)
        with engine.begin() as conn:
            conn.execute(
                text(
                    "CREATE TABLE IF NOT EXISTS alembic_version "
                    "(version_num VARCHAR(32) NOT NULL PRIMARY KEY)"
                )
            )
            rows = conn.execute(text("SELECT version_num FROM alembic_version")).fetchall()
            if not rows:
                conn.execute(
                    text("INSERT INTO alembic_version (version_num) VALUES (:v)"),
                    {"v": EXPECTED_HEAD_REVISION},
                )
            else:
                conn.execute(
                    text("UPDATE alembic_version SET version_num = :v"),
                    {"v": EXPECTED_HEAD_REVISION},
                )
    except Exception:
        pass
    yield


@pytest.fixture(autouse=True)
def _disable_live_http_for_unit_tests(request, monkeypatch):
    """Unit tests may use ASGI, MockTransport and local services. Never send to live AI."""
    if request.node.get_closest_marker("integration"):
        return
    import httpx

    sync = httpx.HTTPTransport.handle_request
    async_send = httpx.AsyncHTTPTransport.handle_async_request

    def check(req):
        if req.url.host not in {"localhost", "127.0.0.1", "::1"}:
            raise httpx.ConnectError("Remote HTTP disabled for isolated tests", request=req)

    def local_sync(self, req):
        check(req)
        return sync(self, req)

    async def local_async(self, req):
        check(req)
        return await async_send(self, req)

    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", local_sync)
    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", local_async)
