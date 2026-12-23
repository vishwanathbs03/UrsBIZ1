"""Prompt 2 regression tests (written fail-first where possible):

1. Full chat lifecycle isolation across Business A, Business B, and legacy business_id=NULL sessions:
   - List (`GET /api/v1/chat`) excludes other businesses and legacy NULL rows.
   - Detail (`GET /api/v1/chat/{id}`) refuses out-of-scope and legacy NULL reads.
   - Delete (`DELETE /api/v1/chat/{id}`) refuses out-of-scope and legacy NULL deletes; A & legacy stay intact.
   - Append (`POST /api/v1/chat/{id}/message`) refuses out-of-scope and legacy NULL writes BEFORE first write
     for BOTH the normal AI path AND the early weekly-cash assistant path. Never relabels session.business_id.
   - Switching A -> B -> A preserves A's stored thread untouched with zero B material.
   - Removed membership causes active-business access check to fail (never silently falls back to None).
   - Mixed-language Kannada/English standalone definitions vs explicit personalized business prompts.

2. Grounded mode EVIDENCE REGISTRY rendering:
   - Unranked `AssistantPromptBuilder.build()` renders `EVIDENCE REGISTRY` with `score_overall` and `68/100`.
   - Explicit `registry=` argument is stored and honored (never discarded).
   - Explicit empty `registry=EvidenceRegistry(empty_ctx)` does NOT leak full context evidence.
   - Empty context renders an explicit missing-evidence limitation without inventing IDs.
   - Standalone general definitions stay free of `EVIDENCE REGISTRY` and private markers.
   - Negative case: Business B's evidence never appears in Business A's grounded request.
"""
from __future__ import annotations

import json
from typing import Any
from uuid import uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.models.business import Business
from app.models.chat import ChatMessage, ChatSession
from app.models.collaboration import BusinessMember, MemberStatus
from app.models.user import User
from app.services.ai.providers.base import (
    AssistantContext,
    AssistantContextDna,
    AssistantContextScore,
    AssistantTurn,
)
from app.services.ai.providers.evidence_registry import EvidenceRegistry
from app.services.ai.providers.factory import ProviderFactory
from app.services.ai.providers.openai_compatible import OpenAICompatibleProvider
from app.services.ai.providers.prompt_builder import AssistantPromptBuilder
from app.services.ai.providers.service import AssistantProviderService
from app.utils.database import Base, get_db
from app.utils.security import create_access_token, hash_password


def _make_ctx(
    *,
    biz_id: int,
    legal_name: str,
    location: str,
    rev: int,
    score: int,
    band: str,
    score_key: str,
    score_title: str,
    score_val: int,
) -> AssistantContext:
    return AssistantContext(
        business_id=biz_id,
        legal_name=legal_name,
        industry="Textiles",
        location=location,
        business_type="Private Limited",
        employee_count=45,
        annual_revenue_inr=rev,
        target_revenue_inr=rev + 10_000_000,
        overall_business_score=score,
        band=band,
        dna=AssistantContextDna("growth_operator", "Growth Operator", 82),
        scores=(
            AssistantContextScore(
                key=score_key, title=score_title, score=score_val, level="Medium"
            ),
        ),
    )


def _offline_openai_provider(captured: list[dict[str, Any]]) -> OpenAICompatibleProvider:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET" and request.url.path.endswith("/models"):
            return httpx.Response(200, json={"data": [{"id": "offline-p2"}]})
        if request.method == "POST" and request.url.path.endswith("/chat/completions"):
            captured.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "Offline P2 answer."}}]},
            )
        return httpx.Response(404, json={"error": "not found"})

    return OpenAICompatibleProvider(
        base_url="http://offline-p2.invalid/v1",
        model="offline-p2",
        api_key="test-offline-key-p2",
        require_json=False,
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )


@pytest.fixture()
def isolated_chat_api():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def _override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    prev = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = _override_db
    client = TestClient(app)
    db = SessionLocal()
    try:
        yield client, db
    finally:
        db.close()
        if prev is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = prev
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def _auth_headers(user: User) -> dict[str, str]:
    tok = create_access_token(subject=str(user.id))
    return {"Authorization": f"Bearer {tok}"}


