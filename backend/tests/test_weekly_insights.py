"""Regression checks for the read-only business review with fictional records."""
from datetime import date, datetime, timedelta, timezone

import pytest

from app.models.accounts_payable import VendorBill
from app.models.accounts_receivable import ARInvoice, ARPaymentAllocation, CustomerPayment
from app.models.sales import SalesTransaction, SalesUpload
from app.services.finance.weekly_insights import weekly_insights
from test_r22_to_r30_cash_review_suite import cash_db, _mk_user_biz, _seed_kit_cash_example
from test_r36_r37_acceptance import r36_env

DAY = date(2026, 12, 20)


@pytest.fixture
def shop(cash_db):
    return _mk_user_biz(cash_db, "insights")


def sale(db, bid, days, amount, customer="Private-01", duplicate=False, status="processed", hour=6, minute=0):
    upload = SalesUpload(business_id=bid, filename="Private.csv", file_format="csv",
                         file_size_bytes=10, status=status)
    db.add(upload)
    db.flush()
    db.add(SalesTransaction(upload_id=upload.id, business_id=bid,
        transaction_date=datetime(2026,12,20,hour,minute,tzinfo=timezone.utc)-timedelta(days=days),
        customer_id=customer, customer_name="Private buyer", product_name="Private goods", quantity=1,
        unit_price=amount, total_amount=amount, is_duplicate=duplicate))


def bill(db, bid, days, amount, status="UNPAID"):
    db.add(VendorBill(business_id=bid, bill_number=f"Private-{days}", vendor_name="Private supplier",
                      bill_date=DAY-timedelta(days=days), due_date=DAY+timedelta(days=2),
                      gross_amount=amount, outstanding_balance=amount, status=status))


def cards(db, bid, lang="en"):
    report = weekly_insights(db, bid, today=DAY, language=lang)
    assert report["period"] == "2026-12-13 – 2026-12-19"
    assert report["previous"] == "2026-12-06 – 2026-12-12"
    assert len(report["sections"]) == 7
    assert all(r["evidence"] for r in report["sections"])
    assert "Private" not in str(report)
    return {r["key"]: r for r in report["sections"]}


def test_empty_is_unknown(cash_db, shop):
    _, biz = shop
    r = cards(cash_db, biz.id)
    assert r["cash"]["value"] == "Forecast unavailable"
    assert r["sales"]["value"] == r["timing"]["value"] == "No records"
    assert r["share"]["value"] == r["unusual"]["value"] == "Insufficient data"


def test_filtered_comparison_and_scope(cash_db, shop):
    _, biz = shop
    _, other = _mk_user_biz(cash_db, "elsewhere")
    sale(cash_db, other.id, 1, 5000)
    sale(cash_db, biz.id, 1, 125.01)
    sale(cash_db, biz.id, 1, 75.01, "Private-02", status="confirmed")
    sale(cash_db, biz.id, 8, 100.01)
    sale(cash_db, biz.id, 1, 4000, duplicate=True)
    sale(cash_db, biz.id, 1, 5000, status="failed")
    sale(cash_db, biz.id, 0, 5000)
    sale(cash_db, biz.id, 15, 5000)
    cash_db.commit()
    driver = cash_db.connection().connection.driver_connection
    before = driver.total_changes
    r = cards(cash_db, biz.id)
    assert r["sales"]["value"] == "₹200.02" and "+₹100.01" in r["sales"]["detail"]
    assert r["share"]["value"] == "62.5%" and r["share"]["action"]
    assert driver.total_changes == before


def test_ist_boundary(cash_db, shop):
    _, biz = shop
    for day,h,m,value in [(1,18,29,10),(1,18,30,100),(8,18,29,40),(8,18,30,20),(15,18,30,1)]:
        sale(cash_db,biz.id,day,value,hour=h,minute=m)
    cash_db.commit()
    row = cards(cash_db,biz.id)["sales"]
    assert row["value"] == "₹30.00" and "₹41.00" in row["detail"]


@pytest.mark.parametrize("code,amount,status", [(None,50,"processed"),("B",-20,"processed"),
    ("A",40,"partial_success"),(" ",10,"processed")])
