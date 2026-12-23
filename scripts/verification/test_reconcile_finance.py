import sqlite3
import unittest
from reconcile_finance import SIDES, reconcile, paise


class Reconciliation(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.db.executescript("""CREATE TABLE businesses(id integer primary key);
        INSERT INTO businesses VALUES(1),(2);
        CREATE TABLE receipt_allocation_events(business_id,allocation_id,amount_paise,event_type);""")
        for doc, pay, line, dkey, ledger, lkey in SIDES.values():
            self.db.executescript(f"""
            CREATE TABLE {doc}(business_id,id,gross_amount,amount_paid,outstanding_balance);
            CREATE TABLE {pay}(business_id,id,amount,unallocated_balance);
            CREATE TABLE {line}(business_id,id,{dkey},payment_id,allocated_amount,status);
            CREATE TABLE {ledger}(business_id,{lkey},reversed_amount,amount_paise,currency);
            INSERT INTO {doc} VALUES(1,1,10000,7500,2500);
            INSERT INTO {pay} VALUES(1,2,10000,2500);
            INSERT INTO {line} VALUES(1,3,1,2,10000,'ALLOCATED');
            INSERT INTO {ledger} VALUES(1,3,2500,250000,'INR');""")

    def issues(self):
        return reconcile(self.db, 1)["customer"]["issue_counts"]

    def test_customer_supplier_partial(self):
        self.assertTrue(all(not r["issue_counts"] for r in reconcile(self.db, 1).values()))

    def test_workspace_full(self):
        self.db.executescript("""DELETE FROM ar_allocation_reversals;
        INSERT INTO receipt_allocation_events VALUES(1,3,1000000,'REVERSED');
        UPDATE ar_invoices SET amount_paid=0,outstanding_balance=10000;
        UPDATE customer_payments SET unallocated_balance=10000;
        UPDATE ar_payment_allocations SET status='REVERSED';""")
        self.assertEqual(self.issues(), {})

    def test_duplicate_path_is_visible(self):
        self.db.execute("INSERT INTO receipt_allocation_events VALUES(1,3,250000,'REVERSED')")
        self.assertEqual(self.issues(), {"both_correction_paths":1})

    def test_one_paisa_differences(self):
        self.db.execute("UPDATE customer_payments SET unallocated_balance=2500.01")
        self.db.execute("UPDATE ar_invoices SET outstanding_balance=2499.99")
        self.assertEqual(self.issues(), {"payment_credit":1, "document_balance":1})

    def test_other_business_excluded(self):
        self.db.execute("INSERT INTO receipt_allocation_events VALUES(2,3,250000,'REVERSED')")
        self.assertFalse(self.issues())
        self.assertEqual(reconcile(self.db,2)["customer"]["issue_counts"], {"unmatched_reversal":1})
        with self.assertRaises(ValueError):
            reconcile(self.db, 3)

    def test_orphan_and_malformed_records(self):
        self.db.execute("UPDATE ar_allocation_reversals SET original_allocation_id=99,currency='USD'")
        issues = self.issues()
        self.assertEqual(issues["unmatched_reversal"], 1)
        self.assertEqual(issues["audit_amount_or_currency"], 1)

    def test_credit_reused_keeps_receipt_total(self):
        self.db.executescript("""INSERT INTO ar_invoices VALUES(1,4,2500,2500,0);
        INSERT INTO ar_payment_allocations VALUES(1,5,4,2,2500,'ALLOCATED');
        UPDATE customer_payments SET unallocated_balance=0;""")
        self.assertFalse(self.issues())

    def test_precision(self):
        self.assertEqual(paise("999999999999999.99"),99999999999999999)
        for n in ("1.001","NaN","-0.01",float(2**46)):
            with self.assertRaises(ValueError): paise(n)


if __name__ == "__main__":
    unittest.main()
