"""Synthetic checks for the weekly cash workspace and its import contract."""
from datetime import date
from io import BytesIO

import pytest
from openpyxl import Workbook
from sqlalchemy import select

from app.models.accounts_receivable import ARInvoice, CustomerPayment
from app.models.cash_review import InvoiceReviewState, ReceiptAllocationEvent
from app.services.finance.cash_files import read_cash_rows
from app.services.finance.weekly_cash_review import to_paise
from app.services.ai.reasoning.weekly_cash_assistant import (
    answer_cash_question_deterministic, detect_weekly_cash_question, run_read_only_weekly_cash_tool,
)
from test_r36_r37_acceptance import r36_env
from test_r22_to_r30_cash_review_suite import cash_db, _mk_user_biz, _seed_kit_cash_example


def workbook(*rows, second=False):
    book = Workbook()
    for row in rows:
        book.active.append(row)
    if second:
        book.create_sheet()
    buffer = BytesIO()
    book.save(buffer)
    book.close()
    return buffer.getvalue()


@pytest.fixture()
def seeded(cash_db):
    user, biz = _mk_user_biz(cash_db, "extensions")
    svc = _seed_kit_cash_example(cash_db, biz, user)
    buf = workbook(["invoice_id", "buyer_alias", "invoice_date", "due_date", "gross_inr"],
                   ["INV-901", "Buyer A", date(2026, 12, 1), date(2026, 12, 11), 8000.25])
    batch = svc.preview_import(business_id=biz.id, filename="literal.xlsx", kind="OPEN_BILLS",
                               actor_user_id=user.id, file_bytes=buf, control_total_inr="8000.25")
    assert batch.issues_json == []
    assert cash_db.scalar(select(ARInvoice).where(ARInvoice.invoice_number == "INV-901")) is None
    svc.confirm_import(business_id=biz.id, approver_user_id=user.id, batch_id=batch.id,
                       expected_version=batch.version)
    return svc, user.id, biz.id


@pytest.mark.parametrize("filename,data", [
    ("broken.xlsx", b"incomplete"),
    ("extra.xlsx", workbook(["a"], ["b"], second=True)),
    ("formula.xlsx", workbook(["a"], ["=2+2"])),
    ("dup.csv", b"ref,REF\nx,y"),
    ("extra.csv", b"ref\nx,y"),
    ("empty.csv", b"ref\n"),
    ("empty.xls", b"ref\nx"),
])
def test_unusable_sheet_is_rejected(filename, data):
    with pytest.raises(ValueError):
        read_cash_rows(filename, data)


def test_split_replay_is_atomic_and_scoped(seeded, cash_db):
    svc, actor, biz = seeded
    options = dict(business_id=biz, receipt_ref="SPLIT15", total_paise=1000000, actor_user_id=actor,
                   already_in_opening_balance=False, request_key="one", received_date=date(2026, 12, 17))
    for lines in [[("A-101", 600000), ("INV-901", 300000)],
                  [("A-101", 600000), ("B-102", 400000)],
                  [("A-101", 100000), ("INV-901", 900000)],
                  [("A-101", 100000), ("A-101", 900000)],
                  [("A-101", 600000), ("Z-absent", 400000)]]:
        with pytest.raises((ValueError, LookupError)):
            svc.split_receipt(**options, lines=lines)
        assert cash_db.scalar(select(CustomerPayment).where(CustomerPayment.payment_reference == "SPLIT15")) is None
        assert svc.compute_weekly_review(business_id=biz)["projected_close"][4] == "-22000.00"
    lines = [("A-101", 600000), ("INV-901", 400000)]
    response = svc.split_receipt(**options, lines=lines)
    assert not response["idempotent_replay"]
    assert svc.split_receipt(**options, lines=lines[::-1])["idempotent_replay"]
    with pytest.raises(ValueError):
        svc.split_receipt(**options, lines=[("A-101", 500000), ("INV-901", 500000)])
    assert svc.compute_weekly_review(business_id=biz)["projected_close"][4] == "-12000.00"
    assert svc.get_outcomes_reconciliation(business_id=biz)["receipt_cash_inr"] == "10000.00"
    later = svc.compute_weekly_review(business_id=biz, as_of_local="2026-12-18")
    assert later["projected_close"][0] == "-12000.00"
    assert later["latest_receipt_date"] == "2026-12-17"
    assert later["opening_as_of"].startswith("2026-12-14")
    assert later["forecast_start"] == "2026-12-18"
    with pytest.raises(ValueError):
        svc.compute_weekly_review(business_id=biz, as_of_local="2026-12-12")


