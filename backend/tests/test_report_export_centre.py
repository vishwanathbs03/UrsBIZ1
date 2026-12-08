"""Comprehensive tests for Reports & Evidence Export Centre (Phase 6.25).

Covers:
  - Report catalogue availability and schemas
  - Report configuration parameter validation (dates, formats, types)
  - All report types live preview with deterministic metrics & provenance
  - Empty datasets & honest missing data states
  - Multi-format generation: PDF, CSV, and Excel (XLSX)
  - CSV/XLSX formula injection protection
  - Unicode and Kannada text handling
  - Report history tracking and pagination
  - Secure downloads, MIME types, and download counter increments
  - Path traversal and arbitrary file access prevention
  - Strict cross-tenant and same-owner active_business_id isolation
  - Report archival / soft-delete preserving audit history
  - Dual-layer audit trail immutability (ORM + DB triggers)
  - Non-mutation guarantee of underlying source data records
"""

import io
import os
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import openpyxl
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.models.business import Business
from app.models.decision_workbench import BusinessDecision
from app.models.business_goal import BusinessGoal
from app.models.business_report import BusinessReport, BusinessReportAudit
from app.models.business_monitoring import BusinessSignalEvent
from app.models.sales import SalesTransaction, SalesUpload
from app.models.user import User
from app.models.what_if_scenario import WhatIfScenario
from app.schemas.business_report import ReportFormat, ReportType
from app.services.report_export_service import (
    _KANNADA_FONT_REGISTERED,
    _UNICODE_FONT_NAME,
    check_kannada_glyph_coverage,
)
from app.services.report_storage_service import ReportStorageService, StorageSecurityError
from app.utils.database import Base, get_db
from app.utils.security import create_access_token


