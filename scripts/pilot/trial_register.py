"""Local register for pilot enrollment, support cases and manual pricing follow-up."""
import argparse
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
import re
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS trials(
 shop TEXT PRIMARY KEY, opened TEXT NOT NULL, review_date TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('trial','interested','closed'))
);
CREATE TABLE IF NOT EXISTS tickets(
 id INTEGER PRIMARY KEY, shop TEXT NOT NULL REFERENCES trials(shop), category TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('open','resolved')), opened TEXT NOT NULL
);
"""
def register(db, args, today):
    db.execute("PRAGMA foreign_keys=ON")
    db.executescript(SCHEMA)
    day=today.isoformat()
    if args.action=="summary":
        return {"trials":dict(db.execute("SELECT status,count(*) FROM trials GROUP BY status")),
                "support":dict(db.execute("SELECT status,count(*) FROM tickets GROUP BY status")),
                "due":list(row[0] for row in db.execute(
                    "SELECT shop FROM trials WHERE status='trial' AND review_date<=? ORDER BY review_date,shop",(day,)))}
    if not re.fullmatch(r"P[0-9]{3}",args.shop) or args.shop=="P000":
        raise ValueError("Use a participant code P001 through P999.")
    with db:
        if args.action=="enroll":
            db.execute("INSERT INTO trials VALUES(?,?,?,'trial')",(args.shop,day,(today+timedelta(days=28)).isoformat()))
        elif args.action=="status":
            if not db.execute("UPDATE trials SET status=? WHERE shop=? AND status='trial'",(args.status,args.shop)).rowcount:
                raise ValueError("An active trial is required.")
        elif args.action=="ticket":
            case=db.execute("INSERT INTO tickets(shop,category,status,opened) VALUES(?,?,'open',?)",
                            (args.shop,args.category,day))
            return {"case":case.lastrowid}
        elif args.action=="resolve":
            if not db.execute("UPDATE tickets SET status='resolved' WHERE id=? AND shop=? AND status='open'",
                              (args.case,args.shop)).rowcount:
                raise ValueError("Open case unavailable for this participant.")
    return {"result":"recorded"}
if __name__=="__main__":
    import json
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--db",type=Path,required=True)
    commands=cli.add_subparsers(dest="action",required=True)
    for name in ("enroll","status","ticket","resolve","summary"):
        sub=commands.add_parser(name)
        if name!="summary":sub.add_argument("shop")
        if name=="status":sub.add_argument("status",choices=("interested","closed"))
        if name=="ticket":sub.add_argument("category",choices=("access","import","balance","export","usability"))
        if name=="resolve":sub.add_argument("case",type=int)
    args=cli.parse_args()
    try:
        with closing(sqlite3.connect(args.db)) as db:
            print(json.dumps(register(db,args,date.today()),indent=2))
    except (ValueError,sqlite3.Error) as exc:
        cli.exit(2,str(exc)+"\n")
