from datetime import datetime, timedelta, timezone

import pytest

from app.services.finance.business_actions import business_actions, queue
from test_follow_up_centre import (DAY, FollowUpOutcomeEvent, _mk_user_biz, cash_db, invoice,
                                   r36_env, shop)


@pytest.mark.parametrize("group,promise,pending,done,expected", [
    ("hold", -1, 1, True, "hold"), ("promise", -1, None, False, "verify"),
    ("promise", 0, None, True, "done"), ("promise", 1, None, False, "wait"),
    ("promise", None, None, False, "verify"), ("promise", 1, 3, False, "pending"),
    ("pending", None, 5, True, "pending"), ("check", None, None, True, "done"),
    ("check", None, None, False, "check"), ("later", None, None, False, "wait")])
def test_priority(group, promise, pending, done, expected):
    row = dict(group=group, promise=None if promise is None else str(DAY + timedelta(days=promise)),
               pending=pending, checked=str(DAY) if done else None)
    assert queue(row, str(DAY)) == expected


def test_windows_and_privacy(cash_db, shop):
    _, bid = shop
    _, other = _mk_user_biz(cash_db, "foreignshop")
    key = invoice(cash_db, bid)
    foreign = invoice(cash_db, other.id, "Other")
    boundary = datetime(2026, 12, 13, 18, 30, tzinfo=timezone.utc)
    for seconds, b, k in [(-604801, bid, key), (-604800, bid, key), (-1, bid, key),
                          (0, bid, key), (604800, bid, key), (1, other.id, foreign), (1, bid, foreign)]:
        cash_db.add(FollowUpOutcomeEvent(business_id=b, ar_invoice_id=k, event_type="PROMISE_RECORDED",
                    event_date=DAY+timedelta(days=8), note="Private note",
                    created_at=boundary+timedelta(seconds=seconds)))
    cash_db.commit()
    data = business_actions(cash_db, bid, today=DAY)
    assert data["current"]["PROMISE_RECORDED"] == 1 and data["previous"]["PROMISE_RECORDED"] == 2
    assert len(data["history"]) == 3 and data["history"][0]["date"] == "2026-12-14"
    assert "Private" not in str(data) and "Other" not in str(data)


def test_order_and_history_limit(cash_db, shop):
    _, bid = shop
    key = invoice(cash_db, bid)
    invoice(cash_db, bid, "large", amount="80.01")
    invoice(cash_db, bid, "review", state="DISPUTED")
    invoice(cash_db, bid, "paid", amount="0", status="PAID")
    for _ in range(32):
        cash_db.add(FollowUpOutcomeEvent(business_id=bid, ar_invoice_id=key, event_type="ASSIGNED",
                    event_date=DAY, created_at=datetime(2026, 12, 19, tzinfo=timezone.utc)))
    cash_db.commit()
    conn = cash_db.connection().connection.driver_connection
    before = conn.total_changes
    data = business_actions(cash_db, bid, today=DAY)
    assert [r["ref"] for r in data["rows"]] == ["review", "large", "P-1"]
    assert len(data["history"]) == 30 and data["current"]["ASSIGNED"] == 32
    assert before == conn.total_changes

def test_action_access(r36_env):
    e = r36_env
    client, headers = e["client"], e["headers"](e["viewer"])
    url = "/api/v1/finance/business-actions"
    params = {"business_id": e["biz_a"].id}
    assert client.get(url, params=params).status_code in (401, 403)
    assert client.get(url, headers=headers).status_code == 422
    assert client.get(url, params={"business_id": e["biz_b"].id}, headers=headers).status_code == 409
    resp = client.get(url, params=params, headers=headers)
    assert resp.status_code == 200 and resp.json()["business_id"] == params["business_id"]
    assert "no-store" in resp.headers["cache-control"]
    assert client.post(url, params=params, headers=headers).status_code == 405


def test_paged_action_parity(cash_db, shop):
    from app.models.cash_review import CashBuyerLink
    _, bid = shop
    _, foreign = _mk_user_biz(cash_db, "elsewhere")
    invoice(cash_db, foreign.id, "PRIVATE")
    for k in range(19):
        invoice(cash_db, bid, f"REF-{k}", due=k % 3 - 1, amount=str(100 + k % 2))
    key = invoice(cash_db, bid, "A%_/9", state="PROMISE_OPEN")
    cash_db.add(CashBuyerLink(invoice_id=key, business_id=bid, buyer_code="AB90"))
    cash_db.commit()
    invoice(cash_db, bid, "held", state="DISPUTED")
    def read(page=1, **kw):
        return business_actions(cash_db, bid, today=DAY, page=page, **kw)
    original = read(None)["rows"]
    assert len(original) == 21
    assert [r for p in range(1, 4) for r in read(p)["rows"]] == original
    assert read(4)["rows"] == [] and read(4)["total"] == 21
    for tab, count in read()["counts"].items():
        expected = [r for r in original if tab in ("all", r["queue"]) or
                    (tab == "today" and r["queue"] not in ("wait", "done"))]
        result = read(tab=tab, page_size=50)
        assert result["total"] == count == len(expected)
        assert result["rows"] == expected
    for term in (" ab90 ", "%", "_", "/", "a%_/9"):
        assert [r["id"] for r in read(search=term)["rows"]] == [key]
    assert read(search="PRIVATE")["counts"]["all"] == 0


def test_page_contract(r36_env):
    e = r36_env
    def fetch(**params):
        return e["client"].get("/api/v1/finance/business-actions",
            params={"business_id": e["biz_a"].id, **params}, headers=e["headers"](e["viewer"]))
    for invalid in (dict(page=0), dict(page_size=51), dict(page_size=0), dict(tab="unknown"),
                    dict(search="X"*101), dict(search="a\x00b")):
        assert fetch(**invalid).status_code == 422
    assert fetch(page=1, business_id=e["biz_b"].id).status_code == 409
    assert "counts" not in fetch().json()
    response = fetch(page=1, tab="today")
    assert response.status_code == 200 and "no-store" in response.headers["cache-control"]
    assert response.json()["page_size"] == 8
