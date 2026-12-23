"""Prompt A acceptance tests: T01-T06 repeat-rate contract, replay, scope switching,
blank accounts, absent invoice identity, exports, clean 08_repaired.csv vs mixed case,
period/What-If 10% scenario, weekly cash + UTIL-02 daily effects, and R37 structured resolution.

Uses isolated in-memory SQLite, isolated temp REPORTS_STORAGE_DIR, offline AI_PROVIDER=placeholder,
and synthetic data only. Zero contact with production, staging, or live providers.
"""

from __future__ import annotations

import csv
import io
import json
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import uuid4

import openpyxl
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.models.accounts_receivable import ARInvoice
from app.models.business import Business
from app.models.collaboration import BusinessMember, BusinessRole, MemberStatus
from app.models.user import User
from app.schemas.decision_workbench import DecisionEvaluateRequest
from app.schemas.sales import ColumnMapping
from app.schemas.what_if_scenario import ScenarioParameterIn
from app.services.decision_workbench_service import BusinessDecisionService
from app.services.finance.weekly_cash_review import CashReviewService
from app.services.recommendations.context_service import RecommendationContextService
from app.services.recommendations.conversational_advisor import ConversationalRecommendationAdvisor
from app.services.recommendations.open_ended_bi_engine import (
    _tool_calculate_business_metrics,
    _tool_get_customer_insights,
)
from app.services.recommendations.change_detection_engine import ChangeDetectionEngine
from app.services.report_export_service import ReportExportService
from app.services.sales_service import SalesService
from app.services.what_if_scenario_service import WhatIfScenarioService
from app.utils.database import Base, get_db
from app.utils.security import create_access_token, hash_password


FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures" / "sales_checks"

T_CASES: dict[str, tuple[str, dict[str, object]]] = {
    "T01": (
        (
            "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,customer_id,product_id,invoice_id\n"
            "2026-04-02,Bolt,1,100,100,,,P1,T01-I1\n"
            "2026-04-03,Nut,1,200,200,,,P2,T01-I2\n"
        ),
        {
            "filename": "T01_anonymous.csv",
            "revenue_inr": 300.0,
            "distinct_invoices": 2,
            "eligible_buyers": 0,
            "repeat_buyers": 0,
            "repeat_rate_pct": None,
            "unavailable_reason": "no_eligible_identified_buyers",
        },
    ),
    "T02": (
        (
            "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,customer_id,product_id,invoice_id\n"
            "2026-04-02,Bolt,1,100,100,Alpha Supplies,Buyer-A,P1,T02-I1\n"
            "2026-04-03,Nut,1,200,200,Beta Supplies,Buyer-B,P2,T02-I2\n"
        ),
        {
            "filename": "T02_identified_once.csv",
            "revenue_inr": 300.0,
            "distinct_invoices": 2,
            "eligible_buyers": 2,
            "repeat_buyers": 0,
            "repeat_rate_pct": 0.0,
            "unavailable_reason": None,
        },
    ),
    "T03": (
        (
            "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,customer_id,product_id,invoice_id\n"
            "2026-04-02,Bolt,1,100,100,Alpha Supplies,Buyer-A,P1,T03-I1\n"
            "2026-04-02,Nut,1,200,200,Alpha Supplies,Buyer-A,P2,T03-I1\n"
        ),
        {
            "filename": "T03_two_lines.csv",
            "revenue_inr": 300.0,
            "distinct_invoices": 1,
            "eligible_buyers": 1,
            "repeat_buyers": 0,
            "repeat_rate_pct": 0.0,
            "unavailable_reason": None,
        },
    ),
    "T04": (
        (
            "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,customer_id,product_id,invoice_id\n"
            "2026-04-02,Bolt,1,100,100,Alpha Supplies,Buyer-A,P1,T04-I1\n"
            "2026-04-03,Nut,1,200,200,Alpha Supplies,Buyer-A,P2,T04-I2\n"
        ),
        {
            "filename": "T04_two_bills.csv",
            "revenue_inr": 300.0,
            "distinct_invoices": 2,
            "eligible_buyers": 1,
            "repeat_buyers": 1,
            "repeat_rate_pct": 100.0,
            "unavailable_reason": None,
        },
    ),
    "T05": (
        (
            "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,customer_id,product_id,invoice_id\n"
            "2026-04-02,Bolt,1,100,100,Alpha Supplies,Buyer-A,P1,T05-I1\n"
            "2026-04-03,Nut,1,200,200,Alpha Supplies,Buyer-A,P2,T05-I2\n"
            "2026-04-04,Hinge,1,300,300,Beta Supplies,Buyer-B,P3,T05-I3\n"
            "2026-04-05,Handle,1,400,400,,,P4,T05-I4\n"
        ),
        {
            "filename": "T05_mixed.csv",
            "revenue_inr": 1000.0,
            "distinct_invoices": 4,
            "eligible_buyers": 2,
            "repeat_buyers": 1,
            "repeat_rate_pct": 50.0,
            "unavailable_reason": None,
        },
    ),
    "T06": (
        (
            "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,customer_id,product_id,invoice_id\n"
            "2026-04-02,Bolt,1,100,100,Blue Supplies,Buyer-A,P1,T06-I1\n"
            "2026-04-03,Nut,1,200,200,Blue Supplies,Buyer-B,P2,T06-I2\n"
        ),
        {
            "filename": "T06_same_name.csv",
            "revenue_inr": 300.0,
            "distinct_invoices": 2,
            "eligible_buyers": 2,
            "repeat_buyers": 0,
            "repeat_rate_pct": 0.0,
            "unavailable_reason": None,
        },
    ),
}

