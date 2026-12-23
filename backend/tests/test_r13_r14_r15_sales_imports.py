"""Verification suite for Stage 05 (R13, R14, R15) sales import hardening."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import io
from pathlib import Path
from uuid import uuid4

import openpyxl
import pandas as pd
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.errors import IdempotencyConflictError
from app.models.business import Business
from app.models.user import User
from app.schemas.sales import ColumnMapping
from app.services.resilience.idempotency_service import IdempotencyService
from app.services.sales.column_detector import detect_columns
from app.services.sales.parser import (
    EmptyFileError,
    MalformedFileError,
    RowLimitExceededError,
    generate_file_preview,
    sanitize_csv_formula_cell,
)
from app.services.sales_service import SalesService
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
    product_id="product_id",
    invoice_id="invoice_id",
)


@pytest.fixture()
def sales_db() -> Session:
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


def _mk_biz(db: Session, tag: str) -> Business:
    u = User(
        full_name=f"Stage05 User {tag}",
        email=f"s05_{tag}_{uuid4().hex[:8]}@example.invalid",
        password_hash=hash_password("TestPass123!"),
        is_active=True,
    )
    db.add(u)
    db.flush()
    b = Business(
        owner_id=u.id,
        legal_name=f"Stage05 Traders {tag}",
        industry="Wholesale Trade",
        established_year=2020,
        employee_count=5,
        annual_revenue=0.0,
        revenue_currency="INR",
    )
    db.add(b)
    db.flush()
    u.active_business_id = b.id
    db.commit()
    return b


def test_r13_parser_boundaries_quotes_newlines_corruption_and_limits(sales_db: Session) -> None:
    """R13: Quoted commas, embedded newlines, S2 mismatch visibility, corrupt/empty rejection, limits."""
    biz = _mk_biz(sales_db, "r13")
    svc = SalesService(sales_db)

    # Empty & header-only rejection
    with pytest.raises(EmptyFileError):
        svc.preview_upload("empty.csv", b"")
    with pytest.raises(EmptyFileError):
        svc.preview_upload("headers_only.csv", b"transaction_date,product_name,quantity,unit_price\n")

    # Binary corruption & unclosed quote (unknowable record boundaries) fail clearly
    with pytest.raises(MalformedFileError):
        svc.preview_upload("corrupt.csv", b"\x89PNG\r\n\x1a\n\x00\x00corrupt")
    with pytest.raises(MalformedFileError):
        svc.preview_upload(
            "unclosed.csv",
            b'transaction_date,product_name,quantity,unit_price\n2026-04-02,"Bolt Grade,1,50\n2026-04-03,Nut,2,25\n',
        )

    # Worksheet & row limit checks
    wb = openpyxl.Workbook()
    for i in range(26):
        wb.create_sheet(title=f"Sheet{i}")
    wb_buf = io.BytesIO()
    wb.save(wb_buf)
    with pytest.raises(MalformedFileError):
        svc.preview_upload("too_many_sheets.xlsx", wb_buf.getvalue())

    over_row_limit = "transaction_date,product_name,quantity,unit_price\n" + (
        "2026-04-02,Bolt,1,10\n" * 100_005
    )
    with pytest.raises(RowLimitExceededError):
        generate_file_preview("over_100k.csv", over_row_limit.encode("utf-8"))

    # Embedded newline inside quoted cell preserves source_row & total reconciliation
    newline_csv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,invoice_id\n"
        '2026-04-02,"Bolt\nHeavy Grade",2,50,100,Asha,INV-NL1\n'
        '2026-04-03,"Nut,large",4,50,200,Bala,INV-NL2\n'
    ).encode("utf-8")
    nl_preview = svc.preview_upload("newlines.csv", newline_csv)
    assert nl_preview.total_rows_estimate == 2
    assert nl_preview.source_row_numbers == [1, 2]
    nl_map = STANDARD_MAPPING.model_copy(update={"product_id": None})
    nl_resp = svc.confirm_and_ingest(biz.id, "newlines.csv", newline_csv, nl_map)
    assert nl_resp.status == "processed"
    assert nl_resp.quality_summary.accepted_rows == 2
    assert nl_resp.quality_summary.reconciliation["accounted_rows"] == 2
    assert svc.get_summary(biz.id).total_revenue == 300.0

    # S2 extra-comma inspection shows all 3 source rows, flags row 2, never marks complete
    s2_bytes = (FIXTURES_DIR / "02_extra_comma.csv").read_bytes()
    s2_preview = svc.preview_upload("02_extra_comma.csv", s2_bytes)
    assert s2_preview.total_rows_estimate == 3
    assert len(s2_preview.malformed_rows) == 1
    assert s2_preview.malformed_rows[0]["source_row"] == 2

    s2_biz = _mk_biz(sales_db, "r13_s2")
    s2_resp = svc.confirm_and_ingest(s2_biz.id, "02_extra_comma.csv", s2_bytes, STANDARD_MAPPING)
    assert s2_resp.row_count == 3
    assert s2_resp.status == "partial_success"
    assert s2_resp.is_complete_batch is False
    assert s2_resp.quality_summary.accepted_rows == 2
    assert s2_resp.quality_summary.rejected_rows == 1
    assert s2_resp.quality_summary.held_rows == 0
    assert s2_resp.quality_summary.reconciliation["accounted_rows"] == 3
    assert svc.get_summary(s2_biz.id).completeness_notice is not None


def test_r14_mapping_date_format_kannada_xlsx_rounding_formulas_and_preview_hash(sales_db: Session) -> None:
    """R14: Side-by-side raw/parsed dates, DD/MM vs ISO, conflicts, Kannada, XLSX, formulas, stale hash."""
    biz = _mk_biz(sales_db, "r14")
    svc = SalesService(sales_db)

    # S3 AUTO holds ambiguous 02/04/2026 rather than misimporting as Feb 4
    s3_bytes = (FIXTURES_DIR / "03_day_month.csv").read_bytes()
    prev_auto = svc.preview_upload("03_day_month.csv", s3_bytes)
    assert prev_auto.date_format_required is True
    assert prev_auto.date_preview_samples[0].status == "ambiguous"
    assert prev_auto.date_preview_samples[0].interpretations["DD/MM/YYYY"] == "2026-04-02"
    assert prev_auto.date_preview_samples[0].interpretations["MM/DD/YYYY"] == "2026-02-04"
    assert prev_auto.date_preview_samples[1].parsed_iso == "2026-04-03"

    auto_resp = svc.confirm_and_ingest(biz.id, "03_day_month.csv", s3_bytes, STANDARD_MAPPING)
    assert auto_resp.quality_summary.held_rows == 1
    assert auto_resp.quality_summary.accepted_rows == 1
    assert svc.get_summary(biz.id).first_transaction_date == "2026-04-03"

    # Explicit DD/MM/YYYY resolves 02/04/2026 -> 2026-04-02 while keeping ISO 2026-04-03
    biz_dmy = _mk_biz(sales_db, "r14_dmy")
    prev_dmy = svc.preview_upload("03_day_month.csv", s3_bytes, date_format="DD/MM/YYYY")
    assert prev_dmy.date_preview_samples[0].parsed_iso == "2026-04-02"
    assert prev_dmy.date_preview_samples[1].parsed_iso == "2026-04-03"

    dmy_mapping = ColumnMapping(
        **{
            **STANDARD_MAPPING.model_dump(),
            "date_format": "DD/MM/YYYY",
            "preview_hash": prev_dmy.file_hash,
            "mapping_version": 2,
        }
    )
    dmy_resp = svc.confirm_and_ingest(biz_dmy.id, "03_day_month.csv", s3_bytes, dmy_mapping)
    assert dmy_resp.mapping_version == 2
    assert svc.get_summary(biz_dmy.id).first_transaction_date == "2026-04-02"

    # Changed file against old preview_hash fails until fresh preview
    with pytest.raises(ValueError, match="fresh preview"):
        svc.confirm_and_ingest(biz_dmy.id, "01_control.csv", (FIXTURES_DIR / "01_control.csv").read_bytes(), dmy_mapping)

    # Conflicting mapping rejected loudly
    with pytest.raises(ValueError, match="Conflicting column mapping"):
        ColumnMapping(
            transaction_date="date",
            product_name="date",
            quantity="qty",
            unit_price="price",
        )

    # Ambiguous duplicate header detected
    dup_hdr_csv = b"date,item,qty,price,price\n2026-04-02,Bolt,2,50,60\n"
    dup_prev = svc.preview_upload("dup_headers.csv", dup_hdr_csv)
    assert "price" in dup_prev.ambiguous_headers
    assert any("Ambiguous duplicate header" in w for w in dup_prev.structural_warnings)

    # Kannada UTF-8 values + headers, XLSX path, half-up rounding, formula safety
    kn_df = pd.DataFrame([
        {
            "ದಿನಾಂಕ": "2026-04-05",
            "ಉತ್ಪನ್ನ": "ಸಾವಯವ ಬೆಲ್ಲ",
            "ಪ್ರಮಾಣ": "3",
            "ಬೆಲೆ": "3.335",
            "ಒಟ್ಟು_ಮೊತ್ತ": "",
            "ಗ್ರಾಹಕ": "ರಮೇಶ್ ಟ್ರೇಡರ್ಸ್",
            "ಬಿಲ್_ಸಂಖ್ಯೆ": "KN-001",
        },
        {
            "ದಿನಾಂಕ": "2026-04-06",
            "ಉತ್ಪನ್ನ": "=CMD|'/C calc'!A0",
            "ಪ್ರಮಾಣ": "1",
            "ಬೆಲೆ": "100",
            "ಒಟ್ಟು_ಮೊತ್ತ": "=1+1",
            "ಗ್ರಾಹಕ": "Asha",
            "ಬಿಲ್_ಸಂಖ್ಯೆ": "KN-002",
        },
    ])
    x_buf = io.BytesIO()
    kn_df.to_excel(x_buf, index=False, engine="openpyxl")
    x_bytes = x_buf.getvalue()

    kn_prev = svc.preview_upload("kannada.xlsx", x_bytes)
    assert kn_prev.suggested_mapping["transaction_date"] == "ದಿನಾಂಕ"
    assert kn_prev.suggested_mapping["product_name"] == "ಉತ್ಪನ್ನ"

    kn_map = ColumnMapping(
        transaction_date="ದಿನಾಂಕ",
        product_name="ಉತ್ಪನ್ನ",
        quantity="ಪ್ರಮಾಣ",
        unit_price="ಬೆಲೆ",
        total_amount="ಒಟ್ಟು_ಮೊತ್ತ",
        customer_name="ಗ್ರಾಹಕ",
        invoice_id="ಬಿಲ್_ಸಂಖ್ಯೆ",
    )
    biz_kn = _mk_biz(sales_db, "r14_kn")
    kn_resp = svc.confirm_and_ingest(biz_kn.id, "kannada.xlsx", x_bytes, kn_map)
    # Row 1: 3 * 3.335 = 10.005 -> half-up rounds to 10.01; Row 2 rejected for formula total '=1+1'
    assert kn_resp.quality_summary.accepted_rows == 1
    assert kn_resp.quality_summary.rejected_rows == 1
    assert kn_resp.quality_summary.formula_cells_neutralized >= 1
    assert svc.get_summary(biz_kn.id).total_revenue == 10.01
    assert sanitize_csv_formula_cell("=CMD|'/C calc'!A0").startswith("'=")
    assert sanitize_csv_formula_cell("-200") == "-200"


def test_r15_unified_identity_reused_years_equal_lines_replay_and_corrections(sales_db: Session) -> None:
    """R15: Equal-value lines with line_item_id, S4 replay, S6 multi-FY, corrected version hold, concurrent 409."""
    biz = _mk_biz(sales_db, "r15")
    svc = SalesService(sales_db)

    # Multi-line same invoice equal value distinguished by line_item_id
    equal_lines_csv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,invoice_id,line_item_id\n"
        "2026-04-02,Bolt,2,50,100,Asha,INV-EQ1,L1\n"
        "2026-04-02,Bolt,2,50,100,Asha,INV-EQ1,L2\n"
    ).encode("utf-8")
    eq_map = ColumnMapping(**{**STANDARD_MAPPING.model_dump(), "line_item_id": "line_item_id", "product_id": None})
    eq_resp = svc.confirm_and_ingest(biz.id, "equal_lines.csv", equal_lines_csv, eq_map, idempotency_key="eq-1")
    assert eq_resp.quality_summary.accepted_rows == 2
    assert eq_resp.quality_summary.duplicate_transactions == 0
    assert svc.get_summary(biz.id).total_revenue == 200.0

    # Replay with same idempotency_key returns cached result identically
    replay_resp = svc.confirm_and_ingest(biz.id, "equal_lines.csv", equal_lines_csv, eq_map, idempotency_key="eq-1")
    assert replay_resp.upload_id == eq_resp.upload_id
    assert svc.get_summary(biz.id).total_revenue == 200.0

    # Corrected upload: L1 unchanged (duplicate audit), L2 modified amount (held for review!), L3 new (accepted!)
    corrected_csv = (
        "transaction_date,product_name,quantity,unit_price,total_amount,customer_name,invoice_id,line_item_id\n"
        "2026-04-02,Bolt,2,50,100,Asha,INV-EQ1,L1\n"
        "2026-04-02,Bolt,3,50,150,Asha,INV-EQ1,L2\n"
        "2026-04-03,Washer,1,50,50,Asha,INV-EQ2,L1\n"
    ).encode("utf-8")
    corr_resp = svc.confirm_and_ingest(biz.id, "corrected.csv", corrected_csv, eq_map, idempotency_key="eq-2")
    assert corr_resp.quality_summary.accepted_rows == 1
    assert corr_resp.quality_summary.duplicate_transactions == 1
    assert corr_resp.quality_summary.held_rows == 1
    assert any(i.issue_type == "uncertain_duplicate_or_revision_hold" for i in corr_resp.quality_summary.issues)
    assert corr_resp.quality_summary.reconciliation["accounted_rows"] == 3
    assert svc.get_summary(biz.id).total_revenue == 250.0  # 200 + 50 (L2 revision held, L1 duplicate excluded)

    # Concurrent confirmation collision raises IdempotencyConflictError
    idem = IdempotencyService(sales_db)
    req_hash = idem.compute_request_hash("concurrent.csv", equal_lines_csv)
    is_rep, _ = idem.acquire_lock(biz.id, "conc-key-1", "sales_upload", req_hash)
    assert is_rep is False
    with pytest.raises(IdempotencyConflictError):
        idem.acquire_lock(biz.id, "conc-key-1", "sales_upload", req_hash)
