"""Read-only view of verified fictional correction receipts. No application imports."""
import argparse
from html import escape
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from rehearse import Request, create, decide, inspect, seed, submit
from verify_receipt import require, unique, verify


def grouped(receipt):
    """One row per verified request. Reconstruct illustrative replacement legs separately."""
    verify(receipt)
    record = receipt["record"]
    gross = record["original"]
    reversed_total = 0
    rows = []
    for item in receipt["postings"]:
        before, after = item["before"]["applied"], item["after"]["applied"]
        gross += after
        reversed_total += before
        require(gross - reversed_total == after and before - after == item["amount"],
                "Replacement projection does not reconcile")
        rows.append(dict(id=item["id"], before=before, after=after, correction=item["amount"],
                         credit=item["after"]["unapplied"], date=item["date"], reason=item["reason"],
                         requester=item["requester"], reviewer=item["reviewer"]))
    require(sum(row["correction"] for row in rows) == receipt["balances"]["unapplied"],
            "Incorrect total credit")
    return dict(record=record, rows=rows, gross=gross, reversed=reversed_total,
                applied=gross-reversed_total, credit=receipt["balances"]["unapplied"])


def examples(db):
    create(db)
    result = []
    for case, (side, amounts) in enumerate([
        ("customer", [250000]), ("supplier", [300000]),
        ("customer", [250000, 250000]), ("supplier", [800000]),
    ], start=1):
        for index, amount in enumerate(amounts):
            request = Request(case, side, amount, ident=f"REQ-{case*100+index:03}", version=index)
            if index == 0:
                seed(db, request)
            require(submit(db, request) == "pending", "Unexpected submission")
            require(decide(db, request) == "committed", "Unexpected decision")
            require(decide(db, request) == "replay", "Duplicate decision applied")
        result.append(inspect(db, request, amounts))
    return result


def rupees(paise):
    whole, fraction = divmod(paise, 100)
    head, tail = divmod(whole, 1000)
    digits = f"{tail:03}" if head else str(tail)
    while head:
        head, pair = divmod(head, 100)
        digits = (f"{pair:02}" if head else str(pair)) + "," + digits
    return f"₹{digits}.{fraction:02}"


def card(receipt, index):
    view = grouped(receipt)
    rec = view["record"]
    customer = rec["side"] == "customer"
    side = "Customer receipt" if customer else "Supplier payment"
    cash = "Received" if customer else "Paid"
    credit = "Customer credit" if customer else "Credit with supplier"
    detail = []
    for r in view["rows"]:
        replacement = ("Reapply " + rupees(r["after"])) if r["after"] else "No replacement"
        detail.append(f"""<details><summary>{r['id']} · Corrected {rupees(r['correction'])}</summary>
        <p>{r['date']} · {escape(r['reason'])}</p>
        <p>Requested by {r['requester']} · Reviewed by {r['reviewer']}</p>
        <p>Applied before {rupees(r['before'])} → after {rupees(r['after'])}</p>
        <p>Illustrative entries for {r['id']}<br>Reverse {rupees(r['before'])} · {replacement}</p>
        <p>Credit after this request {rupees(r['credit'])}</p></details>""")
    return f"""<article><small>CASE {index:02} &nbsp; / &nbsp; {side}</small>
    <h2>{rec['payment']} · {rec['document']}</h2>
    <p>{cash} {rupees(rec['original'])} · Cash unchanged</p>
    <div class="totals"><div>Still applied<b>{rupees(view['applied'])}</b></div>
    <div>{credit}<b>{rupees(view['credit'])}</b></div></div>
    {''.join(detail)}
    <details><summary>How the entries add up</summary>
    <p>Original application plus replacements {rupees(view['gross'])}</p>
    <p>Less reversals {rupees(view['reversed'])}</p>
    <p>Net applied {rupees(view['applied'])}</p>
    <p>Gross activity counts reapplications. No money changed hands during the correction.</p></details>
    </article>"""


def render(receipts):
    return ("""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>UrsBiz · Correction history</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f6f7;color:#163343;font:16px/1.5 system-ui,sans-serif}
main{max-width:1020px;padding:clamp(14px,4vw,40px);margin:auto}header{border-radius:20px;background:#123248;color:white;padding:24px}
h1{font-size:clamp(25px,4vw,40px);line-height:1.1;margin:12px 0}h2{font-size:20px;margin:8px 0}
small{font-weight:700;letter-spacing:.05em}header small{color:#8ee8ce}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(360px,100%),1fr));gap:16px;margin:18px 0}
article{background:white;border:1px solid #d6e1e6;padding:clamp(14px,2vw,24px);border-radius:16px;overflow-wrap:anywhere}
article small,summary{color:#086558}p{font-size:14px;margin:8px 0}.totals{display:flex;gap:14px;flex-wrap:wrap;justify-content:space-between;background:#ebf7f3;padding:14px;border-radius:12px;font-size:13px;margin:16px 0}
b{display:block;font-size:19px;font-variant-numeric:tabular-nums}details{border-top:1px solid #d6e1e6}
summary{font-weight:600;cursor:pointer;padding:12px 0;font-size:14px}summary:focus-visible{outline:3px solid #2186c1}
@media(prefers-color-scheme:dark){body{background:#0e1924;color:#edf6ff}article{background:#142736;border-color:#385060}
article small,summary{color:#85ebcb}.totals{background:#193e41}details{border-color:#385060}}
</style><main><header><small>UrsBiz &nbsp; / &nbsp; OFFLINE DEMO</small><h1>Correction history</h1>
<p>Each card is an independent fictional example. Expand a request to see what changed. No refund or new payment.</p></header>
<section>""" + "".join(card(r, i) for i, r in enumerate(receipts, 1)) +
            """</section><p>Request IDs come from the demo. Reversal and replacement entries illustrate a possible ledger design.
They are calculated from each verified before and after balance. They are not live audit records.</p></main></html>""")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", type=Path, help="Optional fictional receipt exported by Correction Pilot")
    dest = parser.add_mutually_exclusive_group(required=True)
    dest.add_argument("--write", type=Path, help="Create a new offline HTML page")
    dest.add_argument("--check", type=Path, help="Compare with an existing page")
    args = parser.parse_args()
    try:
        if args.receipt:
            require(args.receipt.is_file() and args.receipt.stat().st_size <= 1000000, "Choose a demo under 1 MB")
            records = [json.loads(args.receipt.read_text(encoding="utf-8"), object_pairs_hook=unique)]
        else:
            with TemporaryDirectory() as temp:
                records = examples(Path(temp) / "fictional.sqlite")
        data = render(records).encode("utf-8")
        if args.check:
            require(args.check.read_bytes() == data, "Offline example differs")
        else:
            require(args.write.suffix.lower() == ".html", "Choose a new HTML filename")
            with args.write.open("xb") as output:
                output.write(data)
        print("Verified fictional histories", len(records))
    except (OSError, ValueError, TypeError, RecursionError) as exc:
        parser.error(str(exc))