@pytest.fixture
def db_session():
    """Isolated in-memory SQLite session with StaticPool and active foreign key enforcement."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    SessionMaker = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = SessionMaker()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def test_setup(db_session: Session):
    """Create test users and businesses for tenant isolation."""
    # User 1
    u1 = User(
        email="owner1_reports@example.com",
        password_hash="hash1",
        full_name="Owner One",
        is_active=True,
    )
    db_session.add(u1)
    db_session.commit()
    db_session.refresh(u1)

    b1 = Business(
        owner_id=u1.id,
        legal_name="Enterprise Alpha Manufacturing Pvt Ltd",
        trade_name="Alpha Tech",
        industry="Manufacturing",
        state_region="Karnataka",
        established_year=2021,
        employee_count=12,
        annual_revenue=3500000.0,
    )
    db_session.add(b1)
    db_session.commit()
    db_session.refresh(b1)
    u1.active_business_id = b1.id
    db_session.commit()

    # User 2
    u2 = User(
        email="owner2_reports@example.com",
        password_hash="hash2",
        full_name="Owner Two",
        is_active=True,
    )
    db_session.add(u2)
    db_session.commit()
    db_session.refresh(u2)

    b2 = Business(
        owner_id=u2.id,
        legal_name="Beta Retail Solutions Ltd",
        trade_name="Beta Retail",
        industry="Retail",
        state_region="Maharashtra",
        established_year=2022,
        employee_count=5,
        annual_revenue=1200000.0,
    )
    db_session.add(b2)
    db_session.commit()
    db_session.refresh(b2)
    u2.active_business_id = b2.id
    db_session.commit()

    token_u1 = create_access_token(subject=str(u1.id))
    token_u2 = create_access_token(subject=str(u2.id))

    return {
        "user1": u1,
        "biz1": b1,
        "token1": token_u1,
        "user2": u2,
        "biz2": b2,
        "token2": token_u2,
    }


@pytest.fixture
def client_a(db_session: Session, test_setup):
    """TestClient authenticated as User 1 with biz1 active."""
    app.dependency_overrides[get_db] = lambda: db_session
    client = TestClient(app)
    client.headers = {"Authorization": f"Bearer {test_setup['token1']}"}
    yield client
    app.dependency_overrides.clear()


@pytest.fixture
def client_b(db_session: Session, test_setup):
    """TestClient authenticated as User 2 with biz2 active."""
    app.dependency_overrides[get_db] = lambda: db_session
    client = TestClient(app)
    client.headers = {"Authorization": f"Bearer {test_setup['token2']}"}
    yield client
    app.dependency_overrides.clear()


# ==============================================================================
# 1. Catalog & Configuration Validation
# ==============================================================================

def test_report_catalog_availability(client_a):
    """Verify report catalogue returns all 9 supported business reports."""
    resp = client_a.get("/api/v1/reports/catalog")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total_reports"] >= 9
    types = [item["report_type"] for item in data["items"]]
    assert ReportType.EXECUTIVE_SUMMARY.value in types
    assert ReportType.SALES_REVENUE_PERFORMANCE.value in types
    assert ReportType.CUSTOMER_PERFORMANCE.value in types
    assert ReportType.PRODUCT_PERFORMANCE.value in types
    assert ReportType.DECISIONS_SUMMARY.value in types
    assert ReportType.ALERTS_SUMMARY.value in types
    assert ReportType.GOALS_PROGRESS.value in types
    assert ReportType.DATA_QUALITY_AUDIT.value in types
    assert ReportType.SCENARIO_COMPARISON.value in types


def test_report_configuration_validation(client_a):
    """Reject invalid report types, bad date ranges, and unsupported formats."""
    # 1. Invalid report type
    resp_bad_type = client_a.post(
        "/api/v1/reports/preview",
        json={"report_type": "quantum_stock_prediction"},
    )
    assert resp_bad_type.status_code == 400
    assert "Unsupported report type" in resp_bad_type.json()["detail"]

    # 2. Invalid date range (start > end)
    resp_bad_dates = client_a.post(
        "/api/v1/reports/preview",
        json={
            "report_type": "sales_revenue_performance",
            "start_date": "2026-11-20",
            "end_date": "2026-11-01",
        },
    )
    assert resp_bad_dates.status_code == 400
    assert "start_date" in resp_bad_dates.json()["detail"]

    # 3. Unsupported format in generate
    resp_bad_fmt = client_a.post(
        "/api/v1/reports/generate",
        json={
            "report_type": "executive_summary",
            "format": "DOCX",
        },
    )
    assert resp_bad_fmt.status_code == 400
    assert "Unsupported export format" in resp_bad_fmt.json()["detail"]


# ==============================================================================
# 2. Live Preview & Evidence Provenance
# ==============================================================================

def test_report_preview_executive_summary(client_a):
    """Live preview of Executive Summary with key findings and provenance."""
    resp = client_a.post(
        "/api/v1/reports/preview",
        json={"report_type": "executive_summary"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["report_type"] == "executive_summary"
    assert "Enterprise Alpha Manufacturing" in data["business_name"]
    assert len(data["key_findings"]) >= 2
    assert "health_score" in data["summary_metrics"]
    assert len(data["tables"]) >= 1
    assert data["provenance"]["event_nature"] == "CONFIRMED_EVENT"
    assert "UrsBiz deterministic" in data["provenance"]["disclaimer"]


def test_empty_sales_data_honesty(client_a):
    """Sales report returns MISSING_DATA honestly when no uploads exist."""
    resp = client_a.post(
        "/api/v1/reports/preview",
        json={"report_type": "sales_revenue_performance"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["coverage_status"] == "MISSING_DATA"
    assert data["summary_metrics"]["total_revenue"] == 0.0
    assert data["summary_metrics"]["transaction_count"] == 0
    assert "No sales uploads have been processed" in data["key_findings"][0]


# ==============================================================================
# 3. Multi-Format Report Generation (PDF, CSV, XLSX)
# ==============================================================================

def test_report_generation_pdf(client_a):
    """Generate and verify PDF report file."""
    resp = client_a.post(
        "/api/v1/reports/generate",
        json={
            "report_type": "executive_summary",
            "title": "Quarterly Executive Brief",
            "format": "PDF",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["format"] == "PDF"
    assert data["status"] == "COMPLETED"
    assert data["file_size_bytes"] > 0
    assert len(data["checksum_sha256"]) == 64
    report_id = data["report_id"]

    # Verify download
    dl_resp = client_a.get(f"/api/v1/reports/{report_id}/download")
    assert dl_resp.status_code == 200
    assert dl_resp.headers["content-type"] == "application/pdf"
    assert dl_resp.content.startswith(b"%PDF-")


def test_report_generation_csv_and_formula_injection(db_session: Session, test_setup, client_a):
    """CSV export with formula injection defense, negative number preservation, and UTF-8 BOM encoding."""
    biz1 = test_setup["biz1"]
    up = SalesUpload(
        business_id=biz1.id,
        filename="sales.csv",
        file_format="csv",
        file_size_bytes=512,
        status="completed",
        row_count=2,
        valid_row_count=2,
    )
    db_session.add(up)
    db_session.commit()

    # Product and customer names contain malicious formula injection tokens (=, +, -, @)
    txn1 = SalesTransaction(
        upload_id=up.id,
        business_id=biz1.id,
        transaction_date=datetime.now(timezone.utc) - timedelta(days=2),
        customer_name="=SUM(A1:A10)",  # Formula injection attempt!
        total_amount=15000.0,
        quantity=2,
        unit_price=7500.0,
        product_name="+EVIL_COMMAND()",  # Formula injection attempt!
        is_duplicate=False,
    )
    txn2 = SalesTransaction(
        upload_id=up.id,
        business_id=biz1.id,
        transaction_date=datetime.now(timezone.utc) - timedelta(days=1),
        customer_name="-2+3+cmd|' /C calc'!A0",  # DDE command injection attempt!
        total_amount=5000.0,
        quantity=1,
        unit_price=5000.0,
        product_name="@DANGEROUS()",  # @ prefix injection attempt!
        is_duplicate=False,
    )
    db_session.add_all([txn1, txn2])

    # What-If Scenario with legitimate negative profit/margin figures
    scenario = WhatIfScenario(
        business_id=biz1.id,
        owner_id=biz1.owner_id,
        title="Cost Shock Analysis",
        scenario_type="supplier_cost_increase",
        baseline_metrics={"monthly_gross_profit_inr": 50000.0, "monthly_revenue_inr": 100000.0},
        parameters={"cogs_delta_pct": 15.0},
        projection_result={
            "cases": [
                {
                    "case_label": "Worst Case",
                    "projected_revenue_inr": 100000.0,
                    "revenue_delta_inr": 0.0,
                    "revenue_delta_pct": 0.0,
                    "projected_cogs_inr": 57500.0,
                    "projected_gross_profit_inr": 42500.0,
                    "gross_profit_delta_inr": -7500.0,  # Legitimate negative float
                    "gross_margin_pct": -15.2,  # Legitimate negative percentage
                    "projected_opex_inr": 30000.0,
                    "projected_operating_profit_inr": 12500.0,
                    "operating_profit_delta_inr": -7500.0,
                    "cash_runway_days_estimated": 90,
                    "cash_runway_days_delta": -30,
                    "break_even_revenue_inr": 70588.0,
                }
            ]
        },
    )
    db_session.add(scenario)
    db_session.commit()

    # 1. Test Customer Performance CSV (checks = and - formula escaping)
    cust_resp = client_a.post(
        "/api/v1/reports/generate",
        json={"report_type": "customer_performance", "format": "CSV"},
    )
    assert cust_resp.status_code == 201
    cust_csv_dl = client_a.get(f"/api/v1/reports/{cust_resp.json()['report_id']}/download")
    assert cust_csv_dl.status_code == 200
    assert cust_csv_dl.content.startswith(b"\xef\xbb\xbf")
    cust_text = cust_csv_dl.content.decode("utf-8-sig")

    # Injected formula tokens starting with = or -cmd are neutralized with single quote prefix
    assert "'=SUM(A1:A10)" in cust_text
    assert "'-2+3+cmd|' /C calc'!A0" in cust_text

    # 2. Test Product Performance CSV (checks + and @ formula escaping)
    prod_resp = client_a.post(
        "/api/v1/reports/generate",
        json={"report_type": "product_performance", "format": "CSV"},
    )
    assert prod_resp.status_code == 201
    prod_csv_dl = client_a.get(f"/api/v1/reports/{prod_resp.json()['report_id']}/download")
    assert prod_csv_dl.status_code == 200
    prod_text = prod_csv_dl.content.decode("utf-8-sig")

    assert "'+EVIL_COMMAND()" in prod_text
    assert "'@DANGEROUS()" in prod_text

    # 3. Test Scenario Comparison CSV (verifies legitimate negative numbers are NOT prepended with ')
    scen_resp = client_a.post(
        "/api/v1/reports/generate",
        json={"report_type": "scenario_comparison", "format": "CSV"},
    )
    assert scen_resp.status_code == 201
    scen_csv_dl = client_a.get(f"/api/v1/reports/{scen_resp.json()['report_id']}/download")
    assert scen_csv_dl.status_code == 200
    scen_text = scen_csv_dl.content.decode("utf-8-sig")

    # Legitimate negative financial numbers must NOT be damaged by formula sanitization
    assert "-7500" in scen_text or "-7,500" in scen_text or "-15.2%" in scen_text
    assert "'-7500" not in scen_text
    assert "'-₹7,500" not in scen_text
    assert "'-15.2%" not in scen_text


def test_report_generation_xlsx(db_session: Session, test_setup, client_a):
    """Generate and verify Excel (XLSX) workbook with styled sheets and formula protection."""
    biz1 = test_setup["biz1"]
    up = SalesUpload(
        business_id=biz1.id,
        filename="sales_xlsx.csv",
        file_format="csv",
        file_size_bytes=256,
        status="completed",
        row_count=1,
        valid_row_count=1,
    )
    db_session.add(up)
    db_session.commit()

    txn = SalesTransaction(
        upload_id=up.id,
        business_id=biz1.id,
        transaction_date=datetime.now(timezone.utc) - timedelta(days=2),
        customer_name="=SUM(A1:A10)",  # Formula injection attempt!
        total_amount=15000.0,
        quantity=2,
        unit_price=7500.0,
        product_name="Standard Widget",
        is_duplicate=False,
    )
    db_session.add(txn)
    db_session.commit()

    # Generate Customer Performance in XLSX (contains injected customer name '=SUM(A1:A10)')
    resp = client_a.post(
        "/api/v1/reports/generate",
        json={"report_type": "customer_performance", "format": "XLSX"},
    )
    assert resp.status_code == 201
    report_id = resp.json()["report_id"]

    dl_resp = client_a.get(f"/api/v1/reports/{report_id}/download")
    assert dl_resp.status_code == 200
    assert "spreadsheetml" in dl_resp.headers["content-type"]

    # Verify with openpyxl
    wb = openpyxl.load_workbook(filename=io.BytesIO(dl_resp.content))
    assert "Summary" in wb.sheetnames
    assert "Data Tables" in wb.sheetnames
    assert "Provenance" in wb.sheetnames
    ws1 = wb["Summary"]
    assert "Enterprise Alpha Manufacturing" in str(ws1["A2"].value)

    # Verify that cells with injected formula are stored as string literals ('s'), NEVER formula ('f')
    ws2 = wb["Data Tables"]
    formula_found = False
    for row in ws2.iter_rows():
        for cell in row:
            assert cell.data_type != "f", f"Dangerous formula cell detected in XLSX: {cell.value}"
            if cell.value and "=SUM(A1:A10)" in str(cell.value):
                formula_found = True
                assert cell.data_type == "s"
                assert str(cell.value).startswith("'")
    assert formula_found, "Sanitized formula string '=SUM(A1:A10)' was not found in XLSX data table"


def test_unicode_and_kannada_text_handling(db_session: Session, test_setup, client_a):
    """Graceful Unicode and Kannada text handling with font embedding across all export formats."""
    # 1. Verify bundled Kannada font is registered and has 100% glyph coverage
    assert _KANNADA_FONT_REGISTERED is True
    assert _UNICODE_FONT_NAME == "UrsBizKannada"

    sample_kannada_text = "ಶ್ರೀ ಬಸವೇಶ್ವರ ಎಂಟರ್‌ಪ್ರೈಸಸ್ (Basaveshwara Enterprises)"
    covered, missing = check_kannada_glyph_coverage(_UNICODE_FONT_NAME, sample_kannada_text)
    assert covered is True, f"Missing Kannada/Latin glyphs in {_UNICODE_FONT_NAME}: {missing}"
    assert missing == []

    biz1 = test_setup["biz1"]
    biz1.legal_name = sample_kannada_text
    db_session.commit()

    # 2. PDF generation embeds Kannada TrueType font without crashing
    pdf_resp = client_a.post(
        "/api/v1/reports/generate",
        json={"report_type": "executive_summary", "format": "PDF"},
    )
    assert pdf_resp.status_code == 201
    pdf_dl = client_a.get(f"/api/v1/reports/{pdf_resp.json()['report_id']}/download")
    assert pdf_dl.status_code == 200
    assert pdf_dl.content.startswith(b"%PDF-")
    assert len(pdf_dl.content) > 2000

    # TrueType font program and CID font mapping MUST be embedded into the PDF bytes
    assert b"/FontFile2" in pdf_dl.content or b"/CIDFontType2" in pdf_dl.content
    assert b"NotoSansKannada" in pdf_dl.content or b"Nirmala" in pdf_dl.content

    # 3. CSV generation preserves exact Kannada characters with UTF-8 BOM
    csv_resp = client_a.post(
        "/api/v1/reports/generate",
        json={"report_type": "executive_summary", "format": "CSV"},
    )
    assert csv_resp.status_code == 201
    dl_csv = client_a.get(f"/api/v1/reports/{csv_resp.json()['report_id']}/download")
    assert dl_csv.content.startswith(b"\xef\xbb\xbf")
    csv_text = dl_csv.content.decode("utf-8-sig")
    assert "ಶ್ರೀ ಬಸವೇಶ್ವರ" in csv_text

    # 4. XLSX generation preserves exact Kannada characters
    xlsx_resp = client_a.post(
        "/api/v1/reports/generate",
        json={"report_type": "executive_summary", "format": "XLSX"},
    )
    assert xlsx_resp.status_code == 201
    dl_xlsx = client_a.get(f"/api/v1/reports/{xlsx_resp.json()['report_id']}/download")
    wb = openpyxl.load_workbook(filename=io.BytesIO(dl_xlsx.content))
    assert "ಶ್ರೀ ಬಸವೇಶ್ವರ" in str(wb["Summary"]["A2"].value)


# ==============================================================================
# 4. History, Details, and Downloads
# ==============================================================================

def test_report_history_and_pagination(client_a):
    """Track report generation history and pagination."""
    # Generate 2 reports
    client_a.post("/api/v1/reports/generate", json={"report_type": "executive_summary", "format": "PDF"})
    client_a.post("/api/v1/reports/generate", json={"report_type": "executive_summary", "format": "CSV"})

    hist_resp = client_a.get("/api/v1/reports/history?page=1&page_size=10")
    assert hist_resp.status_code == 200
    data = hist_resp.json()
    assert data["total"] >= 2
    assert len(data["items"]) >= 2
    assert data["items"][0]["status"] == "COMPLETED"


def test_download_increments_counter_and_records_audit(db_session: Session, client_a):
    """Download increments download_count and writes an immutable audit record."""
    gen_resp = client_a.post("/api/v1/reports/generate", json={"report_type": "executive_summary", "format": "PDF"})
    report_id = gen_resp.json()["report_id"]

    # Initial download count is 0
    detail_before = client_a.get(f"/api/v1/reports/{report_id}").json()
    assert detail_before["download_count"] == 0

    # First download
    client_a.get(f"/api/v1/reports/{report_id}/download")

    detail_after = client_a.get(f"/api/v1/reports/{report_id}").json()
    assert detail_after["download_count"] == 1

    # Verify audit record created
    audits = db_session.query(BusinessReportAudit).filter(BusinessReportAudit.action == "DOWNLOADED").all()
    assert len(audits) >= 1
    assert audits[-1].status == "SUCCESS"


# ==============================================================================
# 5. Security: Tenant Isolation, Path Traversal & Symlinks
# ==============================================================================

def test_path_traversal_prevention():
    """Storage service strictly blocks path traversal attempts."""
    storage = ReportStorageService()

    with pytest.raises(StorageSecurityError):
        storage.read_report_file(business_id=1, relative_path="../../etc/passwd")

    with pytest.raises(StorageSecurityError):
        storage.read_report_file(business_id=1, relative_path="2/secret.pdf")

    with pytest.raises(StorageSecurityError):
        storage.save_report_file(business_id=-1, report_id="test", file_format="pdf", content=b"fake")


def test_symlink_escape_prevention(tmp_path):
    """Storage service blocks symlink escapes and containment violations."""
    from pathlib import Path
    storage = ReportStorageService(base_dir=str(tmp_path))

    # Outside secret file
    outside_file = tmp_path / "secret_host_data.txt"
    outside_file.write_text("CONFIDENTIAL_SYSTEM_CONFIG")

    # Tenant directory
    tenant_dir = tmp_path / "1"
    tenant_dir.mkdir(parents=True, exist_ok=True)

    # 1. Test symlink escape during read
    symlink_file = tenant_dir / "symlink_report.pdf"
    symlink_created = False
    try:
        symlink_file.symlink_to(outside_file)
        symlink_created = True
    except (OSError, NotImplementedError):
        pass

    if symlink_created:
        with pytest.raises(StorageSecurityError):
            storage.read_report_file(business_id=1, relative_path="1/symlink_report.pdf")
    else:
        # Mocked verification for OS environments without symlink creation permissions
        orig_resolve = Path.resolve

        def mock_resolve(self, *args, **kwargs):
            if self.name == "symlink_report.pdf":
                return outside_file
            return orig_resolve(self, *args, **kwargs)

        from unittest.mock import patch
        with patch.object(Path, "is_symlink", return_value=True), \
             patch.object(Path, "resolve", side_effect=mock_resolve, autospec=True):
            with pytest.raises(StorageSecurityError):
                storage.read_report_file(business_id=1, relative_path="1/symlink_report.pdf")

    # 2. Test relative path containment checks with Path.relative_to
    with pytest.raises(StorageSecurityError):
        storage.read_report_file(business_id=1, relative_path="../secret_host_data.txt")

    with pytest.raises(StorageSecurityError):
        storage.read_report_file(business_id=1, relative_path="1/../../../secret_host_data.txt")


def test_cross_tenant_report_isolation(client_a, client_b):
    """User B cannot fetch, download, or archive User A's report."""
    gen_resp = client_a.post("/api/v1/reports/generate", json={"report_type": "executive_summary", "format": "PDF"})
    report_id_a = gen_resp.json()["report_id"]

    # User B direct detail fetch -> 404
    resp_detail_b = client_b.get(f"/api/v1/reports/{report_id_a}")
    assert resp_detail_b.status_code == 404

    # User B download attempt -> 404
    resp_dl_b = client_b.get(f"/api/v1/reports/{report_id_a}/download")
    assert resp_dl_b.status_code == 404

    # User B delete attempt -> 404
    resp_del_b = client_b.delete(f"/api/v1/reports/{report_id_a}")
    assert resp_del_b.status_code == 404


