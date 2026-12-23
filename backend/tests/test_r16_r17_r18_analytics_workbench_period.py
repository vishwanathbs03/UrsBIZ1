"""Verification suite for Stage 06 (R16, R17, R18) analytics, workbench, and period baselines."""

from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.models.business import Business
from app.models.user import User
from app.schemas.data_provenance import FreshnessStatus, ModuleDomain
from app.schemas.decision_workbench import DecisionCreateRequest, DecisionEvaluateRequest
from app.schemas.sales import ColumnMapping
from app.schemas.what_if_scenario import ScenarioParameterIn
from app.services.data_integrity.freshness_engine import DataFreshnessEngine
from app.services.decision_workbench_service import BusinessDecisionService
from app.services.report_export_service import ReportExportService
from app.services.sales_service import SalesService
from app.services.what_if_scenario_service import WhatIfScenarioService
from app.utils.database import Base
from app.utils.security import hash_password


FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures" / "sales_checks"

STANDARD_MAPPING = ColumnMapping(
    transaction_date="transaction_date",
    product_name="product_name",
    quantity="quantity",
    unit_price="unit_price",
    total_amount="total_amount",
    customer_name="customer_name",
    customer_id=None,
    product_id="product_id",
    invoice_id="invoice_id",
)


@pytest.fixture()
def stage06_db() -> Session:
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def _mk_user_biz(db: Session, tag: str, annual_revenue: float = 0.0) -> tuple[User, Business]:
    u = User(
        full_name=f"Stage06 User {tag}",
        email=f"s06_{tag}_{uuid4().hex[:8]}@example.invalid",
        password_hash=hash_password("TestPass123!"),
        is_active=True,
    )
    db.add(u)
    db.flush()
    b = Business(
        owner_id=u.id,
        legal_name=f"Stage06 Traders {tag}",
        industry="Wholesale Trade",
        established_year=2020,
        employee_count=5,
        annual_revenue=annual_revenue,
        revenue_currency="INR",
    )
    db.add(b)
    db.flush()
    u.active_business_id = b.id
    db.commit()
    db.refresh(u)
    db.refresh(b)
    return u, b


