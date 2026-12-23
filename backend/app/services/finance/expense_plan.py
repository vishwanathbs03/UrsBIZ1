"""Read-only expense schedule on the same basis as the daily cash brief."""
from collections import Counter
from datetime import date, datetime, timedelta
import unicodedata

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.accounts_payable import VendorBill
from app.models.cash_review import CashObligation
from app.services.finance.cash_daily_brief import IST
from app.services.finance.weekly_cash_review import CashReviewService, paise_to_str, to_paise


def _key(value: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())


def _category(ob):
    # Existing imports default to SUPPLIER_BILL except payroll. Tags are display hints only.
    category = ob.category.upper()
    if category == "PAYROLL_TOTAL" or _key(ob.description).startswith(("payroll", "ವೇತನ")):
        return "payroll"
    for tag in ("rent", "tax", "utilities", "other", "supplier", "payroll"):
        if _key(ob.description).startswith(f"[{tag}]") or category == tag.upper():
            return tag
    return "supplier" if category == "SUPPLIER_BILL" or ob.vendor_bill_id else "other"


def expense_plan(db: Session, business_id: int, *, today: date | None = None) -> dict:
    day = today or datetime.now(IST).date()
    with db.no_autoflush:
        return _plan(db, business_id, day)


def _plan(db, bid, today):
    days = [(today + timedelta(days=i)).isoformat() for i in range(7)]
    obs = db.scalars(select(CashObligation).where(
        CashObligation.business_id == bid, CashObligation.state == "CONFIRMED",
        CashObligation.amount_paise > 0
    ).order_by(CashObligation.due_date, CashObligation.obligation_ref)).all()
    bills = db.execute(select(VendorBill.id, VendorBill.bill_number, VendorBill.vendor_name,
                              VendorBill.due_date, VendorBill.status, VendorBill.outstanding_balance)
                       .where(VendorBill.business_id == bid, VendorBill.bill_date <= today)
                       .order_by(VendorBill.due_date, VendorBill.id)).all()
    by_id = {bill.id: bill for bill in bills}
    links = Counter(o.vendor_bill_id for o in obs if o.vendor_bill_id is not None)
    signatures = Counter((_key(o.description), o.due_date, o.amount_paise) for o in obs)
    bill_keys = Counter((_key(b.vendor_name), _key(b.bill_number)) for b in bills)
    references = {_key(o.obligation_ref) for o in obs}
    rows, extra = [], []
    expected = {}
    for ob in obs:
        bill = by_id.get(ob.vendor_bill_id)
        linked = ob.vendor_bill_id is not None
        mismatch = ob.settled_date is not None or (linked and (
            not bill or bill.status not in ("UNPAID", "PARTIALLY_PAID")
            or to_paise(bill.outstanding_balance) != ob.amount_paise or bill.due_date != ob.due_date))
        duplicate = (linked and links[ob.vendor_bill_id] > 1) or (
            signatures[(_key(ob.description), ob.due_date, ob.amount_paise)] > 1)
        kind = _category(ob)
        rows.append(dict(id=ob.id, ref=ob.obligation_ref, due=ob.due_date.isoformat(),
                         amount=paise_to_str(ob.amount_paise), category=kind,
                         label="" if kind == "payroll" else ob.description,
                         supplier=bill.vendor_name if bill and kind != "payroll" else None,
                         bill=bill.bill_number if bill and kind != "payroll" else None,
                         duplicate=duplicate, mismatch=mismatch))
        if ob.due_date.isoformat() <= days[-1]:
            expected[ob.obligation_ref] = (max(days[0], ob.due_date.isoformat()), paise_to_str(-ob.amount_paise))
    for b in bills:
        if b.id in links or b.outstanding_balance <= 0:
            continue
        extra.append(dict(id=b.id, ref=b.bill_number, supplier=b.vendor_name, due=b.due_date.isoformat(),
                          amount=paise_to_str(to_paise(b.outstanding_balance)),
                          duplicate=(_key(b.bill_number) in references or
                                     bill_keys[(_key(b.vendor_name), _key(b.bill_number))] > 1),
                          mismatch=b.status not in ("UNPAID", "PARTIALLY_PAID")))
    service = CashReviewService(db)
    opening = service._latest_confirmed_opening(bid)
    closes = None
    if opening is None:
        status = "missing"
    elif opening.as_of_date > today:
        status = "future"
    elif (today - opening.as_of_date).days > 7:
        status = "stale"
    elif any(r["mismatch"] for r in rows if r["due"] <= days[-1]):
        status = "review"
    else:
        forecast = service.compute_weekly_review(business_id=bid, as_of_local=days[0], horizon_days=7)
        if forecast.get("opening_as_of") != opening.as_of_local:
            raise ValueError("Opening changed")
        actual = {m["ref"]: (d["date"], m["amount_inr"])
                  for d in forecast["daily_schedule"] for m in d["movements"]
                  if m["kind"] in ("OBLIGATION", "OVERDUE_OBLIGATION") and m["amount_inr"] != "0.00"}
        if actual != expected or [d["date"] for d in forecast["daily_schedule"]] != days:
            raise ValueError("Schedule changed")
        closes = forecast["projected_close"]
        status = "current"
    return dict(business_id=bid, days=days, opening_status=status, closes=closes, rows=rows, unlinked=extra)
