"""Offline regression cases for the stability update. All fixtures are disposable."""
from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import select

from app.middleware.security import _is_upload_path
from app.models.accounts_receivable import ARInvoice, ARPaymentAllocation
from app.models.cash_review import CashImportBatch
from app.services.ai.reasoning.weekly_cash_assistant import (
    answer_cash_question_deterministic, detect_weekly_cash_question, run_read_only_weekly_cash_tool,
)
from app.services.finance.cash_inputs import input_day, input_paise
from app.utils.security import TokenError, create_access_token, decode_access_token
from app.workers.audit_worker import SecurityConfigurationError, validate_worker_url, verify_worker_connection
from test_cash_trust import seeded, ws  # noqa: F401
from test_r36_r37_acceptance import r36_env  # noqa: F401

IMPORTS = "/api/v1/finance/imports"


@pytest.mark.parametrize(("value", "paise"), [
    ("₹1,23,456.78", 12345678), ("INR 123,456.78", 12345678), ("0.01", 1),
    ("-0.20", -20), ("50", 5000), ("1,00,00,000", 1000000000),
])
def test_amount(value, paise):
    assert input_paise(value) == paise


@pytest.mark.parametrize("value", ["0.001", "100,00", "1,234,56.78", "2e3", "NA", "5₹0", "1.1.1",
                                   "1,000000", "=1+1", "10000000000000000", "1_00", "1,00,000.009"])
def test_no_rounding_or_misplaced_commas(value):
    with pytest.raises(ValueError):
        input_paise(value)


@pytest.mark.parametrize("value", ["2026-02-29", "2026-01-10garbage", "2026-01-10T09:77", "2026-01-10T09:00+05:77"])
def test_bad_date(value):
    with pytest.raises(ValueError):
        input_day(value)
    assert input_day("2026-01-10T00:01:01+05:30") == date(2026, 1, 10)


def test_summary_scope_and_previews(ws):
    def counts(biz, status=200):
        response = ws.client.get(IMPORTS + "/summary", params={"business_id": biz}, headers=ws.headers("viewer"))
        assert response.status_code == status, response.text
        return response.json()

    assert counts(ws.biz)["imports"] == {}
    other = ws.env["biz_b"].id
    counts(other, 409)
    response = ws.client.post(IMPORTS + "/preview", data={"kind": "OPENING_CASH", "business_id": other},
        files={"file": ("open.csv", "bad", "text/csv")}, headers=ws.headers("owner"))
    assert response.status_code == 409
    assert ws.db.scalar(select(CashImportBatch)) is None
    assert ws.opening("1000.001").issues_json
    assert counts(ws.biz)["imports"] == {}
    ws.confirm(ws.opening())
    assert ws.confirm(ws.opening("48000.00")).status == "NO_CHANGE"
    assert counts(ws.biz) == {"business_id": ws.biz, "imports": {"OPENING_CASH": 1}}


def test_large_receipt_check_uses_file_limits(ws):
    url = "/api/v1/finance/trust/compare"
    assert _is_upload_path(IMPORTS + "/preview")
    assert _is_upload_path(url)
    assert not _is_upload_path(IMPORTS + "/confirm")

    def compare(blob):
        return ws.client.post(url, headers=ws.headers("owner"),
            data={"business_id": ws.biz, "start": "2026-12-10", "end": "2026-12-14"},
            files={"file": ("checks.csv", blob, "text/csv")})

    header = b"receipt_ref,received_date,amount_inr\n"
    # Legal whitespace inside a CSV field. No high-volume inserts are required.
    row = b"R-1,2026-12-12,100" + b" " * 1024 + b"\n"
    blob = header + b"".join(row.replace(b"R-1", f"R-{i}".encode()) for i in range(1100))
    assert 1024**2 < len(blob) < 5 * 1024**2
    response = compare(blob)
    assert response.status_code == 200, response.text[:220]
    assert len(response.json()["rows"]) == 1100
    assert compare(b"x" * (5 * 1024**2 + 1)).status_code == 413


def test_receipt_evidence(seeded):
    w = seeded
    view = run_read_only_weekly_cash_tool(w.db, business_id=w.biz)
    assert "R-01" in view["opening_receipts"]

    def check(q):
        assert detect_weekly_cash_question(q)
        return answer_cash_question_deterministic(q, view)["text"]

    assert "R-01" in check("Was r-01 included in opening cash?")
    for q in ("Was R-010 included?", "Was R-99 included in opening cash?",
              "Was R-01 included for ₹13,000?", "Was R-01 included for ₹12,000.001?",
              "Was R-010 included for ₹12,000?", "R-010 ಈಗಾಗಲೇ ಸೇರಿಸಿದ್ದೀರಾ?"):
        assert "R-01" not in check(q)
    view["opening_receipts"]["REC-72"] = view["opening_receipts"]["R-01"]
    assert "reference" in check("Was ₹12,000 included?")
    assert "ಸಂಖ್ಯೆ" in check("₹12,000 ಈಗಾಗಲೇ ಸೇರಿಸಿದ್ದೀರಾ?")
    assert "REC-72" in check("Was REC-72 included for ₹12,000?")
    assert "REC-72" not in check("Was R-01 included?")
    assert not w.db.dirty


