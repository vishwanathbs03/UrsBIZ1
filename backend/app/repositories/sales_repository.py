"""Repository for Sales Ingestion and Transaction Aggregations (Phase 3)."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, time, timezone
from typing import Any, Optional
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.models.sales import SalesTransaction, SalesUpload
from app.services.sales.identity import (
    build_sales_identities,
    indian_fiscal_year,
    normalize_token,
    parse_invoice_series_and_number,
)


class SalesRepository:
    """Encapsulates data access and deterministic aggregations for sales transactions."""

    def __init__(self, db: Session) -> None:
        self.db = db

    # =========================================================================
    # Upload Lifecycle
    # =========================================================================

    def create_upload(
        self,
        business_id: int,
        filename: str,
        file_format: str,
        file_size_bytes: int,
        row_count: int,
        valid_row_count: int,
        invalid_row_count: int,
        status: str,
        column_mapping: dict[str, Any] | None,
        quality_summary: dict[str, Any] | None,
        error_message: str | None = None,
        commit: bool = True,
    ) -> SalesUpload:
        """Create and persist (or flush within outer atomic transaction) a SalesUpload record."""
        upload = SalesUpload(
            business_id=business_id,
            filename=filename,
            file_format=file_format,
            file_size_bytes=file_size_bytes,
            row_count=row_count,
            valid_row_count=valid_row_count,
            invalid_row_count=invalid_row_count,
            status=status,
            column_mapping=column_mapping,
            quality_summary=quality_summary,
            error_message=error_message,
        )
        self.db.add(upload)
        if commit:
            self.db.commit()
            self.db.refresh(upload)
        else:
            self.db.flush()
        return upload

    def bulk_insert_transactions(
        self,
        upload_id: int,
        business_id: int,
        rows: list[dict[str, Any]],
        commit: bool = True,
    ) -> int:
        """Insert normalized transactions in bulk for an upload."""
        if not rows:
            return 0

        transactions = [
            SalesTransaction(
                upload_id=upload_id,
                business_id=business_id,
                transaction_date=r["transaction_date"],
                invoice_id=r.get("invoice_id"),
                customer_id=r.get("customer_id"),
                customer_name=r.get("customer_name"),
                product_id=r.get("product_id"),
                product_name=r["product_name"],
                quantity=float(r["quantity"]),
                unit_price=float(r["unit_price"]),
                total_amount=float(r["total_amount"]),
                line_item_id=r.get("line_item_id"),
                is_duplicate=bool(r.get("is_duplicate", False)),
            )
            for r in rows
        ]
        self.db.add_all(transactions)
        if commit:
            self.db.commit()
        else:
            self.db.flush()
        return len(transactions)

    def get_uploads_for_business(self, business_id: int) -> list[SalesUpload]:
        """Fetch all upload records for a business in reverse chronological order."""
        stmt = (
            select(SalesUpload)
            .where(SalesUpload.business_id == business_id)
            .order_by(desc(SalesUpload.created_at))
        )
        return list(self.db.scalars(stmt).all())

    def get_upload_by_id_for_business(
        self, upload_id: int, business_id: int
    ) -> Optional[SalesUpload]:
        """Fetch a specific upload for a business enforcing tenant isolation."""
        stmt = select(SalesUpload).where(
            SalesUpload.id == upload_id,
            SalesUpload.business_id == business_id,
        )
        return self.db.scalars(stmt).first()

    def delete_upload_for_business(self, upload_id: int, business_id: int) -> bool:
        """Delete an upload and cascade-delete its transactions."""
        upload = self.get_upload_by_id_for_business(upload_id, business_id)
        if not upload:
            return False
        self.db.delete(upload)
        self.db.commit()
        return True

    def get_transaction_identity_index(
        self, business_id: int
    ) -> tuple[set[tuple], dict[tuple, dict[str, Any]]]:
        """Build unified exact-duplicate fingerprints and invoice revision slot map for a business."""
        uploads = (
            self.db.query(SalesUpload.id, SalesUpload.column_mapping)
            .filter(SalesUpload.business_id == business_id)
            .all()
        )
        source_by_upload: dict[int, str] = {}
        for up_id, col_map in uploads:
            src = "file_upload"
            if isinstance(col_map, dict) and col_map.get("source_system"):
                src = str(col_map["source_system"])
            source_by_upload[up_id] = src

        txns = (
            self.db.query(
                SalesTransaction.upload_id,
                SalesTransaction.transaction_date,
                SalesTransaction.invoice_id,
                SalesTransaction.product_id,
                SalesTransaction.product_name,
                SalesTransaction.customer_name,
                SalesTransaction.customer_id,
                SalesTransaction.line_item_id,
                SalesTransaction.quantity,
                SalesTransaction.total_amount,
            )
            .filter(SalesTransaction.business_id == business_id)
            .all()
        )

        exact_fps: set[tuple] = set()
        slots: dict[tuple, dict[str, Any]] = {}
        for t in txns:
            src = source_by_upload.get(t.upload_id, "file_upload")
            exact_fp, slot_key = build_sales_identities(
                business_id=business_id,
                source_system=src,
                transaction_date=t.transaction_date,
                invoice_id=t.invoice_id,
                product_name=t.product_name,
                quantity=t.quantity,
                total_amount=t.total_amount,
                customer_name=t.customer_name,
                customer_id=t.customer_id,
                product_id=t.product_id,
                line_item_id=t.line_item_id,
            )
            exact_fps.add(exact_fp)
            if slot_key is not None:
                slots[slot_key] = {
                    "quantity": round(float(t.quantity), 4),
                    "total_amount": round(float(t.total_amount), 2),
                    "date": t.transaction_date.strftime("%Y-%m-%d"),
                }
        return exact_fps, slots

    def get_transaction_fingerprints(self, business_id: int) -> set[tuple]:
        """Fetch canonical existing transaction fingerprints using the unified identity rule."""
        exact_fps, _slots = self.get_transaction_identity_index(business_id)
        return exact_fps

    # =========================================================================
    # Aggregations & Analytics
    # =========================================================================

    def get_sales_summary(
        self, business_id: int, include_duplicates: bool = False
    ) -> dict[str, Any]:
        """Compute high-level summary metrics from historical sales transactions."""
        query = self.db.query(SalesTransaction).filter(
            SalesTransaction.business_id == business_id
        )
        if not include_duplicates:
            query = query.filter(SalesTransaction.is_duplicate.is_(False))
        txns = query.all()

        duplicate_count = (
            self.db.query(func.count(SalesTransaction.id))
            .filter(
                SalesTransaction.business_id == business_id,
                SalesTransaction.is_duplicate.is_(True),
            )
            .scalar()
            or 0
        )

        uploads = self.get_uploads_for_business(business_id)
        incomplete_uploads = [
            u
            for u in uploads
            if u.status != "processed" or (u.invalid_row_count or 0) > 0
        ]
        held_or_rejected_total = sum(int(u.invalid_row_count or 0) for u in uploads)
        completeness_notice = None
        if incomplete_uploads:
            completeness_notice = (
                f"{len(incomplete_uploads)} upload batch(es) have {held_or_rejected_total} held or rejected row(s); "
                "partial totals omit those unaccepted source rows."
            )

        if not txns:
            return {
                "has_sales_data": False,
                "total_transactions": 0,
                "total_revenue": 0.0,
                "total_quantity": 0.0,
                "unique_customers": 0,
                "unique_products": 0,
                "first_transaction_date": None,
                "latest_transaction_date": None,
                "date_range_days": 0,
                "elapsed_days": 0,
                "inclusive_calendar_days": 0,
                "latest_upload_id": uploads[0].id if uploads else None,
                "latest_upload_filename": uploads[0].filename if uploads else None,
                "duplicate_transactions_excluded": duplicate_count,
                "incomplete_upload_count": len(incomplete_uploads),
                "held_or_rejected_rows_count": held_or_rejected_total,
                "completeness_notice": completeness_notice,
            }

        total_rev = sum(t.total_amount for t in txns)
        total_qty = sum(t.quantity for t in txns)
        cust_set = {
            t.customer_name or t.customer_id
            for t in txns
            if (t.customer_name or t.customer_id)
        }
        prod_set = {t.product_name for t in txns}
        dates = [t.transaction_date for t in txns]
        min_date = min(dates)
        max_date = max(dates)
        date_span = (max_date - min_date).days

        latest_upload = uploads[0] if uploads else None

        return {
            "has_sales_data": True,
            "total_transactions": len(txns),
            "total_revenue": round(total_rev, 2),
            "total_quantity": round(total_qty, 2),
            "unique_customers": len(cust_set),
            "unique_products": len(prod_set),
            "first_transaction_date": min_date.strftime("%Y-%m-%d"),
            "latest_transaction_date": max_date.strftime("%Y-%m-%d"),
            "date_range_days": date_span,
            "elapsed_days": date_span,
            "inclusive_calendar_days": date_span + 1,
            "latest_upload_id": latest_upload.id if latest_upload else None,
            "latest_upload_filename": latest_upload.filename if latest_upload else None,
            "duplicate_transactions_excluded": duplicate_count,
            "incomplete_upload_count": len(incomplete_uploads),
            "held_or_rejected_rows_count": held_or_rejected_total,
            "completeness_notice": completeness_notice,
        }

    def get_customer_insights(
        self,
        business_id: int,
        include_duplicates: bool = False,
        start_date: date | datetime | None = None,
        end_date: date | datetime | None = None,
    ) -> dict[str, Any]:
        """Compute deterministic customer purchase metrics using distinct invoices & stable IDs."""
        query = self.db.query(SalesTransaction).filter(
            SalesTransaction.business_id == business_id
        )
        if not include_duplicates:
            query = query.filter(SalesTransaction.is_duplicate.is_(False))
        if start_date is not None:
            s_dt = (
                datetime.combine(start_date, time.min)
                if isinstance(start_date, date) and not isinstance(start_date, datetime)
                else start_date
            )
            query = query.filter(SalesTransaction.transaction_date >= s_dt)
        if end_date is not None:
            e_dt = (
                datetime.combine(end_date, time.max)
                if isinstance(end_date, date) and not isinstance(end_date, datetime)
                else end_date
            )
            query = query.filter(SalesTransaction.transaction_date <= e_dt)
        txns = query.order_by(SalesTransaction.transaction_date.asc()).all()

        if not txns:
            return {
                "total_customers": 0,
                "eligible_buyers": 0,
                "new_customers": 0,
                "repeat_customers": 0,
                "repeat_rate_pct": None,
                "repeat_rate_unavailable_reason": "no_sales_data",
                "order_identity_warning": None,
                "total_revenue": 0.0,
                "average_order_value": 0.0,
                "purchase_frequency": 0.0,
                "distinct_invoices": 0,
                "total_line_items": 0,
                "total_units_sold": 0.0,
                "invoice_aov": None,
                "average_line_value": 0.0,
                "uninvoiced_line_count": 0,
                "uninvoiced_revenue": 0.0,
                "anonymous_walkin_transactions": 0,
                "anonymous_walkin_revenue": 0.0,
                "order_basis": "distinct_invoices",
                "top_customers_by_revenue": [],
                "declining_customers": [],
                "history_span_days": 0,
                "declining_threshold_days": 60,
                "dataset_reference_date": None,
                "period_start": start_date.strftime("%Y-%m-%d") if start_date else None,
                "period_end": end_date.strftime("%Y-%m-%d") if end_date else None,
            }

        dataset_max_date = max(t.transaction_date for t in txns)
        dataset_min_date = min(t.transaction_date for t in txns)
        history_span = (dataset_max_date - dataset_min_date).days

        # Group strictly identified buyers: prefer stable customer_id, else normalized name.
        # Unidentified walk-in rows are kept separate and excluded from repeat-buyer stats.
        by_customer: dict[tuple[str, str], list[SalesTransaction]] = defaultdict(list)
        anonymous_items: list[SalesTransaction] = []
        for t in txns:
            c_id = normalize_token(t.customer_id)
            c_name = normalize_token(t.customer_name)
            if not c_id and not c_name:
                anonymous_items.append(t)
            elif c_id:
                by_customer[("id", c_id)].append(t)
            else:
                by_customer[("name", c_name)].append(t)

        customer_metrics = []
        new_cust_count = 0
        repeat_cust_count = 0
        declining_customers = []

        total_distinct_invoices = 0
        total_invoiced_rev = 0.0
        total_uninvoiced_lines = 0
        total_uninvoiced_rev = 0.0
        total_identified_lines = 0
        total_identified_rev = 0.0

        eligible_buyers = 0
        for (_key_kind, _key_val), items in by_customer.items():
            tot_rev = sum(float(i.total_amount) for i in items)
            tot_units = round(sum(float(i.quantity) for i in items), 2)
            line_count = len(items)
            c_min_date = min(i.transaction_date for i in items)
            c_max_date = max(i.transaction_date for i in items)

            invoiced_items = [i for i in items if i.invoice_id and i.invoice_id.strip()]
            uninvoiced_items = [i for i in items if not (i.invoice_id and i.invoice_id.strip())]

            distinct_inv_keys = {
                (
                    indian_fiscal_year(i.transaction_date),
                    *parse_invoice_series_and_number(i.invoice_id),
                )
                for i in invoiced_items
            }
            inv_count = len(distinct_inv_keys)
            inv_rev = sum(float(i.total_amount) for i in invoiced_items)
            uninv_rev = sum(float(i.total_amount) for i in uninvoiced_items)
            avg_line_val = round(tot_rev / line_count, 2) if line_count > 0 else 0.0

            total_distinct_invoices += inv_count
            total_invoiced_rev += inv_rev
            total_uninvoiced_lines += len(uninvoiced_items)
            total_uninvoiced_rev += uninv_rev
            total_identified_lines += line_count
            total_identified_rev += tot_rev

            if invoiced_items and not uninvoiced_items:
                order_count = inv_count
                cust_basis = "distinct_invoices"
                cust_inv_aov: Optional[float] = round(inv_rev / inv_count, 2) if inv_count > 0 else 0.0
                aov = cust_inv_aov or 0.0
                eligible_buyers += 1
                is_repeat = inv_count >= 2
            elif invoiced_items and uninvoiced_items:
                # Only distinct invoiced orders count toward orders and repeat status;
                # uninvoiced lines remain in revenue and are flagged separately.
                order_count = inv_count
                cust_basis = "mixed"
                cust_inv_aov = round(inv_rev / inv_count, 2) if inv_count > 0 else None
                aov = cust_inv_aov or avg_line_val
                eligible_buyers += 1
                is_repeat = inv_count >= 2
            else:
                # Line-only data (invoice identity absent): never treat each item row
                # as a separate order or repeat purchase.
                order_count = 0
                cust_basis = "line_rows_no_invoice_id"
                cust_inv_aov = None
                aov = avg_line_val
                is_repeat = False

            if is_repeat:
                repeat_cust_count += 1
            else:
                new_cust_count += 1

            days_since_last = (dataset_max_date - c_max_date).days
            if history_span >= 90 and days_since_last >= 60:
                status = "Declining"
            elif order_count == 1 and (dataset_max_date - c_min_date).days <= 30:
                status = "New"
            else:
                status = "Active"

            display_name = next(
                (i.customer_name.strip() for i in items if i.customer_name and i.customer_name.strip()),
                items[0].customer_id or "Unknown Buyer",
            )
            display_cid = next(
                (i.customer_id.strip() for i in items if i.customer_id and i.customer_id.strip()),
                None,
            )

            metric = {
                "customer_name": display_name,
                "customer_id": display_cid,
                "total_revenue": round(tot_rev, 2),
                "total_orders": order_count,
                "distinct_invoices": inv_count,
                "line_items_count": line_count,
                "total_units": tot_units,
                "first_purchase_date": c_min_date.strftime("%Y-%m-%d"),
                "latest_purchase_date": c_max_date.strftime("%Y-%m-%d"),
                "average_order_value": aov,
                "invoice_aov": cust_inv_aov,
                "average_line_value": avg_line_val,
                "order_basis": cust_basis,
                "is_repeat": is_repeat,
                "status": status,
            }
            customer_metrics.append(metric)
            if status == "Declining":
                declining_customers.append(metric)

        # Also account for invoice / line counts on unidentified walk-ins (excluded from customer/repeat metrics)
        anon_inv_items = [i for i in anonymous_items if i.invoice_id and i.invoice_id.strip()]
        anon_uninv_items = [i for i in anonymous_items if not (i.invoice_id and i.invoice_id.strip())]
        anon_inv_keys = {
            (indian_fiscal_year(i.transaction_date), *parse_invoice_series_and_number(i.invoice_id))
            for i in anon_inv_items
        }
        all_lines_count = total_identified_lines + len(anonymous_items)
        all_rev = total_identified_rev + sum(float(i.total_amount) for i in anonymous_items)
        all_units = round(sum(float(t.quantity) for t in txns), 2)
        anon_rev = round(sum(float(i.total_amount) for i in anonymous_items), 2)

        total_customers = len(customer_metrics)
        total_uninvoiced_all = total_uninvoiced_lines + len(anon_uninv_items)
        repeat_rate: Optional[float]
        repeat_rate_unavailable_reason: Optional[str]
        if eligible_buyers > 0:
            repeat_rate = round((repeat_cust_count / eligible_buyers) * 100, 1)
            repeat_rate_unavailable_reason = None
        elif total_customers > 0 and total_uninvoiced_lines > 0:
            repeat_rate = None
            repeat_rate_unavailable_reason = "insufficient_order_identity"
        else:
            repeat_rate = None
            repeat_rate_unavailable_reason = "no_eligible_identified_buyers"

        order_identity_warning: Optional[str] = None
        if total_uninvoiced_all > 0:
            order_identity_warning = (
                f"Order identity (invoice_id) is missing on {total_uninvoiced_all} row(s); "
                "line items are not treated as separate orders or repeat purchases. "
                "All valid rows remain included in total revenue."
            )

        # When invoice_id is present on all identified customer rows, AOV uses distinct invoices cleanly
        overall_invoice_aov = (
            round(total_invoiced_rev / total_distinct_invoices, 2)
            if total_distinct_invoices > 0
            else None
        )
        overall_avg_line = (
            round(all_rev / all_lines_count, 2) if all_lines_count > 0 else 0.0
        )

        total_identified_orders = sum(m["total_orders"] for m in customer_metrics)
        if total_distinct_invoices > 0 and total_uninvoiced_lines == 0:
            overall_basis = "distinct_invoices"
            overall_aov = overall_invoice_aov or 0.0
        elif total_distinct_invoices > 0:
            overall_basis = "mixed"
            overall_aov = (
                overall_invoice_aov
                if overall_invoice_aov is not None
                else overall_avg_line
            )
        elif total_customers > 0 and total_uninvoiced_lines > 0:
            overall_basis = "line_rows_no_invoice_id"
            overall_aov = overall_avg_line
        else:
            overall_basis = (
                "distinct_invoices" if anon_inv_keys and not anon_uninv_items else "line_rows_no_invoice_id"
            )
            overall_aov = (
                round(anon_rev / len(anon_inv_keys), 2)
                if anon_inv_keys and not anon_uninv_items
                else overall_avg_line
            )

        frequency = (
            round(total_identified_orders / eligible_buyers, 2) if eligible_buyers > 0 else 0.0
        )

        top_by_rev = sorted(
            customer_metrics, key=lambda x: x["total_revenue"], reverse=True
        )[:20]
        declining_sorted = sorted(
            declining_customers, key=lambda x: x["total_revenue"], reverse=True
        )[:20]

        return {
            "total_customers": total_customers,
            "eligible_buyers": eligible_buyers,
            "new_customers": new_cust_count,
            "repeat_customers": repeat_cust_count,
            "repeat_rate_pct": repeat_rate,
            "repeat_rate_unavailable_reason": repeat_rate_unavailable_reason,
            "order_identity_warning": order_identity_warning,
            "total_revenue": round(all_rev, 2),
            "average_order_value": overall_aov,
            "purchase_frequency": frequency,
            "distinct_invoices": total_distinct_invoices + len(anon_inv_keys),
            "total_line_items": all_lines_count,
            "total_units_sold": all_units,
            "invoice_aov": overall_invoice_aov,
            "average_line_value": overall_avg_line,
            "uninvoiced_line_count": total_uninvoiced_all,
            "uninvoiced_revenue": round(
                total_uninvoiced_rev + sum(float(i.total_amount) for i in anon_uninv_items),
                2,
            ),
            "anonymous_walkin_transactions": len(anonymous_items),
            "anonymous_walkin_revenue": anon_rev,
            "order_basis": overall_basis,
            "top_customers_by_revenue": top_by_rev,
            "declining_customers": declining_sorted,
            "history_span_days": history_span,
            "declining_threshold_days": 60,
            "dataset_reference_date": dataset_max_date.strftime("%Y-%m-%d"),
            "period_start": dataset_min_date.strftime("%Y-%m-%d"),
            "period_end": dataset_max_date.strftime("%Y-%m-%d"),
        }

    def get_product_insights(
        self, business_id: int, include_duplicates: bool = False
    ) -> dict[str, Any]:
        """Compute product intelligence, separating revenue rankings from volume rankings."""
        query = self.db.query(SalesTransaction).filter(
            SalesTransaction.business_id == business_id
        )
        if not include_duplicates:
            query = query.filter(SalesTransaction.is_duplicate.is_(False))
        txns = query.order_by(SalesTransaction.transaction_date.asc()).all()

        if not txns:
            return {
                "total_products": 0,
                "total_quantity_sold": 0.0,
                "top_products_by_revenue": [],
                "fast_moving_products_by_volume": [],
                "increasing_sales_products": [],
                "decreasing_sales_products": [],
                "insufficient_history_products": [],
            }

        total_quantity_all = sum(t.quantity for t in txns)

        # Group by product_name
        by_product: dict[str, list[SalesTransaction]] = defaultdict(list)
        for t in txns:
            by_product[t.product_name].append(t)

        product_items = []
        increasing = []
        decreasing = []
        insufficient = []

        for name, items in by_product.items():
            tot_rev = sum(i.total_amount for i in items)
            tot_qty = sum(i.quantity for i in items)
            order_count = len(items)
            p_min_date = min(i.transaction_date for i in items)
            p_max_date = max(i.transaction_date for i in items)
            avg_price = round(tot_rev / tot_qty, 2) if tot_qty > 0 else 0.0

            # Trend calculation
            # If fewer than 3 transactions, insufficient history
            if order_count < 3:
                trend = "Insufficient History"
                delta_pct = None
                insufficient.append(name)
            else:
                # Compare first half volume to second half volume
                mid = order_count // 2
                h1_qty = sum(i.quantity for i in items[:mid])
                h2_qty = sum(i.quantity for i in items[mid:])
                if h1_qty > 0:
                    delta_pct = round(((h2_qty - h1_qty) / h1_qty) * 100, 1)
                else:
                    delta_pct = 100.0

                if delta_pct >= 10.0:
                    trend = "Increasing"
                elif delta_pct <= -10.0:
                    trend = "Decreasing"
                else:
                    trend = "Stable"

            item = {
                "product_name": name,
                "product_id": items[0].product_id,
                "total_revenue": round(tot_rev, 2),
                "total_quantity_sold": round(tot_qty, 2),
                "average_unit_price": avg_price,
                "total_transactions": order_count,
                "first_sale_date": p_min_date.strftime("%Y-%m-%d"),
                "latest_sale_date": p_max_date.strftime("%Y-%m-%d"),
                "trend": trend,
                "quantity_delta_pct": delta_pct,
            }
            product_items.append(item)
            if trend == "Increasing":
                increasing.append(item)
            elif trend == "Decreasing":
                decreasing.append(item)

        # Revenue rankings (descending)
        top_by_revenue = sorted(
            product_items, key=lambda x: x["total_revenue"], reverse=True
        )[:20]

        # Volume rankings (descending by total_quantity_sold) - STRICTLY SEPARATE
        fast_moving_by_volume = sorted(
            product_items, key=lambda x: x["total_quantity_sold"], reverse=True
        )[:20]

        insufficient_items = [
            p for p in product_items if p["trend"] == "Insufficient History"
        ]

        return {
            "total_products": len(product_items),
            "total_quantity_sold": round(total_quantity_all, 2),
            "top_products_by_revenue": top_by_revenue,
            "fast_moving_products_by_volume": fast_moving_by_volume,
            "increasing_sales_products": sorted(
                increasing, key=lambda x: x["quantity_delta_pct"] or 0, reverse=True
            ),
            "decreasing_sales_products": sorted(
                decreasing, key=lambda x: x["quantity_delta_pct"] or 0
            ),
            "insufficient_history_products": insufficient_items[:20],
        }

    def get_time_series(
        self, business_id: int, granularity: str = "monthly", include_duplicates: bool = False
    ) -> dict[str, Any]:
        """Aggregate sales into time buckets (monthly, weekly, or daily) without artificial zero-interpolation."""
        query = self.db.query(SalesTransaction).filter(
            SalesTransaction.business_id == business_id
        )
        if not include_duplicates:
            query = query.filter(SalesTransaction.is_duplicate.is_(False))
        txns = query.order_by(SalesTransaction.transaction_date.asc()).all()

        if not txns:
            return {
                "granularity": granularity,
                "points": [],
                "total_periods": 0,
                "active_periods": 0,
                "start_date": None,
                "end_date": None,
            }

        start_date = min(t.transaction_date for t in txns).strftime("%Y-%m-%d")
        end_date = max(t.transaction_date for t in txns).strftime("%Y-%m-%d")

        # Period grouping function
        def format_period(dt: datetime) -> str:
            if granularity == "daily":
                return dt.strftime("%Y-%m-%d")
            elif granularity == "weekly":
                # ISO week format YYYY-Www
                return f"{dt.year}-W{dt.isocalendar().week:02d}"
            else:
                # monthly
                return dt.strftime("%Y-%m")

        buckets: dict[str, list[SalesTransaction]] = defaultdict(list)
        for t in txns:
            p = format_period(t.transaction_date)
            buckets[p].append(t)

        sorted_periods = sorted(buckets.keys())
        points = []

        for p in sorted_periods:
            p_txns = buckets[p]
            p_rev = sum(t.total_amount for t in p_txns)
            p_qty = sum(t.quantity for t in p_txns)
            custs = {
                t.customer_name or t.customer_id
                for t in p_txns
                if (t.customer_name or t.customer_id)
            }
            points.append(
                {
                    "period": p,
                    "revenue": round(p_rev, 2),
                    "quantity": round(p_qty, 2),
                    "transaction_count": len(p_txns),
                    "unique_customers": len(custs),
                    "has_data": True,  # Genuine uploaded sales observations
                }
            )

        return {
            "granularity": granularity,
            "points": points,
            "total_periods": len(points),
            "active_periods": len(points),
            "start_date": start_date,
            "end_date": end_date,
        }
