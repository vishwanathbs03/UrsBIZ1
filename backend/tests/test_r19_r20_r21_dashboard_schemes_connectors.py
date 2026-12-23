"""Verification suite for Stage 07 (R19, R20, R21) dashboard trust, schemes, and connectors."""

from __future__ import annotations

from datetime import date

import pytest

from app.models.business import Business
from app.services.connectors.base import OperationalStatus
from app.services.connectors.implementations.csv_feed import CsvFeedConnector
from app.services.connectors.implementations.tally import TallyConnector
from app.services.connectors.implementations.zoho_books import ZohoBooksConnector
from app.services.schemes_sprint16_service import (
    SCHEMES_CATALOG,
    SchemeRecommendationEngine,
    resolve_scheme_verification_status,
)
from app.services.twin.snapshot import evaluate_score_comparison


def test_r19_score_comparison_rules() -> None:
    """R19: S12 single 78 (no trend), 82->78 (-4 pts), stale, incompatible version/coverage, zero score."""
    # Single snapshot of 78 -> no trend
    single = evaluate_score_comparison(
        [
            {
                "snapshot_date": "2026-12-18",
                "business_id": 1,
                "score": 78,
                "score_version": "intel-v1",
                "coverage_key": "core-5",
            }
        ],
        reference_date="2026-12-18",
    )
    assert single["comparable"] is False
    assert single["delta_points"] is None
    assert single["current_score"] == 78

    # 82 -> 78 -> -4 points fall
    drop = evaluate_score_comparison(
        [
            {"snapshot_date": "2026-12-01", "business_id": 1, "score": 82, "score_version": "intel-v1", "coverage_key": "core-5"},
            {"snapshot_date": "2026-12-18", "business_id": 1, "score": 78, "score_version": "intel-v1", "coverage_key": "core-5"},
        ],
        reference_date="2026-12-18",
    )
    assert drop["comparable"] is True
    assert drop["delta_points"] == -4
    assert drop["direction"] == "down"

    # Stale snapshot (> 30 days)
    stale = evaluate_score_comparison(
        [
            {"snapshot_date": "2026-09-01", "business_id": 1, "score": 80, "score_version": "intel-v1", "coverage_key": "core-5"},
            {"snapshot_date": "2026-10-01", "business_id": 1, "score": 75, "score_version": "intel-v1", "coverage_key": "core-5"},
        ],
        reference_date="2026-12-18",
    )
    assert stale["comparable"] is False
    assert stale["is_stale"] is True

    # Incompatible versions
    mismatch_ver = evaluate_score_comparison(
        [
            {"snapshot_date": "2026-12-01", "business_id": 1, "score": 82, "score_version": "intel-v1", "coverage_key": "core-5"},
            {"snapshot_date": "2026-12-18", "business_id": 1, "score": 78, "score_version": "intel-v2", "coverage_key": "core-5"},
        ],
        reference_date="2026-12-18",
    )
    assert mismatch_ver["comparable"] is False
    assert "versions" in mismatch_ver["reason"].lower()

    # Incompatible coverage
    mismatch_cov = evaluate_score_comparison(
        [
            {"snapshot_date": "2026-12-01", "business_id": 1, "score": 82, "score_version": "intel-v1", "coverage_key": "core-5"},
            {"snapshot_date": "2026-12-18", "business_id": 1, "score": 78, "score_version": "intel-v1", "coverage_key": "core-5+sales"},
        ],
        reference_date="2026-12-18",
    )
    assert mismatch_cov["comparable"] is False
    assert "coverage" in mismatch_cov["reason"].lower()

    # Cross-business blocked
    cross_biz = evaluate_score_comparison(
        [
            {"snapshot_date": "2026-12-01", "business_id": 1, "score": 82, "score_version": "intel-v1", "coverage_key": "core-5"},
            {"snapshot_date": "2026-12-18", "business_id": 2, "score": 78, "score_version": "intel-v1", "coverage_key": "core-5"},
        ],
        reference_date="2026-12-18",
    )
    assert cross_biz["comparable"] is False

    # Real zero score preserved
    zero_case = evaluate_score_comparison(
        [
            {"snapshot_date": "2026-12-01", "business_id": 1, "score": 10, "score_version": "intel-v1", "coverage_key": "core-5"},
            {"snapshot_date": "2026-12-18", "business_id": 1, "score": 0, "score_version": "intel-v1", "coverage_key": "core-5"},
        ],
        reference_date="2026-12-18",
    )
    assert zero_case["comparable"] is True
    assert zero_case["current_score"] == 0
    assert zero_case["delta_points"] == -10


def test_r21_scheme_verification_states_and_connector_honesty() -> None:
    """R21: Scheme verified/stale/unknown/unverified states and disabled stub connector behavior."""
    # Fresh verified vs stale past review date vs unverified vs unknown
    assert resolve_scheme_verification_status(
        {"verified_status": "verified", "review_date": "2026-12-31"}, as_of_date=date(2026, 12, 18)
    ) == "verified"
    assert resolve_scheme_verification_status(
        {"verified_status": "verified", "review_date": "2026-11-01"}, as_of_date=date(2026, 12, 18)
    ) == "stale"
    assert resolve_scheme_verification_status(
        {"verified_status": "unverified"}, as_of_date=date(2026, 12, 18)
    ) == "unverified"
    assert resolve_scheme_verification_status(
        {"verified_status": "unknown"}, as_of_date=date(2026, 12, 18)
    ) == "unknown"

    engine = SchemeRecommendationEngine(repo=None)  # type: ignore[arg-type]
    biz = Business(
        owner_id=1,
        legal_name="Test MSME",
        industry="Manufacturing",
        established_year=2021,
        annual_revenue=500000.0,
    )
    items = [engine.evaluate_scheme(biz, raw) for raw in SCHEMES_CATALOG]
    assert len(items) == 7
    assert all(i.official_source_url.startswith("https://") for i in items)
    assert all(bool(i.review_date) and bool(i.owner) and bool(i.official_scope) for i in items)
    assert {i.verified_status for i in items} == {"stale", "unverified"}

    # Connectors: live access strictly disabled, no false OPERATIONAL claim on stub
    tally = TallyConnector()
    ok_t, msg_t = tally.test_connection({"gateway_url": "https://example.invalid/tally", "company_name": "Test Co"}, {})
    assert ok_t is False
    assert "disabled" in (msg_t or "").lower()

    zoho = ZohoBooksConnector()
    ok_z, msg_z = zoho.test_connection({"organization_id": "123456789"}, {"auth_token": "dummy-token"})
    assert ok_z is False
    assert "disabled" in (msg_z or "").lower()

    csv_conn = CsvFeedConnector()
    assert csv_conn.operational_status == OperationalStatus.BETA
    ok_c, msg_c = csv_conn.test_connection({"feed_url": "https://example.invalid/sales.csv"}, {})
    assert ok_c is False
    assert "disabled" in (msg_c or "").lower()
    with pytest.raises(ConnectionError):
        csv_conn.fetch_records({"feed_url": "https://example.invalid/sales.csv"}, {})

    # Fixture parsing still works cleanly offline
    parsed = tally.map_record(
        {"DATE": "20261101", "VOUCHERNUMBER": "T-101", "PARTYLEDGERNAME": "Asha", "STOCKITEMNAME": "Bolt", "BILLEDQTY": 2, "RATE": 50, "AMOUNT": 100}
    )
    assert parsed.invoice_id == "T-101"
    assert parsed.total_amount == 100.0
