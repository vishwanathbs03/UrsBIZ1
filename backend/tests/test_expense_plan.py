"""Read-only phase 3 tests using a fresh in-memory business."""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.models.accounts_payable import VendorBill
from app.models.cash_review import CashObligation
from app.services.finance.expense_plan import expense_plan
from test_r22_to_r30_cash_review_suite import _mk_user_biz, _seed_kit_cash_example, cash_db
from test_r36_r37_acceptance import r36_env

DAY = date(2026, 12, 16)


@pytest.fixture
def shop(cash_db):
    owner, biz = _mk_user_biz(cash_db, "expense")
    _seed_kit_cash_example(cash_db, biz, owner)
    return biz.id


def add(db, bid, ref, desc, amount=101, offset=0, state="CONFIRMED", link=None):
    db.add(CashObligation(business_id=bid, obligation_ref=ref, description=desc,
                          state=state, category="SUPPLIER_BILL", vendor_bill_id=link,
                          due_date=DAY+timedelta(days=offset), amount_paise=amount,
                          amount_inr=Decimal(amount)/100))
    db.commit()


def vendor(db, bid, ref="S-2", name="Supplier One", amount="1.01"):
    bill = VendorBill(business_id=bid, bill_number=ref, vendor_name=name,
                      gross_amount=Decimal("4.00"), outstanding_balance=Decimal(amount),
                      bill_date=DAY, due_date=DAY, vendor_gstin="REDACTED")
    db.add(bill)
    db.commit()
    return bill.id


def plan(db, bid):
    return expense_plan(db, bid, today=DAY)


def test_exact_and_read_only(cash_db, shop):
    add(cash_db, shop, "O3", "[rent] Unit", offset=-2)
    add(cash_db, shop, "O4", "[tax] Last", offset=6)
    add(cash_db, shop, "O5", "Future", offset=7)
    add(cash_db, shop, "O6", "Settled", state="SETTLED")
    add(cash_db, shop, "O7", "Zero", amount=0)
    driver = cash_db.connection().connection.driver_connection
    before = driver.total_changes
    p = plan(cash_db, shop)
    assert p["closes"] == ["2998.99"]*2 + ["-22001.01"]*4 + ["-22002.02"]
    assert [r["ref"] for r in p["rows"]] == ["O3", "O-01", "O-02", "O4", "O5"]
    assert [r["category"] for r in p["rows"]] == ["rent", "supplier", "payroll", "tax", "supplier"]
    assert driver.total_changes == before


@pytest.mark.parametrize("day,status", [(13,"future"), (14,"current"), (21,"current"), (22,"stale")])
def test_expense_opening_age(cash_db, shop, day, status):
    p = expense_plan(cash_db, shop, today=DAY.replace(day=day))
    assert p["opening_status"] == status
    assert (p["closes"] is not None) == (status == "current")
    assert len(p["rows"]) == 2 and len(p["days"]) == 7


def test_empty_missing(cash_db, shop):
    _, biz = _mk_user_biz(cash_db, "empty")
    p = plan(cash_db, biz.id)
    assert p["opening_status"] == "missing" and p["closes"] is None
    assert p["rows"] == p["unlinked"] == []


def test_duplicate_candidate_preserves_both(cash_db, shop):
    add(cash_db, shop, "A", "Shop   Bill")
    add(cash_db, shop, "B", " shop bill ")
    add(cash_db, shop, "C", "shop bill", amount=102)
    p = plan(cash_db, shop)
    assert [r["ref"] for r in p["rows"] if r["duplicate"]] == ["A","B"]
    assert p["closes"][0] == "2996.96"


def test_supplier_links_and_unlinked(cash_db, shop):
    bill = vendor(cash_db, shop)
    add(cash_db, shop, "X", "Stock", link=bill)
    vendor(cash_db, shop, "O-01")
    vendor(cash_db, shop, "Paid", amount="0")
    p = plan(cash_db, shop)
    assert p["closes"][0] == "2998.99" and "REDACTED" not in str(p)
    row, = [r for r in p["rows"] if r["ref"] == "X"]
    assert row["supplier"] == "Supplier One" and row["bill"] == "S-2"
    extra, = p["unlinked"]
    assert extra["ref"] == "O-01" and extra["duplicate"]


def test_foreign_link_hidden(cash_db, shop):
    _, other = _mk_user_biz(cash_db, "foreign")
    key = vendor(cash_db, other.id, name="Foreign vendor")
    add(cash_db, shop, "X", "Review", link=key)
    p = plan(cash_db, shop)
    assert p["opening_status"] == "review" and p["closes"] is None
    assert "Foreign vendor" not in str(p) and p["unlinked"] == []


def test_multiple_links_and_mismatch(cash_db, shop):
    key = vendor(cash_db, shop)
    add(cash_db, shop, "X", "Part", link=key)
    add(cash_db, shop, "Y", "Other", link=key, amount=103)
    p = plan(cash_db, shop)
    assert p["closes"] is None and p["opening_status"] == "review"
    assert [r["ref"] for r in p["rows"] if r["duplicate"]] == ["X","Y"]
    assert [r["ref"] for r in p["rows"] if r["mismatch"]] == ["Y"]


def test_payroll_and_categories(cash_db, shop):
    add(cash_db, shop, "P", "[payroll] Private description")
    add(cash_db, shop, "U", "[Utilities] Power")
    add(cash_db, shop, "V", "[Other] Repairs")
    p = plan(cash_db, shop)
    assert "Private description" not in str(p)
    assert {"payroll","utilities","other"} <= {r["category"] for r in p["rows"]}


def test_expense_access(r36_env):
    e = r36_env
    client, headers = e["client"], e["headers"](e["viewer"])
    url = "/api/v1/finance/expense-plan"
    params = {"business_id": e["biz_a"].id}
    assert client.get(url, params=params).status_code in (401,403)
    assert client.get(url, headers=headers).status_code == 422
    assert client.get(url, params={"business_id":e["biz_b"].id}, headers=headers).status_code == 409
    resp = client.get(url, params=params, headers=headers)
    assert resp.status_code == 200 and resp.json()["business_id"] == params["business_id"]
    assert "no-store" in resp.headers["cache-control"]
    assert client.post(url, params=params, headers=headers).status_code == 405
