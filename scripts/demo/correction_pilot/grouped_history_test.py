"""Independent checks for the read-only correction display."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import verify_receipt_test
from grouped_history import examples, grouped, render, rupees


class HistoryTests(unittest.TestCase):
    def setUp(self):
        with TemporaryDirectory() as tmp:
            self.receipts = examples(Path(tmp) / "demo.sqlite")

    def test_replacement_math(self):
        result = grouped(self.receipts[0])
        self.assertEqual((result["gross"], result["reversed"], result["applied"], result["credit"]),
                         (1750000, 1000000, 750000, 250000))
        self.assertEqual(len(result["rows"]), 1)

    def test_equal_requests_stay_separate(self):
        result = grouped(self.receipts[2])
        self.assertEqual([r["id"] for r in result["rows"]], ["REQ-300", "REQ-301"])
        self.assertEqual((result["applied"], result["credit"]), (500000, 500000))

    def test_supplier_credit_and_full_reversal(self):
        self.assertEqual(grouped(self.receipts[1])["credit"], 300000)
        self.assertEqual(grouped(self.receipts[3])["applied"], 0)
        self.assertIn("No replacement", render([self.receipts[3]]))

    def test_swapped_business(self):
        self.receipts[1]["postings"][0]["business"] = "Other"
        with self.assertRaises(ValueError):
            render(self.receipts)

    def test_duplicate_request(self):
        events = self.receipts[2]["postings"]
        events[1]["id"] = events[0]["id"]
        with self.assertRaises(ValueError):
            render(self.receipts)

    def test_changed_credit(self):
        self.receipts[0]["balances"]["unapplied"] += 1
        with self.assertRaises(ValueError):
            render(self.receipts)

    def test_reason_and_money(self):
        self.receipts[1]["postings"][0]["reason"] = "<script>demo</script>"
        page = render(self.receipts)
        self.assertNotIn("<script>", page)
        self.assertIn("&lt;script&gt;", page)
        self.assertEqual(rupees(11000001), "₹1,10,000.01")

    def test_existing_browser_model_exports(self):
        for side, expected in (("customer", 749999), ("supplier", 549999)):
            sample = verify_receipt_test.ReceiptChecks().sample(side)
            result = grouped(sample)
            self.assertEqual(result["applied"], expected)
            self.assertEqual(result["rows"][1]["correction"], 1)


if __name__ == "__main__":
    unittest.main()
