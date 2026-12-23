"""Offline UrsBiz subscription register. Monthly service starts on the first of a month."""
import argparse
import json
import re
import sqlite3
from contextlib import closing
from datetime import date
from decimal import Decimal
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS pilot_plans(
 shop TEXT PRIMARY KEY REFERENCES trials(shop), start_month TEXT NOT NULL,
 end_month TEXT, monthly_paise INTEGER NOT NULL CHECK(monthly_paise>0));
CREATE TABLE IF NOT EXISTS pilot_statements(
 shop TEXT REFERENCES pilot_plans(shop), month TEXT, charge_paise INTEGER NOT NULL CHECK(charge_paise>0),
 PRIMARY KEY(shop,month));
CREATE TABLE IF NOT EXISTS pilot_collections(
 reference TEXT PRIMARY KEY, shop TEXT NOT NULL, month TEXT NOT NULL,
 paid_paise INTEGER NOT NULL CHECK(paid_paise>0),
 FOREIGN KEY(shop,month) REFERENCES pilot_statements(shop,month));
"""


def amount(value):
    if not re.fullmatch(r"(0|[1-9][0-9]{0,6})(\.[0-9]{1,2})?", value):
        raise ValueError("Use a positive INR amount with up to two decimal places.")
    result = int(Decimal(value) * 100)
    if result <= 0:
        raise ValueError("The amount must be positive.")
    return result


def operation(db, args, today):
    if not re.fullmatch(r"P(?!000)[0-9]{3}", args.shop):
        raise ValueError("Use a registered pilot code P001–P999.")
    if not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", args.month):
        raise ValueError("Use a service month in YYYY-MM format.")
    date.fromisoformat(args.month+"-01")
    db.execute("PRAGMA foreign_keys=ON")
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='trials'").fetchone():
        raise ValueError("Open the existing pilot register created by trial_register.py.")
    db.executescript(SCHEMA)
    with db:
        db.execute("BEGIN IMMEDIATE")
        reg = db.execute("SELECT status FROM trials WHERE shop=?", (args.shop,)).fetchone()
        if reg is None:
            raise ValueError("Unknown participant.")
        key = (args.shop, args.month)
        plan = db.execute("SELECT start_month,end_month,monthly_paise FROM pilot_plans WHERE shop=?", (args.shop,)).fetchone()
        if args.action == "start":
            price = amount(args.inr)
            if plan is not None:
                if plan != (args.month, None, price):
                    raise ValueError("A different subscription already exists.")
            else:
                if reg[0] != "interested":
                    raise ValueError("Record the participant's interest before enrollment.")
                db.execute("INSERT INTO pilot_plans(shop,start_month,monthly_paise) VALUES(?,?,?)", (*key,price))
            return {"started":args.month,"monthly_paise":price}
        if plan is None:
            raise ValueError("No subscription exists for this shop.")
        start, end, price = plan
        if args.action == "cancel":
            if args.month < start or (end and args.month != end):
                raise ValueError("Check the start month and existing cancellation.")
            if db.execute("SELECT 1 FROM pilot_statements WHERE shop=? AND month>=?",key).fetchone():
                raise ValueError("This cancellation overlaps an issued statement.")
            db.execute("UPDATE pilot_plans SET end_month=? WHERE shop=?", (args.month,args.shop))
            return {"first_unbilled_month":args.month}
        statement = db.execute("SELECT charge_paise FROM pilot_statements WHERE shop=? AND month=?",key).fetchone()
        if args.action == "issue" and not statement:
            if args.month < start or (end and args.month >= end) or args.month > today.strftime("%Y-%m"):
                raise ValueError("This service month is outside the billable period.")
            db.execute("INSERT INTO pilot_statements VALUES(?,?,?)",(*key,price))
            statement = (price,)
        if not statement:
            raise ValueError("Issue a statement for this month first.")
        paid = db.execute("SELECT COALESCE(SUM(paid_paise),0) FROM pilot_collections WHERE shop=? AND month=?",key).fetchone()[0]
        if args.action == "collect":
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,39}", args.reference):
                raise ValueError("Supply a unique register reference of 1–40 letters, digits, dashes or underscores.")
            received = amount(args.inr)
            old = db.execute("SELECT shop,month,paid_paise FROM pilot_collections WHERE reference=?", (args.reference,)).fetchone()
            if old is not None:
                if old != (*key,received):
                    raise ValueError("Reference already used for a different collection.")
            else:
                if received > statement[0] - paid:
                    raise ValueError("Collection exceeds the remaining statement balance.")
                db.execute("INSERT INTO pilot_collections VALUES(?,?,?,?)",(args.reference,*key,received))
                paid += received
        return dict(shop=args.shop,month=args.month,charge_paise=statement[0],
                    recorded_collections_paise=paid,outstanding_paise=statement[0]-paid)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db",required=True,type=Path)
    subs=parser.add_subparsers(dest="action",required=True)
    for name in ("start","issue","collect","cancel","show"):
        cmd=subs.add_parser(name)
        cmd.add_argument("shop")
        cmd.add_argument("month")
        if name in {"start","collect"}: cmd.add_argument("inr")
        if name=="collect": cmd.add_argument("reference")
    args=parser.parse_args()
    try:
        with closing(sqlite3.connect(args.db.resolve(strict=True).as_uri()+"?mode=rw",uri=True)) as db:
            print(json.dumps(operation(db,args,date.today()),indent=2))
    except (OSError,ValueError,sqlite3.Error) as exc:
        parser.exit(2,str(exc)+"\n")
