"""Block 1 acceptance regression suite.

Verifies:
  - S10 calculations: inclusive vs elapsed days, single-day coverage, no invented
    ₹100,000 / 20% repeat / 75% OpEx / 25% margin / 50% concentration baselines,
    confirmed zero sales & zero repeat preserved, unknown repeat stays None.
  - open_ended_bi_engine inclusive coverage & withheld monthly/annual labels for <28/<30 days.
  - S8 fresh business + repaired re-upload + idempotent replay reconciliation counts
    and separate malformed-data quality vs duplicate handling notes.
  - Cash math: ₹48,000 opening, ₹70,000 obligations, ₹10,000 new Thu receipt ->
    Friday closing balance = -12000.00, shortfall = 12000.00, A-101 open = 14000.00,
    prior R-01 (₹12,000) never double counted.
  - Non-owner ANALYST chat access (general + cash), denied FINANCIAL_APPROVE (403),
    removed member denied (404), legacy NULL session preserved and blocked (404).
  - EN & KN deterministic fallback contain zero unsupported ROI claims or model attribution.
"""
from __future__ import annotations

import io
import uuid
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.models.chat import ChatSession
from app.models.collaboration import BusinessMember, BusinessRole, MemberStatus
from app.models.user import User
from app.schemas.advanced_recommendations import ScenarioSimulationRequest
from app.schemas.recommendation_context import (
    BusinessProfileContext,
    CustomerAnalyticsContext,
    DemandForecastContext,
    HealthScoreContext,
    OperationalReadinessContext,
    ProductPerformanceContext,
    SalesIntelligenceContext,
    SchemeMatchingContext,
    UnifiedRecommendationContext,
)
from app.services.ai.providers.base import (
    AssistantContext,
    AssistantContextDna,
    AssistantContextRecommendation,
    AssistantRequest,
    DeterministicFallbackProvider,
)
from app.services.recommendations.open_ended_bi_engine import (
    _tool_calculate_business_metrics,
    _tool_get_sales_trends,
)
from app.services.recommendations.scenario_engine import ScenarioSimulationEngine
from app.utils.database import Base, get_db


def _make_ctx(
    *,
    has_sales: bool = False,
    rev: float = 0.0,
    elapsed_days: int = 0,
    inclusive_days: int = 0,
    annual: float | None = None,
    total_customers: int = 0,
    repeat_customers: int = 0,
    repeat_rate_pct: float | None = None,
    first_date: str | None = None,
    last_date: str | None = None,
    top_customers: list[dict] | None = None,
) -> UnifiedRecommendationContext:
    return UnifiedRecommendationContext(
        business_id=1,
        gathered_at="2026-04-05T00:00:00Z",
        profile=BusinessProfileContext(
            business_id=1,
            legal_name="S10 Synthetic Co",
            industry="Retail",
            annual_revenue=annual,
        ),
        health=HealthScoreContext(overall_score=50, grade="Fair"),
        sales=SalesIntelligenceContext(
            has_sales_data=has_sales,
            total_transactions=3 if has_sales else 0,
            total_revenue=rev,
            date_range_days=elapsed_days,
            inclusive_calendar_days=inclusive_days,
            first_transaction_date=first_date,
            latest_transaction_date=last_date,
        ),
        customers=CustomerAnalyticsContext(
            total_customers=total_customers,
            repeat_customers=repeat_customers,
            repeat_rate_pct=repeat_rate_pct,
            top_customers_by_revenue=top_customers or [],
        ),
        products=ProductPerformanceContext(),
        forecast=DemandForecastContext(),
        schemes=SchemeMatchingContext(),
        readiness=OperationalReadinessContext(),
    )


