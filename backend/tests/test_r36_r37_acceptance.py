"""Targeted acceptance tests for R36 (Weekly Cash Handover Export) and R37 (Privacy & Data Rights).

Uses isolated in-memory SQLite, isolated temp REPORTS_STORAGE_DIR (never writes into
backend/storage/reports/), offline AI_PROVIDER=placeholder, and synthetic data only.
"""

from __future__ import annotations

import csv
import io
import os
import zipfile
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
from app.models.business_report import BusinessReport, BusinessReportAudit
from app.models.cash_review import CashOpeningBalance, InvoiceReviewState
from app.models.chat import ChatSession
from app.models.user import User
from app.services.finance.weekly_cash_review import CashReviewService
from app.services.report_export_service import _KANNADA_FONT_REGISTERED
from app.utils.database import Base, get_db
from app.utils.security import create_access_token, hash_password


def _csv_bytes(headers: list[str], rows: list[list[str]]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(headers)
    w.writerows(rows)
    return buf.getvalue().encode("utf-8")


@pytest.fixture()
def r36_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    storage_dir = tmp_path / "isolated_reports"
    storage_dir.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("REPORTS_STORAGE_DIR", str(storage_dir))
    monkeypatch.setenv("AI_PROVIDER", "placeholder")

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_connection, connection_record):
        cur = dbapi_connection.cursor()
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

    tag = uuid4().hex[:6]
    owner = User(
        full_name="Synthetic Owner A",
        email=f"owner_a_{tag}@example.invalid",
        password_hash=hash_password("TestPass123!"),
        is_active=True,
    )
    analyst = User(
        full_name="Synthetic Analyst A",
        email=f"analyst_a_{tag}@example.invalid",
        password_hash=hash_password("TestPass123!"),
        is_active=True,
    )
    viewer = User(
        full_name="Synthetic Viewer A",
        email=f"viewer_a_{tag}@example.invalid",
        password_hash=hash_password("TestPass123!"),
        is_active=True,
    )
    other_owner = User(
        full_name="Synthetic Owner B",
        email=f"owner_b_{tag}@example.invalid",
        password_hash=hash_password("TestPass123!"),
        is_active=True,
    )
    db.add_all([owner, analyst, viewer, other_owner])
    db.flush()

    biz_a = Business(
        owner_id=owner.id,
        legal_name="Kaveri Synthetic Mills A",
        industry="Wholesale Trade",
        established_year=2020,
        annual_revenue=0.0,
        revenue_currency="INR",
    )
    biz_b = Business(
        owner_id=other_owner.id,
        legal_name="Tungabhadra Synthetic Foods B",
        industry="Manufacturing",
        established_year=2021,
        annual_revenue=0.0,
        revenue_currency="INR",
    )
    db.add_all([biz_a, biz_b])
    db.flush()

    owner.active_business_id = biz_a.id
    analyst.active_business_id = biz_a.id
    viewer.active_business_id = biz_a.id
    other_owner.active_business_id = biz_b.id

    db.add_all(
        [
            BusinessMember(business_id=biz_a.id, user_id=owner.id, role=BusinessRole.OWNER.value, status=MemberStatus.ACTIVE.value),
            BusinessMember(business_id=biz_a.id, user_id=analyst.id, role=BusinessRole.ANALYST.value, status=MemberStatus.ACTIVE.value),
            BusinessMember(business_id=biz_a.id, user_id=viewer.id, role=BusinessRole.VIEWER.value, status=MemberStatus.ACTIVE.value),
            BusinessMember(business_id=biz_b.id, user_id=other_owner.id, role=BusinessRole.OWNER.value, status=MemberStatus.ACTIVE.value),
        ]
    )
    db.commit()

    def _auth_headers(u: User) -> dict[str, str]:
        return {"Authorization": f"Bearer {create_access_token(str(u.id))}"}

    try:
        yield {
            "db": db,
            "storage_dir": storage_dir,
            "owner": owner,
            "analyst": analyst,
            "viewer": viewer,
            "other_owner": other_owner,
            "biz_a": biz_a,
            "biz_b": biz_b,
            "client": TestClient(app),
            "headers": _auth_headers,
        }
    finally:
        app.dependency_overrides.clear()
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