def test_receipt_and_allocated_credit_are_different(seeded):
    svc, actor, biz = seeded
    params = dict(business_id=biz, receipt_ref="OVER", received_date=date(2026, 12, 17),
                  invoice_ref="A-101", actor_user_id=actor, receipt_amount_paise=3000000,
                  allocated_amount_paise=3000000, idempotency_key="over")
    receipt = svc.allocate_receipt(**params)
    assert receipt["payment_unallocated_inr"] == "6000.00"
    assert svc.allocate_receipt(**params)["idempotent_replay"]
    with pytest.raises(ValueError):
        svc.allocate_receipt(**{**params, "allocated_amount_paise": 2400000})
    assert svc.compute_weekly_review(business_id=biz)["projected_close"][4] == "8000.00"
    svc.reverse_allocation(business_id=biz, allocation_id=receipt["allocation_id"],
                           reason="Wrong invoice selected", actor_user_id=actor)
    assert svc.compute_weekly_review(business_id=biz)["projected_close"][4] == "8000.00"
    out = svc.get_outcomes_reconciliation(business_id=biz)
    assert (out["receipt_cash_inr"], out["net_applied_inr"]) == ("30000.00", "0.00")


def test_invoice_review_version_and_no_cross_business_writes(seeded, cash_db):
    svc, actor, biz = seeded
    data = dict(business_id=biz, invoice_ref="INV-901", actor_user_id=actor,
                expected_version=1, reason="Check return count", state="DISPUTED")
    before = svc.compute_weekly_review(business_id=biz)["projected_close"]
    result = svc.update_invoice_review(**data)
    assert result["contact_held"] and not result["external_sent"]
    with pytest.raises(RuntimeError):
        svc.update_invoice_review(**{**data, "state": "RESOLVED"})
    data["expected_version"] = result["version"]
    with pytest.raises(ValueError):
        svc.update_invoice_review(**{**data, "state": "OPEN"})
    with pytest.raises(ValueError):
        svc.update_invoice_review(**{**data, "reason": "   ", "state": "RESOLVED"})
    other, other_biz = _mk_user_biz(cash_db, "other")
    with pytest.raises(LookupError):
        svc.update_invoice_review(**{**data, "business_id": other_biz.id, "actor_user_id": other.id})
    question = "Why is invoice INV-901 on hold?"
    assert detect_weekly_cash_question(question)
    answer = answer_cash_question_deterministic(question, run_read_only_weekly_cash_tool(cash_db, business_id=biz))
    assert "DISPUTED" in answer["text"] and "INV-901" in answer["text"] and "B-102" not in answer["text"]
    svc.update_invoice_review(**{**data, "state": "RESOLVED", "reason": "Quantity verified"})
    after = svc.compute_weekly_review(business_id=biz)
    assert "INV-901" not in after["contact_holds"]
    assert after["projected_close"] == before
    assert cash_db.scalar(select(InvoiceReviewState).where(InvoiceReviewState.invoice_ref == "INV-901")).version == 3


def test_invoice_amount_range():
    with pytest.raises(ValueError):
        to_paise("1e900000")


def test_cash_role_boundaries_and_preview_counters(r36_env):
    from app.monitoring.metrics import REGISTRY
    from test_r36_r37_acceptance import _seed_a101_baseline

    client, headers = r36_env["client"], r36_env["headers"]
    owner, viewer, analyst = (headers(r36_env[name]) for name in ("owner", "viewer", "analyst"))
    _seed_a101_baseline(r36_env["db"], r36_env["biz_a"], r36_env["owner"])
    path = "/api/v1/finance/"
    view = client.get(path + "invoices", headers=viewer).json()
    assert view["can_allocate"] is False and view["can_review"] is False
    state = dict(invoice_ref="B-102", state="RESOLVED", reason="Count verified", expected_version=1)
    for role in (viewer, analyst):
        assert client.post(path + "invoices/review", headers=role, json=state).status_code == 403
    split = dict(receipt_ref="T-01", received_date="2026-12-18", receipt_amount_inr="350",
                 lines=[dict(invoice_ref="A-101", amount_inr="250"), dict(invoice_ref="B-102", amount_inr="100")])
    assert client.post(path + "receipts/split", headers={**viewer, "Idempotency-Key": "test"}, json=split).status_code == 403
    assert client.post(path + "receipts/split", headers=owner, json=split).status_code == 422
    assert client.post(path + "invoices/review", headers=owner, json=state).status_code == 200
    assert client.post(path + "invoices/review", headers=owner, json=state).status_code == 409
    metric = "ursbiz_cash_control_mismatches_total"
    before = REGISTRY.get_sample_value(metric)
    body = workbook(["id", "description", "amount_inr", "due_date"], ["X", "Goods", 200, date(2026, 12, 16)])
    resp = client.post(path + "imports/preview", files={"file": ("sales.xlsx", body)},
                       data={"kind": "OBLIGATIONS", "control_total_inr": "201"}, headers=owner)
    assert resp.status_code == 200 and resp.json()["issues"]
    assert REGISTRY.get_sample_value(metric) == before + 1


