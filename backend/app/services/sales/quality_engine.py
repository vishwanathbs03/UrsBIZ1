"""Data quality validation, convention-aware parsing, and duplicate engine (Phase 3 / R13-R15)."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import math
import re
from typing import Any, Optional

import pandas as pd

from app.schemas.sales import (
    ColumnMapping,
    DataQualitySummary,
    DatePreviewItem,
    HeldRecordItem,
    QualityIssue,
)
from app.services.sales.identity import build_sales_identities, strip_business_scope
from app.services.sales.parser import is_formula_text


_ISO_DATE_RE = re.compile(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?:[T\s](.*))?$")
_DM_OR_MD_RE = re.compile(r"^(\d{1,2})([/-])(\d{1,2})\2(\d{2,4})(?:\s+(.*))?$")


def _quantize_money(value: Decimal | float) -> float:
    dec = value if isinstance(value, Decimal) else Decimal(str(value))
    return float(dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _quantize_qty(value: Decimal | float) -> float:
    dec = value if isinstance(value, Decimal) else Decimal(str(value))
    return float(dec.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def _parse_decimal(raw_val: Any) -> Decimal | None:
    """Clean and parse a numeric Decimal cleanly with accounting negatives and INR symbols."""
    if raw_val is None or (isinstance(raw_val, float) and math.isnan(raw_val)):
        return None
    if is_formula_text(raw_val):
        return None

    val_str = str(raw_val).strip()
    if not val_str or val_str.lower() in {"nan", "none", "null"}:
        return None

    # Normalize Unicode minus sign and parenthesized accounting negatives e.g. (200.00) -> -200.00
    val_str = val_str.replace("−", "-")
    is_paren_negative = val_str.startswith("(") and val_str.endswith(")")
    if is_paren_negative:
        val_str = val_str[1:-1].strip()

    cleaned = (
        val_str.replace("₹", "")
        .replace("Rs.", "")
        .replace("Rs", "")
        .replace("INR", "")
        .replace("$", "")
        .replace("€", "")
        .replace("£", "")
        .replace(",", "")
        .strip()
    )
    if not cleaned:
        return None
    if is_paren_negative and not cleaned.startswith("-"):
        cleaned = "-" + cleaned

    try:
        dec = Decimal(cleaned)
        if not dec.is_finite():
            return None
        return dec
    except InvalidOperation:
        return None


def _parse_float(raw_val: Any) -> float | None:
    """Parse float cleanly with half-up precision helper."""
    dec = _parse_decimal(raw_val)
    if dec is None:
        return None
    return float(dec)


def parse_date_with_metadata(
    raw_val: Any, date_format: str = "AUTO"
) -> tuple[datetime | None, str | None, bool]:
    """Parse a date according to explicit convention while always preserving unambiguous ISO.

    Returns ``(parsed_datetime_utc, error_message, is_ambiguous)``.
    """
    if raw_val is None or (isinstance(raw_val, float) and math.isnan(raw_val)):
        return None, "Date is missing or null.", False

    if is_formula_text(raw_val):
        return None, "Formula expressions in date cells are not evaluated.", False

    val_str = str(raw_val).strip()
    if not val_str or val_str.lower() in {"nan", "none", "null", "nat"}:
        return None, "Date is empty.", False

    fmt_pref = (date_format or "AUTO").strip().upper()

    # 1. Preserve ISO-8601 (YYYY-MM-DD / YYYY/MM/DD ...) unconditionally regardless of DD/MM setting
    iso_match = _ISO_DATE_RE.match(val_str)
    if iso_match:
        try:
            year = int(iso_match.group(1))
            month = int(iso_match.group(2))
            day = int(iso_match.group(3))
            base_dt = datetime(year, month, day, tzinfo=timezone.utc)
            time_suffix = iso_match.group(4)
            if time_suffix:
                parsed = pd.to_datetime(f"{year:04d}-{month:02d}-{day:02d} {time_suffix}", errors="raise")
                pydt = parsed.to_pydatetime()
                return (pydt if pydt.tzinfo else pydt.replace(tzinfo=timezone.utc)), None, False
            return base_dt, None, False
        except Exception as exc:
            return None, f"Could not parse ISO date '{val_str}': {exc}", False

    # 2. Numeric slash/dash ambiguity handling (e.g., 02/04/2026)
    dm_match = _DM_OR_MD_RE.match(val_str)
    if dm_match:
        part1 = int(dm_match.group(1))
        sep = dm_match.group(2)
        part2 = int(dm_match.group(3))
        yr_str = dm_match.group(4)
        yr = int(yr_str)
        if len(yr_str) == 2:
            yr += 2000 if yr < 70 else 1900

        if fmt_pref == "YYYY-MM-DD":
            return (
                None,
                f"Date '{val_str}' does not follow selected YYYY-MM-DD format; choose DD/MM/YYYY or MM/DD/YYYY if applicable.",
                False,
            )

        if fmt_pref == "DD/MM/YYYY":
            try:
                return datetime(yr, part2, part1, tzinfo=timezone.utc), None, False
            except ValueError as exc:
                return None, f"Invalid DD{sep}MM{sep}YYYY date '{val_str}': {exc}", False

        if fmt_pref == "MM/DD/YYYY":
            try:
                return datetime(yr, part1, part2, tzinfo=timezone.utc), None, False
            except ValueError as exc:
                return None, f"Invalid MM{sep}DD{sep}YYYY date '{val_str}': {exc}", False

        # AUTO mode: require confirmation if both components <= 12
        if 1 <= part1 <= 12 and 1 <= part2 <= 12 and part1 != part2:
            dmy_str = f"{yr:04d}-{part2:02d}-{part1:02d}"
            mdy_str = f"{yr:04d}-{part1:02d}-{part2:02d}"
            return (
                None,
                f"Ambiguous date '{val_str}' could mean {dmy_str} (DD/MM/YYYY) or {mdy_str} (MM/DD/YYYY); select a date format before importing.",
                True,
            )
        if part1 > 12:
            try:
                return datetime(yr, part2, part1, tzinfo=timezone.utc), None, False
            except ValueError as exc:
                return None, f"Invalid date '{val_str}': {exc}", False
        if part2 > 12:
            try:
                return datetime(yr, part1, part2, tzinfo=timezone.utc), None, False
            except ValueError as exc:
                return None, f"Invalid date '{val_str}': {exc}", False
        # part1 == part2 <= 12 (e.g. 04/04/2026) -> same calendar date under both conventions
        try:
            return datetime(yr, part1, part2, tzinfo=timezone.utc), None, False
        except ValueError as exc:
            return None, f"Invalid date '{val_str}': {exc}", False

    # 3. Text month names (e.g., 02-Apr-2026, Apr 02, 2026)
    try:
        dt = pd.to_datetime(val_str, errors="raise")
        if pd.isna(dt):
            return None, f"Invalid date value '{val_str}'", False
        pydt = dt.to_pydatetime()
        if pydt.tzinfo is None:
            pydt = pydt.replace(tzinfo=timezone.utc)
        return pydt, None, False
    except Exception as exc:
        return None, f"Could not parse date '{val_str}': {exc}", False


def _parse_date(raw_val: Any, date_format: str = "AUTO") -> tuple[datetime | None, str | None]:
    """Parse various date formats into a timezone-aware UTC datetime."""
    dt, err, _ = parse_date_with_metadata(raw_val, date_format=date_format)
    return dt, err


def inspect_date_column(
    df: pd.DataFrame,
    date_col: Optional[str],
    date_format: str = "AUTO",
    max_samples: int = 10,
) -> tuple[str, bool, list[DatePreviewItem]]:
    """Inspect candidate date values side-by-side and flag DD/MM vs MM/DD ambiguity."""
    if not date_col or date_col not in df.columns:
        return "AUTO", False, []

    source_rows: list[int] = df.attrs.get("source_row_numbers", list(range(1, len(df) + 1)))
    structural_errors: dict[int, dict[str, Any]] = df.attrs.get("structural_row_errors", {})

    samples: list[DatePreviewItem] = []
    saw_ambiguous = False
    saw_dmy_only = False
    saw_mdy_only = False
    saw_iso = False

    for idx, row in df.iterrows():
        i_idx = int(idx)
        src_row = source_rows[i_idx] if i_idx < len(source_rows) else i_idx + 1
        raw_val = "" if i_idx in structural_errors else str(row.get(date_col, "") or "").strip()

        dt, _err, is_ambig = parse_date_with_metadata(raw_val, date_format=date_format)
        interpretations: dict[str, str] = {}

        if _ISO_DATE_RE.match(raw_val):
            saw_iso = True
            if dt:
                interpretations["ISO"] = dt.strftime("%Y-%m-%d")
        elif (dm := _DM_OR_MD_RE.match(raw_val)):
            p1, p2, yr_raw = int(dm.group(1)), int(dm.group(3)), dm.group(4)
            yr = int(yr_raw) + (2000 if len(yr_raw) == 2 and int(yr_raw) < 70 else (1900 if len(yr_raw) == 2 else 0))
            if p1 > 12:
                saw_dmy_only = True
            elif p2 > 12:
                saw_mdy_only = True
            elif p1 != p2:
                saw_ambiguous = True
            try:
                interpretations["DD/MM/YYYY"] = datetime(yr, p2, p1).strftime("%Y-%m-%d")
            except ValueError:
                pass
            try:
                interpretations["MM/DD/YYYY"] = datetime(yr, p1, p2).strftime("%Y-%m-%d")
            except ValueError:
                pass

        if len(samples) < max_samples:
            if i_idx in structural_errors:
                item_status = "malformed_row"
            elif not raw_val:
                item_status = "empty"
            elif is_ambig:
                item_status = "ambiguous"
            elif dt is not None:
                item_status = "parsed"
            else:
                item_status = "invalid"

            samples.append(
                DatePreviewItem(
                    row_index=i_idx + 1,
                    source_row=src_row,
                    raw_value=raw_val,
                    parsed_iso=dt.strftime("%Y-%m-%d") if dt else None,
                    status=item_status,
                    interpretations=interpretations,
                )
            )

    if saw_ambiguous:
        detected = "AMBIGUOUS"
        needs_confirm = (date_format or "AUTO").upper() == "AUTO"
    elif saw_dmy_only and not saw_mdy_only:
        detected = "DD/MM/YYYY"
        needs_confirm = False
    elif saw_mdy_only and not saw_dmy_only:
        detected = "MM/DD/YYYY"
        needs_confirm = False
    elif saw_iso:
        detected = "YYYY-MM-DD"
        needs_confirm = False
    else:
        detected = "AUTO"
        needs_confirm = False

    return detected, needs_confirm, samples


def validate_and_process_sales_data(
    df: pd.DataFrame,
    mapping: ColumnMapping,
    existing_fingerprints: set[tuple] | None = None,
    *,
    business_id: Optional[int] = None,
    existing_revision_slots: dict[tuple, dict[str, Any]] | None = None,
) -> tuple[list[dict[str, Any]], DataQualitySummary]:
    """Validate DataFrame row by row against confirmed mapping with non-overlapping reconciliation."""
    total_rows = len(df)
    valid_rows: list[dict[str, Any]] = []
    issues: list[QualityIssue] = []
    held_records: list[HeldRecordItem] = []

    missing_dates_count = 0
    missing_id_count = 0
    invalid_quantities_count = 0
    invalid_prices_count = 0
    duplicate_count = 0
    calculated_revenues_count = 0
    held_rows_count = 0
    rejected_rows_count = 0
    flagged_rows_count = 0
    formula_cells_neutralized = int(df.attrs.get("formula_cells_count", 0))

    source_rows: list[int] = df.attrs.get("source_row_numbers", list(range(1, total_rows + 1)))
    source_file_lines: list[int] = df.attrs.get("source_file_lines", [r + 1 for r in source_rows])
    structural_errors: dict[int, dict[str, Any]] = df.attrs.get("structural_row_errors", {})

    seen_fingerprints: set[tuple] = set()
    if existing_fingerprints:
        for fp in existing_fingerprints:
            seen_fingerprints.add(fp)
            seen_fingerprints.add(strip_business_scope(fp))

    seen_slots: dict[tuple, dict[str, Any]] = dict(existing_revision_slots or {})

    for idx, row in df.iterrows():
        i_idx = int(idx)
        row_num = i_idx + 1
        src_row = source_rows[i_idx] if i_idx < len(source_rows) else row_num
        phys_line = source_file_lines[i_idx] if i_idx < len(source_file_lines) else src_row + 1

        # 0. Structural column-count mismatch (e.g. unquoted extra comma in S2)
        if i_idx in structural_errors:
            err_info = structural_errors[i_idx]
            rejected_rows_count += 1
            issues.append(
                QualityIssue(
                    row_index=row_num,
                    source_row=src_row,
                    source_file_line=phys_line,
                    issue_type="malformed_column_count",
                    severity="error",
                    message=err_info["reason"],
                    field="row_structure",
                    value=str(err_info["raw_fields"]),
                )
            )
            continue

        row_rejected = False
        row_held = False
        hold_reason = ""
        hold_type = ""

        # 1. Date Validation (convention-aware, ISO preserved)
        raw_date = row.get(mapping.transaction_date)
        txn_date, date_err, is_ambig_date = parse_date_with_metadata(
            raw_date, date_format=mapping.date_format
        )
        if date_err or txn_date is None:
            if is_ambig_date:
                row_held = True
                hold_type = "ambiguous_date_format_unconfirmed"
                hold_reason = date_err or "Date format ambiguity requires confirmation."
                issues.append(
                    QualityIssue(
                        row_index=row_num,
                        source_row=src_row,
                        source_file_line=phys_line,
                        issue_type="ambiguous_date_format_unconfirmed",
                        severity="warning",
                        message=hold_reason,
                        field="transaction_date",
                        value=str(raw_date),
                    )
                )
            else:
                missing_dates_count += 1
                row_rejected = True
                issues.append(
                    QualityIssue(
                        row_index=row_num,
                        source_row=src_row,
                        source_file_line=phys_line,
                        issue_type="missing_or_invalid_date",
                        severity="error",
                        message=date_err or "Invalid transaction date",
                        field="transaction_date",
                        value=str(raw_date),
                    )
                )

        # 2. Product Name Validation (preserves Unicode / Kannada names)
        raw_product = row.get(mapping.product_name)
        product_name = str(raw_product).strip() if raw_product is not None else ""
        if not product_name or product_name.lower() in {"nan", "none", "null"}:
            missing_id_count += 1
            row_rejected = True
            issues.append(
                QualityIssue(
                    row_index=row_num,
                    source_row=src_row,
                    source_file_line=phys_line,
                    issue_type="missing_product_name",
                    severity="error",
                    message="Product name is required and cannot be empty.",
                    field="product_name",
                    value=str(raw_product),
                )
            )
        elif is_formula_text(product_name):
            issues.append(
                QualityIssue(
                    row_index=row_num,
                    source_row=src_row,
                    source_file_line=phys_line,
                    issue_type="formula_cell_not_executed",
                    severity="warning",
                    message="Product text begins with a spreadsheet formula prefix; kept as inert text and never executed.",
                    field="product_name",
                    value=product_name,
                )
            )

        # 3. Quantity & Unit Price Validation (Decimal half-up arithmetic)
        raw_qty = row.get(mapping.quantity)
        qty_dec = _parse_decimal(raw_qty)
        qty = _quantize_qty(qty_dec) if qty_dec is not None else None
        if qty is None or qty <= 0:
            invalid_quantities_count += 1
            row_rejected = True
            issues.append(
                QualityIssue(
                    row_index=row_num,
                    source_row=src_row,
                    source_file_line=phys_line,
                    issue_type="invalid_quantity",
                    severity="error",
                    message=(
                        "Negative quantity detected: Sales quantity must be positive (> 0). Product returns, exchanges, or customer refunds should be recorded via separate credit notes rather than negative sales lines."
                        if (qty is not None and qty < 0)
                        else "Quantity must be a positive number greater than 0."
                    ),
                    field="quantity",
                    value=str(raw_qty),
                )
            )

        raw_price = row.get(mapping.unit_price)
        price_dec = _parse_decimal(raw_price)
        unit_price = _quantize_money(price_dec) if price_dec is not None else None
        if unit_price is None or unit_price <= 0:
            invalid_prices_count += 1
            row_rejected = True
            issues.append(
                QualityIssue(
                    row_index=row_num,
                    source_row=src_row,
                    source_file_line=phys_line,
                    issue_type="invalid_unit_price",
                    severity="error",
                    message="Unit price must be a positive number greater than 0.",
                    field="unit_price",
                    value=str(raw_price),
                )
            )

        # 4. Customer & Optional Fields
        def _opt_str(col: Optional[str]) -> Optional[str]:
            if not col or row.get(col) is None:
                return None
            txt = str(row.get(col)).strip()
            if not txt or txt.lower() in {"nan", "none", "null"}:
                return None
            return txt

        customer_name = _opt_str(mapping.customer_name)
        customer_id = _opt_str(mapping.customer_id)
        product_id = _opt_str(mapping.product_id)
        invoice_id = _opt_str(mapping.invoice_id)
        line_item_id = _opt_str(mapping.line_item_id)

        # 5. Revenue Calculation, Rounding & Credit-Note Visibility (S5)
        total_amount: float | None = None
        is_revenue_missing = False

        if mapping.total_amount:
            raw_total = row.get(mapping.total_amount)
            if (
                raw_total is None
                or (isinstance(raw_total, float) and math.isnan(raw_total))
                or str(raw_total).strip() == ""
                or str(raw_total).strip().lower() in {"nan", "none", "null", "nat"}
            ):
                is_revenue_missing = True
            else:
                tot_dec = _parse_decimal(raw_total)
                if tot_dec is None:
                    row_rejected = True
                    issues.append(
                        QualityIssue(
                            row_index=row_num,
                            source_row=src_row,
                            source_file_line=phys_line,
                            issue_type="invalid_total_amount",
                            severity="error",
                            message=f"Total amount '{raw_total}' could not be parsed as a valid numeric amount.",
                            field="total_amount",
                            value=str(raw_total),
                        )
                    )
                else:
                    total_amount = _quantize_money(tot_dec)
        else:
            is_revenue_missing = True

        if not row_rejected and qty_dec is not None and price_dec is not None:
            expected_total = _quantize_money(qty_dec * price_dec)

            if is_revenue_missing:
                total_amount = expected_total
                calculated_revenues_count += 1
                flagged_rows_count += 1
                issues.append(
                    QualityIssue(
                        row_index=row_num,
                        source_row=src_row,
                        source_file_line=phys_line,
                        issue_type="calculated_revenue",
                        severity="warning",
                        message=(
                            f"Revenue was missing in source row; calculated deterministically as "
                            f"{qty} × {unit_price} = {total_amount}"
                        ),
                        field="total_amount",
                        value=total_amount,
                    )
                )
            elif total_amount is not None:
                if total_amount <= 0:
                    # S5: Keep row visible for credit-note review; never silently net or flip sign!
                    row_held = True
                    hold_type = "credit_note_pending_review"
                    hold_reason = (
                        f"Negative or zero amount ({total_amount}) kept visible for separate credit-note review; "
                        "not netted against sales revenue and not converted positive."
                    )
                    issues.append(
                        QualityIssue(
                            row_index=row_num,
                            source_row=src_row,
                            source_file_line=phys_line,
                            issue_type="credit_note_pending_review",
                            severity="warning",
                            message=hold_reason,
                            field="total_amount",
                            value=total_amount,
                        )
                    )
                else:
                    diff = abs(total_amount - expected_total)
                    if expected_total > 0 and (diff / expected_total) > 0.10:
                        flagged_rows_count += 1
                        issues.append(
                            QualityIssue(
                                row_index=row_num,
                                source_row=src_row,
                                source_file_line=phys_line,
                                issue_type="inconsistent_revenue",
                                severity="warning",
                                message=(
                                    f"Provided revenue ({total_amount}) differs from qty × unit_price ({expected_total}). "
                                    "Recorded provided revenue."
                                ),
                                field="total_amount",
                                value=total_amount,
                            )
                        )

        # 6. Unified Duplicate & Uncertain Revision Check (R15: S4, S6, corrected files)
        is_duplicate = False
        if (
            not row_rejected
            and not row_held
            and txn_date is not None
            and total_amount is not None
            and qty is not None
        ):
            exact_fp, slot_key = build_sales_identities(
                business_id=business_id,
                source_system=mapping.source_system,
                transaction_date=txn_date,
                invoice_id=invoice_id,
                product_name=product_name,
                quantity=qty,
                total_amount=total_amount,
                customer_name=customer_name,
                customer_id=customer_id,
                product_id=product_id,
                line_item_id=line_item_id,
            )

            fp_matches = (
                exact_fp in seen_fingerprints
                or strip_business_scope(exact_fp) in seen_fingerprints
            )
            if fp_matches:
                duplicate_count += 1
                flagged_rows_count += 1
                is_duplicate = True
                issues.append(
                    QualityIssue(
                        row_index=row_num,
                        source_row=src_row,
                        source_file_line=phys_line,
                        issue_type="duplicate_transaction",
                        severity="warning",
                        message=(
                            "Duplicate transaction detected under unified business/source/fiscal-year/invoice/line identity. "
                            "Accepted for audit trail only and excluded from sales totals."
                        ),
                        field="invoice_id" if invoice_id else "transaction_date",
                        value=invoice_id or txn_date.strftime("%Y-%m-%d"),
                    )
                )
            elif slot_key is not None and (
                slot_key in seen_slots or strip_business_scope(slot_key) in seen_slots
            ):
                prior = seen_slots.get(slot_key) or seen_slots.get(strip_business_scope(slot_key)) or {}
                row_held = True
                hold_type = "uncertain_duplicate_or_revision_hold"
                hold_reason = (
                    f"Invoice '{invoice_id}' item '{product_name}' matches existing fiscal-year record "
                    f"(prior qty={prior.get('quantity')}, total={prior.get('total_amount')}, date={prior.get('date')}) "
                    "with differing values. Held for manual revision approval without double-counting."
                )
                issues.append(
                    QualityIssue(
                        row_index=row_num,
                        source_row=src_row,
                        source_file_line=phys_line,
                        issue_type=hold_type,
                        severity="warning",
                        message=hold_reason,
                        field="invoice_id",
                        value=invoice_id,
                    )
                )
            else:
                seen_fingerprints.add(exact_fp)
                seen_fingerprints.add(strip_business_scope(exact_fp))
                if slot_key is not None:
                    slot_meta = {
                        "quantity": qty,
                        "total_amount": total_amount,
                        "date": txn_date.strftime("%Y-%m-%d"),
                    }
                    seen_slots[slot_key] = slot_meta
                    seen_slots[strip_business_scope(slot_key)] = slot_meta

        # Mutually exclusive row classification (Accepted, Duplicate-Audit, Held, Rejected)
        if row_rejected:
            rejected_rows_count += 1
        elif row_held:
            held_rows_count += 1
            held_records.append(
                HeldRecordItem(
                    row_index=row_num,
                    source_row=src_row,
                    issue_type=hold_type or "held_for_review",
                    reason=hold_reason or "Row held for manual verification.",
                    invoice_id=invoice_id,
                    customer_name=customer_name,
                    product_name=product_name or None,
                    total_amount=total_amount,
                    raw_date=str(raw_date) if raw_date is not None else None,
                )
            )
        else:
            assert txn_date is not None
            assert qty is not None
            assert unit_price is not None
            assert total_amount is not None
            valid_rows.append(
                {
                    "transaction_date": txn_date,
                    "invoice_id": invoice_id,
                    "customer_id": customer_id,
                    "customer_name": customer_name,
                    "product_id": product_id,
                    "product_name": product_name,
                    "quantity": qty,
                    "unit_price": unit_price,
                    "total_amount": total_amount,
                    "line_item_id": line_item_id,
                    "is_duplicate": is_duplicate,
                }
            )

    accepted_counted_rows = sum(1 for r in valid_rows if not r["is_duplicate"])
    valid_count = len(valid_rows)
    invalid_rows_total = rejected_rows_count + held_rows_count
    quality_score = (
        round((accepted_counted_rows / total_rows) * 100, 1) if total_rows > 0 else 0.0
    )
    non_duplicate_rows = max(0, total_rows - duplicate_count)
    malformed_data_quality_pct: float | None = (
        round((accepted_counted_rows / non_duplicate_rows) * 100, 1)
        if non_duplicate_rows > 0
        else (100.0 if invalid_rows_total == 0 else 0.0)
    )
    malformed_quality_note = (
        f"Data quality (excluding {duplicate_count} duplicate audit row(s)): "
        f"{accepted_counted_rows}/{non_duplicate_rows} non-duplicate rows accepted cleanly "
        f"({held_rows_count} held, {rejected_rows_count} rejected)."
        if non_duplicate_rows > 0
        else (
            f"All {duplicate_count} source row(s) were duplicate replays; zero malformed rows detected."
            if invalid_rows_total == 0
            else f"{invalid_rows_total} malformed row(s) detected across {total_rows} source row(s)."
        )
    )
    duplicate_handling_note = (
        f"{duplicate_count} duplicate row(s) excluded from revenue totals for idempotency (audit only — not malformed data)."
        if duplicate_count > 0
        else "0 duplicate rows excluded."
    )

    reconciliation = {
        "total_source_rows": total_rows,
        "accepted_counted_rows": accepted_counted_rows,
        "duplicate_excluded_rows": duplicate_count,
        "held_for_review_rows": held_rows_count,
        "rejected_rows": rejected_rows_count,
        "accounted_rows": accepted_counted_rows + duplicate_count + held_rows_count + rejected_rows_count,
    }

    summary = DataQualitySummary(
        total_rows_received=total_rows,
        valid_rows=valid_count,
        invalid_rows=invalid_rows_total,
        flagged_rows=flagged_rows_count,
        accepted_rows=accepted_counted_rows,
        held_rows=held_rows_count,
        rejected_rows=rejected_rows_count,
        missing_dates=missing_dates_count,
        missing_customer_or_product=missing_id_count,
        invalid_quantities=invalid_quantities_count,
        invalid_or_missing_prices=invalid_prices_count,
        duplicate_transactions=duplicate_count,
        calculated_revenues=calculated_revenues_count,
        formula_cells_neutralized=formula_cells_neutralized,
        quality_score=quality_score,
        malformed_data_quality_pct=malformed_data_quality_pct,
        non_duplicate_rows=non_duplicate_rows,
        malformed_quality_note=malformed_quality_note,
        duplicate_handling_note=duplicate_handling_note,
        issues=issues[:100],
        held_records=held_records[:50],
        reconciliation=reconciliation,
    )
    return valid_rows, summary