def test_multi_business_same_owner_isolation(db_session: Session, test_setup, client_a):
    """Strict tenant isolation between two businesses owned by the SAME user."""
    u1 = test_setup["user1"]
    b1 = test_setup["biz1"]

    # Create second business for User 1
    b1_sec = Business(
        owner_id=u1.id,
        legal_name="Enterprise Alpha Logistics Pvt Ltd",
        trade_name="Alpha Logistics",
        industry="Logistics",
        state_region="Karnataka",
        established_year=2023,
        employee_count=4,
        annual_revenue=1000000.0,
    )
    db_session.add(b1_sec)
    db_session.commit()
    db_session.refresh(b1_sec)

    # 1. Generate report under Business 1
    u1.active_business_id = b1.id
    db_session.commit()
    gen_resp = client_a.post("/api/v1/reports/generate", json={"report_type": "executive_summary", "format": "PDF"})
    rep1_id = gen_resp.json()["report_id"]

    # 2. Switch to Business 2
    u1.active_business_id = b1_sec.id
    db_session.commit()

    # History under Business 2 does NOT list Business 1's report
    hist_b2 = client_a.get("/api/v1/reports/history").json()
    rep_ids_b2 = [r["report_id"] for r in hist_b2["items"]]
    assert rep1_id not in rep_ids_b2

    # Direct access returns 404
    assert client_a.get(f"/api/v1/reports/{rep1_id}").status_code == 404
    assert client_a.get(f"/api/v1/reports/{rep1_id}/download").status_code == 404

    # Switch back to Business 1
    u1.active_business_id = b1.id
    db_session.commit()
    assert client_a.get(f"/api/v1/reports/{rep1_id}").status_code == 200