def _opening_line(cash_db, biz):
    return cash_db.scalars(select(ReceiptAllocationEvent).where(
        ReceiptAllocationEvent.business_id == biz,
        ReceiptAllocationEvent.event_type == "ALLOCATED",
        ReceiptAllocationEvent.already_in_opening_balance.is_(True),
    )).one()


def _new_line(svc, biz, actor, ref="NEW", total=1000025, applied=700000):
    return svc.allocate_receipt(business_id=biz, receipt_ref=ref, invoice_ref="A-101",
                                actor_user_id=actor, received_date=date(2026, 12, 17),
                                receipt_amount_paise=total, allocated_amount_paise=applied)


def test_opening_only_reversal_leaves_zero_new_credit_applied(seeded, cash_db):
    svc, actor, biz = seeded
    initial = svc.compute_weekly_review(business_id=biz)["projected_close"]
    original = _opening_line(cash_db, biz)
    assert svc.get_outcomes_reconciliation(business_id=biz)["receipt_breakdown"]["opening"]["net_applied_inr"] == "12000.00"
    options = dict(business_id=biz, allocation_id=original.allocation_id, actor_user_id=actor,
                   reason="Wrong opening invoice", reversal_date=date(2026, 12, 17))
    assert not svc.reverse_allocation(**options)["already_reversed"]
    assert svc.reverse_allocation(**options)["already_reversed"]
    out = svc.get_outcomes_reconciliation(business_id=biz)
    assert out["net_applied_inr"] == out["net_new_cash_inr"] == out["receipt_cash_inr"] == "0.00"
    assert out["reversals_inr"] == "12000.00"  # raw history retains opening activity
    groups = out["receipt_breakdown"]
    assert groups["review_count"] == groups["new"]["receipt_count"] == 0
    assert groups["opening"] == dict(receipt_count=1, received_inr="12000.00", applied_inr="12000.00",
                                     reversed_inr="12000.00", net_applied_inr="0.00", credit_inr="12000.00")
    assert svc.compute_weekly_review(business_id=biz)["projected_close"] == initial


def test_split_reversed_and_opening_reversed_count_once_each(seeded, cash_db):
    svc, actor, biz = seeded
    split = svc.split_receipt(business_id=biz, receipt_ref="REC", total_paise=1000025, actor_user_id=actor,
                              already_in_opening_balance=False, request_key="once", received_date=date(2026, 12, 17),
                              lines=[("A-101", 700000), ("INV-901", 300025)])
    for key in [split["allocations"][1]["allocation_id"], _opening_line(cash_db, biz).allocation_id]:
        svc.reverse_allocation(business_id=biz, allocation_id=key, reason="Wrong invoice",
                               actor_user_id=actor, reversal_date=date(2026, 12, 18))
    out = svc.get_outcomes_reconciliation(business_id=biz)
    assert out["net_applied_inr"] == "7000.00"
    assert out["receipt_cash_inr"] == "10000.25"
    assert out["receipt_breakdown"]["new"] == dict(receipt_count=1, received_inr="10000.25",
        applied_inr="10000.25", reversed_inr="3000.25", net_applied_inr="7000.00", credit_inr="3000.25")
    assert out["receipt_breakdown"]["opening"]["credit_inr"] == "12000.00"