def test_uncertain_share_suppressed(cash_db, shop, code, amount, status):
    _, biz = shop
    sale(cash_db, biz.id, 1, amount, customer=code, status=status)
    sale(cash_db, biz.id, 8, 150)
    cash_db.commit()
    r = cards(cash_db,biz.id)
    assert r["share"]["value"] == "Insufficient data"
    if status == "partial_success":
        assert "withheld" in r["sales"]["detail"] and r["sales"]["action"]


def test_currency_and_concentration_boundary(cash_db, shop):
    _, biz = shop
    biz.revenue_currency = "USD"
    sale(cash_db,biz.id,1,20,"A")
    sale(cash_db,biz.id,2,20,"B")
    cash_db.commit()
    r = cards(cash_db,biz.id)
    assert r["sales"]["value"] == "USD 40.00"
    assert r["share"]["value"] == "50.0%" and r["share"]["action"]
    sale(cash_db,biz.id,1,10,"C")
    cash_db.commit()
    assert cards(cash_db,biz.id)["share"]["action"] is None


def test_bill_threshold_and_exclusions(cash_db, shop):
    _, biz = shop
    for day,value in [(8,5),(9,10),(10,11),(11,12),(2,21),(3,21.01),(0,2000)]:
        bill(cash_db,biz.id,day,value)
    bill(cash_db,biz.id,1,1000,status="CANCELLED")
    cash_db.commit()
    r = cards(cash_db,biz.id)
    assert r["bills"]["value"] == "₹42.01"
    assert r["unusual"]["value"] == "1" and "Above ₹21.00" in r["unusual"]["evidence"]


def test_payment_state_and_due_dates(cash_db, shop):
    _, biz = shop
    for index,(days,allocation,status) in enumerate([(2,"ALLOCATED","SETTLED"),(1,"ALLOCATED","SETTLED"),
            (1,"REVERSED","SETTLED"),(1,"ALLOCATED","PENDING"),(29,"ALLOCATED","SETTLED")]):
        inv = ARInvoice(business_id=biz.id, invoice_number=f"Private-{index}", customer_name="Private",
            invoice_date=DAY-timedelta(days=40), due_date=DAY-timedelta(days=2), gross_amount=20,
            amount_paid=20, outstanding_balance=0, status="PAID")
        paid = CustomerPayment(business_id=biz.id, payment_reference=f"Private-{index}", amount=20,
            payment_date=DAY-timedelta(days=days), status=status)
        cash_db.add_all([inv,paid])
        cash_db.flush()
        cash_db.add(ARPaymentAllocation(business_id=biz.id, invoice_id=inv.id,
            payment_id=paid.id, allocated_amount=20, status=allocation))
    cash_db.commit()
    assert cards(cash_db,biz.id)["timing"]["value"] == "1/2 after due date"


def test_cash_and_holds(cash_db, shop):
    owner, biz = shop
    _seed_kit_cash_example(cash_db,biz,owner)
    r = cards(cash_db,biz.id)
    assert "₹22,000.00" in r["cash"]["value"]
    assert "₹48,000.00 − ₹70,000.00 = −₹22,000.00" in r["cash"]["detail"]
    assert r["overdue"]["value"] == "3 · ₹92,000.00"
    assert "0 · ₹0.00" in r["overdue"]["detail"]
    assert "ಮೊದಲ ಕೊರತೆ" in cards(cash_db,biz.id,"kn")["cash"]["value"]


def test_insight_access(r36_env):
    e = r36_env
    client, headers = e["client"], e["headers"](e["viewer"])
    url = "/api/v1/finance/weekly-insights"
    params = {"business_id": e["biz_a"].id}
    assert client.get(url, params=params).status_code in (401,403)
    assert client.get(url, headers=headers).status_code == 422
    assert client.get(url, params={**params,"language":"fr"},headers=headers).status_code == 422
    assert client.get(url, params={"business_id":e["biz_b"].id}, headers=headers).status_code == 409
    resp = client.get(url, params={**params,"language":"kn"}, headers=headers)
    assert resp.status_code == 200 and resp.json()["business_id"] == params["business_id"]
    assert resp.json()["language"] == "kn" and "no-store" in resp.headers["cache-control"]
    assert client.post(url, params=params, headers=headers).status_code == 405
