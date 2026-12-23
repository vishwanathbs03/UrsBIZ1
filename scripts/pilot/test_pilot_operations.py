import io
import sqlite3
import unittest
from datetime import date
from types import SimpleNamespace as Args
from scorecard import FIELDS, summarize
from trial_register import register
from subscriptions import operation


class Billing(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.today=date(2026,12,22)
        for shop in ("P001","P002"):
            register(self.db,Args(shop=shop,action="enroll"),self.today)
            register(self.db,Args(shop=shop,action="status",status="interested"),self.today)
    def act(self,name,shop="P001",month="2026-12",inr="49.99",reference="FIC-001"):
        return operation(self.db,Args(action=name,shop=shop,month=month,inr=inr,reference=reference),self.today)
    def test_statement_and_partial_collection(self):
        self.assertEqual(self.act("start"),self.act("start"))
        self.assertEqual(self.act("issue"),self.act("issue"))
        self.assertEqual(self.act("collect",inr="10.01")["outstanding_paise"],3998)
        self.assertEqual(self.act("collect",inr="10.01")["outstanding_paise"],3998)
        self.assertEqual(self.act("collect",inr="39.98",reference="FIC-002")["outstanding_paise"],0)
    def test_conflict_and_overcollection(self):
        for shop in ("P001","P002"):
            self.act("start",shop);self.act("issue",shop)
        self.act("collect",inr="1")
        for args in (dict(shop="P002",inr="1"),dict(inr="2"),dict(inr="49",reference="NEW")):
            with self.assertRaises(ValueError): self.act("collect",**args)
        self.assertEqual(self.act("show")["outstanding_paise"],4899)
        self.assertEqual(self.act("show","P002")["outstanding_paise"],4999)
    def test_cancel_and_period_bounds(self):
        self.act("start");self.act("issue")
        with self.assertRaises(ValueError): self.act("cancel")
        for m in ("2026-11","2027-02"):
            with self.assertRaises(ValueError): self.act("issue",month=m)
        self.act("cancel",month="2027-01")
        self.today=date(2027,1,5)
        with self.assertRaises(ValueError): self.act("issue",month="2027-01")
        self.assertEqual(self.act("collect")["outstanding_paise"],0)
    def test_invalid_data(self):
        for values in (dict(inr="0.00"),dict(inr="9.999"),dict(month="2026-13"),dict(shop="P999")):
            with self.assertRaises(ValueError): self.act("start",**values)
    def test_missing_observation(self):
        text=",".join(FIELDS)+"\n"+"P001,1,1,1,10,5,0,0,0,unknown\nP002,1,1,1,10,5,0,0,0,unknown\nP002,2,1,1,10,5,0,0,0,unknown\n"
        row=summarize(io.StringIO(text))["weekly_observation_counts"]["2"]
        self.assertEqual((row["active_two_weeks"],row["previously_active_observed"],row["previously_active"],row["missing_among_shops_seen_in_file"]),(1,1,2,1))


if __name__=="__main__":unittest.main()