def test_credit_reapplied_no_extra_receipt(seeded):
    svc, actor, biz = seeded
    payment = _new_line(svc, biz, actor)
    svc.reverse_allocation(business_id=biz, allocation_id=payment["allocation_id"],
                           actor_user_id=actor, reason="Correction", reversal_date=date(2026, 12, 17))
    _new_line(svc, biz, actor, applied=1000024)
    out = svc.get_outcomes_reconciliation(business_id=biz)
    assert out["receipt_breakdown"]["new"] == dict(receipt_count=1, received_inr="10000.25",
        applied_inr="17000.24", reversed_inr="7000.00", net_applied_inr="10000.24", credit_inr="0.01")


def test_equal_receipts_kept_separate_and_scoped(seeded, cash_db):
    svc, actor, biz = seeded
    other, tenant = _mk_user_biz(cash_db, "unrelated")
    other_svc = _seed_kit_cash_example(cash_db, tenant, other)
    _new_line(other_svc, tenant.id, other.id, ref="PAY1")
    for ref in ("PAY1", "PAY2"):
        _new_line(svc, biz, actor, ref=ref)
    group = svc.get_outcomes_reconciliation(business_id=biz)["receipt_breakdown"]["new"]
    assert (group["receipt_count"], group["received_inr"], group["credit_inr"]) == (2, "20000.50", "6000.50")
    other_out = other_svc.get_outcomes_reconciliation(business_id=tenant.id)
    assert other_out["receipt_cash_inr"] == "10000.25"


def test_offsetting_differences_require_two_reviews(seeded, cash_db):
    from decimal import Decimal
    svc, actor, biz = seeded
    for ref, delta in (("A", "0.01"), ("B", "-0.01")):
        receipt = _new_line(svc, biz, actor, ref=ref)
        cash_db.get(CustomerPayment, receipt["payment_id"]).unallocated_balance += Decimal(delta)
        cash_db.commit()
    out = svc.get_outcomes_reconciliation(business_id=biz)
    assert out["receipt_breakdown"]["review_count"] == 2
    assert out["receipt_breakdown"]["review_refs"] == ["A", "B"]
    assert out["receipt_cash_inr"] == "20000.50"
    assert out["receipt_breakdown"]["new"]["receipt_count"] == 0
    assert "Partial totals" in out["note"]


@pytest.mark.parametrize("fault", ["mixed", "bad_amount", "dangling", "bad_status"])
def test_outcome_flags_inconsistent_records_without_repair(seeded, cash_db, fault):
    from app.models.accounts_receivable import ARPaymentAllocation
    svc, actor, biz = seeded
    entry = _opening_line(cash_db, biz)
    svc.reverse_allocation(business_id=biz, allocation_id=entry.allocation_id, actor_user_id=actor,
                           reason="Test review", reversal_date=date(2026, 12, 17))
    if fault == "mixed":
        entry.already_in_opening_balance = False
    if fault == "bad_amount":
        entry.amount_paise += 1
    if fault == "bad_status":
        cash_db.get(ARPaymentAllocation, entry.allocation_id).status = "ALLOCATED"
    if fault == "dangling":
        entry.allocation_id = None
    cash_db.commit()
    changes = cash_db.connection().connection.driver_connection.total_changes
    out = svc.get_outcomes_reconciliation(business_id=biz)
    assert out["receipt_breakdown"]["review_count"] == 1
    assert out["receipt_breakdown"]["review_refs"] == ["R-01"]
    assert out["receipt_breakdown"]["opening"]["receipt_count"] == 0
    assert cash_db.connection().connection.driver_connection.total_changes == changes


def test_review_examples_capped_and_scoped(seeded, cash_db):
    from decimal import Decimal
    svc, actor, biz = seeded
    _, elsewhere = _mk_user_biz(cash_db, "unrelated")
    for ref in range(6):
        line = _new_line(svc, biz, actor, ref=f"CHK-{ref}", total=101, applied=100)
        cash_db.get(CustomerPayment, line["payment_id"]).unallocated_balance = Decimal("0.02")
        cash_db.commit()
    out = svc.get_outcomes_reconciliation(business_id=biz)["receipt_breakdown"]
    assert out["review_count"] == 6
    assert out["review_refs"] == [f"CHK-{i}" for i in range(5)]
    other = svc.get_outcomes_reconciliation(business_id=elsewhere.id)["receipt_breakdown"]
    assert other["review_count"] == 0 and other["review_refs"] == []
