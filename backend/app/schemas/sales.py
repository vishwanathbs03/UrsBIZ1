"""Pydantic schemas for Sales Ingestion and Sales Intelligence (Phase 3)."""

from __future__ import annotations

from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, model_validator


ALLOWED_DATE_FORMATS = ("AUTO", "DD/MM/YYYY", "MM/DD/YYYY", "YYYY-MM-DD")


class ColumnMapping(BaseModel):
    """Mapping of required and optional conceptual fields to file headers."""

    transaction_date: str = Field(..., description="Column containing transaction/order date")
    product_name: str = Field(..., description="Column containing product/item description or name")
    quantity: str = Field(..., description="Column containing units sold/quantity")
    unit_price: str = Field(..., description="Column containing price per unit")
    customer_name: Optional[str] = Field(None, description="Column containing customer or client name")
    customer_id: Optional[str] = Field(None, description="Column containing customer ID/code")
    product_id: Optional[str] = Field(None, description="Column containing SKU/item code")
    total_amount: Optional[str] = Field(None, description="Column containing gross revenue/total line item amount")
    invoice_id: Optional[str] = Field(None, description="Column containing invoice/bill number")
    line_item_id: Optional[str] = Field(None, description="Column containing stable line item ID/sequence")
    date_format: Literal["AUTO", "DD/MM/YYYY", "MM/DD/YYYY", "YYYY-MM-DD"] = Field(
        "AUTO",
        description="Explicit source date convention (AUTO requires unambiguous ISO/month names or explicit format selection)",
    )
    source_system: str = Field(
        "file_upload",
        description="Origin label for provenance tracking and cross-source identity checks",
    )
    currency: str = Field("INR", description="Currency code for monetary amounts in this upload")
    preview_hash: Optional[str] = Field(
        None,
        description="SHA-256 fingerprint captured during preview to ensure fresh confirmation",
    )
    mapping_version: int = Field(1, ge=1, description="Confirmed mapping schema version")

    @model_validator(mode="after")
    def _normalize_and_validate_conflicts(self) -> "ColumnMapping":
        optional_cols = (
            "customer_name",
            "customer_id",
            "product_id",
            "total_amount",
            "invoice_id",
            "line_item_id",
        )
        for field_name in optional_cols:
            val = getattr(self, field_name)
            if isinstance(val, str):
                cleaned = val.strip()
                setattr(self, field_name, cleaned or None)

        self.transaction_date = self.transaction_date.strip()
        self.product_name = self.product_name.strip()
        self.quantity = self.quantity.strip()
        self.unit_price = self.unit_price.strip()
        self.source_system = (self.source_system or "file_upload").strip() or "file_upload"
        self.currency = (self.currency or "INR").strip().upper() or "INR"

        # Detect conflicting mappings where multiple distinct roles point to the same header.
        distinct_role_fields = (
            "transaction_date",
            "product_name",
            "quantity",
            "unit_price",
            "total_amount",
            "customer_name",
            "customer_id",
            "product_id",
            "invoice_id",
            "line_item_id",
        )
        seen_headers: dict[str, str] = {}
        conflicts: list[str] = []
        for field_name in distinct_role_fields:
            header = getattr(self, field_name)
            if not header:
                continue
            norm_header = header.strip().lower()
            if norm_header in seen_headers:
                prev_field = seen_headers[norm_header]
                conflicts.append(
                    f"Conflicting column mapping: header '{header}' cannot map to both '{prev_field}' and '{field_name}'."
                )
            else:
                seen_headers[norm_header] = field_name

        if conflicts:
            raise ValueError(" ".join(conflicts))
        return self


class DatePreviewItem(BaseModel):
    """Side-by-side raw vs parsed date sample shown before import confirmation."""

    row_index: int
    source_row: int
    raw_value: str
    parsed_iso: Optional[str] = None
    status: str  # parsed, ambiguous, invalid, empty
    interpretations: dict[str, str] = Field(default_factory=dict)


