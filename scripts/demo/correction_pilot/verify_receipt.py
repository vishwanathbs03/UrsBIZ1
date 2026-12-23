"""Check arithmetic and identity consistency on an exported fictional correction receipt.

No application imports or dependencies. An internally consistent demo is not authenticated evidence.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys

FIXTURES = {
    "customer": ("REC-104", "INV-104", "AR-01", 1_000_000),
    "supplier": ("PAY-208", "BILL-208", "AP-01", 800_000),
}


def require(condition, issue):
    if not condition:
        raise ValueError(issue)


def unique(pairs):
    require(len(dict(pairs)) == len(pairs), "Repeated JSON key")
    return dict(pairs)


def fields(obj, keys):
    require(type(obj) is dict and set(obj) == set(keys.split()), "Unexpected receipt fields")


def amounts(record, cash, applied):
    fields(record, "cash applied due unapplied")
    require(all(type(value) is int for value in record.values()), "Use integer paise")
    require(record == dict(cash=cash, applied=applied, due=cash-applied, unapplied=cash-applied),
            "Amounts do not reconcile")


def verify(data):
    fields(data, "format fictional business record version balances postings")
    require(data["format"] == "UrsBiz-demo-v1" and data["fictional"] is True
            and data["business"] == "DEMO-01", "Expected a fictional UrsBiz export")
    ref = data["record"]
    fields(ref, "side payment document line original")
    side = ref["side"]
    require(type(side) is str and side in FIXTURES, "Unknown demo case")
    payment, document, line, cash = FIXTURES[side]
    require(ref == dict(side=side, payment=payment, document=document, line=line, original=cash)
            and type(ref["original"]) is int, "Original sample changed")
    changes = data["postings"]
    require(type(changes) is list and 1 <= len(changes) <= 100 and
            type(data["version"]) is int and data["version"] == len(changes), "Unexpected posting count")
    ids = set()
    applied = cash
    for index, item in enumerate(changes):
        fields(item, "business id version amount reason date requester side line document payment reviewer before after")
        ident = item["id"]
        require(type(ident) is str and re.fullmatch(r"REQ-[0-9]{3,6}", ident)
                and ident not in ids, "Invalid or repeated request")
        ids.add(ident)
        require(type(item["version"]) is int and item["version"] == index, "Out-of-order posting")
        require(item["business"] == data["business"] and
                all(item[k] == ref[k] for k in ("side", "payment", "document", "line")), "Scope changed")
        require(item["requester"] == "owner-01" and item["reviewer"] == "finance-02", "Wrong actors")
        reason = item["reason"]
        require(type(reason) is str and 3 <= len(reason.strip()) <= 160 and
                not re.search(r"[\x00-\x1f\x7f]", reason) and item["date"] == "2026-12-20",
                "Invalid reason or date for this demo")
        amount = item["amount"]
        require(type(amount) is int and 0 < amount <= applied, "Invalid correction amount")
        amounts(item["before"], cash, applied)
        applied -= amount
        amounts(item["after"], cash, applied)
    amounts(data["balances"], cash, applied)
    return f"Verified {side} demo. Corrections {len(ids)}, applied {applied} paise, available {cash-applied} paise, cash {cash} paise."


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    try:
        path = parser.parse_args().receipt
        require(path.is_file() and path.stat().st_size <= 1_000_000, "Choose a demo JSON under 1 MB")
        print(verify(json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)))
    except (ValueError, OSError, RecursionError) as error:
        print("Check failed.", error, file=sys.stderr)
        raise SystemExit(1)
