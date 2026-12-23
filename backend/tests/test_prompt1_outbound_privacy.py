"""Prompt 1 offline outbound-request privacy & deduplication regression suite.

Uses real request construction (`AssistantProviderService`, `AssistantPromptBuilder`,
`OpenAICompatibleProvider`, `OllamaProvider`, `DeterministicFallbackProvider`, and
`ConversationService`) with offline `httpx.MockTransport` doubles and synthetic
in-memory records only. Zero remote AI calls or real customer data.
"""
from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.models.business import Business
from app.models.user import User
from app.repositories.chat_session_repository import ChatSessionRepository
from app.services.ai.providers.base import (
    AnalyticsMetric,
    AssistantContext,
    AssistantContextActionItem,
    AssistantContextDna,
    AssistantContextRecommendation,
    AssistantContextRule,
    AssistantContextScore,
    AssistantTurn,
    DeterministicFallbackProvider,
    ReportSummary,
)
from app.services.ai.providers.factory import ProviderFactory
from app.services.ai.providers.ollama import OllamaProvider
from app.services.ai.providers.openai_compatible import OpenAICompatibleProvider
from app.services.ai.providers.prompt_builder import AssistantPromptBuilder
from app.services.ai.providers.service import AssistantProviderService
from app.services.chat.conversation_service import ConversationService
from app.services.finance.weekly_cash_review import CashReviewService
from app.utils.database import Base
from app.utils.security import hash_password


# Unique fictional markers for Business A, Business B, and one prior finance turn.
MARKERS_BIZ_A = (
    "MARKER_BIZ_A_ID_7101",
    "MARKER_BIZ_A_LEGAL_APEX_SYNTH",
    "MARKER_BIZ_A_TRADE_APEX_SYNTH",
    "MARKER_BIZ_A_LOC_HUBBALLI",
    "18,123,456",
    "18123456",
    "MARKER_BIZ_A_REC_SUPPLIER",
    "MARKER_BIZ_A_RULE_CONC",
    "MARKER_BIZ_A_REP_Q3",
    "MARKER_BIZ_A_INV_A101",
    "MARKER_BIZ_A_KPI_MARGIN",
)
MARKERS_BIZ_B = (
    "MARKER_BIZ_B_ID_8202",
    "MARKER_BIZ_B_LEGAL_BHARAT_SYNTH",
    "MARKER_BIZ_B_TRADE_BHARAT_SYNTH",
    "MARKER_BIZ_B_LOC_MYSURU",
    "94,654,321",
    "94654321",
    "MARKER_BIZ_B_REC_EXPORT",
    "MARKER_BIZ_B_RULE_LIQ",
    "MARKER_BIZ_B_REP_Q3",
    "MARKER_BIZ_B_INV_B202",
    "MARKER_BIZ_B_KPI_DSO",
)
MARKER_PRIOR_USER = "MARKER_PRIOR_FIN_TURN_USER_9911"
MARKER_PRIOR_ASST = "MARKER_PRIOR_FIN_TURN_ASST_9922"
PRIOR_HISTORY = (
    AssistantTurn(role="user", content=f"Review our payables {MARKER_PRIOR_USER}."),
    AssistantTurn(role="assistant", content=f"Opening balance noted {MARKER_PRIOR_ASST}."),
)

STANDALONE_DEFINITIONS = (
    ("What is EBITDA?", "en"),
    ("What is working capital?", "en"),
    ("ಕಾರ್ಯನಿರತ ಬಂಡವಾಳ ಎಂದರೇನು?", "kn"),
    ("EBITDA ಅಂದರೆ ಏನು?", "kn"),
)
EXPLICIT_BUSINESS_PROMPTS = (
    ("What is our current revenue?", "en"),
    ("Explain working capital using my business figures", "en"),
)
AMBIGUOUS_PROMPTS = (
    ("How does that look?", "en"),
    ("Tell me about it", "en"),
    ("Revenue?", "en"),
)