def test_unauthenticated_access_returns_401():
    """Unauthenticated calls return 401."""
    client = TestClient(app)
    assert client.get("/api/v1/reports/catalog").status_code == 401
    assert client.post("/api/v1/reports/preview", json={"report_type": "executive_summary"}).status_code == 401
    assert client.get("/api/v1/reports/history").status_code == 401


# ==============================================================================
# 6. Archival, Audit Immutability & Source Non-Mutation
# ==============================================================================

def test_report_archival_soft_delete(db_session: Session, client_a):
    """Archiving a report prevents future downloads while preserving record and full audit history."""
    gen_resp = client_a.post("/api/v1/reports/generate", json={"report_type": "executive_summary", "format": "PDF"})
    report_id = gen_resp.json()["report_id"]

    del_resp = client_a.delete(f"/api/v1/reports/{report_id}?reason=Superseded+by+new+audit")
    assert del_resp.status_code == 200
    assert del_resp.json()["is_archived"] is True

    # History excludes it
    hist = client_a.get("/api/v1/reports/history").json()
    rep_ids = [r["report_id"] for r in hist["items"]]
    assert report_id not in rep_ids

    # Download attempt returns 404
    assert client_a.get(f"/api/v1/reports/{report_id}/download").status_code == 404

    # Audit records are preserved and an ARCHIVED action was logged
    rep_obj = db_session.query(BusinessReport).filter(BusinessReport.report_id == report_id).first()
    assert rep_obj is not None
    audits = db_session.query(BusinessReportAudit).filter(BusinessReportAudit.report_id == rep_obj.id).all()
    actions = [a.action for a in audits]
    assert "GENERATED" in actions
    assert "ARCHIVED" in actions