def test_full_chat_lifecycle_isolation_a_b_legacy_and_cash_path(isolated_chat_api) -> None:
    client, db = isolated_chat_api
    suffix = uuid4().hex[:6]
    user = User(
        full_name="Lifecycle Owner",
        email=f"life_{suffix}@example.com",
        password_hash=hash_password("TestPass123!"),
        is_active=True,
    )
    db.add(user)
    db.flush()
    biz_a = Business(
        owner_id=user.id,
        legal_name="MARKER_LIFE_A_LEGAL",
        industry="Fasteners",
        established_year=2020,
        annual_revenue=18_000_000.0,
        revenue_currency="INR",
    )
    biz_b = Business(
        owner_id=user.id,
        legal_name="MARKER_LIFE_B_LEGAL",
        industry="Spices",
        established_year=2019,
        annual_revenue=94_000_000.0,
        revenue_currency="INR",
    )
    db.add_all([biz_a, biz_b])
    db.flush()
    user.active_business_id = biz_a.id
    # Seed a legacy session with business_id=NULL and unique marker.
    legacy_sess = ChatSession(
        owner_id=user.id,
        business_id=None,
        title="MARKER_LEGACY_TITLE",
        summary="MARKER_LEGACY_SUMMARY",
        message_count=1,
    )
    db.add(legacy_sess)
    db.flush()
    db.add(
        ChatMessage(
            session_id=legacy_sess.id,
            user_id=user.id,
            role="user",
            content="MARKER_LEGACY_PRIOR_MSG",
        )
    )
    db.commit()
    hdrs = _auth_headers(user)

    # 1. Business A: create A session, send finance turn + follow-up.
    r_create_a = client.post("/api/v1/chat", json={"title": "MARKER_A_TITLE"}, headers=hdrs)
    assert r_create_a.status_code == 201
    sess_a_id = r_create_a.json()["id"]
    sess_a_row = db.query(ChatSession).filter(ChatSession.id == sess_a_id).one()
    assert sess_a_row.business_id == biz_a.id

    r_msg_a1 = client.post(
        f"/api/v1/chat/{sess_a_id}/message",
        json={"content": "What is our current revenue? MARKER_A_FIN_TURN", "mode": "grounded"},
        headers=hdrs,
    )
    assert r_msg_a1.status_code == 200
    assert "1.80 Cr" in r_msg_a1.json()["assistant_message"]["content"]
    assert "9.40 Cr" not in json.dumps(r_msg_a1.json())
    assert "MARKER_LIFE_B_LEGAL" not in json.dumps(r_msg_a1.json())

    # List on A includes A only — excludes legacy NULL row.
    list_a = client.get("/api/v1/chat", headers=hdrs)
    assert list_a.status_code == 200
    list_a_ids = [s["id"] for s in list_a.json()["sessions"]]
    assert sess_a_id in list_a_ids
    assert legacy_sess.id not in list_a_ids
    assert "MARKER_LEGACY_TITLE" not in json.dumps(list_a.json())

    # Legacy detail, delete, append (normal + cash) are refused inside A without mutating legacy row.
    assert client.get(f"/api/v1/chat/{legacy_sess.id}", headers=hdrs).status_code == 404
    assert client.delete(f"/api/v1/chat/{legacy_sess.id}", headers=hdrs).status_code == 404
    assert client.post(
        f"/api/v1/chat/{legacy_sess.id}/message",
        json={"content": "What is our current revenue?", "mode": "grounded"},
        headers=hdrs,
    ).status_code == 404
    assert client.post(
        f"/api/v1/chat/{legacy_sess.id}/message",
        json={"content": "What is our Friday cash gap?", "mode": "grounded"},
        headers=hdrs,
    ).status_code == 404
    db.expire_all()
    assert db.query(ChatMessage).filter(ChatMessage.session_id == legacy_sess.id).count() == 1
    assert db.query(ChatSession).filter(ChatSession.id == legacy_sess.id).one().business_id is None

    # 2. Switch active business to B.
    r_sw_b = client.patch("/api/v1/auth/me", json={"active_business_id": biz_b.id}, headers=hdrs)
    assert r_sw_b.status_code == 200, r_sw_b.text

    # List on B excludes A and legacy.
    list_b = client.get("/api/v1/chat", headers=hdrs)
    assert list_b.status_code == 200
    list_b_blob = json.dumps(list_b.json())
    assert "MARKER_A_TITLE" not in list_b_blob
    assert "MARKER_LEGACY_TITLE" not in list_b_blob
    assert "MARKER_A_FIN_TURN" not in list_b_blob
    assert sess_a_id not in [s["id"] for s in list_b.json()["sessions"]]
    assert legacy_sess.id not in [s["id"] for s in list_b.json()["sessions"]]

    # Detail, delete, normal append, and early cash append on A's session are refused while on B!
    assert client.get(f"/api/v1/chat/{sess_a_id}", headers=hdrs).status_code == 404
    assert client.delete(f"/api/v1/chat/{sess_a_id}", headers=hdrs).status_code == 404
    assert client.post(
        f"/api/v1/chat/{sess_a_id}/message",
        json={"content": "What is our current revenue? MARKER_B_MUST_NOT_WRITE_INTO_A", "mode": "grounded"},
        headers=hdrs,
    ).status_code == 404
    assert client.post(
        f"/api/v1/chat/{sess_a_id}/message",
        json={"content": "What is our Friday cash balance?", "mode": "grounded"},
        headers=hdrs,
    ).status_code == 404

    # Verify stored DB rows for A were NEVER mutated or relabeled.
    db.expire_all()
    sess_a_after = db.query(ChatSession).filter(ChatSession.id == sess_a_id).one()
    assert sess_a_after.business_id == biz_a.id
    msgs_a_after = db.query(ChatMessage).filter(ChatMessage.session_id == sess_a_id).all()
    assert len(msgs_a_after) == 2
    assert "MARKER_B_MUST_NOT_WRITE_INTO_A" not in " ".join(m.content for m in msgs_a_after)

    # Create fresh B session, send B turn (normal + standalone mixed-language definition).
    r_create_b = client.post("/api/v1/chat", json={"title": "MARKER_B_TITLE"}, headers=hdrs)
    assert r_create_b.status_code == 201
    sess_b_id = r_create_b.json()["id"]
    r_msg_b = client.post(
        f"/api/v1/chat/{sess_b_id}/message",
        json={"content": "What is our current revenue? MARKER_B_FIN_TURN", "mode": "grounded"},
        headers=hdrs,
    )
    assert r_msg_b.status_code == 200
    assert "9.40 Cr" in r_msg_b.json()["assistant_message"]["content"]
    assert "1.80 Cr" not in json.dumps(r_msg_b.json())
    assert "MARKER_LIFE_A_LEGAL" not in json.dumps(r_msg_b.json())
    assert "MARKER_A_FIN_TURN" not in json.dumps(r_msg_b.json())

    r_msg_b_mix = client.post(
        f"/api/v1/chat/{sess_b_id}/message",
        json={"content": "EBITDA ಅಂದರೆ ಏನು?", "mode": "open", "language": "kn"},
        headers=hdrs,
    )
    assert r_msg_b_mix.status_code == 200
    mix_body = r_msg_b_mix.json()["assistant_message"]["content"]
    assert "MARKER_LIFE_A_LEGAL" not in mix_body
    assert "MARKER_LIFE_B_LEGAL" not in mix_body

    # 3. Switch back to A and reload — A stays intact with zero B material.
    r_sw_a = client.patch("/api/v1/auth/me", json={"active_business_id": biz_a.id}, headers=hdrs)
    assert r_sw_a.status_code == 200
    get_a = client.get(f"/api/v1/chat/{sess_a_id}", headers=hdrs)
    assert get_a.status_code == 200
    get_a_blob = json.dumps(get_a.json())
    assert "MARKER_A_FIN_TURN" in get_a_blob
    assert "MARKER_B_TITLE" not in get_a_blob
    assert "MARKER_B_FIN_TURN" not in get_a_blob
    assert "MARKER_LIFE_B_LEGAL" not in get_a_blob
    assert "MARKER_LEGACY_PRIOR_MSG" not in get_a_blob


