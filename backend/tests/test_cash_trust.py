"""Offline cash-control regressions with independent business memberships and synthetic data."""
from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.models.accounts_receivable import ARInvoice, CustomerPayment
from app.models.cash_review import CashControlEvent, CashOpeningBalance
from app.services.finance.weekly_cash_review import CashReviewService
from test_r36_r37_acceptance import _seed_a101_baseline, r36_env  # noqa: F401

BASE = "/api/v1/finance/trust"


class Workspace:
    def __init__(self, env):
        self.env, self.db, self.client = env, env["db"], env["client"]
        self.cash = CashReviewService(self.db)
        self.biz, self.actor = env["biz_a"].id, env["owner"].id

    def headers(self, role):
        return self.env["headers"](self.env[role])

    def overview(self, role="owner"):
        resp = self.client.get(BASE, params={"business_id": self.biz}, headers=self.headers(role))
        assert resp.status_code == 200, resp.text
        return resp.json()

    def post(self, path, role="owner", status=200, version=0, **args):
        body = {"business_id": self.biz, "version": version, "reason": "Checked against paper records", **args}
        resp = self.client.post(BASE + path, headers=self.headers(role), json=body)
        assert resp.status_code == status, resp.text
        return resp.json()

    def preview(self, rows, kind="OPENING_CASH"):
        return self.cash.preview_import(business_id=self.biz, actor_user_id=self.actor, kind=kind,
                                        filename="source.csv", file_bytes=rows.encode())

    def opening(self, amt="48000", ref="OPEN-01", day="2026-12-14"):
        return self.preview("as_of_local,currency,balance,source_ref,basis\n"
                            f"{day}T09:00:00+05:30,INR,{amt},{ref},Owner confirmed. Includes R-01.\n")

    def confirm(self, batch):
        return self.cash.confirm_import(business_id=self.biz, batch_id=batch.id, expected_version=batch.version,
                                        approver_user_id=self.actor, idempotency_key=f"test-{batch.id}")


@pytest.fixture()
def ws(r36_env):
    return Workspace(r36_env)


@pytest.fixture()
def seeded(ws):
    _seed_a101_baseline(ws.db, ws.env["biz_a"], ws.env["owner"])
    return ws


def test_opening_stale_preview_duplicate_and_changed_amount(ws):
    assert ws.overview()["week"]["opening"] is None
    pending = ws.opening("50000")
    ws.confirm(ws.opening())
    with pytest.raises(RuntimeError, match="different details"):
        ws.confirm(pending)
    ws.db.rollback()
    assert ws.confirm(ws.opening("48000.00")).status == "NO_CHANGE"
    wrong = ws.opening("50000")
    assert wrong.issues_json[0]["code"] == "OPENING_CONFLICT"
    with pytest.raises(ValueError, match="unresolved"):
        ws.confirm(wrong)
    ws.db.rollback()
    assert ws.opening(ref="OTHER").issues_json
    assert ws.opening(day="2026-12-15").issues_json
    assert ws.overview()["week"]["opening"] == "48000.00"