def test_audit_trail_immutability(db_session: Session, client_a):
    """Audit records are append-only; updates and deletes are blocked."""
    client_a.post("/api/v1/reports/generate", json={"report_type": "executive_summary", "format": "PDF"})
    audit = db_session.query(BusinessReportAudit).first()
    assert audit is not None

    # ORM-level update blocked
    audit.status = "TAMPERED"
    with pytest.raises(ValueError, match="append-only and cannot be updated"):
        db_session.commit()
    db_session.rollback()

    # ORM-level delete blocked
    db_session.delete(audit)
    with pytest.raises(ValueError, match="append-only and cannot be deleted"):
        db_session.commit()
    db_session.rollback()

    # Raw SQL update blocked by DB triggers
    with pytest.raises(Exception):
        db_session.execute(text(f"UPDATE business_report_audits SET status='TAMPERED' WHERE id={audit.id}"))
        db_session.commit()
    db_session.rollback()

    # Raw SQL delete blocked by DB triggers
    with pytest.raises(Exception):
        db_session.execute(text(f"DELETE FROM business_report_audits WHERE id={audit.id}"))
        db_session.commit()
    db_session.rollback()


def test_audit_retention_on_business_deletion(db_session: Session, test_setup, client_a):
    """BusinessReportAudit has ON DELETE RESTRICT foreign key preventing accidental cascade deletion."""
    # 1. Model schema verification: foreign key must specify RESTRICT
    fk_list = list(BusinessReportAudit.__table__.c.business_id.foreign_keys)
    assert len(fk_list) == 1
    assert fk_list[0].ondelete == "RESTRICT"

    # 2. Generate a report which records a BusinessReportAudit
    gen_resp = client_a.post(
        "/api/v1/reports/generate",
        json={"report_type": "executive_summary", "format": "PDF"},
    )
    assert gen_resp.status_code == 201

    biz1 = test_setup["biz1"]
    audits = db_session.query(BusinessReportAudit).filter(BusinessReportAudit.business_id == biz1.id).all()
    assert len(audits) >= 1

    # 3. Raw SQL deletion blocked by database-level RESTRICT foreign key constraint
    with pytest.raises(IntegrityError):
        db_session.execute(text(f"DELETE FROM businesses WHERE id = {biz1.id}"))
        db_session.commit()
    db_session.rollback()

    # 4. ORM-level deletion blocked by append-only audit protections
    with pytest.raises((IntegrityError, ValueError)):
        db_session.delete(biz1)
        db_session.commit()
    db_session.rollback()

    # 5. Verify historical audit records remain intact
    surviving_audits = db_session.query(BusinessReportAudit).filter(BusinessReportAudit.business_id == biz1.id).all()
    assert len(surviving_audits) == len(audits)


