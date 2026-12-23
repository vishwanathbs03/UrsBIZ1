"""Read-only rolling review. No model calls, posting or customer contact."""
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from statistics import median_low, median_high
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.accounts_payable import VendorBill
from app.models.accounts_receivable import ARInvoice, ARPaymentAllocation, CustomerPayment
from app.models.business import Business
from app.models.sales import SalesTransaction, SalesUpload
from app.services.finance.cash_daily_brief import IST
from app.services.finance.expense_plan import expense_plan
from app.services.finance.follow_up_centre import follow_up_centre
from app.services.finance.weekly_cash_review import to_paise


def _money(amount, currency="INR"):
    if currency == "INR":
        prefix = "₹"
    else:
        prefix = currency + " "
    whole, cents = divmod(abs(amount), 100)
    digits = f"{whole:,}"
    if currency == "INR" and whole >= 1000:
        lead, tail = divmod(whole, 1000)
        digits = f"{tail:03}"
        while lead:
            lead, pair = divmod(lead, 100)
            digits = (str(pair) if not lead else f"{pair:02}") + "," + digits
    return ("−" if amount < 0 else "") + prefix + digits + f".{cents:02}"


def _pct(part, total):
    return f"{Decimal(part) * 100 / Decimal(total):.1f}%"


def weekly_insights(db: Session, business_id: int, *, language="en", today: date | None = None):
    with db.no_autoflush:
        return _review(db, business_id, today or datetime.now(IST).date(), language)


