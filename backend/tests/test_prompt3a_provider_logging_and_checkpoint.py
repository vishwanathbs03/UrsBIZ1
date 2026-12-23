"""Prompt 3A regression tests:
1. Offline AI default (placeholder -> deterministic) vs explicit configured providers
   (openai_compatible, ollama) reaching mocked local transports with distinct provenance.
2. In-process Alembic migrations and logging configuration do not disable named loggers
   or evict pytest's caplog handler for subsequent tests.
3. AuditWorkerService.execute_transition_checkpoint uses a single REPEATABLE READ
   snapshot on PostgreSQL and rejects conflicting timestamp/key replays strictly.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import httpx
import pytest
from alembic import command
from alembic.config import Config

from app.config.settings import Settings
from app.services.ai.providers import factory as factory_mod
from app.services.ai.providers.base import (
    AssistantContext,
    AssistantContextDna,
    AssistantRequest,
    DeterministicFallbackProvider,
)
from app.services.ai.providers.ollama import OllamaProvider
from app.services.ai.providers.openai_compatible import OpenAICompatibleProvider
from app.services.audit_signing_service import AuditSigningService, VolatileMemoryKMSProvider
from app.services.audit_worker_service import AuditWorkerService


def _minimal_request(prompt: str = "What is gross margin?") -> AssistantRequest:
    return AssistantRequest(
        user_prompt=prompt,
        mode="open",
        context=AssistantContext(
            business_id=1,
            overall_business_score=68,
            band="Moderate",
            dna=AssistantContextDna(
                archetype_key="steady_trader",
                archetype_title="Steady Trader",
                match_score=75,
            ),
        ),
    )


def test_clean_env_ai_provider_defaults_offline_deterministic(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("AI_PROVIDER", raising=False)
    monkeypatch.delenv("AI_API_KEY", raising=False)
    s = Settings(_env_file=None)  # type: ignore[call-arg]
    assert s.ai_provider == "placeholder"

    provider = factory_mod.ProviderFactory(s).build()
    assert isinstance(provider, DeterministicFallbackProvider)

    resp = provider.complete(_minimal_request())
    assert resp.fallback_used is True
    assert resp.provider_used == "deterministic-fallback"
    assert resp.generation is not None
    assert resp.generation.generation_method == "deterministic"


def test_explicit_openai_compatible_reaches_mocked_local_transport(monkeypatch: pytest.MonkeyPatch) -> None:
    seen_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_urls.append(f"{request.method} {request.url.path}")
        if request.method == "GET":
            return httpx.Response(200, json={"data": [{"id": "mock-model"}]})
        return httpx.Response(
            200,
            json={
                "id": "chatcmpl-mock",
                "choices": [{"message": {"role": "assistant", "content": "Mocked generative reply."}}],
            },
        )

    mock_client = httpx.Client(transport=httpx.MockTransport(handler))

    def _patched_oai(**kwargs: Any) -> OpenAICompatibleProvider:
        return OpenAICompatibleProvider(**kwargs, http_client=mock_client)

    monkeypatch.setattr(factory_mod, "OpenAICompatibleProvider", _patched_oai)
    s = Settings(
        _env_file=None,  # type: ignore[call-arg]
        ai_provider="openai_compatible",
        ai_base_url="http://127.0.0.1:9999/v1",
        ai_model="mock-model",
        ai_api_key="test-local-key",
        ai_require_schema=False,
    )
    provider = factory_mod.ProviderFactory(s).build()
    try:
        assert isinstance(provider, OpenAICompatibleProvider)
        resp = provider.complete(_minimal_request())
        assert resp.fallback_used is False
        assert resp.provider_used == "openai_compatible"
        assert resp.generation is not None
        assert resp.generation.generation_method == "generative"
        assert "Mocked generative reply." in resp.body
        assert any(u.endswith("/chat/completions") for u in seen_urls), seen_urls
    finally:
        mock_client.close()


def test_explicit_ollama_reaches_mocked_local_transport(monkeypatch: pytest.MonkeyPatch) -> None:
    seen_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_urls.append(f"{request.method} {request.url.path}")
        if request.method == "GET" and request.url.path.endswith("/api/tags"):
            return httpx.Response(200, json={"models": [{"name": "mock-llama"}]})
        return httpx.Response(200, json={"response": "Mocked Ollama reply."})

    mock_client = httpx.Client(transport=httpx.MockTransport(handler))

    def _patched_ollama(**kwargs: Any) -> OllamaProvider:
        return OllamaProvider(**kwargs, http_client=mock_client)

    monkeypatch.setattr(factory_mod, "OllamaProvider", _patched_ollama)
    s = Settings(
        _env_file=None,  # type: ignore[call-arg]
        ai_provider="ollama",
        ollama_base_url="http://127.0.0.1:11435",
        ollama_model="mock-llama",
    )
    provider = factory_mod.ProviderFactory(s).build()
    try:
        assert isinstance(provider, OllamaProvider)
        resp = provider.complete(_minimal_request())
        assert resp.fallback_used is False
        assert resp.provider_used == "ollama"
        assert resp.generation is not None
        assert resp.generation.generation_method == "generative"
        assert "Mocked Ollama reply." in resp.body
        assert any(u.endswith("/api/tags") for u in seen_urls), seen_urls
        assert any(u.endswith("/api/generate") for u in seen_urls), seen_urls
    finally:
        mock_client.close()


def test_alembic_upgrade_preserves_existing_named_logger(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    logger_name = "ursbiz.prompt3a_sentinel"
    sentinel_logger = logging.getLogger(logger_name)
    assert sentinel_logger.disabled is False

    db_file = tmp_path / "p3a_mig_log.db"
    cfg = Config(str(Path(__file__).resolve().parents[1] / "migrations.ini"))
    cfg.set_main_option("script_location", str(Path(__file__).resolve().parents[1] / "migrations"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_file.as_posix()}")
    command.upgrade(cfg, "head")

    assert sentinel_logger.disabled is False
    caplog.set_level(logging.INFO, logger=logger_name)
    sentinel_logger.info("sentinel-event-ok")
    assert "sentinel-event-ok" in caplog.text


class _FakeResult:
    def __init__(self, row: Any = None, scalar: Any = None) -> None:
        self._row = row
        self._scalar = scalar

    def fetchone(self) -> Any:
        return self._row

    def scalar_one_or_none(self) -> Any:
        return self._scalar

    def scalar_one(self) -> Any:
        return self._scalar


class _FakeTxn:
    def __init__(self, conn: _FakeConn) -> None:
        self._conn = conn

    def __enter__(self) -> _FakeTxn:
        self._conn.txn_enters += 1
        self._conn.in_txn = True
        return self

    def __exit__(self, *exc: Any) -> bool:
        self._conn.in_txn = False
        return False


class _FakeConn:
    def __init__(self, existing_row: Any, chain_head: str = "a" * 64) -> None:
        self.existing_row = existing_row
        self.chain_head = chain_head
        self.exec_options: list[dict[str, Any]] = []
        self.in_txn = False
        self.txn_enters = 0
        self.queries_in_same_txn: list[bool] = []

    def execution_options(self, **kw: Any) -> _FakeConn:
        self.exec_options.append(kw)
        return self

    def begin(self) -> _FakeTxn:
        return _FakeTxn(self)

    def execute(self, stmt: Any, params: Any = None) -> _FakeResult:
        sql = str(stmt)
        self.queries_in_same_txn.append(self.in_txn)
        if "FROM public.audit_transition_checkpoints" in sql:
            return _FakeResult(row=self.existing_row)
        if "SELECT chain_head_digest FROM public.business_audit_chains" in sql:
            return _FakeResult(scalar=self.chain_head)
        if "FROM public.business_audit_chains" in sql:
            return _FakeResult(row=(self.chain_head, 0))
        if "record_transition_checkpoint" in sql:
            return _FakeResult(scalar=42)
        return _FakeResult()

    def __enter__(self) -> _FakeConn:
        return self

    def __exit__(self, *exc: Any) -> bool:
        return False


class _FakeDialect:
    name = "postgresql"


class _FakeEngine:
    dialect = _FakeDialect()

    def __init__(self, existing_row: Any) -> None:
        self.conns: list[_FakeConn] = []
        self._existing_row = existing_row

    def connect(self) -> _FakeConn:
        c = _FakeConn(self._existing_row)
        self.conns.append(c)
        return c


def test_execute_transition_checkpoint_uses_single_repeatable_read_snapshot() -> None:
    priv, _ = AuditSigningService.generate_keypair()
    kms = VolatileMemoryKMSProvider(key_id="k1", private_key_hex=priv)
    eng = _FakeEngine(existing_row=None)
    ts = datetime(2026, 12, 19, 1, 0, 0, tzinfo=timezone.utc)

    out = AuditWorkerService.execute_transition_checkpoint(
        business_id=7,
        transition_id="T-SNAP",
        kms_provider=kms,
        worker_engine=eng,  # type: ignore[arg-type]
        operator_confirmed=True,
        checkpoint_timestamp=ts,
    )
    assert out["id"] == 42
    pre_conn = eng.conns[0]
    assert {"isolation_level": "REPEATABLE READ"} in pre_conn.exec_options
    assert pre_conn.txn_enters == 1
    assert pre_conn.queries_in_same_txn == [True, True]


def test_execute_transition_checkpoint_replay_and_conflict_validation() -> None:
    priv, _ = AuditSigningService.generate_keypair()
    kms_k1 = VolatileMemoryKMSProvider(key_id="k1", private_key_hex=priv)
    kms_k2 = VolatileMemoryKMSProvider(key_id="k2", private_key_hex=priv)
    ts = datetime(2026, 12, 19, 1, 0, 0, tzinfo=timezone.utc)
    existing = (99, "T-1", 7, "URSBIZ_TRANS_V1", "0" * 128, "1" * 64, "2" * 64, 0, "k1", ts)
    eng = _FakeEngine(existing_row=existing)

    # Identical retry (and UTC-equivalent offset) succeeds idempotently.
    ts_ist = ts.astimezone(timezone(timedelta(hours=5, minutes=30)))
    replay = AuditWorkerService.execute_transition_checkpoint(
        business_id=7,
        transition_id="T-1",
        kms_provider=kms_k1,
        worker_engine=eng,  # type: ignore[arg-type]
        operator_confirmed=True,
        checkpoint_timestamp=ts_ist,
    )
    assert replay["is_idempotent_replay"] is True
    assert replay["id"] == 99

    # Conflicting timestamp must be rejected.
    with pytest.raises(ValueError, match="IDEMPOTENCY CONFLICT"):
        AuditWorkerService.execute_transition_checkpoint(
            business_id=7,
            transition_id="T-1",
            kms_provider=kms_k1,
            worker_engine=eng,  # type: ignore[arg-type]
            operator_confirmed=True,
            checkpoint_timestamp=ts + timedelta(hours=1),
        )

    # Conflicting signing key must be rejected.
    with pytest.raises(ValueError, match="IDEMPOTENCY CONFLICT"):
        AuditWorkerService.execute_transition_checkpoint(
            business_id=7,
            transition_id="T-1",
            kms_provider=kms_k2,
            worker_engine=eng,  # type: ignore[arg-type]
            operator_confirmed=True,
            checkpoint_timestamp=ts,
        )