def test_no_source_data_mutation(db_session: Session, test_setup, client_a):
    """Report generation never mutates underlying business records."""
    biz1 = test_setup["biz1"]
    orig_rev = biz1.annual_revenue
    orig_name = biz1.legal_name

    # Preview and generate multiple reports
    client_a.post("/api/v1/reports/preview", json={"report_type": "executive_summary"})
    client_a.post("/api/v1/reports/generate", json={"report_type": "executive_summary", "format": "PDF"})
    client_a.post("/api/v1/reports/generate", json={"report_type": "executive_summary", "format": "CSV"})

    db_session.refresh(biz1)
    assert biz1.annual_revenue == orig_rev
    assert biz1.legal_name == orig_name


def test_all_catalogue_report_types_preview_and_generation(db_session: Session, test_setup, client_a):
    """Verify live preview and generation for all 9 supported catalogue report types."""
    biz1 = test_setup["biz1"]

    # Seed data for cross-module reports
    # 1. Sales
    up = SalesUpload(
        business_id=biz1.id,
        filename="batch_2026.csv",
        file_format="csv",
        file_size_bytes=1024,
        status="completed",
        row_count=2,
        valid_row_count=2,
    )
    db_session.add(up)
    db_session.commit()

    now_utc = datetime.now(timezone.utc)
    t1 = SalesTransaction(
        upload_id=up.id,
        business_id=biz1.id,
        transaction_date=now_utc - timedelta(days=5),
        customer_name="Customer Alpha",
        total_amount=25000.0,
        quantity=5,
        unit_price=5000.0,
        product_name="Standard Widget A",
        is_duplicate=False,
    )
    t2 = SalesTransaction(
        upload_id=up.id,
        business_id=biz1.id,
        transaction_date=now_utc - timedelta(days=2),
        customer_name="Customer Beta",
        total_amount=30000.0,
        quantity=3,
        unit_price=10000.0,
        product_name="Pro Widget B",
        is_duplicate=False,
    )
    db_session.add_all([t1, t2])

    # 2. Decision
    dec = BusinessDecision(
        business_id=biz1.id,
        owner_id=biz1.owner_id,
        title="Supplier Diversification Decision",
        decision_type="DISCOUNT_CHANGE",
        objective="Reduce single-source risk.",
        status="ACCEPTED",
        decision_rationale="Accepted supplier diversification.",
    )
    db_session.add(dec)

    # 3. Alert
    alert = BusinessSignalEvent(
        event_id="sig_cust_conc_001",
        business_id=biz1.id,
        event_type="CUSTOMER_INACTIVITY",
        source="Sales Ingestion",
        severity="WARNING",
        event_nature="WARNING",
        data_period="Last 30 Days",
        fingerprint="fp_cust_001",
        title="High Customer Concentration Detected",
        what_changed="Top customer concentration increased.",
        why_it_matters="Over-reliance on single customer.",
        suggested_action="Diversify customer base.",
        status="NEW",
    )
    db_session.add(alert)

    # 4. Goal
    goal = BusinessGoal(
        business_id=biz1.id,
        title="Quarterly Sales Target",
        metric_key="monthly_revenue",
        target_value=100000.0,
        baseline_value=0.0,
        status="ACTIVE",
    )
    db_session.add(goal)

    # 5. What-If Scenario
    scenario = WhatIfScenario(
        business_id=biz1.id,
        owner_id=biz1.owner_id,
        title="15% Raw Material Shock",
        scenario_type="supplier_cost_increase",
        baseline_metrics={"monthly_gross_profit_inr": 50000.0, "monthly_revenue_inr": 100000.0},
        parameters={"cogs_delta_pct": 15.0},
        projection_result={
            "cases": [
                {
                    "case_label": "Base Case",
                    "projected_revenue_inr": 100000.0,
                    "revenue_delta_inr": 0.0,
                    "revenue_delta_pct": 0.0,
                    "projected_cogs_inr": 57500.0,
                    "projected_gross_profit_inr": 42500.0,
                    "gross_profit_delta_inr": -7500.0,
                    "gross_margin_pct": 42.5,
                    "projected_opex_inr": 30000.0,
                    "projected_operating_profit_inr": 12500.0,
                    "operating_profit_delta_inr": -7500.0,
                    "cash_runway_days_estimated": 90,
                    "cash_runway_days_delta": -30,
                    "break_even_revenue_inr": 70588.0,
                }
            ]
        },
    )
    db_session.add(scenario)
    db_session.commit()

    all_types = [
        ReportType.EXECUTIVE_SUMMARY.value,
        ReportType.SALES_REVENUE_PERFORMANCE.value,
        ReportType.CUSTOMER_PERFORMANCE.value,
        ReportType.PRODUCT_PERFORMANCE.value,
        ReportType.DECISIONS_SUMMARY.value,
        ReportType.ALERTS_SUMMARY.value,
        ReportType.GOALS_PROGRESS.value,
        ReportType.DATA_QUALITY_AUDIT.value,
        ReportType.SCENARIO_COMPARISON.value,
    ]

    for r_type in all_types:
        # Preview
        prev_resp = client_a.post("/api/v1/reports/preview", json={"report_type": r_type})
        assert prev_resp.status_code == 200, f"Preview failed for {r_type}: {prev_resp.text}"
        data = prev_resp.json()
        assert len(data["key_findings"]) >= 1, f"Missing key findings for {r_type}"
        assert data["provenance"]["disclaimer"], f"Missing disclaimer for {r_type}"

        # Generate PDF
        gen_pdf = client_a.post("/api/v1/reports/generate", json={"report_type": r_type, "format": "PDF"})
        assert gen_pdf.status_code == 201, f"PDF generation failed for {r_type}: {gen_pdf.text}"
        assert gen_pdf.json()["status"] == "COMPLETED"

        # Generate CSV
        gen_csv = client_a.post("/api/v1/reports/generate", json={"report_type": r_type, "format": "CSV"})
        assert gen_csv.status_code == 201, f"CSV generation failed for {r_type}: {gen_csv.text}"
        assert gen_csv.json()["status"] == "COMPLETED"


