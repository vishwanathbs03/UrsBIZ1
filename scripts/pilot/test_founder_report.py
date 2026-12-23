"""Tests for founder_report.py and full fictional paid-pilot lifecycle with duplicate receipts."""
import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace as Args

from founder_report import build_report
from scorecard import FIELDS
from subscriptions import operation
from trial_register import register


class FounderReportTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.today = date(2026, 12, 22)

    def _write_scorecard(self, folder: str) -> Path:
        path = Path(folder) / "scorecard.csv"
        rows = [
            ",".join(FIELDS),
            "P001,1,1,1,40,15,0,0,0,unknown",
            "P001,2,1,1,40,12,0,0,0,unknown",
            "P002,1,1,1,30,15,0,0,0,unknown",
            "P002,2,1,0,0,0,0,0,0,unknown",
            "P003,1,1,1,20,10,0,0,0,unknown",
        ]
        path.write_text("\n".join(rows) + "\n", encoding="utf-8")
        return path

    def test_fictional_lifecycle_duplicate_receipt_and_separation(self):
        # 1) Enroll P001 & P002; only P001 becomes interested, starts paid trial, gets billed, pays (with duplicate replay), cancels next month.
        for shop in ("P001", "P002"):
            register(self.db, Args(action="enroll", shop=shop), self.today)
        register(self.db, Args(action="status", shop="P001", status="interested"), self.today)
        # Support ticket logged & resolved (fictional)
        case_id = register(self.db, Args(action="ticket", shop="P001", category="import"), self.today)["case"]
        register(self.db, Args(action="resolve", shop="P001", case=case_id), self.today)

        # Start fictional ₹199.00/mo experiment for P001 only (test input, not a selected price)
        operation(self.db, Args(action="start", shop="P001", month="2026-12", inr="199.00"), self.today)
        operation(self.db, Args(action="issue", shop="P001", month="2026-12"), self.today)

        # Partial collection + exact duplicate receipt replay (MUST NOT double-count!)
        first = operation(
            self.db,
            Args(action="collect", shop="P001", month="2026-12", inr="100.00", reference="FIC-PAY-001"),
            self.today,
        )
        replay = operation(
            self.db,
            Args(action="collect", shop="P001", month="2026-12", inr="100.00", reference="FIC-PAY-001"),
            self.today,
        )
        self.assertEqual(first, replay)
        self.assertEqual(replay["recorded_collections_paise"], 10000)
        self.assertEqual(replay["outstanding_paise"], 9900)

        # Same reference with conflicting amount MUST raise ValueError
        with self.assertRaises(ValueError):
            operation(
                self.db,
                Args(action="collect", shop="P001", month="2026-12", inr="50.00", reference="FIC-PAY-001"),
                self.today,
            )

        # Final balance collection
        final = operation(
            self.db,
            Args(action="collect", shop="P001", month="2026-12", inr="99.00", reference="FIC-PAY-002"),
            self.today,
        )
        self.assertEqual(final["outstanding_paise"], 0)

        # Cancel effective 2027-01; future issue rejected
        operation(self.db, Args(action="cancel", shop="P001", month="2027-01"), self.today)
        with self.assertRaises(ValueError):
            operation(self.db, Args(action="issue", shop="P001", month="2027-01"), date(2027, 1, 5))

        with tempfile.TemporaryDirectory() as td:
            sc = self._write_scorecard(td)
            report = build_report(
                db=self.db,
                scorecard_path=sc,
                as_of=self.today,
                inputs={
                    "invited_count": 5,
                    "offered_paid_trial_count": 2,
                    "report_week": 2,
                    "support_minutes": 45,
                    "support_rate_per_hour_inr": "200.00",
                    "hosting_inr": "30.00",
                    "ai_inr": "0.00",
                    "other_variable_inr": "10.50",
                    "cost_sources": {
                        "support": "estimate",
                        "hosting": "actual",
                        "ai": "actual",
                        "other_variable": "estimate",
                    },
                },
            )

        # Check explicit denominators & strict separation
        self.assertEqual(report["funnel"]["activated_over_invited"], "3/5 (60.0%)")
        self.assertEqual(report["funnel"]["active_two_weeks_over_prev_active_observed"], "1/2 (50.0%)")
        self.assertEqual(report["funnel"]["active_two_weeks_over_prev_active"], "1/3 (33.3%)")
        self.assertEqual(report["funnel"]["offered_over_activated"], "2/3 (66.7%)")
        self.assertEqual(report["funnel"]["paid_over_offered"], "1/2 (50.0%)")
        self.assertEqual(report["funnel"]["paid_over_accepted"], "1/1 (100.0%)")

        sep = report["commercial_separation"]
        self.assertEqual(sep["enrolled_trials"], 2)
        self.assertEqual(sep["offers_made"], 2)
        self.assertEqual(sep["accepted_agreements"], 1)
        self.assertEqual(sep["issued_statements_inr"], "199.00")
        self.assertEqual(sep["actual_receipts_inr"], "199.00")
        self.assertEqual(sep["unpaid_balance_inr"], "0.00")
        self.assertEqual(sep["cancellations"], 1)

        # Support: 45m @ ₹200/hr = ₹150.00; total cost = 150 + 30 + 0 + 10.50 = ₹190.50; contribution = ₹8.50
        self.assertEqual(report["total_variable_cost_inr"], "190.50")
        self.assertEqual(report["total_contribution_inr"], "8.50")
        self.assertEqual(report["contribution_per_paying_shop_inr"], "8.50")
        self.assertEqual(report["contribution_basis"], "estimate_included")

    def test_repeat_evidence_keeps_withdrawals_and_ignores_later_weeks(self):
        for shop in ("P001", "P002", "P003", "P004"):
            register(self.db, Args(action="enroll", shop=shop), self.today)
        register(self.db, Args(action="status", shop="P004", status="closed"), self.today)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "observations.csv"
            path.write_text("\n".join([
                ",".join(FIELDS + ["independent"]),
                "P001,1,1,1,40,20,0,0,0,unknown,1",
                "P001,2,1,1,40,10,0,0,0,unknown,1",
                "P002,1,1,1,30,15,0,0,0,unknown,0",
                "P002,2,1,1,30,10,0,0,0,unknown,",
                "P003,3,1,1,50,20,0,0,0,unknown,1",
            ]))
            report = build_report(db=self.db, scorecard_path=path, inputs={"report_week": 2})
        self.assertEqual(report["funnel"]["activated"], 2)
        self.assertEqual(report["funnel"]["active_two_consecutive_weeks"], 2)
        self.assertEqual(report["independent_review"], {
            "confirmed_repeat_shops": 1, "active_reviews_with_unknown_assistance": 1,
            "enrolled_including_withdrawals": 4, "shops_with_paired_times": 1,
            "median_paired_minutes_saved": 25,
        })

    def test_partial_register_never_implies_a_zero_receipt(self):
        register(self.db, Args(action="enroll", shop="P001"), self.today)
        report = build_report(db=self.db, inputs={"support_minutes": 0, "support_rate_per_hour_inr": 0,
                              "hosting_inr": 0, "ai_inr": 0, "other_variable_inr": 0})
        self.assertIsNone(report["commercial_separation"]["actual_receipts_inr"])
        self.assertIsNone(report["total_contribution_inr"])
        self.assertIn("pilot_collections", report["missing_data"])
        self.assertEqual(report["commercial_separation"]["enrolled_trials"], 1)

    def test_legacy_scorecard_is_unknown_for_independence(self):
        with tempfile.TemporaryDirectory() as folder:
            report = build_report(scorecard_path=self._write_scorecard(folder))
            self.assertIsNone(report["independent_review"])

    def test_roadmap_monthly_scenarios_and_positive_only_break_even(self):
        model = dict(collected="1049.00", refunds=20, pass_through=30, hosting=80, model=40,
                     storage=10, messaging=5, processor=15, hourly_support_rate=400,
                     company_fixed_cost=1300, support_minutes={"low": 15, "base": 30, "high": 180})
        report = build_report(inputs={"monthly_scenario": model})
        cases = report["monthly_scenario"]["cases"]
        self.assertEqual([c["monthly_contribution_per_active_business_inr"] for c in cases.values()],
                         ["749.00", "649.00", "-351.00"])
        self.assertEqual([c["break_even_active_businesses"] for c in cases.values()], [2, 3, None])
        self.assertIsNone(report["commercial_separation"]["actual_receipts_inr"])
        for field, value in (("refunds", "NaN"), ("model", None), ("hosting", "0.001"),
                             ("support_minutes", {"low": 120, "base": 30, "high": 180})):
            with self.assertRaises(ValueError):
                build_report(inputs={"monthly_scenario": dict(model, **{field: value})})

    def test_invalid_report_weeks_and_inconsistent_observations(self):
        for week in (0, 5, True, "2"):
            with self.assertRaises(ValueError):
                build_report(inputs={"report_week": week})
        register(self.db, Args(action="enroll", shop="P001"), self.today)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "observations.csv"
            for invalid_row in (
                "P002,2,1,1,30,10,0,0,0,unknown,1",
                "P001,2,1,1,50,10,0,0,0,unknown,1",
                "P001,2,1,0,0,0,0,0,0,unknown,1",
                "P001,2,1,1,30,10,0,0,0,unknown,maybe",
            ):
                path.write_text(",".join(FIELDS + ["independent"]) + "\n" +
                                "P001,1,1,1,30,10,0,0,0,unknown,1\n" + invalid_row)
                with self.assertRaises(ValueError):
                    build_report(db=self.db, scorecard_path=path)

    def test_missing_costs_and_zero_payers_never_fabricate_contribution(self):
        report = build_report(db=None, scorecard_path=None, inputs={}, as_of=self.today)
        self.assertIsNone(report["contribution_per_paying_shop_inr"])
        self.assertEqual(report["contribution_basis"], "incomplete_data")
        self.assertIn("invited_count", report["missing_data"])
        self.assertIn("support_minutes_or_rate", report["missing_data"])
        self.assertIn("hosting_inr", report["missing_data"])
        self.assertEqual(report["variable_costs"]["support"]["basis"], "missing")


if __name__ == "__main__":
    unittest.main()