def test_r16_orders_vs_lines_same_names_walkins_and_line_only(stage06_db: Session) -> None:
    """R16: S7 distinct invoices, 2-invoice repeat, same-name ID separation, walk-in exclusion, line-only."""
    # 1. Two invoices for 1 buyer -> repeat=1, repeat_rate=100%
    _, biz_rep = _mk_user_biz(stage06_db, "r16_rep")
    svc = SalesService(stage06_db)
    two_inv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,product_id,invoice_id\n"
        "2026-04-02,Bolt,2,50,100,BuyerA,S1,INV1\n"
        "2026-04-02,Nut,2,50,100,BuyerA,S2,INV1\n"
        "2026-04-10,Hinge,1,400,400,BuyerA,S3,INV2\n"
    ).encode("utf-8")
    svc.confirm_and_ingest(biz_rep.id, "two_inv.csv", two_inv, STANDARD_MAPPING)
    ins_rep = svc.get_customer_insights(biz_rep.id)
    assert ins_rep.total_customers == 1
    assert ins_rep.distinct_invoices == 2
    assert ins_rep.total_line_items == 3
    assert ins_rep.total_units_sold == 5.0
    assert ins_rep.repeat_customers == 1
    assert ins_rep.repeat_rate_pct == 100.0
    assert ins_rep.average_order_value == 300.0
    assert ins_rep.average_line_value == 200.0

    # 2. Two distinct buyers with same customer_name separated by customer_id
    _, biz_names = _mk_user_biz(stage06_db, "r16_same_name")
    same_name_csv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,customer_id,invoice_id\n"
        "2026-04-02,Bolt,1,100,100,Ravi,CUST-1,INV-A\n"
        "2026-04-03,Bolt,1,200,200,Ravi,CUST-2,INV-B\n"
    ).encode("utf-8")
    cid_map = STANDARD_MAPPING.model_copy(update={"product_id": None, "customer_id": "customer_id"})
    svc.confirm_and_ingest(biz_names.id, "same_name.csv", same_name_csv, cid_map)
    ins_names = svc.get_customer_insights(biz_names.id)
    assert ins_names.total_customers == 2
    assert ins_names.repeat_customers == 0
    assert {c.customer_id for c in ins_names.top_customers_by_revenue} == {"CUST-1", "CUST-2"}

    # 3. Unknown / walk-in buyers excluded from repeat-buyer stats.
    # Updated obsolete pre-Block-1 expectation (was == 0.0): when the denominator of
    # eligible identified purchasers is zero, repeat_rate_pct must be None with an
    # explicit unavailable reason rather than masquerading as a measured 0.0%.
    _, biz_walk = _mk_user_biz(stage06_db, "r16_walkin")
    walkin_csv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,invoice_id\n"
        "2026-04-02,Bolt,1,100,100,,W1\n"
        "2026-04-03,Nut,1,150,150,,W2\n"
    ).encode("utf-8")
    svc.confirm_and_ingest(biz_walk.id, "walkin.csv", walkin_csv, STANDARD_MAPPING.model_copy(update={"product_id": None}))
    ins_walk = svc.get_customer_insights(biz_walk.id)
    assert ins_walk.total_customers == 0
    assert ins_walk.eligible_buyers == 0
    assert ins_walk.repeat_customers == 0
    assert ins_walk.repeat_rate_pct is None
    assert ins_walk.repeat_rate_unavailable_reason == "no_eligible_identified_buyers"
    assert ins_walk.total_revenue == 250.0
    assert ins_walk.anonymous_walkin_transactions == 2
    assert ins_walk.anonymous_walkin_revenue == 250.0

    # 3b. Positive-denominator zero case: 2 identified buyers, 1 distinct invoice each -> numeric 0.0 (not None)
    _, biz_zero_rep = _mk_user_biz(stage06_db, "r16_pos_denom_zero")
    zero_rep_csv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,customer_id,invoice_id\n"
        "2026-04-02,Bolt,1,100,100,Alpha,CUST-A,Z1\n"
        "2026-04-03,Nut,1,200,200,Beta,CUST-B,Z2\n"
    ).encode("utf-8")
    svc.confirm_and_ingest(biz_zero_rep.id, "zero_rep.csv", zero_rep_csv, cid_map)
    ins_zero_rep = svc.get_customer_insights(biz_zero_rep.id)
    assert ins_zero_rep.total_customers == 2
    assert ins_zero_rep.eligible_buyers == 2
    assert ins_zero_rep.repeat_customers == 0
    assert ins_zero_rep.repeat_rate_pct == 0.0
    assert type(ins_zero_rep.repeat_rate_pct) is float
    assert ins_zero_rep.repeat_rate_unavailable_reason is None
    assert ins_zero_rep.total_revenue == 300.0

    # 4. Line-only data without invoice_id separates average_line_value from invoice_aov
    # and does NOT treat line items as separate orders or repeat purchases.
    _, biz_lines = _mk_user_biz(stage06_db, "r16_lines_only")
    line_only_csv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name\n"
        "2026-04-02,Bolt,1,100,100,Kiran\n"
        "2026-04-02,Nut,1,200,200,Kiran\n"
    ).encode("utf-8")
    line_map = STANDARD_MAPPING.model_copy(update={"product_id": None, "invoice_id": None})
    svc.confirm_and_ingest(biz_lines.id, "lines_only.csv", line_only_csv, line_map)
    ins_lines = svc.get_customer_insights(biz_lines.id)
    assert ins_lines.order_basis == "line_rows_no_invoice_id"
    assert ins_lines.distinct_invoices == 0
    assert ins_lines.eligible_buyers == 0
    assert ins_lines.repeat_customers == 0
    assert ins_lines.repeat_rate_pct is None
    assert ins_lines.repeat_rate_unavailable_reason == "insufficient_order_identity"
    assert ins_lines.order_identity_warning is not None
    assert ins_lines.top_customers_by_revenue[0].is_repeat is False
    assert ins_lines.top_customers_by_revenue[0].total_orders == 0
    assert ins_lines.invoice_aov is None
    assert ins_lines.uninvoiced_line_count == 2
    assert ins_lines.average_line_value == 150.0


