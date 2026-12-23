"""Durability tests for the fictional UrsBiz correction pilot. No UrsBiz app imports."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import dataclass, replace
import json
import multiprocessing as mp
import os
from pathlib import Path
import sqlite3
import tempfile

from verify_receipt import FIXTURES, verify

BIZ, OWNER, REVIEWER = "DEMO-01", "owner-01", "finance-02"
EXIT_AT_CHECKPOINT = 73
CTX = mp.get_context("spawn")


def check(ok, why):
    if not ok:
        raise AssertionError(why)


@dataclass(frozen=True)
class Request:
    case: int
    side: str
    amount: int
    ident: str = "REQ-001"
    version: int = 0
    business: str = BIZ
    actor: str = OWNER
    reason: str = "Fictional invoice correction"


@contextmanager
def transaction(db, *, write=False):
    # The CLI creates db inside a private temporary folder. No URL, SQL or
    # payment file is accepted. Both backends execute the same statements.
    pg = isinstance(db, dict)
    if pg:
        import psycopg2
        con = psycopg2.connect(**db)
    else:
        con = sqlite3.connect(db, timeout=0, isolation_level=None)
    try:
        cur = con.cursor()
        if not pg:
            cur.execute("PRAGMA synchronous=FULL")
            cur.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        def query(sql, *args):
            cur.execute(sql.replace("?", "%s") if pg else sql, args)
            return cur
        yield query
        con.commit()
    except BaseException:
        con.rollback()
        raise
    finally:
        con.close()


def create(db):
    # One fictional payment, one document and one allocation per independent case.
    with transaction(db, write=True) as q:
        q("CREATE TABLE sample (n INTEGER PRIMARY KEY, side TEXT, current_v INTEGER, "
          "remaining INTEGER CHECK(remaining>=0), reviewer TEXT, closed INTEGER)")
        q("CREATE TABLE payment (n INTEGER PRIMARY KEY, cash INTEGER, credit INTEGER)")
        q("CREATE TABLE handover (n INTEGER PRIMARY KEY, due INTEGER, credit INTEGER, current_v INTEGER)")
        q("CREATE TABLE requests (n INTEGER, ident TEXT, body TEXT, PRIMARY KEY(n,ident))")
        q("CREATE TABLE history (n INTEGER, ident TEXT, seq INTEGER, entry TEXT, "
          "PRIMARY KEY(n,ident), UNIQUE(n,seq))")


def seed(db, req):
    amount = FIXTURES[req.side][3]
    with transaction(db, write=True) as q:
        q("INSERT INTO sample VALUES(?,?,0,?,?,0)", req.case, req.side, amount, REVIEWER)
        q("INSERT INTO payment VALUES(?,?,0)", req.case, amount)
        q("INSERT INTO handover VALUES(?,0,0,0)", req.case)


def body(req):
    return json.dumps(vars(req), sort_keys=True)


def submit(db, req):
    if req.business != BIZ or req.actor != OWNER:
        return "denied"
    if type(req.amount) is not int or req.amount <= 0:
        return "amount"
    with transaction(db, write=True) as q:
        side, version, left, closed = q(
            "SELECT side,current_v,remaining,closed FROM sample WHERE n=?", req.case).fetchone()
        if side != req.side or closed or version != req.version:
            return "unavailable"
        if req.amount > left:
            return "amount"
        q("INSERT INTO requests VALUES(?,?,?) ON CONFLICT(n,ident) DO NOTHING",
          req.case, req.ident, body(req))
        stored = q("SELECT body FROM requests WHERE n=? AND ident=?", req.case, req.ident).fetchone()
        return "pending" if stored == (body(req),) else "changed"


def balances(cash, remaining):
    return dict(cash=cash, applied=remaining, due=cash-remaining, unapplied=cash-remaining)


def checkpoint(name, fault):
    # Only child processes created by this test can stop at a checkpoint.
    if name == fault:
        check(mp.parent_process() is not None, "Refusing to interrupt parent")
        os._exit(EXIT_AT_CHECKPOINT)


def decide(db, req, actor=REVIEWER, *, fault=None, gate=None, nowait=False):
    n = req.case
    with transaction(db, write=True) as q:
        lock = (" FOR UPDATE NOWAIT" if nowait else " FOR UPDATE") if isinstance(db, dict) else ""
        side, version, left, reviewer, closed = q(
            "SELECT side,current_v,remaining,reviewer,closed FROM sample WHERE n=?" + lock, n).fetchone()
        if (req.business != BIZ or req.side != side or req.actor != OWNER or actor != REVIEWER
                or actor != reviewer or actor == req.actor):
            return "denied"
        stored = q("SELECT body FROM requests WHERE n=? AND ident=?", n, req.ident).fetchone()
        if stored != (body(req),):
            return "changed"
        if q("SELECT 1 FROM history WHERE n=? AND ident=?", n, req.ident).fetchone():
            return "replay"
        if closed:
            return "closed"
        if req.version != version:
            return "stale"
        if type(req.amount) is not int or not 0 < req.amount <= left:
            return "amount"
        cash, credit = q("SELECT cash,credit FROM payment WHERE n=?", n).fetchone()
        check(cash == FIXTURES[side][3] and credit + left == cash, "Inconsistent fixture")
        after = left - req.amount
        payment, document, line, _ = FIXTURES[side]
        item = dict(business=BIZ, id=req.ident, version=version, side=side, line=line,
                    document=document, payment=payment, amount=req.amount, requester=req.actor,
                    reviewer=actor, date="2026-12-20", reason=req.reason,
                    before=balances(cash, left), after=balances(cash, after))
        changed = q("UPDATE sample SET remaining=?,current_v=current_v+1 WHERE n=? AND current_v=?",
                    after, n, version)
        check(changed.rowcount == 1, "Stale write")
        checkpoint("allocation", fault)
        q("UPDATE payment SET credit=credit+? WHERE n=?", req.amount, n)
        checkpoint("credit", fault)
        q("INSERT INTO history VALUES(?,?,?,?)", n, req.ident, version+1, json.dumps(item))
        checkpoint("history", fault)
        q("UPDATE handover SET due=?,credit=?,current_v=? WHERE n=?",
          cash-after, credit+req.amount, version+1, n)
        checkpoint("handover", fault)
        if gate:
            ready, release = gate
            ready.set()
            check(release.wait(20), "Timed out waiting for concurrent check")
    checkpoint("commit", fault)
    return "committed"


def inspect(db, req, amounts):
    """Reopen and check all projections against independent expected amounts."""
    n = req.case
    payment, document, line, cash = FIXTURES[req.side]
    total, count = sum(amounts), len(amounts)
    with transaction(db) as q:
        check(q("SELECT remaining,current_v FROM sample WHERE n=?", n).fetchone() == (cash-total, count),
              "Unexpected application or version")
        check(q("SELECT cash,credit FROM payment WHERE n=?", n).fetchone() == (cash, total),
              "Receipt changed or credit mismatch")
        check(q("SELECT due,credit,current_v FROM handover WHERE n=?", n).fetchone() == (total, total, count),
              "Handover differs")
        items = [json.loads(row[0]) for row in q("SELECT entry FROM history WHERE n=? ORDER BY seq", n)]
    check([i["amount"] for i in items] == amounts, "Missing or extra history")
    record = dict(side=req.side, payment=payment, document=document, line=line, original=cash)
    result = dict(format="UrsBiz-demo-v1", fictional=True, business=BIZ, record=record,
                  version=count, balances=balances(cash, cash-total), postings=items)
    if items:
        verify(result)
    return result


def child(db, req, fault, gate):
    check(decide(db, req, fault=fault, gate=gate) == "committed", "Unexpected child result")


def finish(process, expected):
    process.join(25)
    if process.is_alive():
        process.kill()
        process.join()
        raise TimeoutError("Writer stalled")
    check(process.exitcode == expected, f"Unexpected child exit {process.exitcode}")


def pending(db, req):
    check(submit(db, req) == "pending", "Request was not recorded")


def compete(db, req, second):
    # Pause a real child with all changes uncommitted. The parent must see
    # zero effects AND observe a real database lock, not just a timer.
    pending(db, second)
    ready, release = CTX.Event(), CTX.Event()
    writer = CTX.Process(target=child, args=(db, req, None, (ready, release)))
    writer.start()
    try:
        check(ready.wait(20), "Child never acquired lock")
        inspect(db, req, [])
        try:
            decide(db, second, nowait=True)
        except Exception as exc:
            contention = (getattr(exc, "pgcode", None) == "55P03" if isinstance(db, dict)
                          else getattr(exc, "sqlite_errorcode", None) == sqlite3.SQLITE_BUSY)
            if not contention:
                raise
        else:
            raise AssertionError("No database contention observed")
    finally:
        release.set()
        finish(writer, 0)
    expected = "replay" if req.ident == second.ident else "stale"
    check(decide(db, second) == expected, "Second request had unexpected effect")
    result = inspect(db, req, [req.amount])
    check(result["postings"][0]["id"] == req.ident, "Wrong request committed")


def exercise(db, label):
    create(db)
    passed = []
    examples = {}
    for side, part in (("customer", 250000), ("supplier", 300000)):
        full = FIXTURES[side][3]

        def scenario(name, amount=part):
            req = Request(len(passed)+1, side, amount)
            seed(db, req)
            pending(db, req)
            inspect(db, req, [])
            passed.append(side + "/" + name)
            return req

        for size, amount in (("partial", part), ("whole", full), ("one-paisa", 1)):
            req = scenario(size, amount)
            check(decide(db, req) == "committed", "Decision missing")
            check(decide(db, req) == "replay", "Repeated decision changed state")
            receipt = inspect(db, req, [amount])
            if size == "partial":
                examples[side] = receipt

        req = scenario("remainder")
        check(decide(db, req) == "committed", "First decision")
        fresh = replace(req, ident="REQ-002", version=1, amount=full-part)
        check(submit(db, replace(fresh, amount=fresh.amount+1)) == "amount", "Over-correction accepted")
        pending(db, fresh)
        check(decide(db, fresh) == "committed", "Remainder missing")
        check(decide(db, req) == "replay", "Old retry changed new result")
        inspect(db, req, [part, full-part])

        req = scenario("same-amount-different-requests")
        check(decide(db, req) == "committed", "First request")
        fresh = replace(req, ident="REQ-002", version=1)
        pending(db, fresh)
        check(decide(db, fresh) == "committed", "Independent request incorrectly deduplicated")
        inspect(db, req, [part, part])

        req = scenario("bound-request")
        for altered in (replace(req, amount=part+1), replace(req, reason="Changed text")):
            check(submit(db, altered) == decide(db, altered) == "changed", "Request identity changed")
        check(decide(db, replace(req, ident="REQ-099")) == "changed", "Missing request")
        inspect(db, req, [])

        req = scenario("invalid-amounts")
        for invalid in (0, -1, True, 1.5, "0.001", full+1):
            check(submit(db, replace(req, amount=invalid)) == "amount", "Invalid amount accepted")
        inspect(db, req, [])

        req = scenario("different-reviewer")
        for actor in (OWNER, "unassigned", "viewer"):
            check(decide(db, req, actor) == "denied", "Not an assigned independent reviewer")
        check(submit(db, replace(req, actor=REVIEWER)) == "denied", "Non-owner requested")
        inspect(db, req, [])

        req = scenario("unrelated-business")
        foreign = replace(req, business="DEMO-02")
        check(submit(db, foreign) == decide(db, foreign) == "denied", "Unrelated business accepted")
        inspect(db, req, [])

        for name, sql, outcome in [
            ("revoked-after-request", "UPDATE sample SET reviewer=NULL WHERE n=?", "denied"),
            ("closed-after-request", "UPDATE sample SET closed=1 WHERE n=?", "closed"),
        ]:
            req = scenario(name)
            with transaction(db, write=True) as q:
                q(sql, req.case)
            check(decide(db, req) == outcome, "Decision did not recheck state")
            inspect(db, req, [])

        req = scenario("two-process-duplicate")
        compete(db, req, req)
        req = scenario("two-process-different")
        compete(db, req, replace(req, ident="REQ-002", amount=full))

        for stage in ("allocation", "credit", "history", "handover", "commit"):
            req = scenario("process-exit-after-" + stage)
            proc = CTX.Process(target=child, args=(db, req, stage, None))
            proc.start()
            finish(proc, EXIT_AT_CHECKPOINT)
            committed = stage == "commit"
            inspect(db, req, [part] if committed else [])
            check(decide(db, req) == ("replay" if committed else "committed"), "Unsafe retry")
            inspect(db, req, [part])
    check(len(set(passed)) == len(passed) == 36, "Unexpected coverage")
    return dict(engine=label, fictional=True, passed=passed, examples=examples)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true", help="Print report and two fictional receipts")
    parser.add_argument("--postgres-bin", type=Path, help="Optional non-root Linux rehearsal with a fresh private cluster")
    options = parser.parse_args()
    if options.postgres_bin is None:
        with tempfile.TemporaryDirectory(prefix="ursbiz-fictional-") as folder:
            result = exercise(str(Path(folder) / "fictional.sqlite"), "SQLite " + sqlite3.sqlite_version)
    else:
        from rehearsal_pg import private_cluster
        with private_cluster(options.postgres_bin) as (config, label):
            result = exercise(config, label)
    if options.json:
        print(json.dumps(result, indent=2))
    else:
        print("Fictional correction rehearsal |", result["engine"])
        for side, receipt in result["examples"].items():
            print(verify(receipt))
        print("Passed", len(result["passed"]), "cases. Temporary database removed.")
        print("No app posting, refund, policy approval or production clearance.")


if __name__ == "__main__":
    mp.freeze_support()
    main()