def test_revoked_membership_denies_chat_access(isolated_chat_api) -> None:
    client, db = isolated_chat_api
    suffix = uuid4().hex[:6]
    owner = User(
        full_name="Owner",
        email=f"own_{suffix}@example.invalid",
        password_hash=hash_password("TestPass123!"),
        is_active=True,
    )
    member = User(
        full_name="Member",
        email=f"mem_{suffix}@example.invalid",
        password_hash=hash_password("TestPass123!"),
        is_active=True,
    )
    db.add_all([owner, member])
    db.flush()
    biz = Business(
        owner_id=owner.id,
        legal_name="MARKER_SHARED_BIZ",
        industry="Trading",
        established_year=2021,
        annual_revenue=5_000_000.0,
        revenue_currency="INR",
    )
    db.add(biz)
    db.flush()
    membership = BusinessMember(
        business_id=biz.id,
        user_id=member.id,
        role="analyst",
        status=MemberStatus.ACTIVE.value,
    )
    db.add(membership)
    member.active_business_id = biz.id
    db.commit()

    mem_hdrs = _auth_headers(member)
    r_sess = client.post("/api/v1/chat", json={"title": "Member Thread"}, headers=mem_hdrs)
    assert r_sess.status_code == 201
    sid = r_sess.json()["id"]

    # Revoke membership — active_business_id still points to biz.id!
    membership.status = MemberStatus.REMOVED.value if hasattr(MemberStatus, "REMOVED") else "revoked"
    db.commit()

    assert client.get("/api/v1/chat", headers=mem_hdrs).status_code == 404
    assert client.get(f"/api/v1/chat/{sid}", headers=mem_hdrs).status_code == 404
    assert client.delete(f"/api/v1/chat/{sid}", headers=mem_hdrs).status_code == 404
    assert client.post(f"/api/v1/chat", json={"title": "Blocked"}, headers=mem_hdrs).status_code == 404
    assert client.post(
        f"/api/v1/chat/{sid}/message",
        json={"content": "What is our current revenue?", "mode": "grounded"},
        headers=mem_hdrs,
    ).status_code == 404