class FilePreviewResponse(BaseModel):
    """File inspection and candidate column mapping payload."""

    filename: str
    file_format: str
    file_size_bytes: int
    total_rows_estimate: int
    detected_headers: list[str]
    suggested_mapping: dict[str, Optional[str]]
    sample_rows: list[dict[str, Any]]
    confidence_scores: dict[str, float]
    file_hash: str = ""
    source_row_numbers: list[int] = Field(default_factory=list)
    malformed_rows: list[dict[str, Any]] = Field(default_factory=list)
    structural_warnings: list[str] = Field(default_factory=list)
    ambiguous_headers: list[str] = Field(default_factory=list)
    mapping_conflicts: list[str] = Field(default_factory=list)
    detected_date_format: str = "AUTO"
    date_format_required: bool = False
    date_preview_samples: list[DatePreviewItem] = Field(default_factory=list)


class QualityIssue(BaseModel):
    """Specific row-level data quality issue."""

    row_index: int
    issue_type: str  # missing_date, invalid_quantity, invalid_price, duplicate_transaction, calculated_revenue, credit_note_pending_review, etc.
    severity: str    # error (rejected), warning (flagged / held / calculated)
    message: str
    field: Optional[str] = None
    value: Optional[Any] = None
    source_row: Optional[int] = None
    source_file_line: Optional[int] = None


class HeldRecordItem(BaseModel):
    """Explicit visibility record for held rows (credit notes, uncertain matches, unconfirmed dates)."""

    row_index: int
    source_row: Optional[int] = None
    issue_type: str
    reason: str
    invoice_id: Optional[str] = None
    customer_name: Optional[str] = None
    product_name: Optional[str] = None
    total_amount: Optional[float] = None
    raw_date: Optional[str] = None


class DataQualitySummary(BaseModel):
    """Auditable data quality summary of an upload."""

    total_rows_received: int
    valid_rows: int
    invalid_rows: int
    flagged_rows: int
    accepted_rows: int = 0
    held_rows: int = 0
    rejected_rows: int = 0
    missing_dates: int = 0
    missing_customer_or_product: int = 0
    invalid_quantities: int = 0
    invalid_or_missing_prices: int = 0
    duplicate_transactions: int = 0
    calculated_revenues: int = 0
    formula_cells_neutralized: int = 0
    quality_score: float = Field(..., ge=0.0, le=100.0, description="Percentage of fully compliant rows")
    malformed_data_quality_pct: Optional[float] = Field(
        None,
        ge=0.0,
        le=100.0,
        description="Percentage of non-duplicate source rows that passed validation cleanly (excludes duplicate audit rows).",
    )
    non_duplicate_rows: int = 0
    malformed_quality_note: Optional[str] = None
    duplicate_handling_note: Optional[str] = None
    issues: list[QualityIssue] = Field(default_factory=list, description="Audit trail of quality issues")
    held_records: list[HeldRecordItem] = Field(default_factory=list, description="Held rows requiring manual review")
    reconciliation: dict[str, int] = Field(
        default_factory=dict,
        description="Non-overlapping reconciliation counts summing to total_rows_received",
    )


class SalesUploadConfirmRequest(BaseModel):
    """Request payload to parse and ingest confirmed sales data."""

    filename: str
    file_format: str
    column_mapping: ColumnMapping


class SalesUploadResponse(BaseModel):
    """Ingestion confirmation response."""

    upload_id: int
    business_id: int
    filename: str
    file_format: str
    status: str
    row_count: int
    valid_row_count: int
    invalid_row_count: int
    quality_summary: DataQualitySummary
    is_complete_batch: bool = True
    completeness_warning: Optional[str] = None
    mapping_version: int = 1
    date_format: str = "AUTO"
    file_hash: str = ""


class SalesUploadListItem(BaseModel):
    """Summary of a historical upload."""

    id: int
    filename: str
    file_format: str
    file_size_bytes: int
    row_count: int
    valid_row_count: int
    invalid_row_count: int
    status: str
    quality_score: float
    created_at: str


