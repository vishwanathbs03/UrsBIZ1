from datetime import date
import io
import sqlite3
from pathlib import Path
import unittest
from types import SimpleNamespace
from map_open_bills import convert
from trial_register import register
from scorecard import summarize

class PilotTests(unittest.TestCase):
    def test_register(self):
        with sqlite3.connect(":memory:") as db:
            def run(action,shop="P001",**opts):
                return register(db,SimpleNamespace(action=action,shop=shop,**opts),date(2026,12,21))
            run("enroll")
            with self.assertRaises(sqlite3.IntegrityError):run("enroll")
            case=run("ticket",category="balance")["case"]
            with self.assertRaises(ValueError):run("resolve","P002",case=case)
            run("resolve",case=case)
            run("status",status="interested")
            self.assertEqual(run("summary"),{"trials":{"interested":1},"support":{"resolved":1},"due":[]})
    def test_import_mapping(self):
        text="Customer Name,Invoice No,Bill Date,Due Date,Gross Amount\nExample,I-1,2026-12-01,2026-12-10,1250.25\n"
        output,count=convert(io.StringIO(text))
        self.assertEqual(count,1)
        self.assertIn("I-1,Example,2026-12-01,2026-12-10,1250.25",output)
        for bad in (text.replace("Invoice No","Customer Name"),text.replace("1250.25","=12"),
                    text.replace("1250.25","1250.25,extra")):
            with self.assertRaises(ValueError):convert(io.StringIO(bad))
    def test_scorecard(self):
        raw=Path(__file__).with_name("synthetic_example.csv").read_text()
        result=summarize(io.StringIO(raw))
        self.assertEqual((result["shops"],result["average_minutes_saved_per_active_week"],
                          result["hypothetical_monthly_contribution_inr"]),(2,"15.0","209.00"))
        with self.assertRaises(ValueError):summarize(io.StringIO(raw+raw.splitlines()[1]+"\n"))
        empty=summarize(io.StringIO(raw.splitlines()[0]+"\n"))
        self.assertIsNone(empty["average_minutes_saved_per_active_week"])
if __name__=="__main__":unittest.main()