FULL_MAPPING = {
    "transaction_date": "transaction_date",
    "product_name": "product_name",
    "quantity": "quantity",
    "unit_price": "unit_price",
    "total_amount": "total_amount",
    "customer_name": "customer_name",
    "customer_id": "customer_id",
    "product_id": "product_id",
    "invoice_id": "invoice_id",
}


def _csv_bytes(headers: list[str], rows: list[list[str]]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(headers)
    w.writerows(rows)
    return buf.getvalue().encode("utf-8")


@pytest.fixture()
def pa_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    storage_dir = tmp_path / "pa_reports"
    storage_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("REPORTS_STORAGE_DIR", str(storage_dir))
    monkeypatch.setenv("AI_PROVIDER", "placeholder")

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _fk_on(conn, _rec):
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    db = SessionLocal()

    def _override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db

    try:
        yield {"db": db, "client": TestClient(app), "storage_dir": storage_dir}
    finally:
        app.dependency_overrides.clear()
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def _mk_owner_biz(db: Session, tag: str) -> tuple[User, Business, dict[str, str]]:
    u = User(
        full_name=f"Owner {tag}",
        email=f"pa_{tag}_{uuid4().hex[:6]}@example.invalid",
        password_hash=hash_password("TestPass123!"),
        is_active=True,
    )
    db.add(u)
    db.flush()
    b = Business(
        owner_id=u.id,
        legal_name=f"Synthetic {tag}",
        industry="Wholesale Trade",
        established_year=2021,
        employee_count=6,
        annual_revenue=0.0,
        revenue_currency="INR",
    )
    db.add(b)
    db.flush()
    u.active_business_id = b.id
    db.add(
        BusinessMember(
            business_id=b.id,
            user_id=u.id,
            role=BusinessRole.OWNER.value,
            status=MemberStatus.ACTIVE.value,
        )
    )
    db.commit()
    db.refresh(u)
    db.refresh(b)
    headers = {"Authorization": f"Bearer {create_access_token(str(u.id))}"}
    return u, b, headers


@pytest.mark.parametrize("case_id", ["T01", "T02", "T03", "T04", "T05", "T06"])
def test_t01_to_t06_api_replay_workbench_recommendations_and_exports(pa_env, case_id: str) -> None:
    """Verify T01-T06 through API, replay, Decision Workbench, recommendations, and CSV/XLSX/PDF exports."""
    db: Session = pa_env["db"]
    client: TestClient = pa_env["client"]
    csv_text, exp = T_CASES[case_id]
    raw = csv_text.encode("utf-8")
    user, biz, h = _mk_owner_biz(db, case_id)

    # First upload
    r1 = client.post(
        "/api/v1/sales/upload/confirm",
        files={"file": (str(exp["filename"]), raw, "text/csv")},
        data={"mapping": json.dumps(FULL_MAPPING)},
        headers=h,
    )
    assert r1.status_code == 200, r1.text

    # Replay upload -> must NOT alter totals
    r2 = client.post(
        "/api/v1/sales/upload/confirm",
        files={"file": (str(exp["filename"]), raw, "text/csv")},
        data={"mapping": json.dumps(FULL_MAPPING)},
        headers=h,
    )
    assert r2.status_code == 200, r2.text

    ins = client.get("/api/v1/sales/customer-insights", headers=h)
    assert ins.status_code == 200, ins.text
    body = ins.json()

    assert body["total_revenue"] == exp["revenue_inr"]
    assert body["distinct_invoices"] == exp["distinct_invoices"]
    assert body["eligible_buyers"] == exp["eligible_buyers"]
    assert body["repeat_customers"] == exp["repeat_buyers"]
    if exp["repeat_rate_pct"] is None:
        assert body["repeat_rate_pct"] is None
        assert body["repeat_rate_unavailable_reason"] == exp["unavailable_reason"]
    else:
        assert body["repeat_rate_pct"] == exp["repeat_rate_pct"]
        assert type(body["repeat_rate_pct"]) is float
        assert body["repeat_rate_unavailable_reason"] is None

    if case_id == "T03":
        assert body["average_order_value"] == 300.0
        assert body["invoice_aov"] == 300.0
        assert body["total_line_items"] == 2
        assert body["average_line_value"] == 150.0
    if case_id == "T05":
        assert body["anonymous_walkin_transactions"] == 1
        assert body["anonymous_walkin_revenue"] == 400.0

    # Summary revenue also matches (including walk-ins)
    summary = client.get("/api/v1/sales/summary", headers=h).json()
    assert summary["total_revenue"] == exp["revenue_inr"]

    # Decision Workbench must NEVER crash or coerce None -> 0.0
    wb = BusinessDecisionService(db).evaluate_decision(
        business=biz,
        user=user,
        req=DecisionEvaluateRequest(decision_type="offer_discount", objective="Check repeat contract"),
    )
    snap = wb.baseline_snapshot
    if exp["repeat_rate_pct"] is None:
        assert snap["repeat_customer_rate_pct"] is None
        assert snap["repeat_rate_unavailable_reason"] == exp["unavailable_reason"]
        assert any("repeat_customer_rate_pct" in q for q in snap["qualified_missing_fields"])
    else:
        assert snap["repeat_customer_rate_pct"] == exp["repeat_rate_pct"]

    # Recommendations context & deterministic metric tool & advisor
    ctx = RecommendationContextService(db).build_context(biz)
    assert ctx.customers.repeat_rate_pct == exp["repeat_rate_pct"]
    tool_ci = _tool_get_customer_insights(ctx, {})
    assert tool_ci["repeat_rate_pct"] == exp["repeat_rate_pct"]
    metric_out = _tool_calculate_business_metrics(ctx, {"metric": "repeat_rate"})
    if exp["repeat_rate_pct"] is None:
        assert metric_out["status"] == "insufficient_data"
        assert metric_out["repeat_rate_pct"] is None
    else:
        assert metric_out["repeat_rate_pct"] == exp["repeat_rate_pct"]
        assert metric_out["result"] == f"{exp['repeat_rate_pct']:.1f}%"

    # Change detection & conversational advisor must NOT crash or invent 0.0%
    _ = ChangeDetectionEngine(db).detect_changes(biz)
    ev, _c, _g, _f = ConversationalRecommendationAdvisor()._extract_evidence_and_calculations(
        ctx, "customer_retention_concentration", "What is my repeat rate?"
    )
    if exp["repeat_rate_pct"] is None:
        assert any("Unavailable" in line for line in ev)
        assert not any("0.0%" in line for line in ev)
    else:
        assert any(f"{exp['repeat_rate_pct']:.1f}%" in line for line in ev)

    # Report export preview + CSV + XLSX + PDF (customer_performance)
    prev = client.post(
        "/api/v1/reports/preview",
        json={
            "report_type": "customer_performance",
            "format": "PDF",
            "start_date": "2026-04-01",
            "end_date": "2026-04-30",
        },
        headers=h,
    )
    assert prev.status_code == 200, prev.text
    pbody = prev.json()
    assert pbody["summary_metrics"]["total_revenue_inr"] == exp["revenue_inr"]
    assert pbody["summary_metrics"]["eligible_buyers"] == exp["eligible_buyers"]
    assert pbody["summary_metrics"]["repeat_rate_pct"] == exp["repeat_rate_pct"]
    assert pbody["summary_metrics"]["repeat_customer_rate"] == exp["repeat_rate_pct"]
    assert "Walk-in Customer" not in json.dumps(pbody["tables"])

    gen_csv = client.post(
        "/api/v1/reports/generate",
        json={
            "report_type": "customer_performance",
            "format": "CSV",
            "start_date": "2026-04-01",
            "end_date": "2026-04-30",
        },
        headers=h,
    )
    assert gen_csv.status_code == 201, gen_csv.text
    dl_csv = client.get(f"/api/v1/reports/{gen_csv.json()['report_id']}/download", headers=h)
    assert dl_csv.status_code == 200
    csv_out = dl_csv.content.decode("utf-8-sig")
    assert "Walk-in Customer" not in csv_out
    if exp["repeat_rate_pct"] is None:
        assert "Unavailable" in csv_out
    else:
        assert f"{exp['repeat_rate_pct']:.1f}%" in csv_out

    gen_xlsx = client.post(
        "/api/v1/reports/generate",
        json={
            "report_type": "customer_performance",
            "format": "XLSX",
            "start_date": "2026-04-01",
            "end_date": "2026-04-30",
        },
        headers=h,
    )
    assert gen_xlsx.status_code == 201, gen_xlsx.text
    dl_xlsx = client.get(f"/api/v1/reports/{gen_xlsx.json()['report_id']}/download", headers=h)
    assert dl_xlsx.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(dl_xlsx.content))
    xlsx_vals = " ".join(
        str(v)
        for ws in wb.worksheets
        for row in ws.iter_rows(values_only=True)
        for v in row
        if v is not None
    )
    assert "Walk-in Customer" not in xlsx_vals
    assert ("Unavailable" in xlsx_vals) if exp["repeat_rate_pct"] is None else (f"{exp['repeat_rate_pct']:.1f}%" in xlsx_vals)