def test_dual_approval_history_and_replay(seeded):
    w = seeded
    first = w.overview()
    assert first["week"]["first_gap"]["amount"] == "22000.00"
    assert first["checks"]["issue_count"] == 0
    assert first["cleared_receipts"] == []
    payload = dict(opening_id=first["opening_id"], previous_inr="48000.00", amount_inr="50000.01")
    w.post("/corrections", "viewer", 403, **payload)
    w.post("/corrections", "analyst", 422, **{**payload, "amount_inr": "1.789"})
    w.post("/corrections", "owner", 409, **{**payload, "previous_inr": "1.00"})
    req = w.post("/corrections", "analyst", **payload)["version"]
    assert w.overview()["week"]["opening"] == "48000.00"
    assert w.overview("viewer")["pending"] == w.overview("viewer")["history"] == []
    w.post("/corrections", "owner", 409, version=req, **payload)
    w.post("/period", "owner", 409, version=req, through_date="2020-02-01")
    path = f"/corrections/{req}/decision"
    w.post(path, "other_owner", 409, version=req, action="APPROVED")
    w.post(path, "analyst", 403, version=req, action="APPROVED")
    w.post(path, "owner", 403, version=req, action="WITHDRAWN")
    end = w.post(path, version=req, action="APPROVED")["version"]
    w.post(path, "owner", 409, version=req, action="APPROVED")
    w.post(path, "owner", 404, version=end, action="APPROVED")
    final = w.overview()
    assert not final["pending"] and final["week"]["opening"] == "50000.01"
    assert final["week"]["first_gap"]["amount"] == "19999.99"
    assert w.db.scalar(select(CashOpeningBalance.balance_inr)) == Decimal("50000.01")
    decision = next(item for item in final["history"] if item["action"] == "APPROVED")
    assert decision["before"] == "48000.00" and decision["after"] == "50000.01"
    assert decision["request_id"] == req and decision["actor"] == w.actor
    assert w.opening().issues_json[0]["code"] == "OPENING_CONFLICT"


def test_self_approval_withdraw_and_decline(ws):
    ws.confirm(ws.opening())
    payload = dict(opening_id=ws.overview()["opening_id"], previous_inr="48000", amount_inr="5")
    req = ws.post("/corrections", **payload)["version"]
    path = f"/corrections/{req}/decision"
    ws.post(path, "owner", 403, version=req, action="APPROVED")
    version = ws.post(path, version=req, action="WITHDRAWN")["version"]
    req = ws.post("/corrections", "analyst", version=version, **payload)["version"]
    ws.post(f"/corrections/{req}/decision", version=req, action="DECLINED")
    assert ws.overview()["week"]["opening"] == "48000.00"


def test_period_owner_stale_previews_and_writes(ws):
    ws.confirm(ws.opening(day="2020-01-01"))
    pending = ws.opening(day="2020-01-03", ref="LATER")
    ws.post("/period", "analyst", 403, through_date="2020-01-03")
    ws.post("/period", "owner", 422, through_date="2999-01-01")
    v = ws.post("/period", through_date="2020-01-03")["version"]
    assert ws.overview()["closed_through"] == "2020-01-03"
    assert ws.opening(day="2020-01-02", ref="OLD").issues_json
    with pytest.raises(RuntimeError, match="closed through"):
        ws.confirm(pending)
    ws.db.rollback()
    with pytest.raises(ValueError, match="closed through"):
        ws.cash.allocate_receipt(business_id=ws.biz, invoice_ref="INV", received_date=date(2020, 1, 3),
            receipt_ref="RC", receipt_amount_paise=100, allocated_amount_paise=100)
    ws.db.rollback()
    ws.post("/period", "owner", 422, version=v)
    ws.post("/period", through_date=None, version=v)
    assert ws.overview()["closed_through"] is None
    assert ws.confirm(pending).status == "APPROVED_POSTED"


def test_distinct_buyer_codes_atomic_split_and_integrity(ws):
    bills = ("invoice_id,buyer_alias,invoice_date,due_date,gross_inr,buyer_id\n"
             "A,Shop,2020-01-01,2020-01-05,10,ONE\nB,Shop,2020-01-01,2020-01-05,10,TWO\n"
             "C,New name,2020-01-01,2020-01-05,10,ONE\n")
    ws.confirm(ws.preview(bills, "OPEN_BILLS"))
    assert ws.overview()["checks"]["alias_only"] == 0
    args = dict(business_id=ws.biz, receipt_ref="RC", received_date=date(2020, 1, 4), total_paise=200,
                already_in_opening_balance=False, actor_user_id=ws.actor, request_key="test")
    with pytest.raises(ValueError, match="single identified"):
        ws.cash.split_receipt(**args, lines=[("A", 100), ("B", 100)])
    assert ws.db.scalar(select(CustomerPayment)) is None
    ws.cash.split_receipt(**args, lines=[("A", 100), ("C", 100)])
    assert ws.overview()["checks"]["issue_count"] == 0
    inv = ws.db.scalar(select(ARInvoice).where(ARInvoice.invoice_number == "A"))
    inv.outstanding_balance = Decimal("8")
    ws.db.commit()
    assert ws.overview()["checks"]["issues"] == [{"kind": "Invoice balance", "ref": "A"}]


