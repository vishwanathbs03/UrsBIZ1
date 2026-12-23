"""Deterministic Scenario Simulation Engine (Phase 5).

Allows MSME owners to run What-If simulations grounded in their empirical baseline:
  - Sales Growth impact (+5%, +10%, +20%)
  - Customer Retention improvement impact
  - Operating Expense reduction impact
  - Top-Customer Concentration dilution impact

All formulas are transparent, deterministic, and strictly labeled as hypothetical projections.
"""

from __future__ import annotations

import logging
from app.schemas.advanced_recommendations import (
    ScenarioMetricResult,
    ScenarioSimulationRequest,
    ScenarioSimulationResponse,
)
from app.schemas.recommendation_context import UnifiedRecommendationContext

logger = logging.getLogger(__name__)


class ScenarioSimulationEngine:
    """Calculates deterministic hypothetical projections strictly from observed or explicit inputs.

    Zero fabricated defaults:
      - Never clamps short or long sales spans to max(..., 30).
      - Separates elapsed days (max - min) from inclusive calendar coverage (elapsed + 1).
      - Preserves confirmed zero sales and zero repeat customers.
      - Leaves missing revenue, repeat rate, operating expenses, gross margin, and
        customer concentration as None unless explicitly supplied as hypothetical assumptions.
    """

    def simulate(
        self,
        ctx: UnifiedRecommendationContext,
        req: ScenarioSimulationRequest,
    ) -> ScenarioSimulationResponse:
        """Run scenario simulation for the business without hidden defaults."""
        missing_inputs: list[str] = []
        explicit_assumptions_used: list[str] = []
        takeaways: list[str] = []

        # 1. Revenue baseline & inclusive calendar coverage
        is_partial_period = False
        elapsed_days: int | None = None
        coverage_days: int | None = None
        period_desc = ""
        baseline_revenue: float | None = None
        baseline_is_assumption = False

        if ctx.sales.has_sales_data:
            elapsed_days = max(0, int(ctx.sales.date_range_days or 0))
            explicit_incl = int(getattr(ctx.sales, "inclusive_calendar_days", 0) or 0)
            coverage_days = explicit_incl if explicit_incl >= 1 else (elapsed_days + 1)
            first_d = getattr(ctx.sales, "first_transaction_date", None)
            last_d = getattr(ctx.sales, "latest_transaction_date", None)
            period_desc = (
                f"{first_d} to {last_d} ({coverage_days} inclusive day(s), {elapsed_days} elapsed)"
                if first_d and last_d
                else f"{coverage_days} inclusive day(s) ({elapsed_days} elapsed)"
            )
            obs_total = float(ctx.sales.total_revenue)
            if obs_total == 0.0:
                is_partial_period = coverage_days < 28
                baseline_revenue = 0.0
                takeaways.append("Confirmed zero sales in the uploaded ledger; zero is preserved without substitution.")
            elif coverage_days < 28:
                is_partial_period = True
                baseline_revenue = obs_total
            else:
                baseline_revenue = (obs_total / coverage_days) * 30.0
        elif ctx.profile.annual_revenue is not None and ctx.profile.annual_revenue > 0:
            baseline_revenue = float(ctx.profile.annual_revenue) / 12.0
        elif req.assumed_baseline_revenue_inr is not None:
            baseline_revenue = float(req.assumed_baseline_revenue_inr)
            baseline_is_assumption = True
            explicit_assumptions_used.append(
                f"Baseline revenue assumed at ₹{baseline_revenue:,.2f} (user-selected hypothetical assumption)."
            )
        else:
            missing_inputs.append("baseline_revenue (no sales uploaded and no declared annual revenue)")

        projected_revenue: float | None = None
        revenue_delta: float | None = None
        if baseline_revenue is not None:
            projected_revenue = baseline_revenue * (1.0 + (req.sales_growth_pct / 100.0))
            revenue_delta = projected_revenue - baseline_revenue

        rev_metric_name = (
            f"Observed Period Revenue ({period_desc} — not monthly/annual)"
            if is_partial_period
            else (
                "Assumed Baseline Revenue (Hypothetical Assumption)"
                if baseline_is_assumption
                else "Monthly Revenue"
            )
        )
        if baseline_revenue is None or projected_revenue is None or revenue_delta is None:
            rev_metric = ScenarioMetricResult(
                metric_name="Revenue Baseline",
                baseline_value=None,
                projected_value=None,
                delta_value=None,
                unit="₹",
                status="missing_input",
                is_assumption=False,
                formula_explanation=(
                    "Missing input: upload sales records, enter profile annual revenue, "
                    "or supply assumed_baseline_revenue_inr explicitly."
                ),
            )
        else:
            rev_formula = (
                f"Observed partial-period total (₹{baseline_revenue:,.2f} over {period_desc}) "
                f"× (1 + {req.sales_growth_pct}% hypothetical change). Not annualized."
                if is_partial_period
                else (
                    f"User-selected assumption (₹{baseline_revenue:,.2f}) × (1 + {req.sales_growth_pct}% change)"
                    if baseline_is_assumption
                    else f"Baseline (₹{baseline_revenue:,.2f}) × (1 + {req.sales_growth_pct}% sales growth)"
                )
            )
            rev_metric = ScenarioMetricResult(
                metric_name=rev_metric_name,
                baseline_value=round(baseline_revenue, 2),
                projected_value=round(projected_revenue, 2),
                delta_value=round(revenue_delta, 2),
                unit="₹",
                status="assumed" if baseline_is_assumption else "computed",
                is_assumption=baseline_is_assumption,
                formula_explanation=rev_formula,
            )

        # 2. Repeat customer revenue (preserve confirmed 0.0%; keep unknown None)
        repeat_pct: float | None = None
        repeat_is_assumption = False
        elig = ctx.customers.eligible_buyers if ctx.customers.eligible_buyers > 0 or ctx.customers.repeat_rate_pct is None else ctx.customers.total_customers
        if elig > 0 and ctx.customers.repeat_rate_pct is not None:
            repeat_pct = float(ctx.customers.repeat_rate_pct)
        elif req.assumed_repeat_rate_pct is not None:
            repeat_pct = float(req.assumed_repeat_rate_pct)
            repeat_is_assumption = True
            explicit_assumptions_used.append(
                f"Repeat customer rate assumed at {repeat_pct:.1f}% (user-selected hypothetical assumption)."
            )
        else:
            reason = (ctx.customers.repeat_rate_unavailable_reason or "no_eligible_identified_buyers").replace("_", " ")
            missing_inputs.append(f"repeat_rate_pct ({reason})")

        if baseline_revenue is not None and repeat_pct is not None:
            baseline_repeat_rev = baseline_revenue * (repeat_pct / 100.0)
            projected_repeat_rev = baseline_repeat_rev * (1.0 + (req.repeat_customer_rate_improvement_pct / 100.0))
            repeat_delta = projected_repeat_rev - baseline_repeat_rev
            repeat_metric = ScenarioMetricResult(
                metric_name=(
                    "Repeat Customer Revenue (Observed Period)"
                    if is_partial_period
                    else "Repeat Customer Monthly Revenue"
                ),
                baseline_value=round(baseline_repeat_rev, 2),
                projected_value=round(projected_repeat_rev, 2),
                delta_value=round(repeat_delta, 2),
                unit="₹",
                status="assumed" if (repeat_is_assumption or baseline_is_assumption) else "computed",
                is_assumption=(repeat_is_assumption or baseline_is_assumption),
                formula_explanation=(
                    f"Baseline repeat share ({repeat_pct:.1f}% → ₹{baseline_repeat_rev:,.2f}) "
                    f"× (1 + {req.repeat_customer_rate_improvement_pct}% retention lift)"
                ),
            )
        else:
            repeat_metric = ScenarioMetricResult(
                metric_name="Repeat Customer Revenue",
                baseline_value=None,
                projected_value=None,
                delta_value=None,
                unit="₹",
                status="missing_input",
                is_assumption=False,
                formula_explanation=(
                    "Unknown: repeat customer rate or revenue baseline is missing. "
                    "Supply assumed_repeat_rate_pct explicitly to model a hypothetical lift."
                ),
            )

        # 3. Operating expenses & gross margin (NEVER invent 75% OpEx or 25% margin)
        expense_savings: float | None = None
        if req.assumed_monthly_expense_inr is not None:
            baseline_expense = float(req.assumed_monthly_expense_inr)
            expense_savings = baseline_expense * (req.expense_reduction_pct / 100.0)
            projected_expense = baseline_expense - expense_savings
            explicit_assumptions_used.append(
                f"Operating expenses assumed at ₹{baseline_expense:,.2f} (user-selected hypothetical assumption)."
            )
            expense_metric = ScenarioMetricResult(
                metric_name="Operating Expenses (Hypothetical Assumption)",
                baseline_value=round(baseline_expense, 2),
                projected_value=round(projected_expense, 2),
                delta_value=round(-expense_savings, 2),
                unit="₹",
                status="assumed",
                is_assumption=True,
                formula_explanation=(
                    f"Assumed expenses (₹{baseline_expense:,.2f}) - {req.expense_reduction_pct}% cost optimization"
                ),
            )
        else:
            missing_inputs.append("operating_expenses (not ledgered; supply assumed_monthly_expense_inr to model)")
            expense_metric = ScenarioMetricResult(
                metric_name="Operating Expenses",
                baseline_value=None,
                projected_value=None,
                delta_value=None,
                unit="₹",
                status="missing_input",
                is_assumption=False,
                formula_explanation=(
                    "Missing input: operating expenses are not recorded. "
                    "No 75% industry ratio is assumed; provide assumed_monthly_expense_inr explicitly if desired."
                ),
            )

        gross_profit_change: float | None = None
        if req.assumed_gross_margin_pct is not None:
            margin_pct = float(req.assumed_gross_margin_pct)
            explicit_assumptions_used.append(
                f"Gross margin assumed at {margin_pct:.1f}% (user-selected hypothetical assumption)."
            )
            if revenue_delta is not None:
                gross_profit_change = (revenue_delta * (margin_pct / 100.0)) + (expense_savings or 0.0)
        else:
            missing_inputs.append("gross_margin_pct (COGS not recorded; supply assumed_gross_margin_pct to estimate profit change)")
            if expense_savings is not None and req.sales_growth_pct == 0.0:
                gross_profit_change = expense_savings

        # 4. Top-3 customer concentration (NEVER invent 50%)
        baseline_conc: float | None = None
        conc_is_assumption = False
        if ctx.customers.top_customers_by_revenue and ctx.sales.total_revenue > 0:
            top3 = ctx.customers.top_customers_by_revenue[:3]
            top3_rev = sum(float(c.get("total_revenue", c.get("revenue", 0.0)) or 0.0) for c in top3)
            baseline_conc = (top3_rev / float(ctx.sales.total_revenue)) * 100.0
        elif req.assumed_concentration_pct is not None:
            baseline_conc = float(req.assumed_concentration_pct)
            conc_is_assumption = True
            explicit_assumptions_used.append(
                f"Top-3 customer concentration assumed at {baseline_conc:.1f}% (user-selected hypothetical assumption)."
            )
        else:
            missing_inputs.append("customer_concentration (no customer revenue breakdown available)")

        if baseline_conc is not None:
            projected_conc = max(0.0, baseline_conc * (1.0 - (req.concentration_reduction_pct / 100.0)))
            conc_delta = projected_conc - baseline_conc
            conc_metric = ScenarioMetricResult(
                metric_name=(
                    "Top-3 Customer Dependency (Hypothetical Assumption)"
                    if conc_is_assumption
                    else "Top-3 Customer Dependency"
                ),
                baseline_value=round(baseline_conc, 1),
                projected_value=round(projected_conc, 1),
                delta_value=round(conc_delta, 1),
                unit="%",
                status="assumed" if conc_is_assumption else "computed",
                is_assumption=conc_is_assumption,
                formula_explanation=(
                    f"Baseline concentration ({baseline_conc:.1f}%) reduced by "
                    f"{req.concentration_reduction_pct}% through client diversification"
                ),
            )
        else:
            conc_metric = ScenarioMetricResult(
                metric_name="Top-3 Customer Dependency",
                baseline_value=None,
                projected_value=None,
                delta_value=None,
                unit="%",
                status="missing_input",
                is_assumption=False,
                formula_explanation=(
                    "Missing input: customer revenue ledger absent. "
                    "No 50% dependency fallback is invented."
                ),
            )

        metrics = [rev_metric, repeat_metric, expense_metric, conc_metric]

        if is_partial_period and baseline_revenue is not None:
            takeaways.append(
                f"Partial sales coverage ({period_desc}): figures are anchored to the observed "
                f"₹{baseline_revenue:,.2f} total and are NOT annualized or monthly run-rates."
            )
        if revenue_delta is not None and req.sales_growth_pct != 0:
            unit_lbl = "over the same observed span" if is_partial_period else "/month"
            takeaways.append(
                f"A {req.sales_growth_pct:+.0f}% hypothetical sales change corresponds to "
                f"₹{revenue_delta:,.2f} {unit_lbl}."
            )
        if expense_savings is not None and req.expense_reduction_pct > 0:
            takeaways.append(
                f"Under the explicit assumed expense baseline, a {req.expense_reduction_pct:.0f}% cost "
                f"reduction preserves ₹{expense_savings:,.2f}."
            )
        if baseline_conc is not None and req.concentration_reduction_pct > 0 and conc_metric.projected_value is not None:
            takeaways.append(
                f"Diversifying client acquisition models top-3 dependency moving to {conc_metric.projected_value:.1f}%."
            )
        if missing_inputs:
            takeaways.append(
                "Missing inputs were left blank rather than filled with default benchmarks: "
                + "; ".join(missing_inputs)
                + "."
            )
        if not takeaways:
            takeaways.append("Adjust the scenario parameters above to simulate potential financial outcomes.")

        return ScenarioSimulationResponse(
            status="missing_inputs" if baseline_revenue is None else "ok",
            baseline_revenue=round(baseline_revenue, 2) if baseline_revenue is not None else None,
            projected_revenue=round(projected_revenue, 2) if projected_revenue is not None else None,
            estimated_gross_profit_change=(
                round(gross_profit_change, 2) if gross_profit_change is not None else None
            ),
            coverage_days_inclusive=coverage_days,
            elapsed_days=elapsed_days,
            is_partial_period=is_partial_period,
            missing_inputs=missing_inputs,
            explicit_assumptions_used=explicit_assumptions_used,
            metrics=metrics,
            key_takeaways=takeaways,
        )