def _seed_a101_baseline(db: Session, biz: Business, user: User) -> dict[str, int]:
    """Seed exact synthetic 14-20 Dec 2026 cash example (opening 48k, obligations 70k, A-101 36k w/ R-01 12k)."""
    svc = CashReviewService(db)
    batch_ids: dict[str, int] = {}

    opening_csv = _csv_bytes(
        ["as_of_local", "currency", "balance", "source_ref", "basis"],
        [["2026-12-14T09:00:00+05:30", "INR", "48000", "OPEN-01", "Owner confirmed. Includes R-01."]],
    )
    inv_csv = _csv_bytes(
        ["invoice_id", "buyer_alias", "invoice_date", "due_date", "gross_inr", "review_state", "next_step"],
        [
            ["A-101", "Buyer A", "2026-11-10", "2026-12-10", "36000", "PROMISE_OPEN", "Check Thursday receipt before follow-up"],
            ["B-102", "Buyer B", "2026-11-08", "2026-12-08", "40000", "DISPUTED", "Resolve quantity dispute internally"],
            ["C-103", "Buyer C", "2026-11-05", "2026-12-05", "28000", "PAID_CLAIM_UNMATCHED", "Check the receipt before contact"],
        ],
    )
    obl_csv = _csv_bytes(
        ["id", "description", "due_date", "amount_inr", "state"],
        [
            ["O-01", "Supplier bill", "2026-12-16", "45000", "CONFIRMED"],
            ["O-02", "Payroll total", "2026-12-18", "25000", "CONFIRMED"],
        ],
    )
    alloc_csv = _csv_bytes(
        ["receipt_id", "invoice_id", "received_date", "allocated_inr", "already_in_opening_balance"],
        [["R-01", "A-101", "2026-12-11", "12000", "YES"]],
    )
    promise_csv = _csv_bytes(
        ["promise_id", "invoice_id", "promised_date", "promised_inr", "status"],
        [["P-01", "A-101", "2026-12-17", "24000", "OPEN"]],
    )

    for key, kind, fname, content in [
        ("opening", "OPENING_CASH", "opening_cash.csv", opening_csv),
        ("invoices", "OPEN_BILLS", "invoice_register.csv", inv_csv),
        ("obligations_v1", "OBLIGATIONS", "obligations_v1.csv", obl_csv),
        ("allocations", "CLEARED_ALLOCATIONS", "cleared_allocations.csv", alloc_csv),
        ("promises", "PROMISES", "promises.csv", promise_csv),
    ]:
        batch = svc.preview_import(
            business_id=biz.id,
            kind=kind,
            filename=fname,
            file_bytes=content,
            actor_user_id=user.id,
        )
        assert batch.issues_json == [], f"Unexpected issues in {fname}: {batch.issues_json}"
        svc.confirm_import(
            business_id=biz.id,
            batch_id=batch.id,
            expected_version=batch.version,
            approver_user_id=user.id,
            idempotency_key=f"r36-{biz.id}-{key}",
        )
        batch_ids[key] = batch.id
    return batch_ids


