"""R03 reproducible regression suite for UrsBiz Execution Kit S1-S11.

Note:
- All fixtures in ``tests/fixtures/sales_checks`` are preserved byte-for-byte.
- Uses an isolated in-memory / tmp_path SQLite session per test; never touches
  real databases or production configuration.
- Added in R03 before product fixes (expected failing tests demonstrate defects
  S2, S3, S5, S6, S7, S9, S10, S11 while S1, S4, S8 serve as controls).
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.models.business import Business
from app.models.user import User
from app.schemas.decision_workbench import DecisionEvaluateRequest
from app.schemas.sales import ColumnMapping
from app.schemas.what_if_scenario import ScenarioParameterIn
from app.services.decision_workbench_service import BusinessDecisionService
from app.services.sales_service import SalesService
from app.services.what_if_scenario_service import WhatIfScenarioService
from app.utils.database import Base
from app.utils.security import hash_password

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures" / "sales_checks"
S11_TEMPLATE = Path(__file__).resolve().parents[2] / "docs" / "pilot" / "sales_upload_template.csv"

STANDARD_MAPPING = ColumnMapping(
    transaction_date="transaction_date",
    product_name="product_name",
    quantity="quantity",
    unit_price="unit_price",
    total_amount="total_amount",
    customer_name="customer_name",
    product_id="product_id",
    invoice_id="invoice_id",
)


@pytest.fixture()
def isolated_db() -> Session:
    """Create a fresh disposable in-memory SQLite database per test."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def _create_user_and_business(db: Session, tag: str) -> tuple[User, Business]:
    user = User(
        full_name=f"Kit User {tag}",
        email=f"kit_{tag}_{uuid4().hex[:8]}@example.invalid",
        password_hash=hash_password("SynthPass123!"),
        is_active=True,
    )
    db.add(user)
    db.flush()

    business = Business(
        owner_id=user.id,
        legal_name=f"Synthetic Traders {tag}",
        trade_name=f"Synth {tag}",
        industry="Wholesale Trade",
        established_year=2021,
        employee_count=6,
        annual_revenue=0.0,
        revenue_currency="INR",
        city="Tumakuru",
        state_region="Karnataka",
        country="IN",
    )
    db.add(business)
    db.flush()
    user.active_business_id = business.id
    db.commit()
    db.refresh(user)
    db.refresh(business)
    return user, business


def test_s1_clean_control(isolated_db: Session) -> None:
    """S1: 01_control.csv yields 3 rows, 3 invoices, INR 600, 2026-04-02..2026-04-04."""
    _, biz = _create_user_and_business(isolated_db, "s1")
    svc = SalesService(isolated_db)
    raw = (FIXTURES_DIR / "01_control.csv").read_bytes()

    resp = svc.confirm_and_ingest(biz.id, "01_control.csv", raw, STANDARD_MAPPING)
    summary = svc.get_summary(biz.id)

    assert resp.status == "processed"
    assert resp.valid_row_count == 3
    assert summary.total_transactions == 3
    assert summary.total_revenue == 600.0
    assert summary.first_transaction_date == "2026-04-02"
    assert summary.latest_transaction_date == "2026-04-04"


def test_s2_extra_comma_never_silently_dropped(isolated_db: Session) -> None:
    """S2: 02_extra_comma.csv must surface all 3 source rows or reject batch, never mark INR 400 complete."""
    _, biz = _create_user_and_business(isolated_db, "s2")
    svc = SalesService(isolated_db)
    raw = (FIXTURES_DIR / "02_extra_comma.csv").read_bytes()

    # Byte-for-byte check on deliberate malformed fixture
    assert b"2026-04-03,Nut,large,4,50,200,B,S2,INV2" in raw

    try:
        resp = svc.confirm_and_ingest(biz.id, "02_extra_comma.csv", raw, STANDARD_MAPPING)
    except Exception:
        # Raising a clear batch failure (instead of silent skip) satisfies S2
        return

    assert resp.row_count == 3
    assert resp.status != "processed"
    assert resp.quality_summary.quality_score < 100.0