def test_read_only_reconciliation_and_business_isolation(seeded):
    w = seeded
    def compare(lines, status=200, role="analyst", biz=None):
        csv = "receipt_ref,received_date,amount_inr\n" + lines
        resp = w.client.post(BASE + "/compare", headers=w.headers(role),
            data={"business_id": biz or w.biz, "start": "2026-12-10", "end": "2026-12-14"},
            files={"file": ("input.csv", csv, "text/csv")})
        assert resp.status_code == status, resp.text
        return resp.json()
    line = "R-01,2026-12-11,12000\n"
    compare(line, 403, "viewer")
    compare(line, 409, biz=w.env["biz_b"].id)
    compare("R-01,2026-12-15,12000\n", 422)
    compare("R-01,2026-12-11,1.111\n", 422)
    assert compare(line)["matched"] == 1
    assert compare(line + line)["rows"][0]["status"] == "DUPLICATE"
    assert compare(line.replace("-11,", "-10,"))["rows"][0]["status"] == "DATE_MISMATCH"
    diff = compare(line.replace("12000", "12000.01"))
    assert diff["difference"] == "0.01" and diff["rows"][0]["status"] == "AMOUNT_MISMATCH"
    result = compare(line.replace("R-01", "R-02"))
    assert {r["status"] for r in result["rows"]} == {"FILE_ONLY", "RECORDS_ONLY"}
    assert result["difference"] == "0.00" and result["matched"] == 0
    assert w.db.scalar(select(CashControlEvent)) is None and w.overview()["checks"]["receipt_count"] == 1


def test_assistant_cross_checks_exact_closing_in_both_languages(seeded):
    from app.services.ai.reasoning.weekly_cash_assistant import (
        answer_cash_question_deterministic, detect_weekly_cash_question,
        run_read_only_weekly_cash_tool, validate_cash_answer_grounding,
    )
    w = seeded
    w.cash.allocate_receipt(business_id=w.biz, receipt_ref="NEW", invoice_ref="A-101", received_date=date(2026, 12, 17),
        receipt_amount_paise=400001, allocated_amount_paise=400001, actor_user_id=w.actor)
    view = run_read_only_weekly_cash_tool(w.db, business_id=w.biz)
    assert view["arithmetic"]["closing"] == w.overview()["week"]["projected_close"][-1]
    for lang, question in (("en", "Explain the cash calculation"), ("kn", "ನಗದು ಲೆಕ್ಕ ಹೇಗೆ?")):
        assert detect_weekly_cash_question(question)
        answer = answer_cash_question_deterministic(question, view, lang=lang)
        assert answer["language"] == lang
        assert "₹48000.00 + ₹4000.01 − ₹70000.00 = −₹17999.99" in answer["text"]
        assert "OPEN-01" in answer["text"] and "O-02" in answer["text"]
        assert validate_cash_answer_grounding(answer["text"], view) == (True, [])
    shifted = run_read_only_weekly_cash_tool(w.db, business_id=w.biz, as_of_local="2026-12-18")
    assert shifted["arithmetic"] is None


def test_export_filters_private_control_notes_and_other_businesses(ws):
    ws.confirm(ws.opening())
    ws.post("/corrections", "analyst", opening_id=ws.overview()["opening_id"], previous_inr="48000",
            amount_inr="51000", reason="Internal correction note")
    def export(role):
        response = ws.client.get("/api/v1/privacy/export", headers=ws.headers(role))
        assert response.status_code == 200 and "Internal correction note" not in response.text
        return response.json()
    assert export("owner")["cash_control_history"][0]["after_inr"] == "51000.00"
    assert export("viewer")["cash_control_history_included"] is False
    assert export("viewer")["cash_control_history"] == []
    assert export("other_owner")["cash_control_history"] == []


