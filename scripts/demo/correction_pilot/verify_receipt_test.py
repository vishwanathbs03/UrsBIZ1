"""Read the JavaScript engine's real output, then challenge the independent arithmetic checks."""
import copy
import json
from pathlib import Path
import subprocess
import unittest

from verify_receipt import verify, unique


class ReceiptChecks(unittest.TestCase):
    def sample(self, side):
        code = """
const { Book, owner, reviewer, business } = require('./model.js');
const book = new Book(process.argv[1]);
for (const id of ['REQ-001','REQ-002']) {
  const {version,record} = book.view(owner);
  const {command} = book.submit(owner, {id, business, line:record.line, version,
    amount:version ? '0.01' : '2500', date:'2026-12-20', reason:'Duplicate entry'});
  book.approve(reviewer,command);
}
console.log(JSON.stringify(book.exportReceipt(owner)));
"""
        return json.loads(subprocess.check_output(["node", "-e", code, side],
                          cwd=Path(__file__).parent, encoding="utf-8"), object_pairs_hook=unique)

    def test_both_sides(self):
        for side, value in (("customer", 749999), ("supplier", 549999)):
            self.assertIn(str(value), verify(self.sample(side)))

    def test_repeated_key(self):
        with self.assertRaises(ValueError):
            json.loads('{"amount": 20, "amount": 40}', object_pairs_hook=unique)

    def test_invalid_records(self):
        good = self.sample("customer")
        for key, value in (("id", "REQ-001"), ("version", True), ("amount", 1.0),
                           ("amount", 200), ("reviewer", "owner-01"), ("requester", "finance-02"),
                           ("business", "DEMO-02"), ("document", "BILL-208"), ("before", {}),
                           ("reason", " "), ("date", "2026-01-03"), ("extra", "wrong")):
            bad = copy.deepcopy(good)
            bad["postings"][1][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(bad)

    def test_cash_cannot_change(self):
        bad = self.sample("supplier")
        bad["balances"]["cash"] -= 1
        with self.assertRaises(ValueError):
            verify(bad)

    def test_reordering(self):
        bad = self.sample("customer")
        bad["postings"].reverse()
        with self.assertRaises(ValueError):
            verify(bad)


if __name__ == "__main__":
    unittest.main()
