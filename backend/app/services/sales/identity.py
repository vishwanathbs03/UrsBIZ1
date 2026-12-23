"""Canonical sales document and line-item identity helpers (R15).

Provides a single deterministic rule shared between in-file duplicate detection
and cross-upload persistence checks. Preserves fiscal-year invoice reuse
(e.g. INV1 in FY2026-27 vs FY2027-28) while catching replays, repeated rows,
and uncertain revision collisions.
"""

from __future__ import annotations

from datetime import datetime
import re
from typing import Any, Optional


_INVOICE_NUM_RE = re.compile(r"^(.*?)(\d+)\s*$")


def indian_fiscal_year(dt: datetime) -> str:
    """Return Indian fiscal year label (April-March), e.g. 'FY2026-27'."""
    if dt.month >= 4:
        return f"FY{dt.year}-{(dt.year + 1) % 100:02d}"
    return f"FY{dt.year - 1}-{dt.year % 100:02d}"


def parse_invoice_series_and_number(invoice_id: Optional[str]) -> tuple[str, str]:
    """Split an invoice reference into normalized (series, numeric_part).

    Examples:
        'INV1'         -> ('inv', '1')
        'INV-2026/001' -> ('inv-2026/', '1')
        'SR2/INV-01'   -> ('sr2/inv-', '1')
        'MISC-REF'     -> ('misc-ref', '')
    """
    raw = (invoice_id or "").strip().lower()
    if not raw:
        return ("", "")
    match = _INVOICE_NUM_RE.match(raw)
    if not match:
        return (raw, "")
    series, num_digits = match.groups()
    normalized_num = str(int(num_digits)) if num_digits else ""
    return (series, normalized_num)


def normalize_token(value: Optional[str]) -> str:
    """Normalize text tokens conservatively while preserving Unicode characters."""
    return " ".join((value or "").strip().lower().split())


def build_sales_identities(
    *,
    business_id: Optional[int],
    source_system: Optional[str],
    transaction_date: datetime,
    invoice_id: Optional[str],
    product_name: str,
    quantity: float,
    total_amount: float,
    customer_name: Optional[str] = None,
    customer_id: Optional[str] = None,
    product_id: Optional[str] = None,
    line_item_id: Optional[str] = None,
) -> tuple[tuple[Any, ...], Optional[tuple[Any, ...]]]:
    """Return (exact_fingerprint, revision_slot_key) for a normalized sales line.

    - ``exact_fingerprint`` identifies an exact replay / duplicate line.
    - ``revision_slot_key`` identifies the same invoice/document slot within a
      business & fiscal year so modified lines (e.g., corrected quantities or
      totals on the same invoice) can be held for review instead of silently
      overwriting or double-counting.
    """
    biz_scope = business_id if business_id is not None else 0
    src = normalize_token(source_system) or "file_upload"
    fy = indian_fiscal_year(transaction_date)
    date_str = transaction_date.strftime("%Y-%m-%d")
    prod_name_key = normalize_token(product_name)
    prod_id_key = normalize_token(product_id)
    line_key = normalize_token(line_item_id)
    cust_key = normalize_token(customer_id) or normalize_token(customer_name)
    qty_val = round(float(quantity), 4)
    tot_val = round(float(total_amount), 2)

    inv_series, inv_num = parse_invoice_series_and_number(invoice_id)
    has_invoice = bool(inv_series or inv_num)

    if has_invoice:
        exact_fp: tuple[Any, ...] = (
            "inv",
            biz_scope,
            src,
            fy,
            inv_series,
            inv_num,
            line_key,
            prod_id_key,
            date_str,
            prod_name_key,
            qty_val,
            tot_val,
        )
        slot_discriminator = line_key or prod_id_key or prod_name_key
        revision_slot: Optional[tuple[Any, ...]] = (
            "slot_inv",
            biz_scope,
            fy,
            inv_series,
            inv_num,
            slot_discriminator,
        )
        return exact_fp, revision_slot

    exact_fp = (
        "date",
        biz_scope,
        src,
        fy,
        date_str,
        cust_key,
        line_key,
        prod_id_key,
        prod_name_key,
        qty_val,
        tot_val,
    )
    return exact_fp, None


def strip_business_scope(fingerprint: tuple[Any, ...]) -> tuple[Any, ...]:
    """Normalize a fingerprint when comparing across callers omitting business_id."""
    if len(fingerprint) >= 2 and isinstance(fingerprint[1], int):
        return (fingerprint[0], 0, *fingerprint[2:])
    return fingerprint