def _make_biz_a_context() -> AssistantContext:
    return AssistantContext(
        business_id=7101,
        legal_name="MARKER_BIZ_A_LEGAL_APEX_SYNTH",
        trade_name="MARKER_BIZ_A_TRADE_APEX_SYNTH",
        industry="Precision Fasteners",
        sub_industry="Industrial Bolts",
        business_type="Private Limited",
        location="MARKER_BIZ_A_LOC_HUBBALLI",
        employee_count="45",
        annual_revenue_inr=18_123_456,
        target_revenue_inr=30_000_000,
        overall_business_score=68,
        band="Established",
        dna=AssistantContextDna("growth_operator", "Growth Operator", 82),
        goals=("MARKER_BIZ_A_ID_7101",),
        scores=(
            AssistantContextScore(
                key="financial_readiness", title="Financial Readiness", score=72, level="Medium"
            ),
        ),
        recommendations=(
            AssistantContextRecommendation(
                id="MARKER_BIZ_A_REC_SUPPLIER",
                title="Diversify supplier base",
                category="supply_chain",
                priority="High",
                estimated_score_gain=10,
                estimated_roi=15000.0,
                estimated_timeline="2 months",
            ),
        ),
        rules=(
            AssistantContextRule(
                id="MARKER_BIZ_A_RULE_CONC",
                title="Single supplier concentration",
                category="risk",
                priority="High",
                estimated_impact=15,
                reason="Synthetic test rule",
            ),
        ),
        analytics_metrics=(
            AnalyticsMetric(
                metric_id="MARKER_BIZ_A_KPI_MARGIN",
                metric_name="Operating Margin",
                current_value=14.2,
                unit="%",
            ),
        ),
        report_summaries=(
            ReportSummary(
                report_id="MARKER_BIZ_A_REP_Q3",
                report_type="weekly_cash_review",
                generated_at="2026-12-18",
                executive_summary="Synthetic report mentioning MARKER_BIZ_A_INV_A101.",
            ),
        ),
        action_items=(
            AssistantContextActionItem(
                action_id="MARKER_BIZ_A_INV_A101",
                title="Follow up on synthetic invoice",
                status="open",
                priority="High",
                due_in_days=2,
            ),
        ),
    )


def _make_biz_b_context() -> AssistantContext:
    return AssistantContext(
        business_id=8202,
        legal_name="MARKER_BIZ_B_LEGAL_BHARAT_SYNTH",
        trade_name="MARKER_BIZ_B_TRADE_BHARAT_SYNTH",
        industry="Spice Processing",
        sub_industry="Export Grinding",
        business_type="LLP",
        location="MARKER_BIZ_B_LOC_MYSURU",
        employee_count="112",
        annual_revenue_inr=94_654_321,
        target_revenue_inr=120_000_000,
        overall_business_score=81,
        band="Strong",
        dna=AssistantContextDna("export_builder", "Export Builder", 89),
        goals=("MARKER_BIZ_B_ID_8202",),
        scores=(
            AssistantContextScore(
                key="financial_readiness", title="Financial Readiness", score=84, level="High"
            ),
        ),
        recommendations=(
            AssistantContextRecommendation(
                id="MARKER_BIZ_B_REC_EXPORT",
                title="Expand EU certification",
                category="export",
                priority="High",
                estimated_score_gain=9,
                estimated_roi=45000.0,
                estimated_timeline="3 months",
            ),
        ),
        rules=(
            AssistantContextRule(
                id="MARKER_BIZ_B_RULE_LIQ",
                title="Seasonal liquidity dip",
                category="risk",
                priority="Medium",
                estimated_impact=8,
                reason="Synthetic test rule B",
            ),
        ),
        analytics_metrics=(
            AnalyticsMetric(
                metric_id="MARKER_BIZ_B_KPI_DSO",
                metric_name="Days Sales Outstanding",
                current_value=38.0,
                unit="days",
            ),
        ),
        report_summaries=(
            ReportSummary(
                report_id="MARKER_BIZ_B_REP_Q3",
                report_type="weekly_cash_review",
                generated_at="2026-12-18",
                executive_summary="Synthetic report mentioning MARKER_BIZ_B_INV_B202.",
            ),
        ),
        action_items=(
            AssistantContextActionItem(
                action_id="MARKER_BIZ_B_INV_B202",
                title="Follow up on synthetic invoice B",
                status="open",
                priority="Medium",
                due_in_days=4,
            ),
        ),
    )


