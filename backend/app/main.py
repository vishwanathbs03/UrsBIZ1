"""FastAPI application factory.

Creates and configures the UrsBiz backend application. Keeps startup
side-effects isolated so the app is easy to test.
"""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from app.api.v1 import api_router
from app.config.logging import configure_logging, get_logger
import os
from app.config.settings import get_settings, require_production_configuration, validate_security_settings
from app.middleware.cors import install_cors
from app.middleware.performance import install_performance
from app.middleware.security import install_security
from app.monitoring.health import router as monitoring_router
from app.monitoring.logging import configure_structured_logging
from app.monitoring.middleware import install_monitoring
from app.utils.database import bootstrap_schema

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Application lifespan handler — prints a [PASS]/[FAIL] boot summary."""
    settings = get_settings()
    require_production_configuration(settings)
    configure_logging(settings.log_level)
    configure_structured_logging(settings.log_level)
    logger.info("Starting %s v%s (env=%s)", settings.app_name, settings.app_version, settings.app_env)

    # ------------------------------------------------------------------ #
    # Startup validation — prints a readable summary so any developer
    # cloning the repo can immediately see what is and is not configured.
    # ------------------------------------------------------------------ #
    checks_passed = True

    def _check(label: str, ok: bool, detail: str = "") -> None:
        nonlocal checks_passed
        status = "[PASS]" if ok else "[FAIL]"
        msg = f"{status} {label}" + (f" — {detail}" if detail else "")
        if ok:
            print(msg, flush=True)
        else:
            print(msg, flush=True)
            checks_passed = False

    # 1. JWT secret
    _check(
        "JWT Loaded",
        settings.jwt_secret_key not in {"", "change-me", "CHANGE_ME"},
        "JWT_SECRET_KEY is a placeholder — safe for dev, change for prod"
        if settings.jwt_secret_key in {"", "change-me", "CHANGE_ME"}
        else f"algorithm={settings.jwt_algorithm}",
    )

    # 2. CORS configured
    _check("CORS OK", bool(settings.cors_origins_list), f"origins={settings.cors_origins}")

    # 3. Database reachable + schema bootstrap
    bootstrap_failed: Exception | None = None
    try:
        from app.utils.database import (
            bootstrap_schema,
            get_current_revision,
            resolve_expected_head_revision,
        )

        expected_head = resolve_expected_head_revision()
        before = get_current_revision()
        created = bootstrap_schema()
        after = get_current_revision()
        _check(
            "Database Connected",
            True,
            "connection established",
        )
        _check(
            "Migrations Applied",
            after == expected_head,
            (
                f"revision={after or '<none>'} expected={expected_head} "
                f"({'bootstrap upgraded' if created else 'no upgrade needed'})"
            ),
        )
    except Exception as exc:
        bootstrap_failed = exc
        logger.error("Schema bootstrap/migration failed (%s)", type(exc).__name__)
        _check("Database Connected", False, type(exc).__name__)
        _check("Migrations Applied", False, "Review the configured database and migration history.")

    # 4. Security warnings
    warnings = validate_security_settings(settings)
    for warning in warnings:
        logger.warning("security: %s", warning)
    _check("Security Config", not any("production" in w for w in warnings), "see warnings above" if warnings else "")

    if bootstrap_failed is not None and (settings.is_production or os.getenv("URSBIZ_STRICT_MIGRATIONS") == "1"):
        raise RuntimeError(
            f"CRITICAL: Startup aborted because database schema migrations failed ({type(bootstrap_failed).__name__})."
        ) from None

    if settings.is_production and (not expected_head or after != expected_head):
        raise RuntimeError("Database revision differs from the expected application head.")

    print(f"[PASS] API Ready — http://{settings.app_host}:{settings.app_port}/docs", flush=True)
    print("", flush=True)

    if not checks_passed:
        print("[WARN] One or more startup checks FAILED. Review the output above.", flush=True)

    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    """Build and return a configured FastAPI app instance."""
    settings = get_settings()
    # Use the structured-JSON formatter in production; the legacy
    # plain-text formatter is still available for local development
    # by setting APP_ENV=development.
    if settings.app_env.lower() == "production":
        configure_structured_logging(settings.log_level)
    else:
        configure_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.app_debug,
        lifespan=lifespan,
    )

    install_cors(app)
    # Sprint 8 Part 4 — gzip + cache-control headers. Called before
    # security so the security stack sees the compressed body and the
    # /health Cache-Control stamp is added on every code path (including
    # the 413 / 429 envelopes).
    install_performance(app)
    # Security headers / request-size / rate-limit are the OUTERMOST
    # layer (after monitoring). Order is significant — see
    # ``app.middleware.security.install_security``.
    install_security(app)
    install_monitoring(app)
    app.include_router(api_router, prefix="/api/v1")
    # Monitoring routes are mounted at the root (no /api/v1 prefix)
    # so the standard Kubernetes / Docker / Prometheus probe paths
    # (``/health``, ``/health/live``, ``/health/ready``, ``/metrics``)
    # work without a vendor-specific prefix. The existing
    # ``/api/v1/health`` endpoint is preserved for the dashboard
    # contract.
    app.include_router(monitoring_router)

    # Centralized Failure Handling & Resilience Handlers (Phase 5)
    import uuid
    import logging as _logging
    from datetime import datetime, timezone
    from sqlalchemy.exc import SQLAlchemyError
    from app.core.errors import AppResilienceError

    _bootstrap_logger = _logging.getLogger("atlas.error")

    @app.exception_handler(AppResilienceError)
    async def _resilience_error_handler(request, exc: AppResilienceError):
        req_id = getattr(request.state, "request_id", None) or uuid.uuid4().hex
        _bootstrap_logger.warning("AppResilienceError [%s]: %s (request_id=%s)", exc.error_code, exc.safe_message, req_id)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error_code": exc.error_code,
                "safe_message": exc.safe_message,
                "detail": exc.safe_message,
                "request_id": req_id,
                "retryable": exc.retryable,
                "service_name": exc.service_name,
                "hint": exc.hint,
                "extra_details": exc.extra_details,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            headers={"X-Request-ID": req_id},
        )

    @app.exception_handler(SQLAlchemyError)
    async def _sqlalchemy_error_handler(request, exc: SQLAlchemyError):
        req_id = getattr(request.state, "request_id", None) or uuid.uuid4().hex
        _bootstrap_logger.error("Database error in %s: %s (request_id=%s)", request.url.path, exc, req_id, exc_info=True)
        return JSONResponse(
            status_code=503,
            content={
                "error_code": "DATABASE_UNAVAILABLE",
                "safe_message": "Database operation temporarily failed. Changes were safely rolled back. Please retry.",
                "detail": "Database operation temporarily failed. Changes were safely rolled back. Please retry.",
                "request_id": req_id,
                "retryable": True,
                "service_name": "database",
                "hint": "Wait a few seconds and refresh.",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            headers={"X-Request-ID": req_id},
        )

    @app.exception_handler(Exception)
    async def _structured_500_handler(request, exc: Exception):
        req_id = getattr(request.state, "request_id", None) or uuid.uuid4().hex
        _bootstrap_logger.exception("Unhandled exception in request (request_id=%s)", req_id)
        return JSONResponse(
            status_code=500,
            content={
                "error_code": "INTERNAL_SERVER_ERROR",
                "safe_message": "An unexpected server error occurred. Please try again.",
                "detail": "Internal server error",
                "type": type(exc).__name__,
                "request_id": req_id,
                "retryable": True,
                "service_name": "fastapi",
                "hint": "If this persists, check the backend logs.",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            headers={"X-Request-ID": req_id},
        )

    @app.get("/", include_in_schema=False)
    def root() -> dict:
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "health": "/api/v1/health",
            "health_full": "/health",
            "health_live": "/health/live",
            "health_ready": "/health/ready",
            "metrics": "/metrics",
        }

    return app


app = create_app()