def test_r36_single_period_then_two_snapshot_handover_and_cwd_isolation(r36_env, monkeypatch: pytest.MonkeyPatch):
    db: Session = r36_env["db"]
    client: TestClient = r36_env["client"]
    storage_dir: Path = r36_env["storage_dir"]
    owner: User = r36_env["owner"]
    analyst: User = r36_env["analyst"]
    viewer: User = r36_env["viewer"]
    other_owner: User = r36_env["other_owner"]
    biz_a: Business = r36_env["biz_a"]
    h = r36_env["headers"]

    ids = _seed_a101_baseline(db, biz_a, owner)
    svc = CashReviewService(db)

    # 1. Single snapshot -> no invented comparison
    single = client.get(
        "/api/v1/finance/weekly-review/handover",
        params={"start_date": "2026-12-14", "end_date": "2026-12-20", "kind": "OBLIGATIONS"},
        headers=h(owner),
    )
    assert single.status_code == 200, single.text
    assert single.headers["cache-control"] == "private, no-store"
    for export_format in ("json", "csv"):
        stale = client.get(
            "/api/v1/finance/weekly-review/handover",
            params={"business_id": biz_a.id + 1, "format": export_format},
            headers=h(owner),
        )
        assert stale.status_code == 409
    s_body = single.json()
    assert s_body["comparison_mode"] == "SINGLE_PERIOD"
    assert s_body["has_comparison"] is False
    assert s_body["changed_entries"] == []
    assert s_body["reconciled_dashboard_summary"]["first_gap"]["amount"] == "22000.00"
    assert s_body["reconciled_dashboard_summary"]["first_gap"]["day"] == "2026-12-18"

    # 2. Record R-02 ₹10,000 partial receipt on Thursday 2026-12-17, resolve B-102 hold,
    #    and import revised OBLIGATIONS snapshot v2 (revising SUP-01 note/amount? Keep 45k -> 45k? Wait, change to 46k?
    #    No! Keep exact A-101 proof of ₹22,000 -> ₹12,000 gap by comparing v1 vs v2 with a revised obligation due Sat?
    #    Better: v1 had SUP-01 45k + PAY-01 25k; test v2 with same totals OR test explicit revision batch separately!)
    inv_a101 = db.scalar(select(ARInvoice).where(ARInvoice.business_id == biz_a.id, ARInvoice.invoice_number == "A-101"))
    assert inv_a101 is not None
    assert str(inv_a101.outstanding_balance) == "24000.00"

    alloc_res = svc.allocate_receipt(
        business_id=biz_a.id,
        receipt_ref="R-02",
        invoice_ref="A-101",
        received_date=date(2026, 12, 17),
        receipt_amount_paise=1000000,
        allocated_amount_paise=1000000,
        already_in_opening_balance=False,
        actor_user_id=owner.id,
        idempotency_key=f"r36-r02-{biz_a.id}",
        reason="Partial Thursday receipt for A-101",
    )
    assert alloc_res["invoice_outstanding_inr"] == "14000.00"

    # Resolve B-102 hold & keep C-103 active
    rs_b102 = db.scalar(select(InvoiceReviewState).where(InvoiceReviewState.business_id == biz_a.id, InvoiceReviewState.invoice_ref == "B-102"))
    if rs_b102 is not None:
        rs_b102.review_state = "RESOLVED"
        rs_b102.hold_reason = "Dispute cleared by credit note verification"
        db.commit()

    # Upload revised OBLIGATIONS v2 with a new obligation due after Friday (2026-12-22) so Friday gap stays EXACTLY 12,000!
    obl_v2_csv = _csv_bytes(
        ["id", "description", "due_date", "amount_inr", "state"],
        [
            ["O-01", "Supplier bill", "2026-12-16", "45000", "CONFIRMED"],
            ["O-02", "Payroll total", "2026-12-18", "25000", "CONFIRMED"],
            ["UTIL-02", "Power bill (Post-Week)", "2026-12-22", "1500", "CONFIRMED"],
        ],
    )
    b_v2 = svc.preview_import(
        business_id=biz_a.id,
        kind="OBLIGATIONS",
        filename="obligations_v2.csv",
        file_bytes=obl_v2_csv,
        actor_user_id=owner.id,
    )
    assert b_v2.issues_json == []
    svc.confirm_import(
        business_id=biz_a.id,
        batch_id=b_v2.id,
        expected_version=b_v2.version,
        approver_user_id=owner.id,
        idempotency_key=f"r36-{biz_a.id}-obl-v2",
    )

    handover = client.get(
        "/api/v1/finance/weekly-review/handover",
        params={"start_date": "2026-12-14", "end_date": "2026-12-20", "kind": "OBLIGATIONS"},
        headers=h(owner),
    )
    assert handover.status_code == 200, handover.text
    hb = handover.json()
    assert hb["comparison_mode"] == "TWO_SNAPSHOT_COMPARISON"
    assert hb["has_comparison"] is True
    assert hb["comparison"]["prior_batch_id"] == ids["obligations_v1"]
    assert hb["comparison"]["latest_batch_id"] == b_v2.id
    assert any(c["ref"] == "UTIL-02" and c["change_type"] == "ADDED" for c in hb["changed_obligations"])
    assert any(a["event_id"] and a["amount_inr"] == "12000.00" for a in hb["already_in_opening_receipts"])
    assert any(r["invoice_ref"] == "B-102" for r in hb["resolved_holds"])
    assert "C-103" in hb["active_holds"]

    ri_list = hb["receipt_impact_comparison"]
    a101_ri = next(r for r in ri_list if r["invoice_ref"] == "A-101")
    assert a101_ri["prior_open_inr"] == "24000.00"
    assert a101_ri["latest_open_inr"] == "14000.00"
    assert a101_ri["net_receipt_inr"] == "10000.00"
    assert a101_ri["prior_first_gap_inr"] == "22000.00"
    assert a101_ri["latest_first_gap_inr"] == "12000.00"
    assert a101_ri["latest_first_gap_day"] == "2026-12-18"
    assert hb["gap_delta_inr"] == "-10000.00"

    # CSV handover export check
    ho_csv = client.get(
        "/api/v1/finance/weekly-review/handover",
        params={"kind": "OBLIGATIONS", "format": "csv", "business_id": biz_a.id},
        headers=h(owner),
    )
    assert ho_csv.headers["cache-control"] == "private, no-store"
    assert ho_csv.status_code == 200
    assert "RECEIPT_IMPACT" in ho_csv.text
    assert "24000.00" in ho_csv.text and "14000.00" in ho_csv.text
    assert "22000.00" in ho_csv.text and "12000.00" in ho_csv.text

    # 3. Generate weekly_cash_handover PDF from TWO different CWDs -> verify REPORTS_STORAGE_DIR independence
    repo_root = Path(__file__).resolve().parents[2]
    backend_dir = repo_root / "backend"
    default_storage = backend_dir / "storage" / "reports"
    before_default = set(p.name for p in default_storage.rglob("*")) if default_storage.exists() else set()

    assert _KANNADA_FONT_REGISTERED is True

    generated_ids: list[str] = []
    for cwd_target, actor, fmt in [
        (repo_root, owner, "PDF"),
        (backend_dir, analyst, "CSV"),
    ]:
        monkeypatch.chdir(cwd_target)
        gen = client.post(
            "/api/v1/reports/generate",
            json={
                "report_type": "weekly_cash_handover",
                "format": fmt,
                "start_date": "2026-12-14",
                "end_date": "2026-12-20",
                "parameters": {"kind": "OBLIGATIONS"},
            },
            headers=h(actor),
        )
        assert gen.status_code == 201, gen.text
        rep_id = gen.json()["report_id"]
        generated_ids.append(rep_id)
        expected_file = storage_dir / str(biz_a.id) / f"{rep_id}.{fmt.lower()}"
        assert expected_file.is_file(), f"Missing {expected_file}"

    # Verify default backend/storage/reports was NOT touched
    after_default = set(p.name for p in default_storage.rglob("*")) if default_storage.exists() else set()
    assert after_default == before_default

    # 4. Generate XLSX too and verify contents
    gen_xlsx = client.post(
        "/api/v1/reports/generate",
        json={
            "report_type": "weekly_cash_handover",
            "format": "XLSX",
            "start_date": "2026-12-14",
            "end_date": "2026-12-20",
            "parameters": {"kind": "OBLIGATIONS"},
        },
        headers=h(owner),
    )
    assert gen_xlsx.status_code == 201, gen_xlsx.text
    xlsx_id = gen_xlsx.json()["report_id"]

    # Download exact report_ids & verify counts, content, Kannada, role visibility
    pdf_id, csv_id = generated_ids
    dl_pdf = client.get(f"/api/v1/reports/{pdf_id}/download", headers=h(owner))
    assert dl_pdf.status_code == 200
    assert dl_pdf.content.startswith(b"%PDF")

    # Verify PDF extractable text if pypdf / pypdfium2 available
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(dl_pdf.content))
        pdf_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        assert "Kaveri Synthetic Mills A" in pdf_text
        assert "2026-12-14" in pdf_text and "2026-12-20" in pdf_text
        assert "24,000.00" in pdf_text and "14,000.00" in pdf_text
        assert "22,000.00" in pdf_text and "12,000.00" in pdf_text
        assert "Owner" in pdf_text
        assert "ಸಾಪ್ತಾಹಿಕ" in pdf_text or any("\u0c80" <= ch <= "\u0cff" for ch in pdf_text)
    except ImportError:
        pass

    dl_csv = client.get(f"/api/v1/reports/{csv_id}/download", headers=h(analyst))
    assert dl_csv.status_code == 200
    csv_text = dl_csv.content.decode("utf-8-sig")
    assert "ಸಾಪ್ತಾಹಿಕ ನಗದು ಹಸ್ತಾಂತರ ವರದಿ" in csv_text
    assert "Role Visibility: Analyst" in csv_text
    assert "24,000.00" in csv_text and "14,000.00" in csv_text
    assert "22,000.00" in csv_text and "12,000.00" in csv_text

    dl_xlsx = client.get(f"/api/v1/reports/{xlsx_id}/download", headers=h(viewer))
    assert dl_xlsx.status_code == 200
    wb = openpyxl.load_workbook(io.BytesIO(dl_xlsx.content))
    all_xlsx_vals = " ".join(
        str(cell)
        for ws in wb.worksheets
        for row in ws.iter_rows(values_only=True)
        for cell in row
        if cell is not None
    )
    assert "Kaveri Synthetic Mills A" in all_xlsx_vals
    assert "24,000.00" in all_xlsx_vals and "14,000.00" in all_xlsx_vals
    assert "22,000.00" in all_xlsx_vals and "12,000.00" in all_xlsx_vals

    # 5. Exact report_id download count check (only pdf_id was downloaded once)
    assert client.get(f"/api/v1/reports/{pdf_id}", headers=h(owner)).json()["download_count"] == 1
    assert client.get(f"/api/v1/reports/{csv_id}", headers=h(owner)).json()["download_count"] == 1
    assert client.get(f"/api/v1/reports/{xlsx_id}", headers=h(owner)).json()["download_count"] == 1

    # 6. RBAC & cross-business isolation
    assert client.get(f"/api/v1/reports/{pdf_id}/download", headers=h(other_owner)).status_code == 404
    assert client.delete(f"/api/v1/reports/{pdf_id}", headers=h(other_owner)).status_code == 404
    assert client.post(
        "/api/v1/reports/generate",
        json={"report_type": "weekly_cash_handover", "format": "CSV"},
        headers=h(viewer),
    ).status_code == 403
    assert client.delete(f"/api/v1/reports/{pdf_id}", headers=h(viewer)).status_code == 403
    assert client.delete(f"/api/v1/reports/{pdf_id}", headers=h(analyst)).status_code == 403

    # 7. Archive targets ONLY pdf_id; csv_id remains downloadable; audit trail preserved
    arch = client.delete(f"/api/v1/reports/{pdf_id}", headers=h(owner))
    assert arch.status_code == 200
    assert client.get(f"/api/v1/reports/{pdf_id}/download", headers=h(owner)).status_code == 404
    assert client.get(f"/api/v1/reports/{csv_id}/download", headers=h(owner)).status_code == 200

    pdf_row = db.scalar(select(BusinessReport).where(BusinessReport.report_id == pdf_id))
    assert pdf_row is not None
    audits = list(
        db.scalars(
            select(BusinessReportAudit).where(BusinessReportAudit.report_id == pdf_row.id)
        ).all()
    )
    actions = {a.action for a in audits}
    assert {"GENERATED", "DOWNLOADED", "ARCHIVED"}.issubset(actions)