def test_s10_three_inclusive_days_exact_no_hidden_defaults():
    eng = ScenarioSimulationEngine()
    ctx = _make_ctx(
        has_sales=True,
        rev=600.0,
        elapsed_days=2,
        inclusive_days=3,
        total_customers=3,
        repeat_customers=0,
        repeat_rate_pct=0.0,
        first_date="2026-04-02",
        last_date="2026-04-04",
    )
    res = eng.simulate(ctx, ScenarioSimulationRequest(sales_growth_pct=10.0))
    assert res.status == "ok"
    assert res.is_partial_period is True
    assert res.elapsed_days == 2
    assert res.coverage_days_inclusive == 3
    assert res.baseline_revenue == 600.0
    assert res.projected_revenue == 660.0
    assert res.estimated_gross_profit_change is None

    by_name = {m.metric_name: m for m in res.metrics}
    rev_m = next(m for n, m in by_name.items() if "Observed Period Revenue" in n)
    assert rev_m.baseline_value == 600.0
    assert rev_m.projected_value == 660.0
    assert rev_m.delta_value == 60.0
    assert "not monthly/annual" in rev_m.metric_name.lower()

    rep_m = next(m for n, m in by_name.items() if "Repeat Customer" in n)
    assert rep_m.baseline_value == 0.0
    assert rep_m.projected_value == 0.0
    assert rep_m.status == "computed"

    opex_m = next(m for n, m in by_name.items() if "Operating Expenses" in n)
    assert opex_m.baseline_value is None
    assert opex_m.status == "missing_input"

    conc_m = next(m for n, m in by_name.items() if "Top-3" in n)
    assert conc_m.baseline_value is None
    assert conc_m.status == "missing_input"


def test_s10_single_date_and_missing_and_zero_and_unknown_repeat():
    eng = ScenarioSimulationEngine()

    single = eng.simulate(
        _make_ctx(has_sales=True, rev=300.0, elapsed_days=0, inclusive_days=1, first_date="2026-04-02", last_date="2026-04-02"),
        ScenarioSimulationRequest(sales_growth_pct=10.0),
    )
    assert single.elapsed_days == 0
    assert single.coverage_days_inclusive == 1
    assert single.baseline_revenue == 300.0
    assert single.projected_revenue == 330.0

    missing = eng.simulate(_make_ctx(has_sales=False, rev=0.0, annual=None), ScenarioSimulationRequest(sales_growth_pct=10.0))
    assert missing.status == "missing_inputs"
    assert missing.baseline_revenue is None
    assert missing.projected_revenue is None
    assert missing.estimated_gross_profit_change is None
    assert all(m.baseline_value is None for m in missing.metrics)

    zero_sales = eng.simulate(
        _make_ctx(has_sales=True, rev=0.0, elapsed_days=0, inclusive_days=1, annual=500000.0, total_customers=0, repeat_rate_pct=None),
        ScenarioSimulationRequest(sales_growth_pct=10.0),
    )
    assert zero_sales.baseline_revenue == 0.0
    assert zero_sales.projected_revenue == 0.0
    rep_m = next(m for m in zero_sales.metrics if "Repeat Customer" in m.metric_name)
    assert rep_m.baseline_value is None
    assert rep_m.status == "missing_input"


def test_bi_engine_uses_inclusive_days():
    short_ctx = _make_ctx(has_sales=True, rev=600.0, elapsed_days=2, inclusive_days=3)
    trends = _tool_get_sales_trends(short_ctx, {})
    assert trends["inclusive_calendar_days"] == 3
    assert trends["elapsed_days"] == 2
    assert trends["is_partial_period"] is True
    assert trends["average_monthly_revenue"] is None

    thirty_ctx = _make_ctx(has_sales=True, rev=3000.0, elapsed_days=29, inclusive_days=30)
    ann = _tool_calculate_business_metrics(thirty_ctx, {"metric": "annualized_revenue"})
    assert ann["metric"] == "annualized_revenue"
    assert ann["inputs"]["inclusive_calendar_days"] == 30
    assert ann["result"] == f"₹{(3000.0 / 30.0) * 365.25:,.0f}"


