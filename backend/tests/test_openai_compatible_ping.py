"""Focused tests for OpenAICompatibleProvider __init__ ping and placeholder fallback."""

from __future__ import annotations

from types import SimpleNamespace

import httpx

from app.services.ai.providers.base import DeterministicFallbackProvider
from app.services.ai.providers.factory import ProviderFactory
from app.services.ai.providers.openai_compatible import OpenAICompatibleProvider


def test_openai_compatible_init_with_api_key_calls_ping_and_sets_available() -> None:
    """Initializing with a non-empty API key must call ping() rather than raising."""
    captured: list[httpx.Request] = []

    def _handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        if request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [{"id": "gemini-2.0-flash"}]})
        return httpx.Response(404)

    client = httpx.Client(transport=httpx.MockTransport(_handler))
    provider = OpenAICompatibleProvider(
        base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        model="gemini-2.0-flash",
        api_key="gem-test-key",
        http_client=client,
    )

    assert provider.is_available is True
    assert len(captured) == 1
    assert captured[0].url.path.endswith("/models")
    assert captured[0].headers.get("authorization") == "Bearer gem-test-key"


def test_openai_compatible_init_with_api_key_handles_5xx_and_connect_error() -> None:
    """Failed startup ping returns is_available=False without raising."""
    client_503 = httpx.Client(
        transport=httpx.MockTransport(lambda _req: httpx.Response(503))
    )
    provider_503 = OpenAICompatibleProvider(
        base_url="https://example.invalid/v1",
        model="gemini-2.0-flash",
        api_key="gem-test-key",
        http_client=client_503,
    )
    assert provider_503.is_available is False

    def _raise_connect_error(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    client_err = httpx.Client(transport=httpx.MockTransport(_raise_connect_error))
    provider_err = OpenAICompatibleProvider(
        base_url="https://example.invalid/v1",
        model="gemini-2.0-flash",
        api_key="gem-test-key",
        http_client=client_err,
    )
    assert provider_err.is_available is False


def test_openai_compatible_init_without_api_key_skips_ping() -> None:
    """Empty api_key must skip the startup ping and mark provider unavailable."""
    called = False

    def _handler(_request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(200)

    client = httpx.Client(transport=httpx.MockTransport(_handler))
    provider = OpenAICompatibleProvider(
        base_url="https://example.invalid/v1",
        model="gemini-2.0-flash",
        api_key="",
        http_client=client,
    )

    assert called is False
    assert provider.is_available is False


def test_provider_factory_keeps_placeholder_as_deterministic_fallback() -> None:
    """AI_PROVIDER=placeholder continues resolving to DeterministicFallbackProvider."""
    settings = SimpleNamespace(
        ai_provider="placeholder",
        ai_base_url="https://generativelanguage.googleapis.com/v1beta/openai",
        ai_model="gemini-2.0-flash",
        ai_api_key="",
        ai_request_timeout_seconds=60.0,
        ai_require_schema=True,
    )
    factory = ProviderFactory(settings)
    provider = factory.build()

    assert isinstance(provider, DeterministicFallbackProvider)
    assert factory.status_reason() == "placeholder"