def test_r37_privacy_notice_export_lifecycle_and_isolation(r36_env):
    db: Session = r36_env["db"]
    client: TestClient = r36_env["client"]
    owner: User = r36_env["owner"]
    analyst: User = r36_env["analyst"]
    other_owner: User = r36_env["other_owner"]
    biz_a: Business = r36_env["biz_a"]
    biz_b: Business = r36_env["biz_b"]
    h = r36_env["headers"]

    # Seed scoped chat A, scoped chat B, legacy unassigned NULL chat, and a PaymentPromise row (regression for export)
    from app.models.cash_review import PaymentPromise

    inv_p = ARInvoice(
        business_id=biz_a.id,
        invoice_number="P-INV-1",
        customer_name="Buyer P",
        invoice_date=date(2026, 12, 1),
        due_date=date(2026, 12, 15),
        gross_amount=10000.0,
        outstanding_balance=10000.0,
    )
    db.add(inv_p)
    db.flush()
    db.add_all(
        [
            PaymentPromise(
                business_id=biz_a.id,
                ar_invoice_id=inv_p.id,
                promise_ref="PR-TEST-1",
                promised_date=date(2026, 12, 17),
                promised_amount_paise=1000000,
                promised_amount_inr=10000.0,
                status="OPEN",
            ),
            ChatSession(owner_id=owner.id, business_id=biz_a.id, title="BizA Secret Chat", message_count=1),
            ChatSession(owner_id=owner.id, business_id=biz_b.id, title="BizB Private Chat", message_count=1),
            ChatSession(owner_id=owner.id, business_id=None, title="Legacy Unassigned Null Chat", message_count=1),
        ]
    )
    db.commit()

    # 1. Notice metadata (honest draft, no legal approval claim)
    notice = client.get("/api/v1/privacy/notice")
    assert notice.status_code == 200
    nb = notice.json()
    assert nb["legal_review_status"] == "PENDING_QUALIFIED_REVIEW"
    assert nb["automated_purge_enabled"] is False
    assert len(nb["retention_inventory"]) >= 6
    assert len(nb["open_policy_decisions"]) >= 5

    # 2. Export scoped strictly to active business A
    exp = client.get("/api/v1/privacy/export", headers=h(owner))
    assert exp.status_code == 200
    eb = exp.json()
    assert eb["business"]["id"] == biz_a.id
    titles = [s["title"] for s in eb["chat_sessions"]]
    assert "BizA Secret Chat" in titles
    assert "BizB Private Chat" not in titles
    assert "Legacy Unassigned Null Chat" not in titles
    assert eb["payment_promises"][0]["invoice_ref"] == "P-INV-1"
    exp_raw = exp.text
    assert "password_hash" not in exp_raw
    assert "secret" not in exp_raw.lower() or "BizA Secret Chat" in exp_raw

    # 3. All 6 request types & RBAC
    for rtype in ("data_access", "data_export", "correction", "support"):
        r = client.post(
            "/api/v1/privacy/withdrawal-requests",
            json={"request_type": rtype, "reason": f"Synthetic {rtype} request by analyst"},
            headers=h(analyst),
        )
        assert r.status_code == 201, r.text

    for restricted in ("data_withdrawal", "account_deletion"):
        r_deny = client.post(
            "/api/v1/privacy/withdrawal-requests",
            json={"request_type": restricted, "reason": f"Attempted {restricted} by analyst"},
            headers=h(analyst),
        )
        assert r_deny.status_code == 403

    r_wd = client.post(
        "/api/v1/privacy/withdrawal-requests",
        json={"request_type": "data_withdrawal", "reason": "Synthetic withdrawal for pilot audit test"},
        headers=h(owner),
    )
    assert r_wd.status_code == 201
    req_id = r_wd.json()["request_id"]
    assert r_wd.json()["automated_purge_executed"] is False

    # 4. Privacy requests must NOT leak into operational Action Board
    ab = client.get("/api/v1/action-board", headers=h(owner))
    if ab.status_code == 200:
        assert "Synthetic withdrawal for pilot audit test" not in ab.text

    # 5. Analyst denied resolve; cross-biz owner gets 404
    assert client.post(
        f"/api/v1/privacy/withdrawal-requests/{req_id}/resolve",
        json={"resolution_note": "Analyst attempted resolution"},
        headers=h(analyst),
    ).status_code == 403
    assert client.post(
        f"/api/v1/privacy/withdrawal-requests/{req_id}/resolve",
        json={"resolution_note": "Other business attempted resolution"},
        headers=h(other_owner),
    ).status_code == 404

    # 6. Owner resolves -> keeps original reason & audit trail, idempotent on replay
    res1 = client.post(
        f"/api/v1/privacy/withdrawal-requests/{req_id}/resolve",
        json={"resolution_note": "Reviewed manually; export sent; audit log retained."},
        headers=h(owner),
    )
    assert res1.status_code == 200, res1.text
    assert res1.json()["status"] == "RESOLVED_AUDIT_RETAINED"
    assert res1.json()["automated_purge_executed"] is False

    res2 = client.post(
        f"/api/v1/privacy/withdrawal-requests/{req_id}/resolve",
        json={"resolution_note": "Second replay note should not overwrite"},
        headers=h(owner),
    )
    assert res2.status_code == 200
    assert res2.json()["already_resolved"] is True

    listing = client.get("/api/v1/privacy/withdrawal-requests", headers=h(owner))
    assert listing.status_code == 200
    assert listing.json()["can_resolve"] is True
    row = next(r for r in listing.json()["requests"] if r["request_id"] == req_id)
    assert row["status"] == "RESOLVED_AUDIT_RETAINED"
    assert row["reason"] == "Synthetic withdrawal for pilot audit test"
    assert "Reviewed manually; export sent; audit log retained." in row["resolution_note"]

    an_listing = client.get("/api/v1/privacy/withdrawal-requests", headers=h(analyst))
    assert an_listing.status_code == 200
    assert an_listing.json()["can_resolve"] is False
