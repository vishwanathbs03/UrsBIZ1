"""High-level service coordinating Sales Ingestion and Intelligence (Phase 3 & Phase 5 Resilience)."""

from __future__ import annotations

from datetime import date
import hashlib
from typing import Any, Optional
import pandas as pd
from sqlalchemy.orm import Session

from app.repositories.sales_repository import SalesRepository
from app.schemas.sales import (
    ALLOWED_DATE_FORMATS,
    ColumnMapping,
    CustomerInsightsResponse,
    DataQualitySummary,
    FilePreviewResponse,
    ProductInsightsResponse,
    SalesSummaryResponse,
    SalesTimeSeriesResponse,
    SalesUploadListItem,
    SalesUploadResponse,
)
from app.services.sales.column_detector import detect_columns, detect_mapping_conflicts
from app.services.sales.parser import (
    generate_file_preview,
    read_sales_dataframe,
    validate_file_metadata,
)
from app.services.sales.quality_engine import (
    inspect_date_column,
    validate_and_process_sales_data,
)
from app.services.resilience.idempotency_service import IdempotencyService


class SalesService:
    """Service facade for Sales Ingestion and Descriptive Intelligence."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = SalesRepository(db)

    def preview_upload(
        self,
        filename: str,
        file_bytes: bytes,
        *,
        transaction_date_col: Optional[str] = None,
        date_format: str = "AUTO",
    ) -> FilePreviewResponse:
        """Parse file and return preview of headers, candidate mappings, date samples, and warnings."""
        df, preview_meta = generate_file_preview(filename, file_bytes)
        headers = preview_meta["detected_headers"]
        suggested_mapping, confidence_scores = detect_columns(headers)
        if transaction_date_col and transaction_date_col in headers:
            suggested_mapping["transaction_date"] = transaction_date_col

        mapping_conflicts = detect_mapping_conflicts(headers, suggested_mapping)
        selected_date_col = suggested_mapping.get("transaction_date")
        fmt_pref = (date_format or "AUTO").strip().upper()
        if fmt_pref not in ALLOWED_DATE_FORMATS:
            fmt_pref = "AUTO"

        detected_date_format, date_format_required, date_preview_samples = inspect_date_column(
            df, selected_date_col, date_format=fmt_pref
        )

        return FilePreviewResponse(
            filename=preview_meta["filename"],
            file_format=preview_meta["file_format"],
            file_size_bytes=preview_meta["file_size_bytes"],
            total_rows_estimate=preview_meta["total_rows_estimate"],
            detected_headers=headers,
            suggested_mapping=suggested_mapping,
            sample_rows=preview_meta["sample_rows"],
            confidence_scores=confidence_scores,
            file_hash=preview_meta.get("file_hash", ""),
            source_row_numbers=preview_meta.get("source_row_numbers", []),
            malformed_rows=preview_meta.get("malformed_rows", []),
            structural_warnings=preview_meta.get("structural_warnings", []),
            ambiguous_headers=preview_meta.get("ambiguous_headers", []),
            mapping_conflicts=mapping_conflicts,
            detected_date_format=detected_date_format,
            date_format_required=date_format_required,
            date_preview_samples=date_preview_samples,
        )

    def confirm_and_ingest(
        self,
        business_id: int,
        filename: str,
        file_bytes: bytes,
        mapping: ColumnMapping,
        idempotency_key: Optional[str] = None,
        actor_user_id: Optional[int] = None,
    ) -> SalesUploadResponse:
        """Execute full validation on confirmed mapping, persist transactions & audit atomically."""
        idempotency_svc = IdempotencyService(self.db)
        if idempotency_key:
            req_hash = idempotency_svc.compute_request_hash(
                filename, file_bytes, mapping.model_dump()
            )
            is_replay, cached_payload = idempotency_svc.acquire_lock(
                business_id=business_id,
                idempotency_key=idempotency_key,
                operation_type="sales_upload",
                request_hash=req_hash,
            )
            if is_replay and cached_payload:
                return SalesUploadResponse(**cached_payload)

        try:
            file_format = validate_file_metadata(filename, file_bytes)
            actual_file_hash = hashlib.sha256(file_bytes).hexdigest()
            if mapping.preview_hash and mapping.preview_hash != actual_file_hash:
                raise ValueError(
                    "Uploaded file changed after preview; run a fresh preview before confirming import."
                )

            df = read_sales_dataframe(file_bytes, file_format)

            required_cols = [
                mapping.transaction_date,
                mapping.product_name,
                mapping.quantity,
                mapping.unit_price,
            ]
            missing_in_df = [c for c in required_cols if c not in df.columns]
            if missing_in_df:
                raise ValueError(
                    f"Required column(s) {missing_in_df} not found in uploaded file headers {list(df.columns)}."
                )

            optional_cols = [
                col
                for col in (
                    mapping.customer_name,
                    mapping.customer_id,
                    mapping.product_id,
                    mapping.total_amount,
                    mapping.invoice_id,
                    mapping.line_item_id,
                )
                if col
            ]
            missing_opt = [c for c in optional_cols if c not in df.columns]
            if missing_opt:
                raise ValueError(
                    f"Mapped optional column(s) {missing_opt} not found in uploaded file headers {list(df.columns)}."
                )

            existing_fps, existing_slots = self.repo.get_transaction_identity_index(
                business_id
            )
            valid_rows, quality_summary = validate_and_process_sales_data(
                df,
                mapping,
                existing_fingerprints=existing_fps,
                business_id=business_id,
                existing_revision_slots=existing_slots,
            )

            if len(valid_rows) == 0:
                upload_status = "failed"
            elif quality_summary.rejected_rows > 0 or quality_summary.held_rows > 0:
                upload_status = "partial_success"
            else:
                upload_status = "processed"

            is_complete_batch = (
                upload_status == "processed"
                and quality_summary.rejected_rows == 0
                and quality_summary.held_rows == 0
            )
            completeness_warning = None
            if not is_complete_batch:
                completeness_warning = (
                    f"Incomplete batch: {quality_summary.accepted_rows} accepted, "
                    f"{quality_summary.held_rows} held for review, "
                    f"{quality_summary.rejected_rows} rejected out of {len(df)} source row(s). "
                    "Do not treat partial totals as a complete period summary until resolved."
                )

            # Atomic transaction boundary: SalesUpload + SalesTransaction rows +
            # Quality Audit + Idempotency cache commit together or roll back cleanly.
            audit_meta = quality_summary.model_dump()
            audit_meta["actor_user_id"] = actor_user_id
            audit_meta["operation"] = "sales_upload"
            audit_meta["original_reference"] = filename
            audit_meta["version"] = mapping.mapping_version
            audit_meta["file_hash"] = actual_file_hash
            audit_meta["date_format"] = mapping.date_format
            audit_meta["source_system"] = mapping.source_system
            audit_meta["currency"] = mapping.currency
            audit_meta["is_complete_batch"] = is_complete_batch
            audit_meta["ambiguous_headers"] = list(df.attrs.get("ambiguous_headers", []))

            stored_mapping = mapping.model_dump()
            stored_mapping["file_hash"] = actual_file_hash

            upload = self.repo.create_upload(
                business_id=business_id,
                filename=filename,
                file_format=file_format,
                file_size_bytes=len(file_bytes),
                row_count=len(df),
                valid_row_count=len(valid_rows),
                invalid_row_count=quality_summary.invalid_rows,
                status=upload_status,
                column_mapping=stored_mapping,
                quality_summary=audit_meta,
                commit=False,
            )

            if valid_rows:
                self.repo.bulk_insert_transactions(
                    upload_id=upload.id,
                    business_id=business_id,
                    rows=valid_rows,
                    commit=False,
                )

            response = SalesUploadResponse(
                upload_id=upload.id,
                business_id=business_id,
                filename=upload.filename,
                file_format=upload.file_format,
                status=upload.status,
                row_count=upload.row_count,
                valid_row_count=upload.valid_row_count,
                invalid_row_count=upload.invalid_row_count,
                quality_summary=quality_summary,
                is_complete_batch=is_complete_batch,
                completeness_warning=completeness_warning,
                mapping_version=mapping.mapping_version,
                date_format=mapping.date_format,
                file_hash=actual_file_hash,
            )

            if idempotency_key:
                idempotency_svc.record_success(
                    business_id, idempotency_key, response, commit=False
                )

            self.db.commit()
            return response
        except Exception as exc:
            self.db.rollback()
            if idempotency_key:
                idempotency_svc.record_failure(business_id, idempotency_key, str(exc))
            raise

    def get_summary(self, business_id: int) -> SalesSummaryResponse:
        """Fetch sales summary metrics for the business."""
        data = self.repo.get_sales_summary(business_id)
        return SalesSummaryResponse(**data)

    def get_customer_insights(
        self,
        business_id: int,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> CustomerInsightsResponse:
        """Fetch customer metrics, retention, and declining account analysis."""
        data = self.repo.get_customer_insights(
            business_id, start_date=start_date, end_date=end_date
        )
        return CustomerInsightsResponse(**data)

    def get_product_insights(self, business_id: int) -> ProductInsightsResponse:
        """Fetch product intelligence, separating revenue from volume rankings."""
        data = self.repo.get_product_insights(business_id)
        return ProductInsightsResponse(**data)

    def get_time_series(
        self, business_id: int, granularity: str = "monthly"
    ) -> SalesTimeSeriesResponse:
        """Fetch historical time-based sales trends."""
        data = self.repo.get_time_series(business_id, granularity)
        return SalesTimeSeriesResponse(**data)

    def list_uploads(self, business_id: int) -> list[SalesUploadListItem]:
        """List historical uploads for audit trail."""
        uploads = self.repo.get_uploads_for_business(business_id)
        return [
            SalesUploadListItem(
                id=u.id,
                filename=u.filename,
                file_format=u.file_format,
                file_size_bytes=u.file_size_bytes,
                row_count=u.row_count,
                valid_row_count=u.valid_row_count,
                invalid_row_count=u.invalid_row_count,
                status=u.status,
                quality_score=(
                    u.quality_summary.get("quality_score", 0.0)
                    if u.quality_summary
                    else 0.0
                ),
                created_at=u.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            )
            for u in uploads
        ]

    def delete_upload(self, upload_id: int, business_id: int) -> bool:
        """Delete an upload event and its associated transactions."""
        return self.repo.delete_upload_for_business(upload_id, business_id)