def test_inconsistent_reversal_preserves_state(ws):
    bills = "invoice_id,buyer_alias,invoice_date,due_date,gross_inr,buyer_id\nA,Shop,2020-01-01,2020-01-05,10,ONE\n"
    ws.confirm(ws.preview(bills, "OPEN_BILLS"))
    record = ws.cash.allocate_receipt(business_id=ws.biz, receipt_ref="RC", invoice_ref="A",
        received_date=date(2020, 1, 2), receipt_amount_paise=100, allocated_amount_paise=100, actor_user_id=ws.actor)
    inv = ws.db.scalar(select(ARInvoice))
    inv.amount_paid = Decimal("0.00")
    ws.db.commit()
    with pytest.raises(ValueError, match="Inconsistent balances"):
        ws.cash.reverse_allocation(business_id=ws.biz, allocation_id=record["allocation_id"], actor_user_id=ws.actor,
            reason="Recheck payment", reversal_date=date(2020, 1, 4))
    assert ws.db.scalar(select(ARPaymentAllocation.status)) == "ALLOCATED"
    assert ws.overview()["checks"]["issue_count"] > 0


def test_token_lifetime():
    assert decode_access_token(create_access_token(123))["sub"] == "123"
    with pytest.raises(TokenError):
        decode_access_token(create_access_token(123, expires_delta=timedelta(seconds=-5)))


def test_worker_configuration():
    url = "postgresql://ursbiz_kms_worker@127.0.0.1/local"
    validate_worker_url(url)
    for value in ("", "sqlite://", "postgresql://ursbiz_app@127.0.0.1/local", url + "?role=other"):
        with pytest.raises(SecurityConfigurationError):
            validate_worker_url(value)


def test_worker_requires_catalog_prerequisites():
    class FakeConnection:
        admin = False
        available = []

        def execute(self, statement):
            assert str(statement).strip().startswith("SELECT")
            return self

        def mappings(self):
            return self

        def one(self):
            return dict(effective="ursbiz_kms_worker", login="ursbiz_kms_worker", rolsuper=self.admin, rolbypassrls=False)

        def scalars(self, statement):
            assert str(statement).strip().startswith("SELECT")
            return self.available

    db = FakeConnection()
    with pytest.raises(SecurityConfigurationError, match="missing or unavailable"):
        verify_worker_connection(db)
    db.available = ["record_ar_allocation_reversal", "record_ap_allocation_reversal"]
    verify_worker_connection(db)
    db.admin = True
    with pytest.raises(SecurityConfigurationError, match="unprivileged"):
        verify_worker_connection(db)


def test_production_configuration_fails_closed_without_values_in_error():
    from app.config.settings import Settings, require_production_configuration
    from secrets import token_hex

    base = Settings(_env_file=None, app_env="production", database_url="postgresql://127.0.0.1/test",
        jwt_secret_key=token_hex(32), connector_encryption_key=token_hex(32),
        app_debug=False, cookie_httponly=True, cookie_secure=True, cors_origins="https://app.example.com",
        rate_limit_enabled=True, security_headers_enabled=True, kms_provider_type="gcp_kms",
        kms_algorithm="EC_SIGN_ED25519", kms_protection_level="SOFTWARE", kms_project_id="example",
        kms_location_id="local", kms_key_ring_id="example", kms_crypto_key_id="example", kms_key_version_id="1")
    require_production_configuration(base)
    for update in ({"app_debug": True}, {"cookie_secure": False}, {"cookie_httponly": False},
                   {"cors_origins": "*"}, {"cors_origins": "http://app.example.com"},
                   {"kms_provider_type": "memory"}, {"database_url": "sqlite:///test"},
                   {"jwt_secret_key": "CHANGE_ME_GENERATE_HEX_SECRET"},
                   {"connector_encryption_key": base.jwt_secret_key}):
        with pytest.raises(RuntimeError) as error:
            require_production_configuration(base.model_copy(update=update))
        assert base.jwt_secret_key not in str(error.value)
    require_production_configuration(base.model_copy(update={"app_env": "development", "app_debug": True}))