def test_s3_day_month_convention_resolves_to_april_2(isolated_db: Session) -> None:
    """S3: 03_day_month.csv with DD/MM/YYYY selection resolves 02/04/2026 to 2026-04-02."""
    _, biz = _create_user_and_business(isolated_db, "s3")
    svc = SalesService(isolated_db)
    raw = (FIXTURES_DIR / "03_day_month.csv").read_bytes()

    # Require explicit date convention support on ColumnMapping / ingestion
    assert "date_format" in ColumnMapping.model_fields, "ColumnMapping lacks date_format convention field"
    mapping = STANDARD_MAPPING.model_copy(update={"date_format": "DD/MM/YYYY"})
    svc.confirm_and_ingest(biz.id, "03_day_month.csv", raw, mapping)
    summary = svc.get_summary(biz.id)

    assert summary.first_transaction_date == "2026-04-02"
    assert summary.latest_transaction_date == "2026-04-03"


def test_s4_exact_replay_counts_one_sale(isolated_db: Session) -> None:
    """S4: 04_repeat.csv and identical replay count only one INR 100 sale."""
    _, biz = _create_user_and_business(isolated_db, "s4")
    svc = SalesService(isolated_db)
    raw = (FIXTURES_DIR / "04_repeat.csv").read_bytes()

    resp1 = svc.confirm_and_ingest(biz.id, "04_repeat.csv", raw, STANDARD_MAPPING)
    resp2 = svc.confirm_and_ingest(biz.id, "04_repeat.csv", raw, STANDARD_MAPPING)
    summary = svc.get_summary(biz.id)

    assert resp1.quality_summary.duplicate_transactions == 1
    assert resp2.quality_summary.duplicate_transactions == 2
    assert summary.total_revenue == 100.0
    assert summary.total_transactions == 1


def test_s5_negative_amount_kept_visible_for_credit_note_review(isolated_db: Session) -> None:
    """S5: 05_credit_note.csv holds second row visibly as credit-note review without converting positive or netting."""
    _, biz = _create_user_and_business(isolated_db, "s5")
    svc = SalesService(isolated_db)
    raw = (FIXTURES_DIR / "05_credit_note.csv").read_bytes()

    resp = svc.confirm_and_ingest(biz.id, "05_credit_note.csv", raw, STANDARD_MAPPING)
    summary = svc.get_summary(biz.id)

    assert summary.total_revenue == 100.0
    issue_types = {i.issue_type for i in resp.quality_summary.issues}
    assert any("credit_note" in t for t in issue_types), f"Expected credit_note review issue, got {issue_types}"


def test_s6_reused_invoice_number_across_years_retained(isolated_db: Session) -> None:
    """S6: 06_reused_number.csv preserves INV1 in 2026 and 2027 (total INR 200)."""
    _, biz = _create_user_and_business(isolated_db, "s6")
    svc = SalesService(isolated_db)
    raw = (FIXTURES_DIR / "06_reused_number.csv").read_bytes()

    resp = svc.confirm_and_ingest(biz.id, "06_reused_number.csv", raw, STANDARD_MAPPING)
    summary = svc.get_summary(biz.id)

    assert resp.quality_summary.duplicate_transactions == 0
    assert summary.total_transactions == 2
    assert summary.total_revenue == 200.0


def test_s7_two_lines_one_invoice_counts_one_order(isolated_db: Session) -> None:
    """S7: 07_one_invoice.csv gives INR 300 AOV, 1 order, 1 customer, 0 repeat buyers."""
    _, biz = _create_user_and_business(isolated_db, "s7")
    svc = SalesService(isolated_db)
    raw = (FIXTURES_DIR / "07_one_invoice.csv").read_bytes()

    svc.confirm_and_ingest(biz.id, "07_one_invoice.csv", raw, STANDARD_MAPPING)
    insights = svc.get_customer_insights(biz.id)

    assert insights.total_customers == 1
    assert insights.average_order_value == 300.0
    assert insights.repeat_customers == 0
    assert insights.repeat_rate_pct == 0.0
    assert insights.top_customers_by_revenue[0].total_orders == 1