def test_r17_decision_workbench_save_reopen_no_sales_repeat_and_failed_source(stage06_db: Session) -> None:
    """R17: S9 evaluate -> save -> reopen roundtrip, no-sales, nonzero repeat, failed source qualification."""
    # 1. No-sales business: never fabricates revenue/100 or fake AOV
    u_empty, b_empty = _mk_user_biz(stage06_db, "r17_empty", annual_revenue=0.0)
    dec_svc = BusinessDecisionService(stage06_db)
    empty_eval = dec_svc.evaluate_decision(
        business=b_empty,
        user=u_empty,
        req=DecisionEvaluateRequest(decision_type="offer_discount", objective="Test discount without sales"),
    )
    assert empty_eval.baseline_snapshot["has_sales_data"] is False
    assert empty_eval.baseline_snapshot["observed_revenue_inr"] is None
    assert empty_eval.baseline_snapshot["average_order_value_inr"] is None
    assert empty_eval.baseline_snapshot["data_freshness"] == "NO_SALES_DATA"
    assert len(empty_eval.baseline_snapshot["qualified_missing_fields"]) >= 3

    # 2. Save & reopen after S1 (and verify nonzero repeat case too)
    u_rep, b_rep = _mk_user_biz(stage06_db, "r17_rep")
    s_svc = SalesService(stage06_db)
    rep_csv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,invoice_id\n"
        "2026-04-02,Bolt,2,50,100,Buyer1,INV-1\n"
        "2026-04-05,Bolt,2,50,100,Buyer1,INV-2\n"
        "2026-04-06,Nut,4,50,200,Buyer2,INV-3\n"
    ).encode("utf-8")
    s_svc.confirm_and_ingest(b_rep.id, "rep.csv", rep_csv, STANDARD_MAPPING.model_copy(update={"product_id": None}))

    eval_rep = dec_svc.evaluate_decision(
        business=b_rep,
        user=u_rep,
        req=DecisionEvaluateRequest(decision_type="customer_focus", objective="Improve retention"),
    )
    assert eval_rep.baseline_snapshot["repeat_customer_rate_pct"] == 50.0  # NOT 5000.0
    assert eval_rep.baseline_snapshot["top_customer_concentration_pct"] == 50.0

    saved = dec_svc.save_decision(
        business=b_rep,
        user=u_rep,
        req=DecisionCreateRequest(
            decision_type="customer_focus",
            title="S9 Reopen Check",
            objective="Improve retention",
            baseline_snapshot=eval_rep.baseline_snapshot,
            options=eval_rep.options,
            selected_option_id=eval_rep.recommended_option_id,
            status="Decided",
        ),
    )
    reopened = dec_svc.get_decision(saved.id, b_rep, u_rep)
    assert reopened is not None
    assert reopened.baseline_snapshot["repeat_customer_rate_pct"] == 50.0
    assert reopened.baseline_snapshot["average_order_value_inr"] == round(400.0 / 3, 2)

    # 3. Failed source never swallows errors into silent defaults (no hardcoded health=65 or AOV=0)
    with patch.object(SalesService, "get_customer_insights", side_effect=RuntimeError("customer backend down")), patch(
        "app.services.decision_workbench_service.TwinService.compute", side_effect=RuntimeError("twin unavailable")
    ):
        degraded = dec_svc.evaluate_decision(
            business=b_rep,
            user=u_rep,
            req=DecisionEvaluateRequest(decision_type="offer_discount", objective="Degraded check"),
        )
    assert degraded.baseline_snapshot["data_source_status"] == "degraded"
    assert "customer_insights" in degraded.baseline_snapshot["source_errors"]
    assert "digital_twin" in degraded.baseline_snapshot["source_errors"]
    assert degraded.baseline_snapshot["average_order_value_inr"] is None
    assert degraded.baseline_snapshot["overall_health_score"] is None


