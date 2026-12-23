"""Read-only weekly founder report combining trial_register, subscriptions, and scorecard."""
import argparse
import json
import sqlite3
from contextlib import closing
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path

from scorecard import summarize


def _inr_from_paise(paise: int) -> str:
    sign = "-" if paise < 0 else ""
    whole, cents = divmod(abs(paise), 100)
    return f"{sign}{whole}.{cents:02d}"


def _paise(raw) -> int:
    if raw is None or raw == "":
        raise ValueError("Missing INR amount")
    if isinstance(raw, bool):
        raise ValueError("Boolean is not a valid INR amount")
    try:
        value = Decimal(str(raw))
    except InvalidOperation as exc:
        raise ValueError("Invalid INR amount.") from exc
    if not value.is_finite() or value < 0 or value.as_tuple().exponent < -2:
        raise ValueError("Use non-negative INR with at most two decimal places.")
    return int((value * 100).to_integral_exact())


def _ratio(num: int | None, den: int | None) -> str:
    if num is None or den is None:
        return "missing"
    if den == 0:
        return f"{num}/0 (n/a)"
    pct = (Decimal(num) * 100 / Decimal(den)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{num}/{den} ({pct}%)"


def monthly_scenarios(inputs: dict) -> dict:
    """Model one active business per month, with separate company-wide fixed costs."""
    if not isinstance(inputs, dict):
        raise ValueError("monthly_scenario must be an object.")
    required = ("collected", "refunds", "pass_through", "hosting", "model", "storage",
                "messaging", "processor", "hourly_support_rate", "company_fixed_cost")
    amounts = {field: _paise(inputs.get(field)) for field in required}
    minutes = inputs.get("support_minutes")
    if (not isinstance(minutes, dict) or set(minutes) != {"low", "base", "high"}
            or any(type(n) is not int or not 0 <= n <= 31 * 24 * 60 for n in minutes.values())
            or not minutes["low"] <= minutes["base"] <= minutes["high"]):
        raise ValueError("Supply ordered low/base/high monthly support minutes as non-negative integers.")
    net = amounts["collected"] - amounts["refunds"] - amounts["pass_through"]
    direct = sum(amounts[key] for key in ("hosting", "model", "storage", "messaging", "processor"))
    cases = {}
    for level in ("low", "base", "high"):
        support = (amounts["hourly_support_rate"] * minutes[level] + 30) // 60
        margin = net - direct - support
        fixed = amounts["company_fixed_cost"]
        cases[level] = {
            "support_minutes": minutes[level],
            "support_cost_inr": _inr_from_paise(support),
            "monthly_contribution_per_active_business_inr": _inr_from_paise(margin),
            "break_even_active_businesses": (fixed + margin - 1) // margin if margin > 0 else None,
        }
    return {"basis": "scenario assumptions", "net_revenue_inr": _inr_from_paise(net),
            "direct_cost_excluding_support_inr": _inr_from_paise(direct), "cases": cases}


def build_report(
    *,
    db: sqlite3.Connection | None = None,
    scorecard_path: Path | None = None,
    inputs: dict | None = None,
    as_of: date | None = None,
) -> dict:
    """Compute a weekly founder report with explicit denominators and cost provenance.

    Never infers offers, willingness to pay, or missing costs. Keeps offers, accepted
    offers, issued statements, actual receipts, cancellations, and unpaid balances separate.
    """
    meta = inputs or {}
    report_day = (as_of or date.today()).isoformat()
    missing: list[str] = []

    invited = meta.get("invited_count")
    if invited is None:
        missing.append("invited_count")
    elif not isinstance(invited, int) or isinstance(invited, bool) or invited < 0:
        raise ValueError("invited_count must be a non-negative integer.")

    offered = meta.get("offered_paid_trial_count")
    if offered is None:
        missing.append("offered_paid_trial_count")
    elif not isinstance(offered, int) or isinstance(offered, bool) or offered < 0:
        raise ValueError("offered_paid_trial_count must be a non-negative integer.")

    # Scorecard metrics (activated + two consecutive active weeks)
    activated = None
    active_two_weeks = None
    prev_active = None
    prev_active_observed = None
    scorecard_shops = None
    scorecard_week = meta.get("report_week", 2)
    if type(scorecard_week) is not int or not 1 <= scorecard_week <= 4:
        raise ValueError("report_week must be an integer from 1 to 4.")
    tables = set()
    if db is not None:
        tables = {row[0] for row in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        missing.extend(sorted({"trials", "pilot_plans", "pilot_statements", "pilot_collections"} - tables))
    roster = {row[0] for row in db.execute("SELECT shop FROM trials")} if "trials" in tables else None
    independent_review = None
    if scorecard_path is not None:
        with scorecard_path.open(encoding="utf-8-sig", newline="") as stream:
            sc = summarize(stream, through_week=scorecard_week, enrolled=roster)
        independent_review = sc["independent_review"]
        scorecard_shops = sc["shops"]
        activated = sc["onboarded_at_last_observation"]
        wk = sc["weekly_observation_counts"].get(str(scorecard_week))
        if wk is not None:
            active_two_weeks = wk["active_two_weeks"]
            prev_active = wk["previously_active"]
            prev_active_observed = wk["previously_active_observed"]
    else:
        missing.append("scorecard_csv")

    # Separate register/billing ledger metrics
    enrolled_trials = interested_trials = closed_trials = 0
    accepted_agreements = cancelled_agreements = 0
    issued_statements_count = issued_paise = 0
    paying_shops_count = received_paise = 0
    if db is None:
        missing.append("pilot_db")
    else:
        if "trials" in tables:
            counts = dict(db.execute("SELECT status, count(*) FROM trials GROUP BY status"))
            enrolled_trials = sum(counts.values())
            interested_trials = counts.get("interested", 0)
            closed_trials = counts.get("closed", 0)
        if "pilot_plans" in tables:
            accepted_agreements = db.execute("SELECT count(*) FROM pilot_plans").fetchone()[0]
            cancelled_agreements = db.execute(
                "SELECT count(*) FROM pilot_plans WHERE end_month IS NOT NULL"
            ).fetchone()[0]
        if "pilot_statements" in tables:
            row = db.execute("SELECT count(*), COALESCE(sum(charge_paise), 0) FROM pilot_statements").fetchone()
            issued_statements_count, issued_paise = row[0], row[1]
        if "pilot_collections" in tables:
            row = db.execute(
                "SELECT count(DISTINCT shop), COALESCE(sum(paid_paise), 0) FROM pilot_collections"
            ).fetchone()
            paying_shops_count, received_paise = row[0], row[1]

    unpaid_paise = max(0, issued_paise - received_paise)

    # Variable costs with explicit actual / estimate / missing provenance
    cost_defs = [
        ("hosting_inr", "hosting"),
        ("ai_inr", "ai"),
        ("other_variable_inr", "other_variable"),
    ]
    sources = meta.get("cost_sources") or {}
    costs_breakdown: dict[str, dict] = {}
    all_costs_present = True
    any_estimate = False
    total_cost_paise = 0

    support_minutes = meta.get("support_minutes")
    support_rate = meta.get("support_rate_per_hour_inr")
    if support_minutes is None or support_rate is None:
        costs_breakdown["support"] = {
            "minutes": support_minutes,
            "rate_per_hour_inr": None if support_rate is None else str(support_rate),
            "cost_inr": None,
            "basis": "missing",
        }
        missing.append("support_minutes_or_rate")
        all_costs_present = False
    else:
        if isinstance(support_minutes, bool) or not isinstance(support_minutes, (int, float)) or support_minutes < 0:
            raise ValueError("support_minutes must be non-negative.")
        rate_paise = _paise(support_rate)
        support_cost_paise = int(
            (Decimal(str(support_minutes)) * Decimal(rate_paise) / Decimal(60)).quantize(
                Decimal("1"), rounding=ROUND_HALF_UP
            )
        )
        basis = sources.get("support", "estimate")
        if basis not in {"actual", "estimate"}:
            raise ValueError("cost_sources entries must be 'actual' or 'estimate'.")
        if basis == "estimate":
            any_estimate = True
        total_cost_paise += support_cost_paise
        costs_breakdown["support"] = {
            "minutes": support_minutes,
            "rate_per_hour_inr": _inr_from_paise(rate_paise),
            "cost_inr": _inr_from_paise(support_cost_paise),
            "basis": basis,
        }

    for field, key in cost_defs:
        raw = meta.get(field)
        if raw is None or raw == "":
            costs_breakdown[key] = {"cost_inr": None, "basis": "missing"}
            missing.append(field)
            all_costs_present = False
        else:
            val_paise = _paise(raw)
            basis = sources.get(key, "estimate")
            if basis not in {"actual", "estimate"}:
                raise ValueError("cost_sources entries must be 'actual' or 'estimate'.")
            if basis == "estimate":
                any_estimate = True
            total_cost_paise += val_paise
            costs_breakdown[key] = {"cost_inr": _inr_from_paise(val_paise), "basis": basis}

    if "pilot_collections" in tables and all_costs_present:
        total_contribution_paise = received_paise - total_cost_paise
        total_contribution_inr: str | None = _inr_from_paise(total_contribution_paise)
        if paying_shops_count > 0:
            per_paying_paise = int(
                (Decimal(total_contribution_paise) / Decimal(paying_shops_count)).quantize(
                    Decimal("1"), rounding=ROUND_HALF_UP
                )
            )
            contribution_per_paying_shop_inr: str | None = _inr_from_paise(per_paying_paise)
        else:
            contribution_per_paying_shop_inr = None
            missing.append("no_paying_shops")
        contribution_basis = "estimate_included" if any_estimate else "actual"
    else:
        total_contribution_inr = None
        contribution_per_paying_shop_inr = None
        contribution_basis = "incomplete_data"

    return {
        "as_of": report_day,
        "report_week": scorecard_week,
        "independent_review": independent_review,
        "release_decision": "HOLD",
        "monthly_scenario": monthly_scenarios(meta["monthly_scenario"]) if "monthly_scenario" in meta else None,
        "funnel": {
            "invited": invited,
            "activated": activated,
            "activated_over_invited": _ratio(activated, invited),
            "activated_over_observed": _ratio(activated, scorecard_shops),
            "active_two_consecutive_weeks": active_two_weeks,
            "active_two_weeks_over_prev_active_observed": _ratio(active_two_weeks, prev_active_observed),
            "active_two_weeks_over_prev_active": _ratio(active_two_weeks, prev_active),
            "offered_paid_trial": offered,
            "offered_over_activated": _ratio(offered, activated),
            "actually_paid_shops": paying_shops_count if "pilot_collections" in tables else None,
            "paid_over_offered": _ratio(paying_shops_count if "pilot_collections" in tables else None, offered),
            "paid_over_accepted": _ratio(
                paying_shops_count if "pilot_collections" in tables else None,
                accepted_agreements if "pilot_plans" in tables else None,
            ),
        },
        "commercial_separation": {
            "enrolled_trials": enrolled_trials if "trials" in tables else None,
            "interested_status_only": interested_trials if "trials" in tables else None,
            "closed_trials": closed_trials if "trials" in tables else None,
            "offers_made": offered,
            "accepted_agreements": accepted_agreements if "pilot_plans" in tables else None,
            "issued_statements_count": issued_statements_count if "pilot_statements" in tables else None,
            "issued_statements_inr": _inr_from_paise(issued_paise) if "pilot_statements" in tables else None,
            "actual_receipts_inr": _inr_from_paise(received_paise) if "pilot_collections" in tables else None,
            "unpaid_balance_inr": _inr_from_paise(unpaid_paise) if {"pilot_collections", "pilot_statements"} <= tables else None,
            "cancellations": cancelled_agreements if "pilot_plans" in tables else None,
        },
        "variable_costs": costs_breakdown,
        "total_variable_cost_inr": _inr_from_paise(total_cost_paise) if all_costs_present else None,
        "total_contribution_inr": total_contribution_inr,
        "contribution_per_paying_shop_inr": contribution_per_paying_shop_inr,
        "contribution_basis": contribution_basis,
        "missing_data": sorted(set(missing)),
        "note": "Willingness to pay is counted only from actual receipts, never from compliments or surveys.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, help="Existing pilot SQLite register (opened read-only).")
    parser.add_argument("--scorecard", type=Path, help="Anonymous weekly scorecard CSV.")
    parser.add_argument("--inputs", type=Path, help="JSON file with invited/offered counts and variable costs.")
    parser.add_argument("--as-of", type=date.fromisoformat)
    args = parser.parse_args()
    try:
        meta = json.loads(args.inputs.read_text(encoding="utf-8")) if args.inputs else None
        if args.db is not None:
            with closing(sqlite3.connect(args.db.resolve(strict=True).as_uri() + "?mode=ro", uri=True)) as db:
                out = build_report(db=db, scorecard_path=args.scorecard, inputs=meta, as_of=args.as_of)
        else:
            out = build_report(db=None, scorecard_path=args.scorecard, inputs=meta, as_of=args.as_of)
        print(json.dumps(out, indent=2))
    except (OSError, ValueError, sqlite3.Error, json.JSONDecodeError) as exc:
        parser.exit(2, str(exc) + "\n")


if __name__ == "__main__":
    main()