def test_grounded_evidence_registry_unranked_explicit_exclusion_and_isolation() -> None:
    biz_a = _make_ctx(
        biz_id=101,
        legal_name="Acme Textiles Pvt Ltd",
        location="Surat",
        rev=18_000_000,
        score=68,
        band="Established",
        score_key="financial_readiness",
        score_title="Financial Readiness",
        score_val=72,
    )
    biz_b = _make_ctx(
        biz_id=202,
        legal_name="MARKER_BIZ_B_PRIVATE",
        location="Mysuru",
        rev=95_000_000,
        score=91,
        band="Strong",
        score_key="export_readiness_b",
        score_title="Export Readiness B",
        score_val=93,
    )
    builder = AssistantPromptBuilder()

    # 1. Unranked grounded request renders EVIDENCE REGISTRY with score_overall & 68/100.
    req_unranked = builder.build(context=biz_a, user_prompt="What is my score?", mode="grounded")
    rendered_unranked = builder.render_user_message(req_unranked)
    assert "=== EVIDENCE REGISTRY" in rendered_unranked
    assert "score_overall" in rendered_unranked
    assert "68/100" in rendered_unranked
    assert "MARKER_BIZ_B_PRIVATE" not in rendered_unranked
    assert "export_readiness_b" not in rendered_unranked

    # 2. Explicit registry argument is honored (e.g. custom filtered registry).
    explicit_reg = EvidenceRegistry(biz_a)
    req_explicit = builder.build(
        context=biz_a, user_prompt="What is my score?", mode="grounded", registry=explicit_reg
    )
    rendered_explicit = builder.render_user_message(req_explicit)
    assert "=== EVIDENCE REGISTRY" in rendered_explicit
    assert "score_overall" in rendered_explicit
    assert "68/100" in rendered_explicit

    # 3. Explicit empty registry exclusion MUST NOT fall back to full context evidence.
    empty_ctx = AssistantContext(
        business_id=0,
        overall_business_score=0,
        band="",
        dna=AssistantContextDna("", "", 0),
    )
    req_excluded = builder.build(
        context=biz_a,
        user_prompt="What is my score?",
        mode="grounded",
        registry=EvidenceRegistry(empty_ctx),
    )
    rendered_excluded = builder.render_user_message(req_excluded)
    assert "=== EVIDENCE REGISTRY" in rendered_excluded
    reg_block = rendered_excluded.split("=== EVIDENCE REGISTRY", 1)[1].split(
        "=== END EVIDENCE REGISTRY ===", 1
    )[0]
    assert "score_overall" not in reg_block
    assert "financial_readiness" not in reg_block
    assert "no business evidence" in reg_block.lower()

    # 4. General definition stays free of EVIDENCE REGISTRY and private markers.
    req_edu = builder.build(
        context=biz_a,
        user_prompt="What is EBITDA?",
        mode="grounded",
        registry=explicit_reg,
        history=(AssistantTurn(role="user", content="MARKER_PRIOR_TURN"),),
    )
    rendered_edu = builder.render_user_message(req_edu)
    assert "EVIDENCE REGISTRY" not in rendered_edu
    assert "score_overall" not in rendered_edu
    assert "Acme Textiles" not in rendered_edu
    assert "MARKER_PRIOR_TURN" not in rendered_edu

    # 5. Offline OpenAI-compatible payload carries score_overall & 68/100 for A and zero B evidence.
    captured: list[dict[str, Any]] = []
    provider = _offline_openai_provider(captured)
    try:
        svc = AssistantProviderService(
            context_builder=type(
                "_CB", (), {"build": lambda _s, owner_id, user_prompt="": biz_a if owner_id == 101 else biz_b}
            )(),
            provider_factory=ProviderFactory(),
        )
        svc.generate(
            owner_id=101,
            user_prompt="What is my score?",
            mode="grounded",
            provider=provider,
        )
    finally:
        provider.close()
    assert len(captured) == 1
    blob = json.dumps(captured[0], ensure_ascii=False)
    assert "=== EVIDENCE REGISTRY" in blob
    assert "score_overall" in blob
    assert "68/100" in blob
    assert "MARKER_BIZ_B_PRIVATE" not in blob
    assert "export_readiness_b" not in blob
    assert "91/100" not in blob