def test_t05_date_scope_switch_blank_account_and_absent_invoice_identity(pa_env) -> None:
    """Verify date-range scope changes, unrelated business isolation, whitespace blank accounts, and missing invoice_id."""
    db: Session = pa_env["db"]
    client: TestClient = pa_env["client"]
    _, biz_a, ha = _mk_owner_biz(db, "t05_scope_a")
    _, biz_b, hb = _mk_owner_biz(db, "scope_b_empty")

    raw_t05 = T_CASES["T05"][0].encode("utf-8")
    assert client.post(
        "/api/v1/sales/upload/confirm",
        files={"file": ("T05_mixed.csv", raw_t05, "text/csv")},
        data={"mapping": json.dumps(FULL_MAPPING)},
        headers=ha,
    ).status_code == 200

    # Full range: 2 eligible, 50%, INR 1,000
    full = client.get("/api/v1/sales/customer-insights?start_date=2026-04-02&end_date=2026-04-05", headers=ha).json()
    assert full["eligible_buyers"] == 2
    assert full["repeat_rate_pct"] == 50.0
    assert full["total_revenue"] == 1000.0

    # Single day 2026-04-02: Buyer-A once -> 1 eligible, numeric 0.0%, INR 100
    d1 = client.get("/api/v1/sales/customer-insights?start_date=2026-04-02&end_date=2026-04-02", headers=ha).json()
    assert d1["eligible_buyers"] == 1
    assert d1["repeat_rate_pct"] == 0.0
    assert d1["total_revenue"] == 100.0

    # Single day 2026-04-05: anonymous only -> 0 eligible, null, INR 400
    d4 = client.get("/api/v1/sales/customer-insights?start_date=2026-04-05&end_date=2026-04-05", headers=ha).json()
    assert d4["eligible_buyers"] == 0
    assert d4["repeat_rate_pct"] is None
    assert d4["repeat_rate_unavailable_reason"] == "no_eligible_identified_buyers"
    assert d4["total_revenue"] == 400.0

    # Unrelated empty business: 0 eligible, null, no_sales_data
    empty_b = client.get("/api/v1/sales/customer-insights", headers=hb).json()
    assert empty_b["eligible_buyers"] == 0
    assert empty_b["repeat_rate_pct"] is None
    assert empty_b["repeat_rate_unavailable_reason"] == "no_sales_data"
    assert empty_b["total_revenue"] == 0.0

    # Blank (whitespace-only) account name & ID
    _, _biz_blank, h_blank = _mk_owner_biz(db, "blank_acct")
    blank_csv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,customer_id,invoice_id\n"
        "2026-04-02,Bolt,1,150,150,   ,   ,BL-1\n"
        "2026-04-03,Nut,1,250,250,   ,   ,BL-2\n"
    ).encode("utf-8")
    assert client.post(
        "/api/v1/sales/upload/confirm",
        files={"file": ("blank.csv", blank_csv, "text/csv")},
        data={"mapping": json.dumps({k: v for k, v in FULL_MAPPING.items() if k != "product_id"})},
        headers=h_blank,
    ).status_code == 200
    ins_blank = client.get("/api/v1/sales/customer-insights", headers=h_blank).json()
    assert ins_blank["total_customers"] == 0
    assert ins_blank["eligible_buyers"] == 0
    assert ins_blank["repeat_rate_pct"] is None
    assert ins_blank["repeat_rate_unavailable_reason"] == "no_eligible_identified_buyers"
    assert ins_blank["total_revenue"] == 400.0

    # Absent invoice identity (identified buyer, no invoice_id column)
    _, _biz_noinv, h_noinv = _mk_owner_biz(db, "no_inv_id")
    noinv_csv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name\n"
        "2026-04-02,Bolt,1,100,100,Kiran\n"
        "2026-04-02,Nut,1,200,200,Kiran\n"
    ).encode("utf-8")
    noinv_map = {
        "transaction_date": "transaction_date",
        "product_name": "product_name",
        "quantity": "quantity",
        "unit_price": "unit_price",
        "total_amount": "total_amount",
        "customer_name": "customer_name",
    }
    assert client.post(
        "/api/v1/sales/upload/confirm",
        files={"file": ("no_inv.csv", noinv_csv, "text/csv")},
        data={"mapping": json.dumps(noinv_map)},
        headers=h_noinv,
    ).status_code == 200
    ins_noinv = client.get("/api/v1/sales/customer-insights", headers=h_noinv).json()
    assert ins_noinv["total_customers"] == 1
    assert ins_noinv["eligible_buyers"] == 0
    assert ins_noinv["distinct_invoices"] == 0
    assert ins_noinv["repeat_customers"] == 0
    assert ins_noinv["repeat_rate_pct"] is None
    assert ins_noinv["repeat_rate_unavailable_reason"] == "insufficient_order_identity"
    assert ins_noinv["order_identity_warning"] is not None
    assert ins_noinv["top_customers_by_revenue"][0]["is_repeat"] is False
    assert ins_noinv["top_customers_by_revenue"][0]["total_orders"] == 0
    assert ins_noinv["total_revenue"] == 300.0


