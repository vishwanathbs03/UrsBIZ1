"""Compare recorded allocations, reversals, document balances and payment credit for one shop."""
import argparse
import json
import os
import sqlite3
from collections import Counter
from contextlib import closing
from decimal import Decimal
from pathlib import Path

SIDES = {
    "customer": ("ar_invoices", "customer_payments", "ar_payment_allocations", "invoice_id",
                 "ar_allocation_reversals", "original_allocation_id"),
    "supplier": ("vendor_bills", "vendor_payments", "vendor_payment_allocations", "bill_id",
                 "vendor_allocation_reversals", "vendor_allocation_id"),
}


def paise(value):
    # SQLite NUMERIC can return floats. Stop if its precision cannot distinguish every paisa.
    if isinstance(value, float) and abs(value) >= 2**46:
        raise ValueError("SQLite amount exceeds reliable paise precision. Use the PostgreSQL snapshot.")
    number = Decimal(str(value))
    if not number.is_finite() or number < 0 or number * 100 != (number * 100).to_integral_value():
        raise ValueError("Expected a non-negative amount with at most two decimal places")
    return int(number * 100)


def reconcile(connection, business, postgres=False):
    placeholder = "%s" if postgres else "?"
    prefix = "public." if postgres else ""
    def rows(table, columns, condition=""):
        with closing(connection.cursor()) as cursor:
            cursor.execute(f"SELECT {columns} FROM {prefix}{table} WHERE business_id={placeholder} {condition}", (business,))
            yield from cursor

    report = {}
    with closing(connection.cursor()) as cursor:
        cursor.execute(f"SELECT id FROM {prefix}businesses WHERE id={placeholder}", (business,))
        if cursor.fetchone() is None:
            raise ValueError("Business does not exist in this snapshot.")
    for side, (docs, pays, allocations, doc_id, audit, allocation_id) in SIDES.items():
        counts, examples = Counter(), []
        def flag(reason, row_id):
            counts[reason] += 1
            if len(examples) < 50:
                examples.append(dict(issue=reason, id=row_id))
        ledger, workspace = Counter(), Counter()
        for key, amount, exact, currency in rows(audit, f"{allocation_id},reversed_amount,amount_paise,currency"):
            money = paise(amount)
            if money <= 0 or currency != "INR" or (exact is not None and exact != money):
                flag("audit_amount_or_currency", key)
            ledger[key] += money
        if side == "customer":
            for key, exact in rows("receipt_allocation_events", "allocation_id,amount_paise", "AND event_type='REVERSED'"):
                if key is None or exact <= 0:
                    flag("invalid_workspace_reversal", key)
                else:
                    workspace[key] += exact
        document_applied, payment_applied = Counter(), Counter()
        allocation_count = 0
        for key, doc, pay, amount, status in rows(allocations, f"id,{doc_id},payment_id,allocated_amount,status"):
            allocation_count += 1
            original = paise(amount)
            audited = ledger.pop(key, 0)
            legacy = workspace.pop(key, 0)
            if audited and legacy:
                flag("both_correction_paths", key)
            # A dual-path row is ambiguous. Surface it and do not add the corrections together.
            reversed_paise = audited or legacy
            if original <= 0 or reversed_paise > original:
                flag("allocation_amount", key)
            applied = original - reversed_paise
            if status != ("REVERSED" if applied == 0 else "ALLOCATED"):
                flag("allocation_status_or_missing_history", key)
            document_applied[doc] += applied
            payment_applied[pay] += applied
        for key in sorted(ledger.keys() | workspace.keys()):
            flag("unmatched_reversal", key)
        documents = payments = 0
        for key, gross, paid, outstanding in rows(docs, "id,gross_amount,amount_paid,outstanding_balance"):
            documents += 1
            applied = document_applied.pop(key, 0)
            if paise(paid) != applied or paise(gross) != applied + paise(outstanding):
                flag("document_balance", key)
        for key, amount, credit in rows(pays, "id,amount,unallocated_balance"):
            payments += 1
            if paise(amount) != payment_applied.pop(key, 0) + paise(credit):
                flag("payment_credit", key)
        for key in document_applied:
            flag("unmatched_document", key)
        for key in payment_applied:
            flag("unmatched_payment", key)
        report[side] = dict(documents=documents, payments=payments, allocations=allocation_count,
                            issue_counts=dict(counts), examples=examples)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--sqlite", type=Path, help="Restored SQLite snapshot")
    group.add_argument("--postgres", action="store_true", help="Use URSBIZ_REVIEW_DSN for a disposable review database")
    cli.add_argument("--business", type=int, required=True)
    args = cli.parse_args()
    if args.business <= 0:
        cli.error("Supply a positive business ID")
    if args.postgres:
        import psycopg2
        dsn = os.environ.get("URSBIZ_REVIEW_DSN")
        if not dsn:
            cli.error("Set URSBIZ_REVIEW_DSN in the local review environment")
        db = psycopg2.connect(dsn, connect_timeout=5)
    else:
        db = sqlite3.connect(args.sqlite.resolve(strict=True).as_uri() + "?mode=ro", uri=True)
    with closing(db):
        if args.postgres:
            db.set_session(readonly=True, isolation_level="REPEATABLE READ")
        else:
            db.execute("BEGIN")
        report = reconcile(db, args.business, args.postgres)
    print(json.dumps(report, indent=2))
    if any(side["issue_counts"] for side in report.values()):
        return 1
    if not any(side["allocations"] for side in report.values()):
        print("No allocations available for comparison.")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
