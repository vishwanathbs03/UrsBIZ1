"""Core readiness, diagnostic parity and safe failure responses."""
from unittest.mock import Mock

from fastapi import Response
import pytest
from app.monitoring import health


@pytest.fixture
def probes(monkeypatch):
    for name in ("database", "knowledge", "ai"):
        monkeypatch.setattr(health, "_probe_" + name, lambda: (True, "ok"))
    monkeypatch.setattr(health, "_probe_migrations", lambda: (True, "up_to_date", health.EXPECTED_HEAD_REVISION, []))


@pytest.mark.parametrize("name", ["database", "knowledge", "migrations", "ai", "none"])
def test_core_status(probes, monkeypatch, name):
    if name != "none":
        result = (False, "pending", "", []) if name == "migrations" else (False, "unavailable")
        monkeypatch.setattr(health, "_probe_" + name, lambda: result)
    res = Response()
    body = health.health_ready(res)
    core = name in ("ai", "none")
    assert body["ready"] is core
    assert res.status_code == (200 if core else 503)
    assert res.headers["Cache-Control"] == "no-store"
    assert body["degraded"] is (name == "ai")
    assert health.health_full()["status"] == ("down" if not core else "degraded" if name == "ai" else "ok")
    assert health.health_live() == {"status": "alive"}


@pytest.mark.parametrize("name,probe", [
    ("SessionLocal", "_probe_database"),
    ("JsonKnowledgeRepository", "_probe_knowledge"),
    ("get_current_revision", "_probe_migrations"),
])
def test_public_probe_failure(monkeypatch, name, probe):
    monkeypatch.setattr(health, name, Mock(side_effect=RuntimeError("synthetic-private-detail")))
    result = getattr(health, probe)()
    assert result[0] is False and "synthetic-private-detail" not in str(result)


def test_bootstrap_failure(monkeypatch):
    monkeypatch.setattr(health, "get_current_revision", lambda: health.EXPECTED_HEAD_REVISION)
    monkeypatch.setattr(health, "get_missing_tables", lambda: [])
    monkeypatch.setattr(health, "get_last_bootstrap_error", lambda: "synthetic-private-detail")
    assert health._probe_migrations()[:2] == (False, "bootstrap_failed")


def test_ai_probe_error(monkeypatch):
    from app.services.ai import resilient_client
    monkeypatch.setattr(resilient_client, "get_gemini_circuit_breaker", Mock(side_effect=RuntimeError("private")))
    assert health._probe_ai() == (False, "ai_unavailable")