def test_fallback_en_and_kn_omit_ungrounded_roi_and_model_names():
    provider = DeterministicFallbackProvider()
    ctx = AssistantContext(
        business_id=1,
        legal_name="Demo Co",
        overall_business_score=60,
        band="Established",
        dna=AssistantContextDna(archetype_key="founder_led", archetype_title="Founder-led", match_score=70),
        recommendations=(
            AssistantContextRecommendation(
                id="r1",
                title="Improve catalog",
                priority="High",
                category="growth",
                estimated_roi=71.0,
                estimated_score_gain=5.0,
                estimated_timeline="30 days",
            ),
        ),
    )
    for lang in ("en", "kn"):
        req = AssistantRequest(user_prompt="Summarize my business", history=(), context=ctx, mode="grounded", language=lang)
        resp = provider.complete(req, reason="not_configured")
        assert resp.fallback_used is True
        assert "ROI ₹" not in resp.body
        low = resp.body.lower()
        assert "gemini-" not in low
        assert "llama3" not in low
        assert "gpt-" not in low


@pytest.fixture
def isolated_client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def _override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    client = TestClient(app)
    try:
        yield client, TestingSessionLocal
    finally:
        app.dependency_overrides.pop(get_db, None)
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def _register_and_login(client: TestClient, tag: str) -> tuple[dict, str]:
    email = f"{tag}_{uuid.uuid4().hex[:8]}@example.com"
    pw = "StrongPass123!"
    r = client.post("/api/v1/auth/register", json={"full_name": f"{tag} User", "email": email, "password": pw})
    assert r.status_code == 201, r.text
    l = client.post("/api/v1/auth/login", json={"email": email, "password": pw})
    assert l.status_code == 200, l.text
    return l.json()["user"], email