def test_period_protects_prior_payment_against_reversal(ws):
    bills = "invoice_id,buyer_alias,invoice_date,due_date,gross_inr,buyer_id\nA,Shop,2020-01-01,2020-01-05,10,ONE\n"
    ws.confirm(ws.preview(bills, "OPEN_BILLS"))
    result = ws.cash.allocate_receipt(business_id=ws.biz, receipt_ref="RC", invoice_ref="A",
        received_date=date(2020, 1, 2), receipt_amount_paise=100, allocated_amount_paise=100, actor_user_id=ws.actor)
    ws.post("/period", through_date="2020-01-03")
    with pytest.raises(ValueError, match="closed through"):
        ws.cash.reverse_allocation(business_id=ws.biz, allocation_id=result["allocation_id"], actor_user_id=ws.actor,
            reason="Recheck payment", reversal_date=date(2020, 1, 4))
    ws.db.rollback()
    assert ws.db.scalar(select(ARInvoice.amount_paid)) == Decimal("1.00")


def test_restore_keeps_opening_controls_and_refuses_destructive_downgrade(ws, tmp_path):
    import hashlib
    import sqlite3
    from contextlib import closing
    from pathlib import Path
    from alembic import command
    from alembic.config import Config
    from scripts.cash_snapshot import backup_and_check

    ws.confirm(ws.opening())
    ws.post("/period", through_date="2020-01-03")
    source, dest = tmp_path / "synthetic.db", tmp_path / "copy.db"
    with closing(sqlite3.connect(source)) as synthetic:
        ws.db.connection().connection.driver_connection.backup(synthetic)
        synthetic.execute("CREATE TABLE alembic_version (version_num VARCHAR(32) PRIMARY KEY)")
        synthetic.execute("INSERT INTO alembic_version VALUES ('20261219_0003')")
        synthetic.commit()
    before = source.read_bytes()
    assert backup_and_check(source, dest) == hashlib.sha256(dest.read_bytes()).hexdigest()
    with pytest.raises(FileExistsError):
        backup_and_check(source, dest)
    assert source.read_bytes() == before
    cfg = Config(str(Path(__file__).resolve().parents[1] / "migrations.ini"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{dest.as_posix()}")
    with pytest.raises(RuntimeError, match="Cash control data exists"):
        command.downgrade(cfg, "20261219_0002")
    with closing(sqlite3.connect(dest)) as restored:
        assert restored.execute("SELECT balance_paise FROM cash_opening_balances").fetchone() == (4800000,)
        assert restored.execute("SELECT action FROM cash_control_events").fetchone() == ("CLOSED",)


def test_normalized_duplicates_and_reused_identifiers(ws):
    assert ws.opening(day="2026-12-14zz").issues_json
    bills = "invoice_id,buyer_alias,invoice_date,due_date,gross_inr,buyer_id\nA,Shop,2020-01-01,2020-01-05,10,ONE\n"
    ws.confirm(ws.preview(bills, "OPEN_BILLS"))
    assert ws.preview(bills.replace("ONE", "TWO"), "OPEN_BILLS").issues_json
    assert ws.confirm(ws.preview(bills.replace(",10,", ",10.00,"), "OPEN_BILLS")).status == "NO_CHANGE"
    bill = "id,description,due_date,amount_inr,state\nC,Goods,2020-01-02,25,CONFIRMED\n"
    ws.confirm(ws.preview(bill, "OBLIGATIONS"))
    assert ws.preview(bill.replace(",25,", ",26,"), "OBLIGATIONS").issues_json
    assert ws.confirm(ws.preview(bill.replace(",25,", ",25.00,"), "OBLIGATIONS")).status == "NO_CHANGE"