class _FakeContextBuilder:
    def __init__(self, ctx_map: dict[int, AssistantContext]) -> None:
        self._ctx_map = ctx_map
        self.active_owner_biz: dict[int, int] = {}

    def build(self, *, owner_id: int, user_prompt: str = "") -> AssistantContext:
        key = self.active_owner_biz.get(owner_id, owner_id)
        return self._ctx_map[key]


def _make_offline_openai_provider(
    captured_payloads: list[dict[str, Any]],
) -> OpenAICompatibleProvider:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET" and request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [{"id": "offline-test-model"}]})
        if request.method == "POST" and request.url.path.endswith("/chat/completions"):
            body = json.loads(request.content.decode("utf-8"))
            captured_payloads.append(body)
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "content": "Offline synthetic response for verification."
                            }
                        }
                    ]
                },
            )
        return httpx.Response(404, json={"error": "unexpected offline path"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    return OpenAICompatibleProvider(
        base_url="http://offline.invalid/v1",
        model="offline-test-model",
        api_key="test-offline-key-000",
        require_json=False,
        http_client=client,
    )


def _make_offline_ollama_provider(
    captured_payloads: list[dict[str, Any]],
) -> OllamaProvider:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET" and request.url.path.endswith("/api/tags"):
            return httpx.Response(200, json={"models": [{"name": "offline-ollama"}]})
        if request.method == "POST" and request.url.path.endswith("/api/generate"):
            body = json.loads(request.content.decode("utf-8"))
            captured_payloads.append(body)
            return httpx.Response(
                200,
                json={"response": "Offline synthetic ollama response."},
            )
        return httpx.Response(404, json={"error": "unexpected offline path"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    return OllamaProvider(
        base_url="http://offline-ollama.invalid",
        model="offline-ollama",
        http_client=client,
    )


class _SpyToolDispatcher:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def dispatch_with_plan(self, **kwargs: Any):
        self.calls.append(str(kwargs.get("owner_id")))
        from app.services.ai.reasoning.tool_selector import DispatchOutcome, ToolPlan

        return DispatchOutcome(
            plan=ToolPlan(required=(), optional=(), excluded=(), reason="spy"),
            results=(),
            envelopes=(),
            traces=(),
        )


def _marker_counts(blob: str, markers: tuple[str, ...]) -> dict[str, int]:
    return {m: blob.count(m) for m in markers}


def _assert_zero_markers(blob: str, markers: tuple[str, ...], *, label: str) -> None:
    hits = {m: c for m, c in _marker_counts(blob, markers).items() if c > 0}
    assert hits == {}, f"Unexpected private markers leaked in {label}: {hits}"


@pytest.mark.parametrize("mode", ["grounded", "open"])
@pytest.mark.parametrize("prompt,lang", STANDALONE_DEFINITIONS)
@pytest.mark.parametrize("with_history", [False, True])
def test_openai_compatible_standalone_definitions_exclude_all_private_markers(
    mode: str, prompt: str, lang: str, with_history: bool
) -> None:
    captured: list[dict[str, Any]] = []
    spy = _SpyToolDispatcher()
    provider = _make_offline_openai_provider(captured)
    service = AssistantProviderService(
        context_builder=_FakeContextBuilder({7101: _make_biz_a_context()}),
        provider_factory=ProviderFactory(),
        tool_dispatcher=spy,  # type: ignore[arg-type]
    )
    try:
        service.generate(
            owner_id=7101,
            user_prompt=prompt,
            history=PRIOR_HISTORY if with_history else (),
            mode=mode,  # type: ignore[arg-type]
            language=lang,
            provider=provider,
        )
    finally:
        provider.close()

    assert len(captured) == 1
    assert spy.calls == [], f"Unexpected business tool dispatch for standalone definition: {spy.calls}"

    outbound_blob = json.dumps(captured[0], ensure_ascii=False)
    _assert_zero_markers(outbound_blob, MARKERS_BIZ_A, label=f"openai/{mode}/{prompt}/hist={with_history}")
    _assert_zero_markers(outbound_blob, MARKERS_BIZ_B, label=f"openai/{mode}/{prompt}/hist={with_history}")
    _assert_zero_markers(
        outbound_blob, (MARKER_PRIOR_USER, MARKER_PRIOR_ASST), label=f"openai/{mode}/{prompt}/hist={with_history}"
    )
    assert "7101" not in outbound_blob
    assert "=== BUSINESS SNAPSHOT ===" not in outbound_blob
    assert "=== EVIDENCE REGISTRY" not in outbound_blob
    assert "CONVERSATION HISTORY" not in outbound_blob
    assert "educational or conceptual" in outbound_blob.lower()
    if lang == "kn":
        assert "KANNADA" in outbound_blob
    assert prompt in outbound_blob


@pytest.mark.parametrize("mode", ["grounded", "open"])
@pytest.mark.parametrize("prompt,lang", STANDALONE_DEFINITIONS)
def test_ollama_standalone_definitions_exclude_all_private_markers(
    mode: str, prompt: str, lang: str
) -> None:
    captured: list[dict[str, Any]] = []
    spy = _SpyToolDispatcher()
    provider = _make_offline_ollama_provider(captured)
    service = AssistantProviderService(
        context_builder=_FakeContextBuilder({7101: _make_biz_a_context()}),
        provider_factory=ProviderFactory(),
        tool_dispatcher=spy,  # type: ignore[arg-type]
    )
    try:
        service.generate(
            owner_id=7101,
            user_prompt=prompt,
            history=PRIOR_HISTORY,
            mode=mode,  # type: ignore[arg-type]
            language=lang,
            provider=provider,
        )
    finally:
        provider.close()

    assert len(captured) == 1
    assert spy.calls == []
    outbound_blob = json.dumps(captured[0], ensure_ascii=False)
    _assert_zero_markers(outbound_blob, MARKERS_BIZ_A, label=f"ollama/{mode}/{prompt}")
    _assert_zero_markers(outbound_blob, (MARKER_PRIOR_USER, MARKER_PRIOR_ASST), label=f"ollama/{mode}/{prompt}")
    assert "7101" not in outbound_blob
    assert "=== BUSINESS SNAPSHOT ===" not in outbound_blob
    assert "educational or conceptual" in outbound_blob.lower()
    if lang == "kn":
        assert "KANNADA" in outbound_blob


@pytest.mark.parametrize("mode", ["grounded", "open"])
@pytest.mark.parametrize("prompt,lang", EXPLICIT_BUSINESS_PROMPTS)
def test_explicit_business_prompt_includes_active_business_and_prior_turn_once(
    mode: str, prompt: str, lang: str
) -> None:
    captured_oai: list[dict[str, Any]] = []
    provider_oai = _make_offline_openai_provider(captured_oai)
    captured_ol: list[dict[str, Any]] = []
    provider_ol = _make_offline_ollama_provider(captured_ol)
    service = AssistantProviderService(
        context_builder=_FakeContextBuilder({7101: _make_biz_a_context()}),
        provider_factory=ProviderFactory(),
    )
    try:
        service.generate(
            owner_id=7101,
            user_prompt=prompt,
            history=PRIOR_HISTORY,
            mode=mode,  # type: ignore[arg-type]
            language=lang,
            provider=provider_oai,
        )
        service.generate(
            owner_id=7101,
            user_prompt=prompt,
            history=PRIOR_HISTORY,
            mode=mode,  # type: ignore[arg-type]
            language=lang,
            provider=provider_ol,
        )
    finally:
        provider_oai.close()
        provider_ol.close()

    oai_blob = json.dumps(captured_oai[0], ensure_ascii=False)
    ol_blob = json.dumps(captured_ol[0], ensure_ascii=False)

    # Active business A is present once in snapshot; business B is completely absent.
    for label, blob in (("openai", oai_blob), ("ollama", ol_blob)):
        assert "=== BUSINESS SNAPSHOT ===" in blob, label
        assert "MARKER_BIZ_A_LEGAL_APEX_SYNTH" in blob, label
        assert "18,123,456" in blob, label
        _assert_zero_markers(blob, MARKERS_BIZ_B, label=f"{label}/{mode}/{prompt}")
        assert blob.count(MARKER_PRIOR_USER) == 1, f"{label}/{mode}/{prompt}: expected 1 prior user turn, got {blob.count(MARKER_PRIOR_USER)}"
        assert blob.count(MARKER_PRIOR_ASST) == 1, f"{label}/{mode}/{prompt}: expected 1 prior assistant turn, got {blob.count(MARKER_PRIOR_ASST)}"

    # OpenAI-compatible carries prior turns as separate messages[], NOT duplicated in final user content.
    final_user_content = captured_oai[0]["messages"][-1]["content"]
    assert "CONVERSATION HISTORY" not in final_user_content
    assert MARKER_PRIOR_USER not in final_user_content
    assert MARKER_PRIOR_ASST not in final_user_content


@pytest.mark.parametrize("prompt,lang", AMBIGUOUS_PROMPTS)
def test_ambiguous_prompt_clarifies_without_leaking_private_context(prompt: str, lang: str) -> None:
    captured: list[dict[str, Any]] = []
    spy = _SpyToolDispatcher()
    provider = _make_offline_openai_provider(captured)
    service = AssistantProviderService(
        context_builder=_FakeContextBuilder({7101: _make_biz_a_context()}),
        provider_factory=ProviderFactory(),
        tool_dispatcher=spy,  # type: ignore[arg-type]
    )
    try:
        service.generate(
            owner_id=7101,
            user_prompt=prompt,
            history=PRIOR_HISTORY,
            mode="grounded",
            language=lang,
            provider=provider,
        )
    finally:
        provider.close()

    assert spy.calls == []
    blob = json.dumps(captured[0], ensure_ascii=False)
    _assert_zero_markers(blob, MARKERS_BIZ_A, label=f"ambiguous/{prompt}")
    _assert_zero_markers(blob, (MARKER_PRIOR_USER, MARKER_PRIOR_ASST), label=f"ambiguous/{prompt}")
    assert "clarif" in blob.lower()


@pytest.mark.parametrize("mode", ["grounded", "open"])
@pytest.mark.parametrize("prompt,lang", STANDALONE_DEFINITIONS)
def test_deterministic_fallback_standalone_definitions_exclude_private_markers(
    mode: str, prompt: str, lang: str
) -> None:
    service = AssistantProviderService(
        context_builder=_FakeContextBuilder({7101: _make_biz_a_context()}),
        provider_factory=ProviderFactory(),
    )
    resp = service.generate(
        owner_id=7101,
        user_prompt=prompt,
        history=PRIOR_HISTORY,
        mode=mode,  # type: ignore[arg-type]
        language=lang,
        provider=DeterministicFallbackProvider(),
    )
    assert resp.fallback_used is True
    assert resp.generation is not None
    assert resp.generation.generation_method == "deterministic"
    _assert_zero_markers(resp.body, MARKERS_BIZ_A, label=f"fallback/{mode}/{prompt}")
    _assert_zero_markers(resp.body, (MARKER_PRIOR_USER, MARKER_PRIOR_ASST), label=f"fallback/{mode}/{prompt}")
    assert "7101" not in resp.body
    assert "0/100" not in resp.body
    if resp.generation.grounded_payload:
        payload_blob = json.dumps(resp.generation.grounded_payload, ensure_ascii=False)
        _assert_zero_markers(payload_blob, MARKERS_BIZ_A, label=f"fallback-payload/{mode}/{prompt}")


def test_business_a_to_b_switch_blocks_cross_business_context_and_history() -> None:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    captured: list[dict[str, Any]] = []
    provider = _make_offline_openai_provider(captured)
    try:
        user = User(
            full_name="Switch Owner",
            email=f"switch_{uuid4().hex[:8]}@example.invalid",
            password_hash=hash_password("TestPass123!"),
            is_active=True,
        )
        db.add(user)
        db.flush()
        biz_a = Business(
            owner_id=user.id,
            legal_name="MARKER_BIZ_A_LEGAL_APEX_SYNTH",
            industry="Precision Fasteners",
            established_year=2020,
            annual_revenue=18_123_456.0,
            revenue_currency="INR",
        )
        biz_b = Business(
            owner_id=user.id,
            legal_name="MARKER_BIZ_B_LEGAL_BHARAT_SYNTH",
            industry="Spice Processing",
            established_year=2019,
            annual_revenue=94_654_321.0,
            revenue_currency="INR",
        )
        db.add_all([biz_a, biz_b])
        db.flush()
        user.active_business_id = biz_a.id
        db.commit()

        fake_cb = _FakeContextBuilder({biz_a.id: _make_biz_a_context(), biz_b.id: _make_biz_b_context()})
        fake_cb.active_owner_biz[user.id] = biz_a.id

        assistant_svc = AssistantProviderService(
            context_builder=fake_cb,
            provider_factory=ProviderFactory(),
        )
        # Monkeypatch factory.build to return our offline provider double.
        assistant_svc._factory = type(
            "_F", (), {"_settings": None, "build": lambda _self: provider}
        )()  # type: ignore[assignment]

        conv = ConversationService(ChatSessionRepository(db), assistant_service=assistant_svc)
        session = conv.create_session(owner_id=user.id, title="A session", business_id=biz_a.id)

        # Turn 1 on Business A — records prior finance turn marker in session A.
        conv.append_message(
            owner_id=user.id,
            session_id=session["id"],
            content=f"What is our current revenue? {MARKER_PRIOR_USER}",
            mode="grounded",
            active_business_id=biz_a.id,
        )
        assert len(captured) == 1
        blob_a = json.dumps(captured[0], ensure_ascii=False)
        assert "MARKER_BIZ_A_LEGAL_APEX_SYNTH" in blob_a
        _assert_zero_markers(blob_a, MARKERS_BIZ_B, label="turn1-biz-a")

        # Switch active business to B and attempt a write on the old A session.
        # Prompt 2 strengthens isolation: cross-business append MUST be refused
        # BEFORE the first write (ChatSessionNotFound), never mutating A or
        # sending a provider request for B on A's thread.
        from app.repositories.chat_session_repository import ChatSessionNotFound

        user.active_business_id = biz_b.id
        fake_cb.active_owner_biz[user.id] = biz_b.id
        db.commit()

        with pytest.raises(ChatSessionNotFound):
            conv.append_message(
                owner_id=user.id,
                session_id=session["id"],
                content="What is our current revenue?",
                mode="grounded",
                active_business_id=biz_b.id,
            )
        assert len(captured) == 1

        # Fresh Business B session receives ONLY B's context with zero A markers/history.
        session_b = conv.create_session(owner_id=user.id, title="B fresh", business_id=biz_b.id)
        conv.append_message(
            owner_id=user.id,
            session_id=session_b["id"],
            content="What is our current revenue?",
            mode="grounded",
            active_business_id=biz_b.id,
        )
        assert len(captured) == 2
        blob_b = json.dumps(captured[1], ensure_ascii=False)
        assert "MARKER_BIZ_B_LEGAL_BHARAT_SYNTH" in blob_b
        assert "94,654,321" in blob_b
        _assert_zero_markers(blob_b, MARKERS_BIZ_A, label="turn2-biz-b-fresh-session")
        _assert_zero_markers(blob_b, (MARKER_PRIOR_USER,), label="turn2-biz-b-fresh-session-history")

        # Standalone definition inside Business B session sends zero private markers or history.
        conv.append_message(
            owner_id=user.id,
            session_id=session_b["id"],
            content="What is EBITDA?",
            mode="open",
            active_business_id=biz_b.id,
        )
        assert len(captured) == 3
        blob_b_edu = json.dumps(captured[2], ensure_ascii=False)
        _assert_zero_markers(blob_b_edu, MARKERS_BIZ_A, label="turn3-biz-b-edu")
        _assert_zero_markers(blob_b_edu, MARKERS_BIZ_B, label="turn3-biz-b-edu")
        _assert_zero_markers(blob_b_edu, (MARKER_PRIOR_USER,), label="turn3-biz-b-edu-history")
    finally:
        provider.close()
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def test_weekly_cash_review_excludes_promise_and_r01_double_count() -> None:
    """Confirm cash review still excludes promised receipts and does not double-count earlier ₹12,000."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        user = User(
            full_name="Cash Check",
            email=f"cashcheck_{uuid4().hex[:8]}@example.invalid",
            password_hash=hash_password("TestPass123!"),
            is_active=True,
        )
        db.add(user)
        db.flush()
        biz = Business(
            owner_id=user.id,
            legal_name="Synthetic Cash Co",
            industry="Trading",
            established_year=2021,
            annual_revenue=0.0,
            revenue_currency="INR",
        )
        db.add(biz)
        db.flush()
        user.active_business_id = biz.id
        db.commit()

        svc = CashReviewService(db)
        fixtures = [
            (
                "OPENING_CASH",
                "opening_cash.csv",
                b"as_of_local,currency,balance,source_ref,basis\n"
                b"2026-12-14T09:00:00+05:30,INR,48000,OPEN-01,Owner confirmed. Includes R-01. No other movements assumed.\n",
            ),
            (
                "OPEN_BILLS",
                "invoice_register.csv",
                b"invoice_id,buyer_alias,invoice_date,due_date,gross_inr,review_state,next_step\n"
                b"A-101,Buyer A,2026-11-10,2026-12-10,36000,PROMISE_OPEN,Check Thursday receipt before follow-up\n"
                b"B-102,Buyer B,2026-11-08,2026-12-08,40000,DISPUTED,Resolve quantity dispute internally\n"
                b"C-103,Buyer C,2026-11-05,2026-12-05,28000,PAID_CLAIM_UNMATCHED,Check the receipt before contact\n",
            ),
            (
                "OBLIGATIONS",
                "obligations.csv",
                b"id,description,due_date,amount_inr,state\n"
                b"O-01,Supplier bill,2026-12-16,45000,CONFIRMED\n"
                b"O-02,Payroll total,2026-12-18,25000,CONFIRMED\n",
            ),
            (
                "CLEARED_ALLOCATIONS",
                "cleared_allocations.csv",
                b"receipt_id,invoice_id,received_date,allocated_inr,already_in_opening_balance\n"
                b"R-01,A-101,2026-12-11,12000,YES\n",
            ),
            (
                "PROMISES",
                "promises.csv",
                b"promise_id,invoice_id,promised_date,promised_inr,status\n"
                b"P-01,A-101,2026-12-17,24000,OPEN\n",
            ),
        ]
        for kind, fname, raw in fixtures:
            batch = svc.preview_import(
                business_id=biz.id,
                kind=kind,
                filename=fname,
                file_bytes=raw,
                actor_user_id=user.id,
            )
            assert batch.issues_json == [], f"Unexpected issues in {fname}: {batch.issues_json}"
            svc.confirm_import(
                business_id=biz.id,
                batch_id=batch.id,
                expected_version=batch.version,
                approver_user_id=user.id,
                idempotency_key=f"p1-{kind}",
            )

        base = svc.compute_weekly_review(
            business_id=biz.id,
            as_of_local="2026-12-14T09:00:00+05:30",
            horizon_days=7,
        )
        assert base["opening"] == "48000.00"
        assert base["projected_close"][4] == "-22000.00"
        assert base["first_gap"] == {"day": "2026-12-18", "amount": "22000.00"}
        assert base["promises_excluded"] == ["P-01"]
        assert "R-01" in base["opening_includes_receipts"]

        full = svc.compute_weekly_review(
            business_id=biz.id,
            as_of_local="2026-12-14T09:00:00+05:30",
            hypothetical_receipt={"invoice_ref": "A-101", "receipt_on": "2026-12-17", "amount_inr": "24000"},
        )
        assert full["projected_close"][4] == "2000.00"
        partial = svc.compute_weekly_review(
            business_id=biz.id,
            as_of_local="2026-12-14T09:00:00+05:30",
            hypothetical_receipt={"invoice_ref": "A-101", "receipt_on": "2026-12-17", "amount_inr": "10000"},
        )
        assert partial["projected_close"][4] == "-12000.00"
        late = svc.compute_weekly_review(
            business_id=biz.id,
            as_of_local="2026-12-14T09:00:00+05:30",
            hypothetical_receipt={"invoice_ref": "A-101", "receipt_on": "2026-12-19", "amount_inr": "24000"},
        )
        assert late["projected_close"][4] == "-22000.00"
        assert late["projected_close"][5] == "2000.00"
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()
