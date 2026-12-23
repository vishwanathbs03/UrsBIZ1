"""Read-only daily collection tasks and two rolling windows of recorded activity."""
from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func, or_, select, true

from app.models.accounts_receivable import ARInvoice
from app.models.cash_review import FollowUpOutcomeEvent as Event
from app.services.finance.cash_daily_brief import IST
from app.services.finance.follow_up_centre import follow_up_centre, invoice_row, invoice_statement

KINDS = ("CHECK_COMPLETED", "PROMISE_RECORDED", "ASSIGNED")
ORDER = ("hold", "verify", "pending", "check", "done", "wait")


def queue(row, day):
    if row["group"] == "hold":
        return "hold"
    if row["group"] == "promise" and (not row["promise"] or row["promise"] <= day):
        return "done" if row["checked"] == day else "verify"
    if row["pending"]:
        return "pending"
    if row["group"] == "check":
        return "done" if row["checked"] == day else "check"
    return "wait"


def _page(db, business_id, day, page, size, tab, search):
    # One statement keeps counts and rows consistent even on an empty or stale page.
    source = invoice_statement(business_id, day).order_by(None).subquery()
    i = source.c
    hold = or_(i.status.is_(None), i.status.not_in(("UNPAID", "PARTIALLY_PAID")),
               i.review_state.not_in(("OPEN", "RESOLVED", "PROMISE_OPEN")))
    group = case((hold, "hold"),
                 (or_(i.promised.is_not(None), i.review_state == "PROMISE_OPEN"), "promise"),
                 (i.pending.is_not(None), "pending"), (i.due_date > day, "later"), else_="check")
    stmt = select(source, group.label("task_group"))
    term = search.strip().lower()
    if term:
        stmt = stmt.where(or_(func.lower(i.invoice_number).contains(term, autoescape=True),
                              func.lower(i.buyer_code).contains(term, autoescape=True)))
    grouped = stmt.subquery()
    g = grouped.c
    priority = case(
        (g.task_group == "hold", "hold"),
        ((g.task_group == "promise") & or_(g.promised.is_(None), g.promised <= day),
         case((g.checked == day, "done"), else_="verify")),
        (g.pending.is_not(None), "pending"),
        (g.task_group == "check", case((g.checked == day, "done"), else_="check")),
        else_="wait")
    tasks = select(grouped, priority.label("queue")).cte("tasks")
    t = tasks.c
    filters = {key: t.queue == key for key in ORDER}
    filters.update(today=t.queue.not_in(("done", "wait")), all=true())
    counts = select(*(func.count(case((expr, 1))).label("n_" + key)
                      for key, expr in filters.items())).select_from(tasks).subquery()
    rank = case({key: idx for idx, key in enumerate(ORDER)}, value=t.queue)
    def ordering_within_queue(x):
        return func.coalesce(x.promised, x.due_date), x.outstanding_balance.desc(), x.id

    batch = (select(tasks, rank.label("rank_order")).where(filters[tab])
             .order_by(rank, *ordering_within_queue(t)).offset((page - 1) * size).limit(size).subquery())
    query = (select(counts, batch).select_from(counts.outerjoin(batch, true()))
             .order_by(batch.c.rank_order, *ordering_within_queue(batch.c)))
    with db.no_autoflush:
        records = db.execute(query).all()
    totals = {key: records[0]._mapping["n_" + key] for key in filters}
    rows = [dict(invoice_row(r, day, r.task_group), queue=r.queue) for r in records if r.id is not None]
    return dict(business_id=business_id, as_of=day.isoformat(), page=page, page_size=size,
                total=totals[tab], counts=totals, rows=rows)


def business_actions(db, business_id, *, today=None, page=None, page_size=8, tab="all", search=""):
    day = today or datetime.now(IST).date()
    if page is not None:
        result = _page(db, business_id, day, page, page_size, tab, search)
    else:
        # Compatibility for existing callers that consume the full list.
        result = follow_up_centre(db, business_id, today=day)
        for row in result["rows"]:
            row["queue"] = queue(row, result["as_of"])
        result["rows"].sort(key=lambda r: (ORDER.index(r["queue"]), r["promise"] or r["due"],
                                           -int(r["balance"].replace(".", "")), r["id"]))
    start = day - timedelta(days=13)
    middle = day - timedelta(days=6)
    # SQLite's server timestamps are naive UTC. PostgreSQL returns aware values.
    def midnight(d):
        return datetime.combine(d, datetime.min.time(), tzinfo=IST).astimezone(timezone.utc)

    query = select(Event.created_at, Event.event_type, ARInvoice.invoice_number).join(
        ARInvoice, ARInvoice.id == Event.ar_invoice_id
    ).where(Event.business_id == business_id, ARInvoice.business_id == business_id,
            Event.event_type.in_(KINDS), Event.created_at >= midnight(start),
            Event.created_at < midnight(day + timedelta(days=1))
            ).order_by(Event.created_at.desc(), Event.id.desc())
    current, previous = dict.fromkeys(KINDS, 0), dict.fromkeys(KINDS, 0)
    history = []
    with db.no_autoflush:
        for stamp, kind, ref in db.execute(query.execution_options(yield_per=250)):
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=timezone.utc)
            local = stamp.astimezone(IST).date()
            counts = current if local >= middle else previous
            counts[kind] += 1
            if len(history) < 30:
                history.append(dict(date=local.isoformat(), kind=kind, ref=ref))
    return dict(**result, since=middle.isoformat(), current=current, previous=previous, history=history)