class SalesSummaryResponse(BaseModel):
    """High-level summary of active business's historical sales data."""

    has_sales_data: bool
    total_transactions: int
    total_revenue: float
    total_quantity: float
    unique_customers: int
    unique_products: int
    first_transaction_date: Optional[str] = None
    latest_transaction_date: Optional[str] = None
    date_range_days: int = 0
    elapsed_days: int = 0
    inclusive_calendar_days: int = 0
    latest_upload_id: Optional[int] = None
    latest_upload_filename: Optional[str] = None
    duplicate_transactions_excluded: int = 0
    incomplete_upload_count: int = 0
    held_or_rejected_rows_count: int = 0
    completeness_notice: Optional[str] = None


class CustomerMetricItem(BaseModel):
    """Individual customer performance metrics."""

    customer_name: str
    customer_id: Optional[str] = None
    total_revenue: float
    total_orders: int
    distinct_invoices: int = 0
    line_items_count: int = 0
    total_units: float = 0.0
    first_purchase_date: str
    latest_purchase_date: str
    average_order_value: float
    invoice_aov: Optional[float] = None
    average_line_value: float = 0.0
    order_basis: str = "distinct_invoices"
    is_repeat: bool
    status: str  # Active, Declining, New


class CustomerInsightsResponse(BaseModel):
    """Customer purchasing insights and retention analysis."""

    total_customers: int
    eligible_buyers: int = 0
    new_customers: int
    repeat_customers: int
    repeat_rate_pct: Optional[float] = None
    repeat_rate_unavailable_reason: Optional[str] = None
    order_identity_warning: Optional[str] = None
    total_revenue: float = 0.0
    average_order_value: float
    purchase_frequency: float
    distinct_invoices: int = 0
    total_line_items: int = 0
    total_units_sold: float = 0.0
    invoice_aov: Optional[float] = None
    average_line_value: float = 0.0
    uninvoiced_line_count: int = 0
    uninvoiced_revenue: float = 0.0
    anonymous_walkin_transactions: int = 0
    anonymous_walkin_revenue: float = 0.0
    order_basis: str = "distinct_invoices"
    period_start: Optional[str] = None
    period_end: Optional[str] = None
    top_customers_by_revenue: list[CustomerMetricItem]
    declining_customers: list[CustomerMetricItem]
    history_span_days: int
    declining_threshold_days: int = 60
    dataset_reference_date: Optional[str] = Field(
        None,
        description="Latest transaction date in the dataset used as the anchor for calculating customer inactivity.",
    )
    inactivity_definition: str = (
        "Customer is considered 'Declining' if no transaction was recorded in the last 60 days "
        "relative to the dataset reference date, provided the business has at least 90 days of overall sales history."
    )


class ProductMetricItem(BaseModel):
    """Individual product performance metrics."""

    product_name: str
    product_id: Optional[str] = None
    total_revenue: float
    total_quantity_sold: float
    average_unit_price: float
    total_transactions: int
    first_sale_date: str
    latest_sale_date: str
    trend: str  # Increasing, Stable, Decreasing, Insufficient History
    quantity_delta_pct: Optional[float] = None


class ProductInsightsResponse(BaseModel):
    """Product sales insights distinguishing volume from revenue."""

    total_products: int
    total_quantity_sold: float
    top_products_by_revenue: list[ProductMetricItem]
    fast_moving_products_by_volume: list[ProductMetricItem]
    increasing_sales_products: list[ProductMetricItem]
    decreasing_sales_products: list[ProductMetricItem]
    insufficient_history_products: list[ProductMetricItem]


class TimeSeriesPoint(BaseModel):
    """Data point in a sales time series."""

    period: str
    revenue: float
    quantity: float
    transaction_count: int
    unique_customers: int
    has_data: bool  # True if real transactions exist, False if interval was empty


class SalesTimeSeriesResponse(BaseModel):
    """Time-based sales aggregations."""

    granularity: str  # monthly, weekly, daily
    points: list[TimeSeriesPoint]
    total_periods: int
    active_periods: int
    start_date: Optional[str] = None
    end_date: Optional[str] = None