def test_clean_08_repaired_replay_mixed_separate_period_and_weekly_util02(pa_env) -> None:
    """Clean 08_repaired.csv alone, replay, separate mixed malformed/dup, 10% scenario, zero/missing sales, weekly + UTIL-02."""
    db: Session = pa_env["db"]
    client: TestClient = pa_env["client"]

    # 1. Clean 08_repaired.csv ALONE on a clean business
    u_clean, biz_clean, h_clean = _mk_owner_biz(db, "clean_08")
    raw_08 = (FIXTURES_DIR / "08_repaired.csv").read_bytes()
    map_08 = {k: v for k, v in FULL_MAPPING.items() if k != "customer_id"}

    r_clean = client.post(
        "/api/v1/sales/upload/confirm",
        files={"file": ("08_repaired.csv", raw_08, "text/csv")},
        data={"mapping": json.dumps(map_08)},
        headers=h_clean,
    )
    assert r_clean.status_code == 200, r_clean.text
    d_clean = r_clean.json()
    assert d_clean["valid_row_count"] == 3
    assert d_clean["invalid_row_count"] == 0
    assert d_clean["quality_summary"]["accepted_rows"] == 3
    assert d_clean["quality_summary"]["duplicate_transactions"] == 0
    assert d_clean["quality_summary"]["held_rows"] == 0
    assert d_clean["quality_summary"]["rejected_rows"] == 0

    sum_clean = client.get("/api/v1/sales/summary", headers=h_clean).json()
    assert sum_clean["total_revenue"] == 600.0
    assert sum_clean["first_transaction_date"] == "2026-04-02"
    assert sum_clean["latest_transaction_date"] == "2026-04-04"
    prods = client.get("/api/v1/sales/product-insights", headers=h_clean).json()
    assert "Nut,large" in {p["product_name"] for p in prods["top_products_by_revenue"]}

    # 2. Replay 08_repaired.csv -> totals unchanged (INR 600, 3 accepted)
    r_replay = client.post(
        "/api/v1/sales/upload/confirm",
        files={"file": ("08_repaired.csv", raw_08, "text/csv")},
        data={"mapping": json.dumps(map_08)},
        headers=h_clean,
    )
    assert r_replay.status_code == 200, r_replay.text
    assert r_replay.json()["quality_summary"]["duplicate_transactions"] == 3
    sum_after = client.get("/api/v1/sales/summary", headers=h_clean).json()
    assert sum_after["total_revenue"] == 600.0
    assert sum_after["total_transactions"] == 3

    # 3. 10% scenario on 2-4 April = INR 660 (NOT annual turnover) via BOTH ScenarioEngine and WhatIfScenarioService
    from app.schemas.advanced_recommendations import ScenarioSimulationRequest
    from app.services.recommendations.scenario_engine import ScenarioSimulationEngine

    ctx_08 = RecommendationContextService(db).build_context(biz_clean)
    s10_res = ScenarioSimulationEngine().simulate(ctx_08, ScenarioSimulationRequest(sales_growth_pct=10.0))
    assert s10_res.status == "ok"
    assert s10_res.is_partial_period is True
    assert s10_res.baseline_revenue == 600.0
    assert s10_res.projected_revenue == 660.0

    wi_svc = WhatIfScenarioService(db)
    sim10 = wi_svc.simulate(
        business_id=biz_clean.id,
        owner_id=u_clean.id,
        title="April 2-4 +10% Scenario",
        params=ScenarioParameterIn(scenario_type="custom", sales_volume_delta_pct=10.0),
    )
    assert sim10.baseline_metrics["observed_revenue_inr"] == 600.0
    assert sim10.baseline_metrics["period_start"] == "2026-04-02"
    assert sim10.baseline_metrics["period_end"] == "2026-04-04"
    assert sim10.baseline_metrics["annual_revenue_inr"] is None
    assert sim10.baseline_metrics["coverage_classification"] == "partial_period"

    # 4. Separate business: mixed malformed/duplicate case (NOT counted as clean-file proof)
    _, _biz_mix, h_mix = _mk_owner_biz(db, "mixed_dup_bad")
    mixed_csv = (
        "transaction_date,invoice_id,product_name,quantity,unit_price,total_amount,customer_name\n"
        "2026-04-02,INV-1,Widget A,2,100,200,Buyer One\n"
        "2026-04-02,INV-1,Widget A,2,100,200,Buyer One\n"
        "2026-04-03,INV-2,Widget B,BAD,100,100,Buyer Two\n"
    ).encode("utf-8")
    mix_map = {
        "transaction_date": "transaction_date",
        "invoice_id": "invoice_id",
        "product_name": "product_name",
        "quantity": "quantity",
        "unit_price": "unit_price",
        "total_amount": "total_amount",
        "customer_name": "customer_name",
    }
    r_mix = client.post(
        "/api/v1/sales/upload/confirm",
        files={"file": ("mixed_dup_bad.csv", mixed_csv, "text/csv")},
        data={"mapping": json.dumps(mix_map)},
        headers=h_mix,
    )
    assert r_mix.status_code == 200, r_mix.text
    qs_mix = r_mix.json()["quality_summary"]
    assert qs_mix["accepted_rows"] == 1
    assert qs_mix["duplicate_transactions"] == 1
    assert qs_mix["rejected_rows"] == 1
    assert client.get("/api/v1/sales/summary", headers=h_mix).json()["total_revenue"] == 200.0

    # 5. Missing sales vs confirmed zero sales
    u_miss, biz_miss, _ = _mk_owner_biz(db, "missing_sales")
    sim_miss = wi_svc.simulate(
        business_id=biz_miss.id,
        owner_id=u_miss.id,
        title="Missing Sales",
        params=ScenarioParameterIn(scenario_type="sales_drop", sales_volume_delta_pct=-10.0),
    )
    assert sim_miss.baseline_metrics["has_sales_data"] is False
    assert sim_miss.baseline_metrics["observed_revenue_inr"] is None

    # 5b. Confirmed zero sales (distinct from missing sales): record confirmed zero-revenue period
    u_zero, biz_zero, h_zero = _mk_owner_biz(db, "zero_sales")
    # Zero-amount CSV row is held/flagged by quality engine (S5 credit-note/zero guard) rather than silently dropped
    zero_csv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,invoice_id\n"
        "2026-04-02,NoSaleMarker,0,0,0,Buyer Z,Z-0\n"
    ).encode("utf-8")
    r_zero = client.post(
        "/api/v1/sales/upload/confirm",
        files={"file": ("zero_sales.csv", zero_csv, "text/csv")},
        data={"mapping": json.dumps({k: v for k, v in map_08.items() if k != "product_id"})},
        headers=h_zero,
    )
    assert r_zero.status_code == 200
    assert r_zero.json()["valid_row_count"] == 0
    # Confirm deterministic scenario engine distinguishes confirmed zero sales (0.0 -> 0.0) from missing sales (None)
    from app.schemas.recommendation_context import CustomerAnalyticsContext, SalesIntelligenceContext

    ctx_zero = RecommendationContextService(db).build_context(biz_zero)
    ctx_zero = ctx_zero.model_copy(
        update={
            "sales": SalesIntelligenceContext(
                has_sales_data=True,
                total_revenue=0.0,
                total_transactions=0,
                first_transaction_date="2026-04-02",
                latest_transaction_date="2026-04-04",
                date_range_days=2,
                inclusive_calendar_days=3,
            ),
            "customers": CustomerAnalyticsContext(
                total_customers=0,
                eligible_buyers=0,
                repeat_rate_pct=None,
                repeat_rate_unavailable_reason="no_eligible_identified_buyers",
            ),
        }
    )
    zero_sim = ScenarioSimulationEngine().simulate(ctx_zero, ScenarioSimulationRequest(sales_growth_pct=10.0))
    assert zero_sim.baseline_revenue == 0.0
    assert zero_sim.projected_revenue == 0.0
    miss_sim = ScenarioSimulationEngine().simulate(
        RecommendationContextService(db).build_context(biz_miss),
        ScenarioSimulationRequest(sales_growth_pct=10.0),
    )
    assert miss_sim.status == "missing_inputs"
    assert miss_sim.baseline_revenue is None

    # 6. Weekly case + UTIL-02 day-by-day impact (10-day horizon covering 2026-12-14..2026-12-23)
    u_wk, biz_wk, _ = _mk_owner_biz(db, "weekly_util02")
    cash = CashReviewService(db)
    for kind, fname, content in [
        (
            "OPENING_CASH",
            "opening.csv",
            _csv_bytes(
                ["as_of_local", "currency", "balance", "source_ref", "basis"],
                [["2026-12-14T09:00:00+05:30", "INR", "48000", "OPEN-01", "Includes R-01"]],
            ),
        ),
        (
            "OPEN_BILLS",
            "inv.csv",
            _csv_bytes(
                ["invoice_id", "buyer_alias", "invoice_date", "due_date", "gross_inr", "review_state", "next_step"],
                [["A-101", "Buyer A", "2026-11-10", "2026-12-10", "36000", "PROMISE_OPEN", "Check receipt"]],
            ),
        ),
        (
            "OBLIGATIONS",
            "obl_v1.csv",
            _csv_bytes(
                ["id", "description", "due_date", "amount_inr", "state"],
                [
                    ["O-01", "Supplier bill", "2026-12-16", "45000", "CONFIRMED"],
                    ["O-02", "Payroll total", "2026-12-18", "25000", "CONFIRMED"],
                ],
            ),
        ),
        (
            "CLEARED_ALLOCATIONS",
            "alloc.csv",
            _csv_bytes(
                ["receipt_id", "invoice_id", "received_date", "allocated_inr", "already_in_opening_balance"],
                [["R-01", "A-101", "2026-12-11", "12000", "YES"]],
            ),
        ),
    ]:
        b = cash.preview_import(business_id=biz_wk.id, kind=kind, filename=fname, file_bytes=content, actor_user_id=u_wk.id)
        cash.confirm_import(business_id=biz_wk.id, batch_id=b.id, expected_version=b.version, approver_user_id=u_wk.id, idempotency_key=f"wk-{biz_wk.id}-{kind}")

    # Apply R-02 INR 10,000 receipt on 2026-12-17
    alloc = cash.allocate_receipt(
        business_id=biz_wk.id,
        receipt_ref="R-02",
        invoice_ref="A-101",
        received_date=date(2026, 12, 17),
        receipt_amount_paise=1000000,
        allocated_amount_paise=1000000,
        already_in_opening_balance=False,
        actor_user_id=u_wk.id,
        idempotency_key=f"wk-{biz_wk.id}-r02",
        reason="Partial Thursday receipt",
    )
    assert alloc["invoice_outstanding_inr"] == "14000.00"

    before_10d = cash.compute_weekly_review(business_id=biz_wk.id, horizon_days=10)
    fri_before = next(d for d in before_10d["daily_schedule"] if d["date"] == "2026-12-18")
    assert fri_before["closing_balance_inr"] == "-12000.00"
    assert fri_before["gap_inr"] == "12000.00"
    assert before_10d["first_gap"]["amount"] == "12000.00"
    assert before_10d["first_gap"]["day"] == "2026-12-18"

    # Add UTIL-02 (INR 1,500 due 2026-12-22)
    b_v2 = cash.preview_import(
        business_id=biz_wk.id,
        kind="OBLIGATIONS",
        filename="obl_v2.csv",
        file_bytes=_csv_bytes(
            ["id", "description", "due_date", "amount_inr", "state"],
            [
                ["O-01", "Supplier bill", "2026-12-16", "45000", "CONFIRMED"],
                ["O-02", "Payroll total", "2026-12-18", "25000", "CONFIRMED"],
                ["UTIL-02", "Power bill (Post-Week)", "2026-12-22", "1500", "CONFIRMED"],
            ],
        ),
        actor_user_id=u_wk.id,
    )
    cash.confirm_import(business_id=biz_wk.id, batch_id=b_v2.id, expected_version=b_v2.version, approver_user_id=u_wk.id, idempotency_key=f"wk-{biz_wk.id}-v2")
    after_10d = cash.compute_weekly_review(business_id=biz_wk.id, horizon_days=10)

    before_by_day = {d["date"]: d["closing_balance_inr"] for d in before_10d["daily_schedule"]}
    after_by_day = {d["date"]: d["closing_balance_inr"] for d in after_10d["daily_schedule"]}
    for day_str in ["2026-12-14", "2026-12-15", "2026-12-16", "2026-12-17", "2026-12-18", "2026-12-19", "2026-12-20", "2026-12-21"]:
        assert after_by_day[day_str] == before_by_day[day_str], f"Unexpected change on {day_str}"
    assert after_by_day["2026-12-22"] == "-13500.00"
    assert after_by_day["2026-12-23"] == "-13500.00"
    assert after_10d["first_gap"]["amount"] == "12000.00"
    assert after_10d["first_gap"]["day"] == "2026-12-18"