def test_r18_period_preservation_gaps_zero_sales_full_year_and_freshness(stage06_db: Session) -> None:
    """R18: Partial months/gaps, zero sales + editable overrides, full-year export, real freshness, report period."""
    # 1. Partial month with gap (Jan 5 & Mar 20 = 75-day span) -> never treated as annual
    _, biz_gap = _mk_user_biz(stage06_db, "r18_gap", annual_revenue=0.0)
    s_svc = SalesService(stage06_db)
    gap_csv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,invoice_id\n"
        "2026-01-05,Bolt,10,50,500,Asha,G1\n"
        "2026-03-20,Nut,10,50,500,Bala,G2\n"
    ).encode("utf-8")
    s_svc.confirm_and_ingest(biz_gap.id, "gap.csv", gap_csv, STANDARD_MAPPING.model_copy(update={"product_id": None}))

    wi_svc = WhatIfScenarioService(stage06_db)
    sim_gap = wi_svc.simulate(
        business_id=biz_gap.id,
        owner_id=biz_gap.owner_id,
        title="Gap Check",
        params=ScenarioParameterIn(scenario_type="sales_drop", sales_volume_delta_pct=-10.0),
    )
    assert sim_gap.baseline_metrics["observed_revenue_inr"] == 1000.0
    assert sim_gap.baseline_metrics["annual_revenue_inr"] is None
    assert sim_gap.baseline_metrics["coverage_classification"] == "partial_period"
    assert sim_gap.baseline_metrics["period_start"] == "2026-01-05"
    assert sim_gap.baseline_metrics["period_end"] == "2026-03-20"
    assert sim_gap.baseline_metrics["is_hypothetical_run_rate"] is True

    # Report export carries observed period & partial warning
    rep_svc = ReportExportService(stage06_db)
    _f, r_sum, _t, r_prov, _cov = rep_svc._collect_sales_revenue_data(biz_gap, date(2026, 1, 1), date(2026, 12, 31))
    assert r_sum["observed_revenue_inr"] == 1000.0
    assert r_sum["period_start"] == "2026-01-05"
    assert r_sum["period_end"] == "2026-03-20"
    assert r_sum["coverage_classification"] == "partial_period"
    assert "2026-01-05" in r_prov.observation_window

    # 2. Zero sales + missing balances + explicit editable overrides
    _, biz_zero = _mk_user_biz(stage06_db, "r18_zero", annual_revenue=0.0)
    sim_zero = wi_svc.simulate(
        business_id=biz_zero.id,
        owner_id=biz_zero.owner_id,
        title="Zero Sales Override Check",
        params=ScenarioParameterIn(
            scenario_type="supplier_cost_increase",
            cogs_delta_pct=10.0,
            assumptions_overrides={
                "gross_margin_pct": 42.0,
                "cash_balance_inr": 250_000.0,
                "monthly_opex_inr": 40_000.0,
                "monthly_revenue_inr": 150_000.0,
            },
        ),
    )
    assert sim_zero.baseline_metrics["has_sales_data"] is False
    assert sim_zero.baseline_metrics["observed_revenue_inr"] is None
    assert sim_zero.baseline_metrics["gross_margin_pct"] == 42.0
    assert sim_zero.baseline_metrics["cash_balance_inr"] == 250_000.0
    assert sim_zero.baseline_metrics["monthly_opex_inr"] == 40_000.0
    assert sim_zero.baseline_metrics["monthly_revenue_inr"] == 150_000.0
    assert sim_zero.baseline_metrics["data_freshness"] == "UNAVAILABLE"

    # 3. Full-year export (Jan 1 to Dec 31) sets coverage_classification=full_year & genuine annual_revenue_inr
    _, biz_full = _mk_user_biz(stage06_db, "r18_full", annual_revenue=0.0)
    full_csv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,invoice_id\n"
        "2026-01-01,Bolt,100,100,10000,Asha,F1\n"
        "2026-12-31,Bolt,200,100,20000,Asha,F2\n"
    ).encode("utf-8")
    s_svc.confirm_and_ingest(biz_full.id, "full_year.csv", full_csv, STANDARD_MAPPING.model_copy(update={"product_id": None}))
    sim_full = wi_svc.simulate(
        business_id=biz_full.id,
        owner_id=biz_full.owner_id,
        title="Full Year Export",
        params=ScenarioParameterIn(scenario_type="sales_drop", sales_volume_delta_pct=-10.0),
    )
    assert sim_full.baseline_metrics["coverage_classification"] == "full_year"
    assert sim_full.baseline_metrics["observed_revenue_inr"] == 30_000.0
    assert sim_full.baseline_metrics["annual_revenue_inr"] == 30_000.0
    assert sim_full.baseline_metrics["is_hypothetical_run_rate"] is False

    # 4. DataFreshnessEngine evaluates actual dataset date vs reference date
    fe = DataFreshnessEngine()
    st_old, age_old, _ = fe.evaluate_freshness(
        ModuleDomain.SALES,
        "2020-01-01",
        reference_time=datetime(2026, 4, 15, tzinfo=timezone.utc),
    )
    assert st_old == FreshnessStatus.EXPIRED_OR_UNAVAILABLE
    assert age_old > 2000
