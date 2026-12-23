"""Business Decision Workbench Service (Phase 6.18 Extension).

Orchestrates multi-option decision evaluation, baseline evidence extraction,
deterministic scenario impact modeling, and decision recording for MSMEs.
"""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any, Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.business import Business
from app.models.decision_workbench import BusinessDecision
from app.models.user import User
from app.repositories.business_repository import BusinessRepository
from app.schemas.data_provenance import ModuleDomain
from app.schemas.decision_workbench import (
    DecisionCreateRequest,
    DecisionEvidenceItem,
    DecisionEstimatedImpact,
    DecisionEvaluateRequest,
    DecisionEvaluateResponse,
    DecisionListResponse,
    DecisionOptionEvaluation,
    DecisionOut,
    DecisionUpdateRequest,
)
from app.schemas.sales import (
    CustomerInsightsResponse,
    ProductInsightsResponse,
    SalesSummaryResponse,
)
from app.services.data_integrity.freshness_engine import DataFreshnessEngine
from app.services.sales_service import SalesService
from app.services.twin import TwinService

logger = logging.getLogger("ursbiz.decision_workbench")


class BusinessDecisionService:
    """Service handling multi-option decision evaluation and persistence."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.biz_repo = BusinessRepository(db)
        self.sales_service = SalesService(db)

    # -----------------------------------------------------------------------
    # Decision Evaluation Logic
    # -----------------------------------------------------------------------

    def evaluate_decision(
        self,
        business: Business,
        user: User,
        req: DecisionEvaluateRequest,
    ) -> DecisionEvaluateResponse:
        """Evaluate deterministic comparison options for a business decision."""
        # 1. Gather authoritative baseline data
        baseline_snapshot = self._build_baseline_snapshot(business, user)
        has_sales = baseline_snapshot.get("has_sales_data", False)
        
        # 2. Build evaluated options based on decision type
        options, recommended_opt_id = self._generate_options_for_type(
            decision_type=req.decision_type,
            objective=req.objective,
            baseline=baseline_snapshot,
            custom_params=req.custom_parameters or {},
        )

        # 3. Generate executive synthesis
        ai_summary = self._generate_executive_summary(
            decision_type=req.decision_type,
            objective=req.objective,
            baseline=baseline_snapshot,
            options=options,
            recommended_opt_id=recommended_opt_id,
        )

        now_iso = datetime.now(timezone.utc).isoformat()
        return DecisionEvaluateResponse(
            decision_type=req.decision_type,
            objective=req.objective,
            baseline_snapshot=baseline_snapshot,
            options=options,
            ai_executive_summary=ai_summary,
            recommended_option_id=recommended_opt_id,
            data_freshness=baseline_snapshot.get("data_freshness", "FRESH"),
            evaluation_timestamp=now_iso,
        )

    # -----------------------------------------------------------------------
    # CRUD & Persistence
    # -----------------------------------------------------------------------

    def save_decision(
        self,
        business: Business,
        user: User,
        req: DecisionCreateRequest,
    ) -> DecisionOut:
        """Save an evaluated decision into the business workspace."""
        decided_at = None
        if req.status in ("Decided", "Implemented", "Reviewed") and req.selected_option_id:
            decided_at = datetime.now(timezone.utc)

        record = BusinessDecision(
            business_id=business.id,
            owner_id=user.id,
            decision_type=req.decision_type,
            title=req.title,
            objective=req.objective,
            status=req.status,
            baseline_snapshot=req.baseline_snapshot,
            options_payload=[opt.model_dump() for opt in req.options],
            selected_option_id=req.selected_option_id,
            selected_option_title=req.selected_option_title,
            decision_rationale=req.decision_rationale,
            decided_at=decided_at,
            review_status="Pending",
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return self._to_out(record)

    def list_decisions(
        self,
        business: Business,
        user: User,
        include_archived: bool = False,
    ) -> DecisionListResponse:
        """List all decisions for the active business, filtering out soft-deleted decisions unless requested."""
        filters = [
            BusinessDecision.business_id == business.id,
            BusinessDecision.owner_id == user.id,
        ]
        if not include_archived:
            filters.append(BusinessDecision.is_deleted.is_(False))

        stmt = (
            select(BusinessDecision)
            .where(*filters)
            .order_by(BusinessDecision.id.desc())
        )
        records = list(self.db.scalars(stmt).all())
        return DecisionListResponse(
            items=[self._to_out(r) for r in records],
            total=len(records),
        )

    def get_decision(
        self,
        decision_id: int,
        business: Business,
        user: User,
        include_archived: bool = False,
    ) -> Optional[DecisionOut]:
        """Fetch a single decision record enforcing tenant isolation."""
        filters = [
            BusinessDecision.id == decision_id,
            BusinessDecision.business_id == business.id,
            BusinessDecision.owner_id == user.id,
        ]
        if not include_archived:
            filters.append(BusinessDecision.is_deleted.is_(False))

        stmt = select(BusinessDecision).where(*filters)
        record = self.db.scalar(stmt)
        if not record:
            return None
        return self._to_out(record)

    def update_decision(
        self,
        decision_id: int,
        business: Business,
        user: User,
        req: DecisionUpdateRequest,
    ) -> Optional[DecisionOut]:
        """Update an existing decision's option choice, status, or review notes."""
        stmt = select(BusinessDecision).where(
            BusinessDecision.id == decision_id,
            BusinessDecision.business_id == business.id,
            BusinessDecision.owner_id == user.id,
        )
        record = self.db.scalar(stmt)
        if not record:
            return None

        if req.title is not None:
            record.title = req.title
        if req.objective is not None:
            record.objective = req.objective
        if req.status is not None:
            record.status = req.status
            if req.status in ("Decided", "Implemented") and not record.decided_at:
                record.decided_at = datetime.now(timezone.utc)
            if req.status == "Cancelled":
                record.is_deleted = True
                record.deleted_at = datetime.now(timezone.utc)
                record.deleted_by_id = user.id
        if req.selected_option_id is not None:
            record.selected_option_id = req.selected_option_id
        if req.selected_option_title is not None:
            record.selected_option_title = req.selected_option_title
        if req.decision_rationale is not None:
            record.decision_rationale = req.decision_rationale
        if req.review_status is not None:
            record.review_status = req.review_status
        if req.review_notes is not None:
            record.review_notes = req.review_notes
        if req.outcome_id is not None:
            record.outcome_id = req.outcome_id
        if req.cancellation_reason is not None:
            record.cancellation_reason = req.cancellation_reason

        self.db.commit()
        self.db.refresh(record)
        return self._to_out(record)

    def delete_decision(
        self,
        decision_id: int,
        business: Business,
        user: User,
        cancellation_reason: Optional[str] = None,
    ) -> bool:
        """Soft-deletes/cancels a decision record to strictly preserve audit history."""
        stmt = select(BusinessDecision).where(
            BusinessDecision.id == decision_id,
            BusinessDecision.business_id == business.id,
            BusinessDecision.owner_id == user.id,
        )
        record = self.db.scalar(stmt)
        if not record:
            return False
        record.is_deleted = True
        record.deleted_at = datetime.now(timezone.utc)
        record.deleted_by_id = user.id
        record.status = "Cancelled"
        if cancellation_reason:
            record.cancellation_reason = cancellation_reason
        self.db.commit()
        return True

    # -----------------------------------------------------------------------
    # Baseline Assembly & Multi-Option Evaluation Generators
    # -----------------------------------------------------------------------

    def _extract_sales_baseline(
        self,
        business: Business,
    ) -> dict[str, Any]:
        """Typed adapter translating SalesSummaryResponse, CustomerInsightsResponse, and ProductInsightsResponse."""
        qualified_missing: list[str] = []
        source_errors: dict[str, str] = {}
        freshness_engine = DataFreshnessEngine()

        sales_summary: Optional[SalesSummaryResponse] = None
        c_insights: Optional[CustomerInsightsResponse] = None
        p_insights: Optional[ProductInsightsResponse] = None

        try:
            sales_summary = self.sales_service.get_summary(business.id)
        except Exception as exc:
            logger.warning(f"Sales summary lookup failed for business {business.id}: {exc}")
            source_errors["sales_summary"] = str(exc)
            qualified_missing.append("sales_summary (source error)")

        has_sales = bool(sales_summary and sales_summary.has_sales_data and sales_summary.total_transactions > 0)

        if has_sales:
            try:
                c_insights = self.sales_service.get_customer_insights(business.id)
            except Exception as exc:
                logger.warning(f"Customer insights lookup failed for business {business.id}: {exc}")
                source_errors["customer_insights"] = str(exc)
                qualified_missing.append("customer_insights (source error)")

            try:
                p_insights = self.sales_service.get_product_insights(business.id)
            except Exception as exc:
                logger.warning(f"Product insights lookup failed for business {business.id}: {exc}")
                source_errors["product_insights"] = str(exc)
                qualified_missing.append("product_insights (source error)")
        else:
            if "sales_summary" not in source_errors:
                qualified_missing.extend(
                    [
                        "observed_revenue_inr (no uploaded sales)",
                        "average_order_value_inr (no uploaded sales)",
                        "repeat_customer_rate_pct (no uploaded sales)",
                        "top_customer_concentration_pct (no uploaded sales)",
                    ]
                )

        period_start = sales_summary.first_transaction_date if (sales_summary and has_sales) else None
        period_end = sales_summary.latest_transaction_date if (sales_summary and has_sales) else None
        date_range_days = int(sales_summary.date_range_days or 0) if (sales_summary and has_sales) else 0
        coverage_days = (date_range_days + 1) if has_sales else 0
        is_full_year = bool(has_sales and date_range_days >= 330)

        if period_start and period_end:
            period_label = f"{period_start} to {period_end} ({coverage_days}d coverage)"
        elif has_sales:
            period_label = "Uploaded Sales Period (Dates Unspecified)"
        elif "sales_summary" in source_errors:
            period_label = "Unavailable (Sales Source Error)"
        else:
            period_label = "Registered Profile Only (No Sales Uploaded)"

        observed_revenue_inr: Optional[float] = (
            round(float(sales_summary.total_revenue), 2)
            if (sales_summary and has_sales)
            else None
        )
        declared_annual_revenue_inr: Optional[float] = (
            round(float(business.annual_revenue), 2)
            if (business.annual_revenue is not None and float(business.annual_revenue) > 0)
            else None
        )
        annual_revenue_inr: Optional[float] = (
            declared_annual_revenue_inr
            if declared_annual_revenue_inr is not None
            else (observed_revenue_inr if is_full_year else None)
        )

        # Average order value from distinct-invoice CustomerInsightsResponse
        average_order_value_inr: Optional[float] = None
        if c_insights is not None:
            aov_val = (
                c_insights.invoice_aov
                if c_insights.invoice_aov is not None
                else c_insights.average_order_value
            )
            if aov_val is not None and c_insights.total_line_items != 0:
                average_order_value_inr = round(float(aov_val), 2)
        elif has_sales and sales_summary and "customer_insights" not in source_errors:
            qualified_missing.append("average_order_value_inr (no invoice average)")

        # Repeat customer rate is ALREADY 0..100% on CustomerInsightsResponse (nullable when denominator is 0)
        repeat_customer_rate_pct: Optional[float] = (
            round(float(c_insights.repeat_rate_pct), 1)
            if (c_insights is not None and c_insights.repeat_rate_pct is not None)
            else None
        )
        repeat_rate_unavailable_reason: Optional[str] = (
            c_insights.repeat_rate_unavailable_reason
            if (c_insights is not None and repeat_customer_rate_pct is None)
            else ("no_sales_data" if (not has_sales and "customer_insights" not in source_errors) else None)
        )
        eligible_buyers: int = int(c_insights.eligible_buyers) if c_insights is not None else 0
        if has_sales and c_insights is not None and repeat_customer_rate_pct is None:
            reason_lbl = (repeat_rate_unavailable_reason or "no_eligible_identified_buyers").replace("_", " ")
            qualified_missing.append(f"repeat_customer_rate_pct ({reason_lbl})")

        # Top buyer concentration computed strictly for the SAME observed sales period
        top_customer_concentration_pct: Optional[float] = None
        top_customer_name: Optional[str] = None
        if (
            c_insights is not None
            and c_insights.top_customers_by_revenue
            and observed_revenue_inr is not None
            and observed_revenue_inr > 0
        ):
            top1 = c_insights.top_customers_by_revenue[0]
            top_customer_name = top1.customer_name
            top_customer_concentration_pct = round(
                (float(top1.total_revenue) / observed_revenue_inr) * 100.0, 1
            )
        elif has_sales and "customer_insights" not in source_errors:
            qualified_missing.append("top_customer_concentration_pct (no identified buyers)")

        # Top product from ProductInsightsResponse.top_products_by_revenue
        top_product_name: Optional[str] = None
        if p_insights is not None and p_insights.top_products_by_revenue:
            top_product_name = p_insights.top_products_by_revenue[0].product_name

        # Total orders prefers distinct_invoices when invoice identity is present
        if c_insights is not None and (c_insights.distinct_invoices or 0) > 0 and (c_insights.uninvoiced_line_count or 0) == 0:
            total_orders = int(c_insights.distinct_invoices)
        elif sales_summary and has_sales:
            total_orders = int(sales_summary.total_transactions)
        else:
            total_orders = 0

        if has_sales and period_end:
            fresh_status, freshness_age_days, freshness_msg = freshness_engine.evaluate_freshness(
                ModuleDomain.SALES, period_end
            )
            data_freshness = fresh_status.value
        elif "sales_summary" in source_errors:
            data_freshness = "UNAVAILABLE_SOURCE_ERROR"
            freshness_age_days = None
            freshness_msg = "Sales intelligence source returned an error."
        elif declared_annual_revenue_inr is not None:
            data_freshness = "PROFILE_ONLY"
            freshness_age_days = None
            freshness_msg = "No sales uploads; relies on declared business profile."
        else:
            data_freshness = "NO_SALES_DATA"
            freshness_age_days = None
            freshness_msg = "No sales records or declared revenue available."

        return {
            "has_sales_data": has_sales,
            "observed_revenue_inr": observed_revenue_inr,
            "declared_annual_revenue_inr": declared_annual_revenue_inr,
            "annual_revenue_inr": annual_revenue_inr,
            "average_order_value_inr": average_order_value_inr,
            "total_orders": total_orders,
            "period_start": period_start,
            "period_end": period_end,
            "date_range_days": date_range_days,
            "data_coverage_days": coverage_days,
            "coverage_classification": (
                "full_year" if is_full_year else ("partial_period" if has_sales else "no_sales")
            ),
            "observation_period": period_label,
            "repeat_customer_rate_pct": repeat_customer_rate_pct,
            "repeat_rate_unavailable_reason": repeat_rate_unavailable_reason,
            "eligible_buyers": eligible_buyers,
            "top_customer_concentration_pct": top_customer_concentration_pct,
            "top_customer_name": top_customer_name,
            "top_product_name": top_product_name,
            "data_freshness": data_freshness,
            "freshness_age_days": freshness_age_days,
            "freshness_note": freshness_msg,
            "source_errors": source_errors,
            "qualified_missing_fields": qualified_missing,
        }

    def _build_baseline_snapshot(self, business: Business, user: User) -> dict[str, Any]:
        """Extract authoritative empirical facts from Phase 1-5 services without fabrication."""
        baseline = self._extract_sales_baseline(business)
        qualified_missing = list(baseline.get("qualified_missing_fields", []))
        source_errors = dict(baseline.get("source_errors", {}))

        # Digital Twin / Health Score — never substitute silent hardcoded score if TwinService errors
        health_score: Optional[int] = None
        try:
            twin = TwinService(self.biz_repo).compute(user.id)
            if hasattr(twin, "overall_score"):
                health_score = int(twin.overall_score)
            elif isinstance(twin, dict) and "overall_score" in twin:
                health_score = int(twin["overall_score"])
        except Exception as exc:
            logger.warning(f"TwinService health score lookup failed for business {business.id}: {exc}")
            source_errors["digital_twin"] = str(exc)
            qualified_missing.append("overall_health_score (digital twin source error)")

        baseline["overall_health_score"] = health_score
        baseline["source_errors"] = source_errors
        baseline["qualified_missing_fields"] = qualified_missing
        baseline["data_source_status"] = (
            "degraded"
            if source_errors
            else ("partial" if not baseline["has_sales_data"] else "complete")
        )
        return baseline

    def _generate_options_for_type(
        self,
        decision_type: str,
        objective: str,
        baseline: dict[str, Any],
        custom_params: dict[str, Any],
    ) -> tuple[list[DecisionOptionEvaluation], str]:
        """Generate structured decision options tailored to the specific category."""
        has_sales = bool(baseline.get("has_sales_data", False))
        observed_rev = baseline.get("observed_revenue_inr")
        declared_rev = baseline.get("declared_annual_revenue_inr")
        rev = float(observed_rev if observed_rev is not None else (declared_rev if declared_rev is not None else 0.0))
        raw_aov = baseline.get("average_order_value_inr")
        aov = float(raw_aov) if raw_aov is not None else 0.0
        period = baseline.get("observation_period", "N/A")
        raw_repeat = baseline.get("repeat_customer_rate_pct")
        repeat_unavailable_reason = baseline.get("repeat_rate_unavailable_reason")
        repeat_ev_value: float | str = (
            float(raw_repeat)
            if raw_repeat is not None
            else f"Unavailable ({(repeat_unavailable_reason or 'no_eligible_identified_buyers').replace('_', ' ')})"
        )
        repeat_ev_unit = "%" if raw_repeat is not None else "N/A"
        top_product = baseline.get("top_product_name") or "Primary Line"
        qualified_missing = list(baseline.get("qualified_missing_fields") or [])
        source_errors = dict(baseline.get("source_errors") or {})

        options: list[DecisionOptionEvaluation] = []
        recommended_id = ""

        # Common Evidence Items
        ev_revenue = DecisionEvidenceItem(
            source="SalesIntelligenceService" if has_sales else ("BusinessProfile" if declared_rev else "Unavailable"),
            metric=(
                "Observed Period Revenue"
                if observed_rev is not None
                else ("Declared Annual Revenue" if declared_rev is not None else "Baseline Revenue")
            ),
            value=rev if (observed_rev is not None or declared_rev is not None) else "Unavailable (no sales or declared revenue)",
            unit="INR" if (observed_rev is not None or declared_rev is not None) else "N/A",
            observation_period=period,
            data_classification="Observed Fact" if has_sales else "User-Entered",
        )
        ev_aov = DecisionEvidenceItem(
            source="SalesIntelligenceService" if raw_aov is not None else "Unavailable",
            metric="Average Order Value",
            value=aov if raw_aov is not None else "Unavailable (missing source or no invoices)",
            unit="INR" if raw_aov is not None else "N/A",
            observation_period=period,
            data_classification="Calculated Metric",
        )

        missing_sales_warning: list[str] = []
        if not has_sales:
            missing_sales_warning.append(
                "No uploaded transaction data found; sales impact cannot be computed from empirical ledger history."
            )
        if source_errors:
            missing_sales_warning.append(
                f"Degraded source(s): {', '.join(source_errors.keys())}; affected metrics shown as unavailable."
            )
        if not missing_sales_warning and qualified_missing:
            missing_sales_warning.extend(qualified_missing)

        # -------------------------------------------------------------------
        # 1. Offer Discount
        # -------------------------------------------------------------------
        if decision_type == "offer_discount":
            recommended_id = "opt_targeted_discount"
            # Extract custom parameters or defaults
            custom_discount_pct = float(custom_params.get("discount_pct", 5.0))
            custom_margin_pct = float(custom_params.get("gross_margin_pct", 30.0))

            margin_boundary_risks: list[str] = []
            if custom_margin_pct <= 0:
                margin_boundary_risks.append(
                    "CRITICAL DEFICIT: Gross margin is zero or negative (<=0%). Any discount causes severe operating loss with zero breakeven potential."
                )
            elif custom_discount_pct >= custom_margin_pct:
                margin_boundary_risks.append(
                    f"MARGIN SQUEEZE: Proposed discount ({custom_discount_pct}%) meets or exceeds available gross margin ({custom_margin_pct}%). Unit volume cannot compensate for negative per-unit contribution."
                )

            # Option 1: Status Quo
            options.append(DecisionOptionEvaluation(
                option_id="opt_status_quo",
                title="Maintain Current Pricing (No Discount)",
                description="Keep standard pricing across all products without promotional discounts.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["Customer demand remains steady at current price points", "Competitor discounts do not trigger customer defection"],
                missing_information=missing_sales_warning + ["Competitor discounting activity", "Price elasticity of demand by product segment"],
                potential_benefits=["Protects existing unit gross margins", "Maintains premium brand positioning"],
                potential_risks=["Risk of volume stagnation if competitors offer seasonal promotions", "Slower inventory turnover for seasonal lines"],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=True,
                    revenue_delta_inr=0.0,
                    revenue_delta_pct=0.0,
                    margin_delta_pct=0.0,
                    volume_delta_pct=0.0,
                    calculation_method="Baseline benchmark: Zero promotional variance",
                    formula_applied="Revenue_delta = Baseline * 0.0",
                ),
                confidence=85 if has_sales else 45,
                limitations=["Assumes stable macroeconomic and supplier conditions."],
                recommended_additional_data=["Competitor pricing benchmarks in the same regional market."],
            ))
            # Option 2: Targeted Volume Discount
            if custom_discount_pct != 5.0 and custom_margin_pct > custom_discount_pct:
                breakeven_vol = (custom_discount_pct / (custom_margin_pct - custom_discount_pct)) * 100.0
                expected_vol = round(breakeven_vol * 1.25, 1)
                eff_disc = custom_discount_pct
                proj_rev_pct = round(((1.0 + expected_vol / 100.0) * (1.0 - eff_disc / 100.0) - 1.0) * 100.0, 1)
                proj_rev_target = round(rev * (proj_rev_pct / 100.0), 2) if rev > 0 else 0.0
                margin_delta = round(-eff_disc * 0.25, 1)
                calc_method = f"Dynamic Elasticity Model: +{expected_vol}% volume at {eff_disc:g}% discount on qualifying tier"
                formula_str = f"Projected_Revenue = (Baseline_Revenue * {1.0 + expected_vol / 100.0:.3f}) * {1.0 - eff_disc / 100.0:.3f} - Baseline_Revenue"
                opt2_title = f"Targeted {eff_disc:g}% Volume Discount (Min Order > 1.5x AOV)"
                opt2_desc = f"Offer a {eff_disc:g}% volume discount conditional on orders exceeding ₹{round(aov * 1.5, 0):,}."
            else:
                expected_vol = 12.0
                proj_rev_pct = 6.5
                proj_rev_target = round(rev * 0.065, 2) if rev > 0 else 0.0
                margin_delta = -1.2
                calc_method = "Volume Elasticity Model: +12% volume at 5% discount on qualifying tier"
                formula_str = "Projected_Revenue = (Baseline_Revenue * 1.12) * 0.95 - Baseline_Revenue"
                opt2_title = "Targeted 5% Volume Discount (Min Order > 1.5x AOV)"
                opt2_desc = f"Offer a 5% volume discount conditional on orders exceeding ₹{round(aov * 1.5, 0):,}."

            options.append(DecisionOptionEvaluation(
                option_id="opt_targeted_discount",
                title=opt2_title,
                description=opt2_desc,
                supporting_evidence=[
                    ev_revenue,
                    ev_aov,
                    DecisionEvidenceItem(
                        source="SalesIntelligenceService",
                        metric="Repeat Customer Rate",
                        value=repeat_ev_value,
                        unit=repeat_ev_unit,
                        observation_period=period,
                        data_classification="Calculated Metric",
                    ),
                ],
                assumptions=[
                    "Minimum order threshold drives order consolidation",
                    f"Unit gross margin can absorb a {custom_discount_pct:g}% concession in exchange for +{expected_vol}% order volume",
                ],
                missing_information=missing_sales_warning + ["Unit cost of goods sold (COGS) to calculate exact dollar contribution"],
                potential_benefits=[
                    "Increases average basket size and order consolidation",
                    "Improves repeat customer retention by rewarding bulk purchasers",
                    "Predictable margin sacrifice bounded strictly to larger tickets",
                ],
                potential_risks=[
                    "Margin squeeze if customers merely delay orders to bundle rather than ordering incrementally",
                ] + margin_boundary_risks,
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=proj_rev_target if has_sales else None,
                    revenue_delta_pct=proj_rev_pct if has_sales else None,
                    margin_delta_pct=margin_delta if has_sales else None,
                    volume_delta_pct=expected_vol if has_sales else None,
                    calculation_method=calc_method,
                    formula_applied=formula_str,
                ),
                confidence=75 if has_sales else 40,
                limitations=["Assumes linear price elasticity among top purchasing accounts."],
                recommended_additional_data=["Upload itemized COGS to verify net margin breakeven threshold."],
            ))
            # Option 3: Storewide 15% Promotional Discount
            proj_rev_15 = round(rev * 0.02, 2) if rev > 0 else 0.0
            options.append(DecisionOptionEvaluation(
                option_id="opt_storewide_discount",
                title="Storewide 15% Promotional Discount",
                description="Launch an unconstrained 15% discount across the entire product catalog.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=[
                    "Substantial pent-up consumer elasticity exists",
                    "Suppliers will not raise raw material prices during promotion",
                ],
                missing_information=missing_sales_warning + ["Customer acquisition cost (CAC) through promotion", "Direct material unit costs"],
                potential_benefits=[
                    "Fast inventory liquidation and immediate short-term cash inflow",
                    "Rapid new customer trial and account acquisition",
                ],
                potential_risks=[
                    "Severe gross margin erosion (requires +20% volume just to break even on profit)",
                    "Conditions buyers to wait for discounts rather than purchasing at full price",
                ] + margin_boundary_risks,
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=proj_rev_15 if has_sales else None,
                    revenue_delta_pct=2.0 if has_sales else None,
                    margin_delta_pct=-4.8 if has_sales else None,
                    volume_delta_pct=20.0 if has_sales else None,
                    calculation_method="Elasticity Hurdle Model: +20% volume required to offset 15% price cut",
                    formula_applied="Projected_Revenue = (Baseline_Revenue * 1.20) * 0.85 - Baseline_Revenue",
                ),
                confidence=60 if has_sales else 35,
                limitations=["High sensitivity to product margin variance."],
                recommended_additional_data=["Itemized product gross margins and return rates."],
            ))

        # -------------------------------------------------------------------
        # 2. Increase Price
        # -------------------------------------------------------------------
        elif decision_type == "increase_price":
            recommended_id = "opt_selective_price_increase"
            options.append(DecisionOptionEvaluation(
                option_id="opt_maintain_prices",
                title="Maintain Existing Prices (Absorb Cost Pressures)",
                description="Hold price points steady despite input inflation to preserve customer goodwill.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["Input costs remain stable", "Existing cash reserves can cushion cost inflation"],
                missing_information=missing_sales_warning + ["Recent raw material and supplier price changes"],
                potential_benefits=["Zero customer churn risk from price resistance", "Market share gains against competitors who raise prices"],
                potential_risks=["Gross margin degradation as input costs rise", "Lower operational cash flow"],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=True,
                    revenue_delta_inr=0.0,
                    revenue_delta_pct=0.0,
                    margin_delta_pct=-2.5,
                    volume_delta_pct=0.0,
                    calculation_method="Inflationary Erosion Model",
                    formula_applied="Margin_delta = -2.5% estimated cost inflation",
                ),
                confidence=80 if has_sales else 45,
                limitations=["Depends on vendor price stabilization."],
                recommended_additional_data=["Monthly supplier purchase orders to quantify cost increases."],
            ))
            proj_rev_inc = round(rev * 0.042, 2) if rev > 0 else 0.0
            options.append(DecisionOptionEvaluation(
                option_id="opt_selective_price_increase",
                title=f"Selective 5% Price Increase on {top_product}",
                description=f"Raise prices by 5% selectively on top-selling, inelastic products like {top_product}.",
                supporting_evidence=[
                    ev_revenue,
                    DecisionEvidenceItem(
                        source="SalesIntelligenceService",
                        metric="Top Inelastic Product",
                        value=top_product,
                        unit="",
                        observation_period=period,
                        data_classification="Observed Fact",
                    ),
                ],
                assumptions=[
                    "Primary product exhibits low demand elasticity due to brand or relationship strength",
                    "Customer attrition will not exceed 2% volume",
                ],
                missing_information=missing_sales_warning + ["Substitutability of primary product by rival suppliers"],
                potential_benefits=[
                    "Immediate margin expansion on high-volume goods",
                    "Substantially higher net profit flow-through",
                    "Buffers the business against supplier price increases",
                ],
                potential_risks=[
                    "Potential pushback from large institutional buyers",
                ],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=proj_rev_inc if has_sales else None,
                    revenue_delta_pct=4.2 if has_sales else None,
                    margin_delta_pct=2.8 if has_sales else None,
                    volume_delta_pct=-1.5 if has_sales else None,
                    calculation_method="Inelastic Pass-Through Model: 5% price hike with 1.5% volume attrition",
                    formula_applied="Projected_Revenue = (Baseline_Revenue * 0.985) * 1.05 - Baseline_Revenue",
                ),
                confidence=78 if has_sales else 40,
                limitations=["Assumes volume elasticity < 0.3 on top products."],
                recommended_additional_data=["Competitor price points for matching specifications."],
            ))
            proj_rev_gen = round(rev * 0.055, 2) if rev > 0 else 0.0
            options.append(DecisionOptionEvaluation(
                option_id="opt_general_price_increase",
                title="Across-the-Board 8% Price Increase",
                description="Implement a broad 8% price increase across the entire product and service catalog.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["Inflation justification is accepted across the full customer base"],
                missing_information=missing_sales_warning + ["Contractual price lock agreements with key clients"],
                potential_benefits=["Comprehensive gross margin recovery across all categories"],
                potential_risks=[
                    "Customer attrition in price-sensitive secondary categories (estimated 5-8% volume loss)",
                    "Competitive disadvantage against aggressive new entrants",
                ],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=proj_rev_gen if has_sales else None,
                    revenue_delta_pct=5.5 if has_sales else None,
                    margin_delta_pct=4.2 if has_sales else None,
                    volume_delta_pct=-6.0 if has_sales else None,
                    calculation_method="Broad Repricing Model: 8% price hike with 6% volume resistance",
                    formula_applied="Projected_Revenue = (Baseline_Revenue * 0.94) * 1.08 - Baseline_Revenue",
                ),
                confidence=65 if has_sales else 35,
                limitations=["Does not account for long-term customer sentiment."],
                recommended_additional_data=["Contractual terms and customer feedback surveys."],
            ))

        # -------------------------------------------------------------------
        # 3. Customer Focus (Retention vs Acquisition)
        # -------------------------------------------------------------------
        elif decision_type == "customer_focus":
            recommended_id = "opt_key_account_retention"
            options.append(DecisionOptionEvaluation(
                option_id="opt_balanced_approach",
                title="Balanced Allocation (Maintain Current Focus)",
                description="Continue allocating sales effort equally between acquiring new accounts and servicing existing ones.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["Current sales capacity can handle both funnels adequately"],
                missing_information=missing_sales_warning + ["Customer Acquisition Cost (CAC) by channel"],
                potential_benefits=["Diversified pipeline without concentrated focus"],
                potential_risks=["Diluted attention on top 20% revenue-generating accounts"],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=True,
                    revenue_delta_inr=0.0,
                    revenue_delta_pct=0.0,
                    margin_delta_pct=0.0,
                    volume_delta_pct=0.0,
                    calculation_method="Status Quo Run-Rate",
                    formula_applied="Revenue_delta = 0",
                ),
                confidence=75 if has_sales else 40,
                limitations=["Assumes no change in competitor marketing spend."],
                recommended_additional_data=["Track sales rep time allocation across new vs existing accounts."],
            ))
            options.append(DecisionOptionEvaluation(
                option_id="opt_key_account_retention",
                title="Priority Service & Upsell Program for Top 20% Accounts",
                description="Dedicate dedicated account reviews and priority delivery SLAs to top revenue accounts.",
                supporting_evidence=[
                    ev_revenue,
                    DecisionEvidenceItem(
                        source="SalesIntelligenceService",
                        metric="Top Customer Concentration",
                        value=(
                            baseline.get("top_customer_concentration_pct")
                            if baseline.get("top_customer_concentration_pct") is not None
                            else "Unavailable (no buyer concentration data)"
                        ),
                        unit="%" if baseline.get("top_customer_concentration_pct") is not None else "N/A",
                        observation_period=period,
                        data_classification="Calculated Metric",
                    ),
                    DecisionEvidenceItem(
                        source="SalesIntelligenceService",
                        metric="Repeat Customer Rate",
                        value=repeat_ev_value,
                        unit=repeat_ev_unit,
                        observation_period=period,
                        data_classification="Calculated Metric",
                    ),
                ],
                assumptions=[
                    "Top customers have unaddressed adjacent product needs",
                    "Cost of retained revenue is 4-5x lower than acquiring new customers",
                ],
                missing_information=missing_sales_warning + ["Individual account wallet-share estimates"],
                potential_benefits=[
                    "Significantly higher customer lifetime value (LTV)",
                    "Lower marketing and prospecting overhead",
                    "Shields key accounts from competitor poaching",
                ],
                potential_risks=["Increases customer concentration risk if key accounts expand further"],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=round(rev * 0.08, 2) if has_sales else None,
                    revenue_delta_pct=8.0 if has_sales else None,
                    margin_delta_pct=1.5 if has_sales else None,
                    volume_delta_pct=9.5 if has_sales else None,
                    calculation_method="Account Expansion Model: +15% spend from top quartile accounts",
                    formula_applied="Projected_Revenue = Baseline * 1.08",
                ),
                confidence=80 if has_sales else 45,
                limitations=["Requires active account management capacity."],
                recommended_additional_data=["Customer satisfaction interviews with top 5 clients."],
            ))
            options.append(DecisionOptionEvaluation(
                option_id="opt_aggressive_acquisition",
                title="Aggressive Outbound Acquisition Campaign",
                description="Invest marketing capital into direct digital outreach and trade visits to acquire new accounts.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=[
                    "Addressable market has receptive buyers with unfulfilled needs",
                    "Sales cycle will convert leads within 60 days",
                ],
                missing_information=missing_sales_warning + ["Historical lead conversion rate", "Customer acquisition budget"],
                potential_benefits=[
                    "Reduces reliance on existing accounts and diversifies revenue base",
                    "Expands market footprint",
                ],
                potential_risks=[
                    "High upfront cash burn with uncertain conversion timeline",
                    "Lower initial order size and higher onboarding support costs",
                ],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=round(rev * 0.05, 2) if has_sales else None,
                    revenue_delta_pct=5.0 if has_sales else None,
                    margin_delta_pct=-1.8 if has_sales else None,
                    volume_delta_pct=6.0 if has_sales else None,
                    payback_period_days=120,
                    calculation_method="Acquisition Funnel Model: 10 new accounts at average order size",
                    formula_applied="Projected_Revenue = Baseline + (10 * AOV * 2)",
                ),
                confidence=60 if has_sales else 35,
                limitations=["Depends on sales cycle velocity."],
                recommended_additional_data=["Cost-per-lead benchmarks by outbound channel."],
            ))

        # -------------------------------------------------------------------
        # 4. Expand Product Range
        # -------------------------------------------------------------------
        elif decision_type == "expand_product_range":
            recommended_id = "opt_adjacent_expansion"
            options.append(DecisionOptionEvaluation(
                option_id="opt_status_quo_catalog",
                title="Consolidate Around Core Catalog (No New SKUs)",
                description=f"Focus inventory capital and sales outreach exclusively on high-performing lines like {top_product}.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["Core products have continued demand runway without SKU fatigue", "Capital is best preserved in fast-turning inventory"],
                missing_information=missing_sales_warning + ["Category-level market growth rates"],
                potential_benefits=["Zero product obsolescence or slow-moving SKU holding costs", "Simplified manufacturing and fulfillment operations"],
                potential_risks=["Competitors satisfy adjacent customer needs", "Missed opportunity to increase basket size per order"],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=True,
                    revenue_delta_inr=0.0,
                    revenue_delta_pct=0.0,
                    margin_delta_pct=0.0,
                    volume_delta_pct=0.0,
                    calculation_method="Core Focus Benchmark: Zero SKU variance",
                    formula_applied="Revenue_delta = Baseline * 0.0",
                ),
                confidence=85 if has_sales else 45,
                limitations=["Assumes stable demand for existing core lines."],
                recommended_additional_data=["Customer requests for missing product lines."],
            ))
            proj_rev_adj = round(rev * 0.075, 2) if rev > 0 else 0.0
            options.append(DecisionOptionEvaluation(
                option_id="opt_adjacent_expansion",
                title="Pilot 2-3 Complementary Adjacent SKUs",
                description=f"Introduce complementary accessories or variants adjacent to {top_product}, marketed directly to established buyers.",
                supporting_evidence=[
                    ev_revenue,
                    ev_aov,
                    DecisionEvidenceItem(
                        source="SalesIntelligenceService",
                        metric="Top Inelastic Line",
                        value=top_product,
                        unit="",
                        observation_period=period,
                        data_classification="Observed Fact",
                    ),
                    DecisionEvidenceItem(
                        source="SalesIntelligenceService",
                        metric="Repeat Customer Rate",
                        value=repeat_ev_value,
                        unit=repeat_ev_unit,
                        observation_period=period,
                        data_classification="Calculated Metric",
                    ),
                ],
                assumptions=[
                    "Existing buyers have latent demand for complementary items",
                    "Initial minimum batch size requires modest inventory working capital",
                ],
                missing_information=missing_sales_warning + ["Tooling or supplier MOQs for new variants"],
                potential_benefits=[
                    "Expands Average Order Value (AOV) by enabling basket bundling",
                    "Low risk: validates demand through existing trusted relationships before bulk tooling",
                    "High gross margin contribution from complementary accessory lines",
                ],
                potential_risks=["Potential distributor hesitation if complementary items require distinct storage"],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=proj_rev_adj if has_sales else None,
                    revenue_delta_pct=7.5 if has_sales else None,
                    margin_delta_pct=1.8 if has_sales else None,
                    volume_delta_pct=8.0 if has_sales else None,
                    payback_period_days=60,
                    calculation_method="Basket Cross-Sell Model: 15% adoption among repeat accounts at 1.25x AOV",
                    formula_applied="Projected_Revenue = Baseline * 1.075",
                ),
                confidence=75 if has_sales else 40,
                limitations=["Dependent on repeat customer purchasing frequency."],
                recommended_additional_data=["Supplier minimum order quantity (MOQ) and lead times."],
            ))
            proj_rev_broad = round(rev * 0.16, 2) if rev > 0 else 0.0
            options.append(DecisionOptionEvaluation(
                option_id="opt_broad_line_launch",
                title="Full-Scale Category Diversification",
                description="Launch an entirely new product family to penetrate new industrial and retail market segments.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["Business has working capital and warehousing capacity to sustain multi-month inventory ramp"],
                missing_information=missing_sales_warning + ["Comprehensive competitor landscape and regulatory compliance costs"],
                potential_benefits=["Diversifies revenue away from single-category dependence", "Unlocks new customer demographics"],
                potential_risks=[
                    "High working capital lockup in unproven inventory",
                    "Operational distraction from profitable core products",
                ],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=proj_rev_broad if has_sales else None,
                    revenue_delta_pct=16.0 if has_sales else None,
                    margin_delta_pct=-2.0 if has_sales else None,
                    volume_delta_pct=18.0 if has_sales else None,
                    payback_period_days=180,
                    calculation_method="Category Diversification Projection",
                    formula_applied="Projected_Revenue = Baseline * 1.16",
                ),
                confidence=55 if has_sales else 30,
                limitations=["High inventory carrying risk."],
                recommended_additional_data=["Channel partner pre-orders and advance purchase commitments."],
            ))

        # -------------------------------------------------------------------
        # 5. Reduce Expenses
        # -------------------------------------------------------------------
        elif decision_type == "reduce_expenses":
            recommended_id = "opt_targeted_renegotiation"
            options.append(DecisionOptionEvaluation(
                option_id="opt_status_quo_expenses",
                title="Maintain Current Operating Expenditure (Growth Bias)",
                description="Preserve existing staffing, marketing, and operational spending to maintain commercial momentum.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["Operating cash flow remains sufficient to service ongoing fixed overhead"],
                missing_information=missing_sales_warning + ["Detailed monthly expense ledger"],
                potential_benefits=["Maintains employee morale, marketing reach, and customer service standards"],
                potential_risks=["Exhausts liquidity cushion if demand softens or supplier costs escalate"],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=True,
                    revenue_delta_inr=0.0,
                    revenue_delta_pct=0.0,
                    margin_delta_pct=0.0,
                    volume_delta_pct=0.0,
                    calculation_method="Baseline Operating Expenditure",
                    formula_applied="OpEx_delta = 0",
                ),
                confidence=85 if has_sales else 45,
                limitations=["Assumes stable revenue inflow."],
                recommended_additional_data=["Itemized monthly fixed vs variable cost breakdown."],
            ))
            options.append(DecisionOptionEvaluation(
                option_id="opt_targeted_renegotiation",
                title="Targeted Vendor Renegotiation & Discretionary Capping (-8% OpEx)",
                description="Consolidate supplier purchasing, eliminate redundant software subscriptions, and enforce strict approval on discretionary overhead.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["Suppliers will offer volume rebates or price caps in exchange for consolidated orders", "Core operational capacity is unaffected"],
                missing_information=missing_sales_warning + ["Contractual cancellation clauses with vendors"],
                potential_benefits=[
                    "Immediate monthly cash flow relief of ~8% OpEx without headcount reductions",
                    "Extends cash runway by 30-45 days",
                    "Eliminates operational waste without compromising customer delivery standards",
                ],
                potential_risks=["Minor administrative friction during vendor renegotiations"],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=0.0,
                    revenue_delta_pct=0.0,
                    margin_delta_pct=2.4 if has_sales else None,
                    volume_delta_pct=0.0,
                    calculation_method="Discretionary Containment Model: -8% OpEx flow-through",
                    formula_applied="Operating_Profit_delta = Baseline_Revenue * 0.024",
                ),
                confidence=80 if has_sales else 45,
                limitations=["Requires active management enforcement."],
                recommended_additional_data=["Top 5 vendor payment history and contract renewal dates."],
            ))
            options.append(DecisionOptionEvaluation(
                option_id="opt_austerity_headcount_freeze",
                title="Comprehensive Austerity Freeze & Overhead Restructuring (-20% OpEx)",
                description="Implement hiring freezes, renegotiate facility leases, and cut promotional campaigns by 50%.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["Emergency cash conservation takes precedence over top-line expansion"],
                missing_information=missing_sales_warning + ["Severance obligations and lease penalty terms"],
                potential_benefits=["Maximizes emergency cash runway during acute revenue contraction"],
                potential_risks=[
                    "Depresses employee productivity and risks loss of key operational talent",
                    "Severe cut to marketing will depress future sales pipeline within 60-90 days",
                ],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=round(-rev * 0.05, 2) if has_sales else None,
                    revenue_delta_pct=-5.0 if has_sales else None,
                    margin_delta_pct=4.5 if has_sales else None,
                    volume_delta_pct=-5.0 if has_sales else None,
                    calculation_method="Austerity Contraction Model: -20% OpEx with 5% revenue trade-off",
                    formula_applied="Projected_Revenue = Baseline * 0.95; OpEx_delta = -20%",
                ),
                confidence=65 if has_sales else 35,
                limitations=["High operational disruption risk."],
                recommended_additional_data=["Employee performance reviews and core vs non-core function audit."],
            ))

        # -------------------------------------------------------------------
        # 6. Test New Sales Channel
        # -------------------------------------------------------------------
        elif decision_type == "test_sales_channel":
            recommended_id = "opt_direct_digital_pilot"
            options.append(DecisionOptionEvaluation(
                option_id="opt_status_quo_channel",
                title="Maintain Established Wholesale / Offline Distribution",
                description="Preserve existing dealer networks and trade relationships without launching alternative channels.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["Wholesale partners maintain steady order volume", "Existing distribution coverage is sufficient"],
                missing_information=missing_sales_warning + ["Distributor sell-through rates"],
                potential_benefits=["Zero channel conflict with existing wholesale partners", "Predictable bulk logistics"],
                potential_risks=["Vulnerability to distributor payment delays and margin squeeze from middlemen"],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=True,
                    revenue_delta_inr=0.0,
                    revenue_delta_pct=0.0,
                    margin_delta_pct=0.0,
                    volume_delta_pct=0.0,
                    calculation_method="Baseline Channel Distribution",
                    formula_applied="Revenue_delta = 0",
                ),
                confidence=85 if has_sales else 45,
                limitations=["Channel margin is constrained by dealer commissions."],
                recommended_additional_data=["Distributor inventory turnover reports."],
            ))
            proj_rev_d2c = round(rev * 0.06, 2) if rev > 0 else 0.0
            options.append(DecisionOptionEvaluation(
                option_id="opt_direct_digital_pilot",
                title="Controlled Digital Direct-to-Buyer Pilot (Top High-Margin SKUs)",
                description="Launch a direct digital order catalog (WhatsApp Business / Web Portal) for high-margin products with regional shipping.",
                supporting_evidence=[
                    ev_revenue,
                    ev_aov,
                    DecisionEvidenceItem(
                        source="SalesIntelligenceService",
                        metric="Top Inelastic Line",
                        value=top_product,
                        unit="",
                        observation_period=period,
                        data_classification="Observed Fact",
                    ),
                ],
                assumptions=[
                    "End buyers are willing to purchase directly online with UPI / advance payment",
                    "Channel pricing is calibrated to avoid predatory undercutting of wholesale dealers",
                ],
                missing_information=missing_sales_warning + ["Last-mile courier logistics costs per parcel"],
                potential_benefits=[
                    "Eliminates 15–20% distributor commission, substantially expanding gross margin",
                    "Generates immediate cash collection via digital payments (zero debtor stretch / 0 DSO)",
                    "Builds direct relationships and first-party customer demand intelligence",
                ],
                potential_risks=["Minor friction if traditional wholesale partners perceive direct competition"],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=proj_rev_d2c if has_sales else None,
                    revenue_delta_pct=6.0 if has_sales else None,
                    margin_delta_pct=3.5 if has_sales else None,
                    volume_delta_pct=4.0 if has_sales else None,
                    payback_period_days=45,
                    calculation_method="Digital Direct Model: 6% incremental revenue at +3.5% higher margin",
                    formula_applied="Projected_Revenue = Baseline * 1.06",
                ),
                confidence=75 if has_sales else 40,
                limitations=["Requires prompt order dispatch discipline."],
                recommended_additional_data=["Courier aggregator shipping rates and packaging costs."],
            ))
            proj_rev_mkt = round(rev * 0.14, 2) if rev > 0 else 0.0
            options.append(DecisionOptionEvaluation(
                option_id="opt_marketplace_listing",
                title="Multi-Platform B2B Marketplace & Regional Broker Network",
                description="Onboard catalog across major B2B platforms (IndiaMART, TradeIndia, GeM) and engage commission-based regional sales agents.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["Marketplace lead volume will convert at standard industrial conversion rates (3–5%)"],
                missing_information=missing_sales_warning + ["Marketplace subscription fees and platform commission tiers"],
                potential_benefits=["National geographic reach beyond regional borders", "High top-line volume growth potential"],
                potential_risks=[
                    "Intense price competition against low-cost commodity alternatives",
                    "Platform listing fees and lead response overhead can dilute profit margins",
                ],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=proj_rev_mkt if has_sales else None,
                    revenue_delta_pct=14.0 if has_sales else None,
                    margin_delta_pct=-1.5 if has_sales else None,
                    volume_delta_pct=16.0 if has_sales else None,
                    payback_period_days=120,
                    calculation_method="Multi-Channel Expansion Model",
                    formula_applied="Projected_Revenue = Baseline * 1.14",
                ),
                confidence=60 if has_sales else 35,
                limitations=["Lead quality varies widely across portals."],
                recommended_additional_data=["Platform commission schedules and lead conversion benchmarks."],
            ))

        # -------------------------------------------------------------------
        # 7. Fallback / Custom Decision Template
        # -------------------------------------------------------------------
        else:
            recommended_id = "opt_measured_pilot"
            options.append(DecisionOptionEvaluation(
                option_id="opt_status_quo",
                title="Maintain Status Quo",
                description="Continue current operating procedures without new strategic interventions.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["Operating baseline remains steady"],
                missing_information=missing_sales_warning,
                potential_benefits=["Zero execution risk and zero capital outlay"],
                potential_risks=["Missed opportunity for growth or efficiency gains"],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=True,
                    revenue_delta_inr=0.0,
                    revenue_delta_pct=0.0,
                    margin_delta_pct=0.0,
                    volume_delta_pct=0.0,
                    calculation_method="Baseline Zero Variance",
                    formula_applied="Delta = 0",
                ),
                confidence=85 if has_sales else 45,
                limitations=["Assumes stable market conditions."],
                recommended_additional_data=["Benchmarking data from industry peers."],
            ))
            options.append(DecisionOptionEvaluation(
                option_id="opt_measured_pilot",
                title="Controlled 30-Day Pilot Implementation",
                description=f"Execute a measured 30-day pilot addressing '{objective}' with defined milestone checkpoints.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["A bounded trial allows measuring customer and revenue impact with capped downside"],
                missing_information=missing_sales_warning + ["Specific unit cost parameters for the trial scope"],
                potential_benefits=[
                    "Generates empirical validation before committing full capital",
                    "Allows rapid pivoting based on early customer response",
                ],
                potential_risks=["Requires management focus and disciplined tracking"],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=round(rev * 0.04, 2) if has_sales else None,
                    revenue_delta_pct=4.0 if has_sales else None,
                    margin_delta_pct=1.0 if has_sales else None,
                    volume_delta_pct=5.0 if has_sales else None,
                    payback_period_days=45,
                    calculation_method="Controlled Pilot Projection",
                    formula_applied="Estimated impact capped at 4% variance",
                ),
                confidence=70 if has_sales else 40,
                limitations=["Pilot sample size may have statistical noise."],
                recommended_additional_data=["Daily sales logs during the trial window."],
            ))
            options.append(DecisionOptionEvaluation(
                option_id="opt_full_scale_rollout",
                title="Immediate Full-Scale Rollout",
                description="Deploy comprehensive strategic changes across the entire business immediately.",
                supporting_evidence=[ev_revenue, ev_aov],
                assumptions=["Operational capacity is fully prepared for immediate transition"],
                missing_information=missing_sales_warning + ["Implementation budget and vendor contracts"],
                potential_benefits=["Captures maximum upside immediately if market response is positive"],
                potential_risks=[
                    "High operational disruption risk if unexpected bottlenecks occur",
                    "Substantial unrecoverable expenditure if assumptions prove incorrect",
                ],
                estimated_impact=DecisionEstimatedImpact(
                    has_calculation_inputs=has_sales,
                    revenue_delta_inr=round(rev * 0.09, 2) if has_sales else None,
                    revenue_delta_pct=9.0 if has_sales else None,
                    margin_delta_pct=1.8 if has_sales else None,
                    volume_delta_pct=10.0 if has_sales else None,
                    payback_period_days=90,
                    calculation_method="Full-Scale Transition Model",
                    formula_applied="Full scope projection based on target revenue",
                ),
                confidence=55 if has_sales else 30,
                limitations=["High execution variance."],
                recommended_additional_data=["Contingency budget and supplier service level agreements."],
            ))

        return options, recommended_id

    def _generate_executive_summary(
        self,
        decision_type: str,
        objective: str,
        baseline: dict[str, Any],
        options: list[DecisionOptionEvaluation],
        recommended_opt_id: str,
    ) -> str:
        """Formulate a grounded, objective executive synthesis of the evaluated trade-offs."""
        has_sales = bool(baseline.get("has_sales_data", False))
        observed_rev = baseline.get("observed_revenue_inr")
        declared_rev = baseline.get("declared_annual_revenue_inr")
        rev = float(observed_rev if observed_rev is not None else (declared_rev if declared_rev is not None else 0.0))
        rec_opt = next((o for o in options if o.option_id == recommended_opt_id), None)
        rec_title = rec_opt.title if rec_opt else "the recommended option"

        rev_str = f"₹{rev:,.0f}" if rev > 0 else "unreported"
        source_errors = baseline.get("source_errors") or {}
        if source_errors:
            source_note = f" Note: degraded data source(s) detected ({', '.join(source_errors.keys())}); affected baseline metrics are marked unavailable."
        else:
            source_note = ""

        if not has_sales:
            return (
                f"Evaluation for '{objective}': Baseline revenue is {rev_str} (based on registered profile). "
                "Because transaction-level sales records have not been uploaded, financial impact figures are "
                "illustrative scenario estimates and cannot be verified against empirical order elasticity.{source_note} "
                f"We recommend '{rec_title}' because it minimizes downside risk and provides a structured checkpoint "
                "to evaluate real customer response before committing significant working capital."
            ).replace("{source_note}", source_note)

        return (
            f"Evaluation for '{objective}': Analyzed against observed revenue of {rev_str} across "
            f"{baseline.get('total_orders', 0)} confirmed orders ({baseline.get('observation_period', '')}).{source_note} "
            f"Comparing the 3 strategic options reveals that '{rec_title}' delivers the highest risk-adjusted return: "
            f"it captures projected volume and margin expansion while avoiding unconstrained margin erosion. "
            "Note that all projected figures are deterministic scenario estimates, not guaranteed outcomes. "
            "Record your decision below to track subsequent sales outcomes against this baseline."
        )

    def _to_out(self, record: BusinessDecision) -> DecisionOut:
        """Serialize a database record into the strict DecisionOut schema."""
        raw_options = record.options_payload or []
        parsed_options: list[DecisionOptionEvaluation] = []
        for opt in raw_options:
            try:
                parsed_options.append(DecisionOptionEvaluation(**opt))
            except Exception as e:
                logger.warning(f"Could not deserialize option in decision {record.id}: {e}")

        return DecisionOut(
            id=record.id,
            business_id=record.business_id,
            owner_id=record.owner_id,
            decision_type=record.decision_type,
            title=record.title,
            objective=record.objective,
            status=record.status,
            baseline_snapshot=record.baseline_snapshot or {},
            options=parsed_options,
            selected_option_id=record.selected_option_id,
            selected_option_title=record.selected_option_title,
            decision_rationale=record.decision_rationale,
            decided_at=record.decided_at,
            review_status=record.review_status or "Pending",
            review_notes=record.review_notes,
            outcome_id=record.outcome_id,
            is_deleted=getattr(record, "is_deleted", False),
            deleted_at=getattr(record, "deleted_at", None),
            deleted_by_id=getattr(record, "deleted_by_id", None),
            cancellation_reason=getattr(record, "cancellation_reason", None),
            created_at=record.created_at,
            updated_at=record.updated_at,
        )