def _review(db, bid, today, language):
    def t(en, kn):
        return kn if language == "kn" else en

    def span(start, end):
        return f"{start} – {end-timedelta(days=1)}"

    start = today - timedelta(days=7)
    prior = start - timedelta(days=7)
    report = dict(business_id=bid, language=language, as_of=today.isoformat(),
                  period=span(start, today), previous=span(prior, start), sections=[])
    sections = report["sections"]

    def add(key, title, value, detail, evidence, action=None, target=None):
        sections.append(dict(key=key, title=title, value=value, detail=detail,
                             evidence=evidence or [t("No matching records.", "ಹೊಂದುವ ದಾಖಲೆ ಇಲ್ಲ.")],
                             action=action, target=target if action else None))

    def sample(lines):
        if len(lines) <= 5:
            return lines
        return lines[:5] + [t("More records included", "ಸೇರಿಸಿದ ಇತರ ದಾಖಲೆಗಳು") + f" · {len(lines)-5}"]

    plan = expense_plan(db, bid, today=today)
    due = [r for r in plan["rows"] if r["due"] <= plan["days"][-1]]
    flags = [r for r in due if r["duplicate"] or r["mismatch"]]
    unlinked = [r for r in plan["unlinked"] if r["due"] <= plan["days"][-1]]
    closes = plan["closes"]
    gap = next((i for i, v in enumerate(closes or []) if Decimal(v) < 0), None)
    through = plan["days"][gap if gap is not None else -1]
    included = [r for r in due if r["due"] <= through]
    scheduled = sum(to_paise(r["amount"]) for r in included)
    cash_evidence = [f'{t("Obligation", "ಪಾವತಿ")} #{r["id"]} · {r["due"]} · {_money(to_paise(r["amount"]))}'
                     for r in included]
    cash_evidence = [t("Confirmed through ", "ದೃಢಪಡಿಸಿದ ಪಾವತಿ ") + through + " · " + _money(scheduled),
                     t("Possible duplicates or conflicts", "ನಕಲು ಅಥವಾ ವ್ಯತ್ಯಾಸ") + f" · {len(flags)}",
                     t("Unlinked bills excluded", "ಸೇರಿಸದ ಬಿಲ್‌ಗಳು") + f" · {len(unlinked)}"] + sample(cash_evidence)
    if not closes:
        warning = {
            "missing": t("Opening cash missing", "ಆರಂಭಿಕ ನಗದು ಇಲ್ಲ"),
            "future": t("Opening date is in the future", "ಆರಂಭಿಕ ದಿನಾಂಕ ಮುಂದಿದೆ"),
            "stale": t("Opening is over seven days old", "ಆರಂಭಿಕ ನಗದು ಏಳು ದಿನಗಳಿಗಿಂತ ಹಳೆಯದು"),
            "review": t("Conflicting bill records", "ಬಿಲ್‌ಗಳ ವ್ಯತ್ಯಾಸ"),
        }[plan["opening_status"]]
        value, detail = t("Forecast unavailable", "ಅಂದಾಜು ಲಭ್ಯವಿಲ್ಲ"), warning
        action = t("Check the opening balance and bill details.", "ಆರಂಭಿಕ ನಗದು ಮತ್ತು ಬಿಲ್ ಪರಿಶೀಲಿಸಿ.")
    else:
        end = to_paise(closes[gap if gap is not None else -1])
        value = (t("First shortfall", "ಮೊದಲ ಕೊರತೆ") + f" · {through} · {_money(-end)}" if gap is not None
                 else t("No shortfall in listed payments", "ಪಟ್ಟಿಯ ಪಾವತಿಗಳಲ್ಲಿ ಕೊರತೆ ಇಲ್ಲ"))
        detail = (t("Opening plus included receipts", "ಆರಂಭಿಕ ನಗದು ಮತ್ತು ಸೇರಿದ ರಸೀದಿಗಳು")
                  + f" {_money(end+scheduled)} − {_money(scheduled)} = {_money(end)} · {through}")
        cash_evidence.extend(f"{d} · {_money(to_paise(v))}" for d, v in zip(plan["days"], closes))
        action = (t("Check flagged or unlinked bills before relying on the forecast.",
                    "ಅಂದಾಜು ಬಳಸುವ ಮೊದಲು ವ್ಯತ್ಯಾಸ ಮತ್ತು ಲಿಂಕ್ ಇಲ್ಲದ ಬಿಲ್ ಪರಿಶೀಲಿಸಿ.") if flags or unlinked else
                  t("Compare payment dates in the planner.", "ಯೋಜನೆಯಲ್ಲಿ ಪಾವತಿ ದಿನಾಂಕ ಹೋಲಿಸಿ.") if gap is not None else None)
    add("cash", t("Next seven days", "ಮುಂದಿನ ಏಳು ದಿನ"), value, detail, cash_evidence, action, "expenses")

    invoices = follow_up_centre(db, bid, today=today)["rows"]
    late = [r for r in invoices if r["days_late"]]
    checks = [r for r in late if r["group"] == "check"]
    overdue = sum(to_paise(r["balance"]) for r in late)
    add("overdue", t("Overdue now", "ಅವಧಿ ಮೀರಿದ ಬಾಕಿ"), f"{len(late)} · {_money(overdue)}",
        t("For internal check", "ಆಂತರಿಕ ಪರಿಶೀಲನೆಗೆ") + f" · {len(checks)} · "
        + _money(sum(to_paise(r["balance"]) for r in checks)) + ". "
        + t("Unpaid invoices add no cash.", "ಬಾಕಿ ಬಿಲ್‌ಗಳು ನಗದಿಗೆ ಸೇರುವುದಿಲ್ಲ."),
        [t("Holds, promises or pending reviews", "ತಡೆ, ಭರವಸೆ ಅಥವಾ ಪರಿಶೀಲನೆಯಲ್ಲಿರುವವು") + f" · {len(late)-len(checks)}"]
        + sample([f'#{r["id"]} · {r["due"]} · {_money(to_paise(r["balance"]))}' for r in late]),
        t("Check receipts and review held items internally.", "ರಸೀದಿ ಹಾಗೂ ತಡೆಹಿಡಿದ ಬಿಲ್ ಪರಿಶೀಲಿಸಿ.") if late else None,
        "followups")

    # Current allocation state, counted by allocation rather than distinct buyers or invoices.
    a, p, i = ARPaymentAllocation, CustomerPayment, ARInvoice
    paid = db.execute(select(a.id, p.payment_date, i.due_date, a.allocated_amount)
        .join(p, p.id == a.payment_id).join(i, i.id == a.invoice_id)
        .where(a.business_id == bid, p.business_id == bid, i.business_id == bid,
               a.status == "ALLOCATED", p.status == "SETTLED", a.allocated_amount > 0,
               p.payment_date >= today-timedelta(days=28), p.payment_date < today)
        .order_by(p.payment_date.desc(), a.id)).all()
    delayed = [r for r in paid if r.payment_date > r.due_date]
    missing = t("No records", "ದಾಖಲೆ ಇಲ್ಲ")
    add("timing", t("Payment timing · 28 days", "ಪಾವತಿ ಸಮಯ · 28 ದಿನ"),
        (f"{len(delayed)}/{len(paid)} " + t("after due date", "ಅವಧಿ ನಂತರ")) if paid else missing,
        t("Active receipt allocations by payment date. Splits count separately.",
          "ಪಾವತಿ ದಿನಾಂಕದ ಪ್ರಕಾರ ಸಕ್ರಿಯ ಹಂಚಿಕೆಗಳು. ವಿಭಜನೆಗಳನ್ನು ಪ್ರತ್ಯೇಕವಾಗಿ ಎಣಿಸಲಾಗಿದೆ."),
        [span(today-timedelta(days=28), today), t("Due → paid", "ಅವಧಿ → ಪಾವತಿ")]
        + sample([f"#{r.id} · {r.due_date} → {r.payment_date} · {_money(to_paise(r.allocated_amount))}" for r in paid]))

    def compare(key, title, records, currency, partial, basis):
        # Dates, integer minor units, source row IDs. Empty windows are unknown.
        recent = [r for r in records if r[0] >= start]
        old = [r for r in records if r[0] < start]
        total = sum(r[1] for r in recent)
        last = sum(r[1] for r in old)
        def label(rows, amount):
            return _money(amount, currency) if rows else missing
        text = t("Previous", "ಹಿಂದಿನದು") + " · " + label(old, last)
        if partial:
            text += " · " + t("Partial upload. Comparison withheld.", "ಅಪೂರ್ಣ ಆಮದು. ಹೋಲಿಕೆ ಲಭ್ಯವಿಲ್ಲ.")
        elif recent and old:
            text += " · " + t("Change", "ಬದಲಾವಣೆ") + " " + ("+" if total > last else "") + _money(total-last, currency)
        else:
            text += " · " + t("Two periods needed.", "ಎರಡೂ ಅವಧಿಗಳ ಮಾಹಿತಿ ಬೇಕು.")
        evidence = [basis]
        for dates, rows in ((report["period"], recent), (report["previous"], old)):
            evidence.append(dates + " · " + t("Rows", "ಸಾಲುಗಳು") + f" {len(rows)}")
            evidence.extend(sample([f"#{ident} · {day} · {_money(n, currency)}" for day,n,ident in rows]))
        add(key, title, label(recent, total), text, evidence,
            t("Resolve incomplete sales uploads.", "ಅಪೂರ್ಣ ಮಾರಾಟ ಆಮದು ಪರಿಶೀಲಿಸಿ.") if partial else None)
        return recent, old

    currency = db.scalar(select(Business.revenue_currency).where(Business.id == bid))
    if not re.fullmatch("[A-Z]{3}", currency or ""):
        raise ValueError("Invalid sales currency")
    def midnight(day):
        return datetime.combine(day, time.min, IST).astimezone(timezone.utc)
    s, u = SalesTransaction, SalesUpload
    sales = db.execute(select(s.id, s.transaction_date, s.total_amount, s.customer_id, u.status)
        .join(u, u.id == s.upload_id)
        .where(s.business_id == bid, u.business_id == bid, s.is_duplicate.is_(False),
               u.status.in_(("processed", "confirmed", "partial_success")),
               s.transaction_date >= midnight(prior), s.transaction_date < midnight(today))
        .order_by(s.transaction_date.desc(), s.id)).all()
    processed, customers = [], Counter()
    partial = False
    eligible = True
    for r in sales:
        moment = r.transaction_date
        local = (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)).astimezone(IST).date()
        amount = to_paise(r.total_amount)
        processed.append((local, amount, r.id))
        partial |= r.status == "partial_success"
        if local >= start:
            code = (r.customer_id or "").strip()
            eligible &= bool(code) and amount > 0
            customers[code] += amount
    recent, _ = compare("sales", t("Recorded sales", "ದಾಖಲಾದ ಮಾರಾಟ"), processed, currency, partial,
                        t("Sales line IDs · marked duplicates excluded", "ಮಾರಾಟ ಸಾಲುಗಳು · ಗುರುತಿಸಿದ ನಕಲು ಹೊರತುಪಡಿಸಿ"))
    if eligible and customers and not partial:
        top = customers.most_common(1)[0][1]
        total = sum(customers.values())
        share = _pct(top, total)
        add("share", t("Largest customer share", "ಅತಿ ದೊಡ್ಡ ಗ್ರಾಹಕರ ಪಾಲು"), share,
            t("Share of recorded sales by customer ID.", "ಗ್ರಾಹಕರ ಕೋಡ್ ಪ್ರಕಾರ ಮಾರಾಟದ ಪಾಲು."),
            [report["period"], f"{_money(top,currency)} / {_money(total,currency)}",
             t("Distinct customer IDs", "ಗ್ರಾಹಕರ ಕೋಡ್‌ಗಳ ಸಂಖ್ಯೆ") + f" · {len(customers)}",
             t("Review flag at 50% or more.", "50% ಅಥವಾ ಹೆಚ್ಚು ಇದ್ದರೆ ಪರಿಶೀಲಿಸಿ.")],
            t("Check reliance on one customer against the sales register.", "ಒಬ್ಬ ಗ್ರಾಹಕರ ಮೇಲಿನ ಅವಲಂಬನೆ ಪರಿಶೀಲಿಸಿ.")
            if 2 * top >= total else None)
    else:
        add("share", t("Largest customer share", "ಅತಿ ದೊಡ್ಡ ಗ್ರಾಹಕರ ಪಾಲು"),
            t("Insufficient data", "ಮಾಹಿತಿ ಸಾಲದು"),
            t("Needs positive sales, customer IDs and complete uploads.", "ಧನಾತ್ಮಕ ಮಾರಾಟ, ಗ್ರಾಹಕರ ಕೋಡ್ ಮತ್ತು ಪೂರ್ಣ ಆಮದು ಅಗತ್ಯ."),
            [report["period"], t("Sales rows", "ಮಾರಾಟ ಸಾಲುಗಳು") + f" · {len(recent)}"])

    b = VendorBill
    bills = db.execute(select(b.bill_date, b.gross_amount, b.id).where(
        b.business_id == bid, b.bill_date >= prior, b.bill_date < today, b.gross_amount > 0,
        b.status.in_(("UNPAID", "PARTIALLY_PAID", "PAID"))).order_by(b.bill_date.desc(), b.id)).all()
    current, earlier = compare("bills", t("Supplier bills issued", "ಪೂರೈಕೆದಾರರ ಬಿಲ್‌ಗಳು"),
        [(r.bill_date,to_paise(r.gross_amount),r.id) for r in bills], "INR", False,
        t("Gross bills by issue date. Cash payments are separate.", "ಬಿಲ್ ದಿನಾಂಕದ ಒಟ್ಟು ಮೊತ್ತ. ಪಾವತಿ ಪ್ರತ್ಯೇಕ."))
    enough = len(earlier) >= 3 and bool(current)
    # Twice the median is always an integer for integer paise.
    baseline = [r[1] for r in earlier]
    limit = median_low(baseline) + median_high(baseline) if enough else 0
    unusual = [r for r in current if r[1] > limit] if enough else []
    add("unusual", t("Large supplier bills", "ದೊಡ್ಡ ಪೂರೈಕೆದಾರರ ಬಿಲ್‌ಗಳು"),
        str(len(unusual)) if enough else t("Insufficient data", "ಮಾಹಿತಿ ಸಾಲದು"),
        t("Above twice the previous median. Check bill type and quantity.",
          "ಹಿಂದಿನ ಮಧ್ಯಕದ ಎರಡರಷ್ಟಕ್ಕಿಂತ ಹೆಚ್ಚು. ಬಿಲ್ ಮತ್ತು ಪ್ರಮಾಣ ಪರಿಶೀಲಿಸಿ.") if enough else
        t("Needs three prior bills and one recent bill.", "ಹಿಂದಿನ ಮೂರು ಬಿಲ್ ಮತ್ತು ಇತ್ತೀಚಿನ ಒಂದು ಬಿಲ್ ಅಗತ್ಯ."),
        [report["previous"] + f" · {len(earlier)}", report["period"] + f" · {len(current)}"]
        + ([t("Above ", "ಮಿತಿ ") + _money(limit)] if enough else [])
        + sample([f"#{r[2]} · {r[0]} · {_money(r[1])}" for r in unusual]),
        t("Check large bills against their original records.", "ದೊಡ್ಡ ಬಿಲ್‌ಗಳನ್ನು ಮೂಲ ದಾಖಲೆಗಳೊಂದಿಗೆ ಹೋಲಿಸಿ.") if unusual else None)
    return report