def test_s8_repaired_quoted_comma_retained(isolated_db: Session) -> None:
    """S8: 08_repaired.csv retains 'Nut,large' and imports 3 rows for INR 600."""
    _, biz = _create_user_and_business(isolated_db, "s8")
    svc = SalesService(isolated_db)
    raw = (FIXTURES_DIR / "08_repaired.csv").read_bytes()

    resp = svc.confirm_and_ingest(biz.id, "08_repaired.csv", raw, STANDARD_MAPPING)
    summary = svc.get_summary(biz.id)
    products = svc.get_product_insights(biz.id)

    assert resp.valid_row_count == 3
    assert summary.total_revenue == 600.0
    assert "Nut,large" in {p.product_name for p in products.top_products_by_revenue}


def test_s9_decision_workbench_after_s1(isolated_db: Session) -> None:
    """S9: Decision Workbench after S1 uses INR 200 AOV, 50% top-buyer share, 0% repeat rate."""
    user, biz = _create_user_and_business(isolated_db, "s9")
    sales_svc = SalesService(isolated_db)
    raw = (FIXTURES_DIR / "01_control.csv").read_bytes()
    sales_svc.confirm_and_ingest(biz.id, "01_control.csv", raw, STANDARD_MAPPING)

    dec_svc = BusinessDecisionService(isolated_db)
    eval_resp = dec_svc.evaluate_decision(
        business=biz,
        user=user,
        req=DecisionEvaluateRequest(
            decision_type="offer_discount",
            objective="Evaluate whether a targeted discount improves order value.",
        ),
    )

    snap = eval_resp.baseline_snapshot
    assert snap["average_order_value_inr"] == 200.0
    assert snap["top_customer_concentration_pct"] == 50.0
    assert snap["repeat_customer_rate_pct"] == 0.0
    assert "2026-04-02" in str(snap["observation_period"])


def test_s10_what_if_preserves_observed_period_after_s1(isolated_db: Session) -> None:
    """S10: What-If after S1 preserves 2-4 April and does not report INR 600 as annual turnover."""
    _, biz = _create_user_and_business(isolated_db, "s10")
    sales_svc = SalesService(isolated_db)
    raw = (FIXTURES_DIR / "01_control.csv").read_bytes()
    sales_svc.confirm_and_ingest(biz.id, "01_control.csv", raw, STANDARD_MAPPING)

    wi_svc = WhatIfScenarioService(isolated_db)
    res = wi_svc.simulate(
        business_id=biz.id,
        owner_id=biz.owner_id,
        title="S10 Period Check",
        params=ScenarioParameterIn(scenario_type="sales_drop", sales_volume_delta_pct=-10.0),
    )

    assert res.baseline_metrics.get("annual_revenue_inr") != 600.0
    assert res.baseline_metrics.get("observed_revenue_inr") == 600.0
    assert "2026-04-02" in str(res.baseline_metrics.get("observation_period", ""))


def test_s11_what_if_preserves_pilot_template_period(isolated_db: Session) -> None:
    """S11: docs/pilot/sales_upload_template.csv (20 rows, INR 44,295 for 5 Jan-26 Feb) not treated as annual."""
    _, biz = _create_user_and_business(isolated_db, "s11")
    sales_svc = SalesService(isolated_db)
    raw = S11_TEMPLATE.read_bytes()
    resp = sales_svc.confirm_and_ingest(biz.id, "sales_upload_template.csv", raw, STANDARD_MAPPING)
    assert resp.valid_row_count == 20

    wi_svc = WhatIfScenarioService(isolated_db)
    res = wi_svc.simulate(
        business_id=biz.id,
        owner_id=biz.owner_id,
        title="S11 Period Check",
        params=ScenarioParameterIn(scenario_type="sales_drop", sales_volume_delta_pct=-10.0),
    )

    assert res.baseline_metrics.get("annual_revenue_inr") != 44295.0
    assert res.baseline_metrics.get("observed_revenue_inr") == 44295.0
    assert "2026-01-05" in str(res.baseline_metrics.get("observation_period", ""))