def test_worker_rejects_wrong_audience_before_query():
    """Keep the worker error stable across JWT library versions, before any ledger access."""
    from unittest.mock import Mock

    from jwt.exceptions import InvalidAudienceError

    from app.services.audit_worker_service import AuditWorkerService, SecurityViolation, TestIdentityAuthority

    issuer = TestIdentityAuthority()
    database = Mock()
    token = issuer.mint_token(subject=1, audience="other-service")
    with pytest.raises(SecurityViolation, match="Invalid audience") as error:
        AuditWorkerService.verify_actor_and_bind(
            auth_token=token, business_id=1, worker_engine=database, idp_public_key_pem=issuer.public_key_pem
        )
    database.connect.assert_not_called()
    assert isinstance(error.value.__cause__, InvalidAudienceError)
    assert token not in str(error.value)


@pytest.fixture()
def allocated_receipt(ws):
    bills = ("invoice_id,buyer_alias,invoice_date,due_date,gross_inr,buyer_id\n"
             "A,Shop,2020-01-01,2020-01-05,10000,ONE\n")
    ws.confirm(ws.preview(bills, "OPEN_BILLS"))
    rec = ws.cash.allocate_receipt(
        business_id=ws.biz, receipt_ref="RC", invoice_ref="A", received_date=date(2020, 1, 2),
        receipt_amount_paise=1000000, allocated_amount_paise=1000000, actor_user_id=ws.actor,
    )
    return ws, {"allocation_id": rec["allocation_id"], "reason": "Wrong invoice selected"}


def _allocation_snapshot(w):
    from app.models.accounts_receivable import CustomerPayment
    from app.models.cash_review import ReceiptAllocationEvent

    w.db.expire_all()
    inv = w.db.scalar(select(ARInvoice))
    pay = w.db.scalar(select(CustomerPayment))
    reversed_ids = list(w.db.scalars(select(ReceiptAllocationEvent.id).where(
        ReceiptAllocationEvent.event_type == "REVERSED"
    )))
    return (inv.amount_paid, inv.outstanding_balance, pay.amount, pay.unallocated_balance,
            w.db.scalar(select(ARPaymentAllocation.status)), len(reversed_ids))


@pytest.mark.parametrize(("extra", "query", "status"), [
    ({"amount_inr": "2500.00"}, "", 422),
    ({"reversal_amount_inr": "2500.00"}, "", 422),
    ({"amount_paise": 250000}, "", 422),
    ({"expected_allocated_inr": "2500.00"}, "", 409),
    ({"expected_allocated_inr": "10000.001"}, "", 422),
    ({"allocation_id": True}, "", 422),
    ({}, "?amount_inr=2500.00", 422),
])
def test_reversal_never_silently_accepts_partial_requests(allocated_receipt, extra, query, status):
    w, body = allocated_receipt
    before = _allocation_snapshot(w)
    assert before == (10000, 0, 10000, 0, "ALLOCATED", 0)
    response = w.client.post("/api/v1/finance/receipts/reverse" + query, json={**body, **extra},
                             headers=w.headers("owner"))
    assert response.status_code == status, response.text
    assert _allocation_snapshot(w) == before


def test_reversal_rejects_business_change_and_viewer(allocated_receipt):
    w, body = allocated_receipt
    before = _allocation_snapshot(w)
    for role, biz, expected in (("owner", w.env["biz_b"].id, 409), ("viewer", w.biz, 403)):
        response = w.client.post("/api/v1/finance/receipts/reverse", headers=w.headers(role),
            json={**body, "business_id": biz, "expected_allocated_inr": "10000.00"})
        assert response.status_code == expected, response.text
        assert _allocation_snapshot(w) == before


@pytest.mark.parametrize("include_review", [False, True])
def test_reversal_returns_full_allocation_to_credit_once(allocated_receipt, include_review):
    w, body = allocated_receipt
    if include_review:
        body.update(business_id=w.biz, expected_allocated_inr="10000.00")
    url = "/api/v1/finance/receipts/reverse"
    for repeat in (False, True):
        response = w.client.post(url, json=body, headers=w.headers("owner"))
        assert response.status_code == 200, response.text
        assert response.json()["already_reversed"] is repeat
        if not repeat:
            assert response.json()["reversed_inr"] == "10000.00"
        assert _allocation_snapshot(w) == (0, 10000, 10000, 10000, "REVERSED", 1)