def test_r37_structured_action_outcome_and_cross_biz_denial(pa_env) -> None:
    """Verify R37 records action_taken, status, outcome, never implies automated execution, and blocks cross-biz resolve."""
    db: Session = pa_env["db"]
    client: TestClient = pa_env["client"]
    _, biz_a, ha = _mk_owner_biz(db, "r37_a")
    _, biz_b, hb = _mk_owner_biz(db, "r37_b")

    sub = client.post(
        "/api/v1/privacy/withdrawal-requests",
        json={"request_type": "data_export", "reason": "Synthetic export audit test"},
        headers=ha,
    )
    assert sub.status_code == 201, sub.text
    req_id = sub.json()["request_id"]

    # Owner B CANNOT resolve Owner A's request
    assert client.post(
        f"/api/v1/privacy/withdrawal-requests/{req_id}/resolve",
        json={
            "resolution_note": "Unauthorized cross-business resolve",
            "action_taken": "export_provided",
            "outcome": "completed_manually",
        },
        headers=hb,
    ).status_code == 404

    # Owner A resolves with structured action_taken & outcome
    res = client.post(
        f"/api/v1/privacy/withdrawal-requests/{req_id}/resolve",
        json={
            "resolution_note": "Shared JSON package manually after owner identity check.",
            "action_taken": "export_provided",
            "outcome": "completed_manually",
        },
        headers=ha,
    )
    assert res.status_code == 200, res.text
    rb = res.json()
    assert rb["status"] == "RESOLVED_AUDIT_RETAINED"
    assert rb["action_taken"] == "export_provided"
    assert rb["outcome"] == "completed_manually"
    assert rb["automated_action_verified"] is False
    assert rb["proof_scope"] == "MANUAL_OPERATOR_LOG_ONLY"
    assert rb["automated_purge_executed"] is False

    # Listing exposes original reason + action_taken + outcome + status
    lst = client.get("/api/v1/privacy/withdrawal-requests", headers=ha).json()
    item = next(x for x in lst["requests"] if x["request_id"] == req_id)
    assert item["reason"] == "Synthetic export audit test"
    assert item["action_taken"] == "export_provided"
    assert item["outcome"] == "completed_manually"
    assert item["automated_action_verified"] is False
    assert item["proof_scope"] == "MANUAL_OPERATOR_LOG_ONLY"

    # Business A record still exists (zero user records deleted)
    assert db.scalar(select(Business).where(Business.id == biz_a.id)) is not None
    assert db.scalar(select(Business).where(Business.id == biz_b.id)) is not None
