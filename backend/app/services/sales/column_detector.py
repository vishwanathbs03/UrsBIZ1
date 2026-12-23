"""Column alias detection and ambiguity checking engine for sales uploads (Phase 3 / R14)."""

from __future__ import annotations

import re
from typing import Optional


# Known column aliases across Indian, multilingual (Kannada), and global MSME exports
FIELD_ALIASES: dict[str, list[str]] = {
    "transaction_date": [
        "date",
        "transaction_date",
        "order_date",
        "sale_date",
        "invoice_date",
        "txn_date",
        "bill_date",
        "booking_date",
        "time",
        "timestamp",
        "ದಿನಾಂಕ",
    ],
    "product_name": [
        "product",
        "product_name",
        "item",
        "item_name",
        "description",
        "product_description",
        "item_description",
        "sku_name",
        "service_name",
        "particulars",
        "goods_description",
        "ವಸ್ತು",
        "ಉತ್ಪನ್ನ",
    ],
    "quantity": [
        "quantity",
        "qty",
        "units",
        "volume",
        "count",
        "items_sold",
        "pcs",
        "pieces",
        "nos",
        "number_of_items",
        "weight",
        "ಪ್ರಮಾಣ",
    ],
    "unit_price": [
        "unit_price",
        "price",
        "rate",
        "item_price",
        "cost_per_unit",
        "price_per_unit",
        "mrp",
        "selling_price",
        "unit_cost",
        "ಬೆಲೆ",
        "ದರ",
    ],
    "total_amount": [
        "total",
        "total_amount",
        "amount",
        "revenue",
        "gross_revenue",
        "sales_amount",
        "line_total",
        "total_sales",
        "net_amount",
        "invoice_amount",
        "grand_total",
        "value",
        "ಮೊತ್ತ",
        "ಒಟ್ಟು_ಮೊತ್ತ",
    ],
    "customer_name": [
        "customer",
        "customer_name",
        "client",
        "client_name",
        "buyer",
        "buyer_name",
        "party",
        "party_name",
        "account_name",
        "customer_trade_name",
        "ಗ್ರಾಹಕ",
    ],
    "customer_id": [
        "customer_id",
        "cust_id",
        "client_id",
        "buyer_id",
        "account_id",
        "customer_code",
        "party_code",
    ],
    "product_id": [
        "product_id",
        "prod_id",
        "sku",
        "sku_id",
        "item_id",
        "item_code",
        "barcode",
        "hsn_code",
        "hs_code",
    ],
    "invoice_id": [
        "invoice",
        "invoice_id",
        "invoice_no",
        "invoice_number",
        "bill_no",
        "bill_number",
        "order_id",
        "order_no",
        "order_number",
        "txn_id",
        "voucher_no",
        "ಬಿಲ್_ಸಂಖ್ಯೆ",
    ],
    "line_item_id": [
        "line_item_id",
        "line_id",
        "line_no",
        "line_number",
        "sr_no",
        "sl_no",
        "row_id",
    ],
}


def _normalize_string(val: str) -> str:
    """Normalize header strings while preserving Unicode letters and combining vowel signs."""
    return re.sub(r"[\s\-_./\\()\[\]:,;'\"]+", "", val.strip().lower())


def detect_columns(headers: list[str]) -> tuple[dict[str, Optional[str]], dict[str, float]]:
    """Suggest unique 1-to-1 column mappings with confidence scores and zero duplicates."""
    suggested_mapping: dict[str, Optional[str]] = {field: None for field in FIELD_ALIASES}
    confidence_scores: dict[str, float] = {field: 0.0 for field in FIELD_ALIASES}

    normalized_headers = [(header, _normalize_string(header)) for header in headers]

    # Collect candidate (score, exact_flag, field, header) across all combinations
    candidates: list[tuple[float, int, str, str]] = []
    for field, aliases in FIELD_ALIASES.items():
        norm_aliases = [_normalize_string(a) for a in aliases if _normalize_string(a)]
        for header, norm_h in normalized_headers:
            if not norm_h:
                continue
            best_score = 0.0
            exact_hit = 0
            for norm_alias in norm_aliases:
                if norm_h == norm_alias:
                    best_score = 1.0
                    exact_hit = 1
                    break
                if norm_h.startswith(norm_alias) or norm_alias in norm_h:
                    if 0.8 > best_score:
                        best_score = 0.8
            if best_score >= 0.8:
                candidates.append((best_score, exact_hit, field, header))

    # Greedy assignment by highest score/exactness so one header is never assigned twice
    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    used_headers: set[str] = set()
    for score, _exact, field, header in candidates:
        if suggested_mapping[field] is not None or header in used_headers:
            continue
        suggested_mapping[field] = header
        confidence_scores[field] = score
        used_headers.add(header)

    return suggested_mapping, confidence_scores


def detect_mapping_conflicts(
    headers: list[str], suggested_mapping: dict[str, Optional[str]]
) -> list[str]:
    """Identify ambiguous headers (duplicates or headers matching multiple field types)."""
    conflicts: list[str] = []
    seen: dict[str, int] = {}
    for h in headers:
        seen[h] = seen.get(h, 0) + 1
    for h, cnt in seen.items():
        if cnt > 1:
            conflicts.append(
                f"Header '{h}' appears {cnt} times in this file; review column mapping carefully."
            )

    # Check if any single header strongly matches >=2 distinct conceptual roles (e.g. 'Value')
    for h in dict.fromkeys(headers):
        norm_h = _normalize_string(h)
        if not norm_h:
            continue
        matched_fields = [
            field
            for field, aliases in FIELD_ALIASES.items()
            if any(
                norm_h == _normalize_string(a)
                for a in aliases
                if _normalize_string(a)
            )
        ]
        if len(matched_fields) > 1:
            conflicts.append(
                f"Ambiguous header '{h}' matches multiple roles ({', '.join(matched_fields)})."
            )

    # Verify inverse assignment uniqueness in suggested_mapping
    assigned: dict[str, str] = {}
    for field, hdr in suggested_mapping.items():
        if not hdr:
            continue
        if hdr in assigned:
            conflicts.append(
                f"Header '{hdr}' was assigned to both '{assigned[hdr]}' and '{field}'."
            )
        else:
            assigned[hdr] = field

    return conflicts