def test_reversal_preview_and_stale_confirmation(allocated_receipt):
    w, body = allocated_receipt
    base = "/api/v1/finance/receipts/"
    headers = w.headers("owner")
    data = dict(allocation_id=body["allocation_id"], business_id=w.biz, expected_allocated_inr="10000.00")
    before = _allocation_snapshot(w)
    def preview(role="owner", **changes):
        return w.client.post(base+"reversal-preview", json={**data, **changes}, headers=w.headers(role))
    assert preview("viewer").status_code == 403
    assert preview(business_id=w.env["biz_b"].id).status_code == 409
    assert preview(amount_inr="2500.00").status_code == 422
    assert preview(expected_allocated_inr="9999.00").status_code == 409
    result = preview().json()
    for label in ("invoice", "credit"):
        assert result[label+"_before"] == "0.00"
        assert result[label+"_after"] == "10000.00"
    assert result["receipt_total"] == "10000.00"
    assert _allocation_snapshot(w) == before
    confirm = {**data, **body, "expected_snapshot": result["snapshot"]}
    inv = w.db.scalar(select(ARInvoice))
    inv.gross_amount += Decimal("1")
    inv.outstanding_balance += Decimal("1")
    w.db.commit()
    changed = _allocation_snapshot(w)
    assert w.client.post(base+"reverse", json=confirm, headers=headers).status_code == 409
    assert _allocation_snapshot(w) == changed
    confirm["expected_snapshot"] = preview().json()["snapshot"]
    assert w.client.post(base+"reverse", json=confirm, headers=headers).status_code == 200
    assert preview().status_code == 409
    assert w.client.post(base+"reverse", json=confirm, headers=headers).json()["already_reversed"] is True


def test_missing_close_date_stops_posting(monkeypatch):
    from types import SimpleNamespace
    from app.services.finance import cash_safeguards as guards
    event = SimpleNamespace(action="CLOSED", through_date=None)
    monkeypatch.setattr(guards, "latest_period", lambda *_: event)
    with pytest.raises(ValueError, match="no cutoff"):
        guards.require_open(None, 1, date.today())
    event.action = "REOPENED"
    guards.require_open(None, 1, date.today())


@pytest.mark.parametrize("action", ["recommend", "decline", "withdraw"])
def test_advisory_inbox_separate_from_money(allocated_receipt, action):
    w, body = allocated_receipt
    url = "/api/v1/finance/correction-inbox"
    before = _allocation_snapshot(w)
    def read(role):
        return w.client.get(url, params={"business_id": w.biz}, headers=w.headers(role))
    def post(role, version, **data):
        payload = {"business_id": w.biz, "version": version, "reason": "Wrong invoice checked", **data}
        return w.client.post(url, json=payload, headers=w.headers(role))
    proposal = dict(action="propose", allocation_id=body["allocation_id"], original="10000.00", correction="2500.00")
    assert read("viewer").status_code == 403
    start = read("analyst").json()["version"]
    assert post("analyst", start, **{**proposal, "business_id": w.env["biz_b"].id}).status_code == 409
    assert post("analyst", start, **{**proposal, "correction": "10000.01"}).status_code == 422
    result = post("analyst", start, **proposal)
    assert result.status_code == 200, result.text
    index = read("owner").json()
    item = index["items"][0]
    assert (item["remaining"], item["correction"], item["state"]) == ("7500.00", "2500.00", "Pending")
    version = index["version"]
    assert post("analyst", version, **proposal).status_code == 409
    assert post("analyst", version, action="recommend", request_id=item["id"]).status_code == 403
    role = "analyst" if action == "withdraw" else "owner"
    decision = dict(action=action, request_id=item["id"])
    assert post(role, start, **decision).status_code == 409
    assert post(role, version, **decision).status_code == 200
    closed = read("owner").json()
    assert closed["items"] == []
    decision_row = closed["history"][0]
    states = {"recommend": "ALLOCATION_RECOMMENDED", "decline": "ALLOCATION_DECLINED", "withdraw": "ALLOCATION_WITHDRAWN"}
    assert decision_row["action"] == states[action]
    assert decision_row["request_id"] == item["id"] and decision_row["correction"] == "2500.00"
    assert set(decision_row) == {"request_id", "action", "correction", "decided_at"}
    assert _allocation_snapshot(w) == before


def test_changed_advisory_cannot_be_recommended(allocated_receipt):
    w, body = allocated_receipt
    url = "/api/v1/finance/correction-inbox"
    def read(role):
        return w.client.get(url, params={"business_id": w.biz}, headers=w.headers(role)).json()
    def submit(role, **fields):
        return w.client.post(url, headers=w.headers(role), json={"business_id":w.biz,
            "version":read(role)["version"], "reason":"Check accounting records", **fields})
    assert submit("owner", action="propose", allocation_id=body["allocation_id"],
                  original="10000.00", correction="2500").status_code == 200
    item = read("owner")["items"][0]
    assert submit("owner", action="recommend", request_id=item["id"]).status_code == 403
    assert submit("owner", action="withdraw", request_id=item["id"]).status_code == 200
    assert submit("analyst", action="propose", allocation_id=body["allocation_id"],
                  original="10000.00", correction="2500").status_code == 200
    item = read("owner")["items"][0]
    assert w.client.post("/api/v1/finance/receipts/reverse", headers=w.headers("owner"), json=body).status_code == 200
    assert read("owner")["items"][0]["state"] == "Unavailable"
    assert submit("owner", action="recommend", request_id=item["id"]).status_code == 409
    assert submit("owner", action="decline", request_id=item["id"]).status_code == 200