def test_s8_fresh_repaired_replay_and_cash_signs_and_analyst_rbac(isolated_client):
    client, SessionLocal = isolated_client

    # Owner registers and creates Business A
    owner_user, _ = _register_and_login(client, "owner")
    owner_cookies = dict(client.cookies)
    biz_a = client.post(
        "/api/v1/business/minimal",
        json={
            "legal_name": "Alpha Synthetic Traders",
            "industry": "Retail",
            "established_year": 2020,
            "employee_count": 5,
            "annual_revenue": 1200000,
            "revenue_currency": "INR",
        },
        cookies=owner_cookies,
    )
    assert biz_a.status_code == 201, biz_a.text
    biz_a_id = biz_a.json()["business"]["id"]

    # S8 fresh upload with 1 valid, 1 malformed bad qty, 1 duplicate row in same file
    s8_csv = (
        "transaction_date,invoice_id,product_name,quantity,unit_price,total_amount,customer_name\n"
        "2026-04-02,INV-1,Widget A,2,100,200,Buyer One\n"
        "2026-04-02,INV-1,Widget A,2,100,200,Buyer One\n"
        "2026-04-03,INV-2,Widget B,BAD,100,100,Buyer Two\n"
    )
    mapping = {
        "transaction_date": "transaction_date",
        "invoice_id": "invoice_id",
        "product_name": "product_name",
        "quantity": "quantity",
        "unit_price": "unit_price",
        "total_amount": "total_amount",
        "customer_name": "customer_name",
        "date_format": "YYYY-MM-DD",
    }

    def _upload(content: str, fname: str):
        prev = client.post(
            "/api/v1/sales/upload/preview",
            data={"date_format": "YYYY-MM-DD"},
            files={"file": (fname, io.BytesIO(content.encode("utf-8")), "text/csv")},
            cookies=owner_cookies,
        )
        assert prev.status_code == 200, prev.text
        m = {**mapping, "preview_hash": prev.json().get("file_hash")}
        import json as _json

        conf = client.post(
            "/api/v1/sales/upload/confirm",
            files={"file": (fname, io.BytesIO(content.encode("utf-8")), "text/csv")},
            data={"mapping": _json.dumps(m)},
            cookies=owner_cookies,
        )
        assert conf.status_code in (200, 201), conf.text
        return conf.json()

    u1 = _upload(s8_csv, "s8_fresh.csv")
    q1 = u1["quality_summary"]
    rec1 = q1["reconciliation"]
    assert rec1["accepted_counted_rows"] + rec1["duplicate_excluded_rows"] + rec1["held_for_review_rows"] + rec1["rejected_rows"] == rec1["total_source_rows"]
    assert rec1["duplicate_excluded_rows"] == 1
    assert rec1["rejected_rows"] == 1
    assert q1["malformed_data_quality_pct"] == 50.0  # 1 accepted / 2 non-duplicate rows
    assert "duplicate" in q1["duplicate_handling_note"].lower()

    # Repaired re-upload (fix INV-2 qty to 4, total 400 -> combined total ₹600)
    s8_fixed = (
        "transaction_date,invoice_id,product_name,quantity,unit_price,total_amount,customer_name\n"
        "2026-04-02,INV-1,Widget A,2,100,200,Buyer One\n"
        "2026-04-03,INV-2,Widget B,4,100,400,Buyer Two\n"
    )
    u2 = _upload(s8_fixed, "s8_repaired.csv")
    rec2 = u2["quality_summary"]["reconciliation"]
    assert rec2["accepted_counted_rows"] == 1
    assert rec2["duplicate_excluded_rows"] == 1
    assert u2["quality_summary"]["malformed_data_quality_pct"] == 100.0  # 0 malformed rows!

    sum_before = client.get("/api/v1/sales/summary", cookies=owner_cookies).json()
    assert sum_before["total_revenue"] == 600.0
    assert sum_before["inclusive_calendar_days"] == 2
    assert sum_before["elapsed_days"] == 1

    # Identical replay leaves revenue unchanged
    _upload(s8_fixed, "s8_replay.csv")
    sum_after = client.get("/api/v1/sales/summary", cookies=owner_cookies).json()
    assert sum_after["total_revenue"] == 600.0

    # Weekly cash math: ₹48k opening, ₹70k obligations, A-101 ₹36k gross with R-01 ₹12k in opening, +₹10k cleared Thu
    import json as _json

    def _cash_import(kind: str, csv_text: str):
        p = client.post(
            "/api/v1/finance/imports/preview",
            data={"kind": kind},
            files={"file": (f"{kind}.csv", io.BytesIO(csv_text.encode("utf-8")), "text/csv")},
            cookies=owner_cookies,
        )
        assert p.status_code == 200, p.text
        body = p.json()
        assert body["issues"] == [], body
        c = client.post(
            "/api/v1/finance/imports/confirm",
            json={"batch_id": body["batch_id"], "expected_version": body["version"]},
            headers={"Idempotency-Key": f"idem-{body['batch_id']}-{uuid.uuid4().hex[:6]}"},
            cookies=owner_cookies,
        )
        assert c.status_code == 200, c.text

    _cash_import(
        "OPENING_CASH",
        "as_of_local,currency,balance,source_ref,basis\n2026-12-14T09:00:00+05:30,INR,48000,OPEN-01,Owner confirmed. Includes R-01.\n",
    )
    _cash_import(
        "OPEN_BILLS",
        "invoice_id,buyer_alias,invoice_date,due_date,gross_inr,review_state,next_step\nA-101,Buyer A,2026-11-10,2026-12-10,36000,PROMISE_OPEN,Check receipt\n",
    )
    _cash_import(
        "OBLIGATIONS",
        "id,description,due_date,amount_inr,state\nO-01,Supplier bill,2026-12-16,45000,CONFIRMED\nO-02,Payroll total,2026-12-18,25000,CONFIRMED\n",
    )
    _cash_import(
        "CLEARED_ALLOCATIONS",
        "receipt_id,invoice_id,received_date,allocated_inr,already_in_opening_balance\nR-01,A-101,2026-12-11,12000,YES\n",
    )

    alloc = client.post(
        "/api/v1/finance/receipts/allocate",
        json={
            "receipt_ref": "R-02",
            "invoice_ref": "A-101",
            "received_date": "2026-12-17",
            "receipt_amount_inr": "10000.00",
            "allocated_amount_inr": "10000.00",
            "already_in_opening_balance": False,
        },
        headers={"Idempotency-Key": "idem-r02-a101"},
        cookies=owner_cookies,
    )
    assert alloc.status_code == 200, alloc.text
    assert alloc.json()["invoice_outstanding_inr"] == "14000.00"

    rev = client.get("/api/v1/finance/weekly-review?as_of_local=2026-12-14T09:00:00+05:30&horizon_days=7", cookies=owner_cookies)
    assert rev.status_code == 200, rev.text
    rj = rev.json()
    assert rj["projected_close"][4] == "-12000.00"
    assert rj["first_gap"]["amount"] == "12000.00"
    assert rj["first_gap"]["day"] == "2026-12-18"
    assert "R-01" in rj["opening_includes_receipts"]

    # Create a pending follow-up proposal as Owner
    prop = client.post(
        "/api/v1/finance/follow-ups/propose",
        json={"invoice_ref": "A-101", "draft_message": "Draft internal check"},
        cookies=owner_cookies,
    )
    assert prop.status_code == 200, prop.text
    approval_id = prop.json()["approval_id"]

    # Create legacy NULL chat session for owner — must stay blocked (404) & preserved
    with SessionLocal() as db:
        legacy = ChatSession(
            owner_id=owner_user["id"],
            business_id=None,
            title="Legacy Unassigned Thread",
            message_count=0,
            fallback_used=False,
        )
        db.add(legacy)
        db.commit()
        db.refresh(legacy)
        legacy_id = legacy.id

    assert client.get(f"/api/v1/chat/{legacy_id}", cookies=owner_cookies).status_code == 404
    with SessionLocal() as db:
        kept = db.get(ChatSession, legacy_id)
        assert kept is not None and kept.business_id is None

    # Register ANALYST and grant ANALYST membership on Business A
    client.cookies.clear()
    analyst_user, _ = _register_and_login(client, "analyst")
    analyst_cookies = dict(client.cookies)
    with SessionLocal() as db:
        db.add(
            BusinessMember(
                business_id=biz_a_id,
                user_id=analyst_user["id"],
                role=BusinessRole.ANALYST,
                status=MemberStatus.ACTIVE,
            )
        )
        u_row = db.get(User, analyst_user["id"])
        u_row.active_business_id = biz_a_id
        db.commit()

    # ANALYST can chat (general + cash) but cannot approve financial follow-ups (403)
    sess = client.post("/api/v1/chat", json={"title": "Analyst Session"}, cookies=analyst_cookies)
    assert sess.status_code == 201, sess.text
    sid = sess.json()["id"]

    g_msg = client.post(
        f"/api/v1/chat/{sid}/message",
        json={"content": "What is my business health?", "mode": "grounded", "language": "en"},
        cookies=analyst_cookies,
    )
    assert g_msg.status_code == 200, g_msg.text

    c_msg = client.post(
        f"/api/v1/chat/{sid}/message",
        json={"content": "Why is there a Friday shortfall?", "mode": "grounded", "language": "en"},
        cookies=analyst_cookies,
    )
    assert c_msg.status_code == 200, c_msg.text
    assert "12000.00" in c_msg.json()["assistant_message"]["content"]

    deny = client.post(
        f"/api/v1/finance/follow-ups/{approval_id}/transition",
        json={"action": "approve", "reason": "Analyst trying to approve"},
        cookies=analyst_cookies,
    )
    assert deny.status_code == 403, deny.text

    # Remove membership -> analyst immediately gets 404
    with SessionLocal() as db:
        m = db.query(BusinessMember).filter(BusinessMember.business_id == biz_a_id, BusinessMember.user_id == analyst_user["id"]).one()
        m.status = MemberStatus.REVOKED
        db.commit()

    after_revoke = client.post(
        f"/api/v1/chat/{sid}/message",
        json={"content": "Check again", "mode": "grounded", "language": "en"},
        cookies=analyst_cookies,
    )
    assert after_revoke.status_code == 404, after_revoke.text