def test_download_regenerates_missing_file_for_pdf_csv_xlsx(
    db_session: Session, test_setup, client_a, tmp_path, monkeypatch
):
    """Completed reports missing from ephemeral disk regenerate cleanly for PDF, CSV, and XLSX."""
    monkeypatch.setenv("REPORTS_STORAGE_DIR", str(tmp_path))

    for fmt in ("PDF", "CSV", "XLSX"):
        gen_resp = client_a.post(
            "/api/v1/reports/generate",
            json={"report_type": "executive_summary", "format": fmt},
        )
        assert gen_resp.status_code == 201
        rep = gen_resp.json()
        report_id = rep["report_id"]

        db_row = (
            db_session.query(BusinessReport)
            .filter(BusinessReport.report_id == report_id)
            .one()
        )
        stored_file = tmp_path / db_row.file_path
        assert stored_file.is_file()

        # Simulate ephemeral serverless container eviction
        stored_file.unlink()
        assert not stored_file.exists()

        dl_resp = client_a.get(f"/api/v1/reports/{report_id}/download")
        assert dl_resp.status_code == 200, f"Regeneration failed for {fmt}: {dl_resp.text}"
        assert stored_file.is_file()

        if fmt == "PDF":
            assert dl_resp.content.startswith(b"%PDF-")
            assert dl_resp.headers["content-type"].startswith("application/pdf")
        elif fmt == "CSV":
            text_out = dl_resp.content.decode("utf-8-sig")
            assert test_setup["biz1"].legal_name in text_out
        elif fmt == "XLSX":
            wb = openpyxl.load_workbook(io.BytesIO(dl_resp.content))
            assert "Summary" in wb.sheetnames

        detail = client_a.get(f"/api/v1/reports/{report_id}").json()
        assert detail["download_count"] == 1


def test_download_missing_file_preserves_tenant_isolation_and_restrictions(
    db_session: Session, test_setup, client_a, client_b, tmp_path, monkeypatch
):
    """Missing-file fallback must still enforce tenant ownership, status, archive, and path checks."""
    monkeypatch.setenv("REPORTS_STORAGE_DIR", str(tmp_path))

    gen_resp = client_a.post(
        "/api/v1/reports/generate",
        json={"report_type": "executive_summary", "format": "PDF"},
    )
    assert gen_resp.status_code == 201
    report_id = gen_resp.json()["report_id"]

    db_row = (
        db_session.query(BusinessReport)
        .filter(BusinessReport.report_id == report_id)
        .one()
    )
    stored_file = tmp_path / db_row.file_path
    stored_file.unlink()

    # 1. Cross-tenant user still gets 404 even though file is missing
    assert client_b.get(f"/api/v1/reports/{report_id}/download").status_code == 404

    # 2. Failed or incomplete status is never regenerated
    db_row.status = "FAILED"
    db_session.commit()
    assert client_a.get(f"/api/v1/reports/{report_id}/download").status_code == 404

    # 3. Archived report is never regenerated
    db_row.status = "COMPLETED"
    db_row.is_archived = True
    db_session.commit()
    assert client_a.get(f"/api/v1/reports/{report_id}/download").status_code == 404

    # 4. Path-traversal file_path still triggers 403 StorageSecurityError (no fallback)
    db_row.is_archived = False
    db_row.file_path = f"{test_setup['biz2'].id}/{report_id}.pdf"
    db_session.commit()
    assert client_a.get(f"/api/v1/reports/{report_id}/download").status_code == 403


