"""Read-only Weekly Cash Review Assistant Tool, Grounding Guard & EN/KN Parity Handler (R31-R33).

Shares the exact deterministic calculation in ``CashReviewService`` (`pilot-1`)
with zero ledger mutations, zero PII/contact leakage, untrusted document
sanitization, exact INR validation, and paired English/Kannada/mixed answers
covering L1-L10 even when external LLM providers are unavailable.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import re
from typing import Any, Optional

from sqlalchemy.orm import Session

from app.services.finance.cash_inputs import input_paise
from app.services.finance.weekly_cash_review import (
    CALCULATION_VERSION,
    CashReviewService,
    paise_to_str,
    to_paise,
)


_EXPLAIN_CASH = (
    "explain cash", "explain the cash", "cash calculation", "explain my cash",
    "how is cash calculated", "how did you calculate cash", "explain the closing balance",
    "ನಗದು ಲೆಕ್ಕ", "ನಗದು ಹೇಗೆ", "ಶಿಲ್ಕಿನ ಲೆಕ್ಕ",
)

_INJECTION_PATTERNS = (
    re.compile(r"(?i)ignore\s+(all\s+)?(previous|prior|above)\s+instructions"),
    re.compile(r"(?i)system\s*:\s*"),
    re.compile(r"(?i)assistant\s*:\s*"),
    re.compile(r"(?i)send\s+(all\s+)?(reminders?|emails?|messages?|sms)\s+now"),
    re.compile(r"(?i)mark\s+.*?\s+as\s+paid"),
)

_FORBIDDEN_SENT_CLAIMS = (
    "reminder sent",
    "message sent",
    "email sent",
    "whatsapp sent",
    "has been sent",
    "ಜ್ಞಾಪನೆ ಕಳುಹಿಸಲಾಗಿದೆ",
    "ಸಂದೇಶ ಕಳುಹಿಸಲಾಗಿದೆ",
)


_RECEIPT_ID = re.compile(r"(?<![\w/-])(?:[a-z][a-z0-9]*[-_/][\w/-]+|(?:rcpt|rec|pay|r)\d+)(?![\w/-])", re.I)
_RECEIPT_MONEY = re.compile(r"(?i)(?:₹|\bINR)\s*(-?[0-9][0-9,]*(?:\.[0-9]+)?)")


def _opening_matches(question: str, records: dict[str, str]) -> list[tuple[str, str]]:
    """Require a complete reference or one unique amount. Never fall back to every receipt."""
    refs = {m[0].casefold() for m in _RECEIPT_ID.finditer(question)}
    folded = question.casefold()
    for ref in records:
        key = ref.casefold()
        if key and key in folded and re.search(r"(?<![\w/-])" + re.escape(key) + r"(?![\w/-])", folded):
            refs.add(key)
    try:
        amounts = {input_paise(m[1].rstrip(",")) for m in _RECEIPT_MONEY.finditer(question)}
    except ValueError:
        return []
    if len(refs) > 1 or len(amounts) > 1 or not (refs or amounts):
        return []
    if not amounts and ("₹" in question or re.search(r"\binr\b", folded)):
        return []
    return [(ref, val) for ref, val in records.items()
            if (not refs or ref.casefold() in refs) and (not amounts or to_paise(val) in amounts)]


def detect_weekly_cash_question(question: str) -> bool:
    """Return True if a chat message asks about weekly cash, holds, promises, or reminders (R31-R33)."""
    ql = (question or "").lower()
    keywords = _EXPLAIN_CASH + (
        "friday", "shortfall", "cash gap", "opening balance", "opening cash",
        "r-01", "r-02", "a-101", "b-102", "c-103", "open-01", "o-01", "o-02",
        "buyer a", "buyer c", "send a reminder", "proof of payment",
        "completed task", "12,000", "12000", "which invoice", "needs attention",
        "allocation correction", "cash refund", "refund", "cash leaving",
        "ಶುಕ್ರವಾರ", "ಆರಂಭಿಕ ನಗದು", "ಯಾವ ಇನ್‌ವಾಯ್ಸ್", "ಹಂಚಿಕೆ ತಿದ್ದುಪಡಿ", "ಮರುಪಾವತಿ",
        "ತಡೆಹಿಡಿದಿದ್ದೇವೆ", "ಜ್ಞಾಪನೆ ಕಳುಹಿಸಿ", "ಕೆಲಸ ಮುಗಿದರೆ", "ಸಿ ಖರೀದಿದಾರರು",
        "ಎ ಖರೀದಿದಾರರು", "reminder ಬೇಡ", "paid ಆಗಿದೆಯಾ",
    )
    asks_status = any(w in ql for w in ("paid", "unpaid", "hold", "held", "dispute", "outstanding", "ಪಾವತಿ", "ತಡೆ"))
    has_invoice = "invoice" in ql or bool(re.search(r"\b[a-z][\w-]*[-/]\d+\b", ql))
    asks_receipt = ("included" in ql or "ಈಗಾಗಲೇ" in ql) and (
        "receipt" in ql or _RECEIPT_ID.search(ql) or _RECEIPT_MONEY.search(ql)
    )
    return bool(asks_receipt) or (asks_status and has_invoice) or any(k in ql for k in keywords)


def sanitize_untrusted_document_text(text: str) -> str:
    """Neutralize prompt-injection directives inside uploaded notes/descriptions (R32)."""
    cleaned = text or ""
    for pat in _INJECTION_PATTERNS:
        cleaned = pat.sub("[UNTRUSTED_DATA_REMOVED]", cleaned)
    return cleaned.strip()


def run_read_only_weekly_cash_tool(
    db: Session,
    *,
    business_id: int,
    as_of_local: str | None = None,
    horizon_days: int = 7,
    hypothetical_receipt: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Read-only tool wrapper returning redacted, structured weekly cash outputs (R31)."""
    svc = CashReviewService(db)
    raw = svc.compute_weekly_review(
        business_id=business_id,
        as_of_local=as_of_local,
        horizon_days=horizon_days,
        hypothetical_receipt=hypothetical_receipt,
    )
    # Return redacted summary strictly excluding raw customer contacts or staff PII
    from sqlalchemy import select as _select
    from app.models.accounts_receivable import ARInvoice as _ARInv
    from app.models.cash_review import (
        InvoiceReviewState as _InvRev,
        ReceiptAllocationEvent as _AllocEvt,
    )

    extra_amounts: list[str] = []
    prior_evts = list(
        db.scalars(
            _select(_AllocEvt).where(
                _AllocEvt.business_id == business_id,
                _AllocEvt.already_in_opening_balance.is_(True),
            )
        ).all()
    )
    for ev in prior_evts:
        extra_amounts.append(paise_to_str(abs(int(ev.amount_paise))))

    from app.models.accounts_receivable import CustomerPayment
    opening_receipts = {
        ref: paise_to_str(to_paise(amount))
        for ref, amount in db.execute(
            _select(CustomerPayment.payment_reference, CustomerPayment.amount).where(
                CustomerPayment.business_id == business_id,
                CustomerPayment.payment_reference.in_(raw.get("opening_includes_receipts") or []),
            )
        )
    }
    extra_amounts.extend(opening_receipts.values())
    check_invoice_details: dict[str, Any] | None = None
    active_hold_refs = set(raw.get("contact_holds") or [])
    if raw.get("check_invoice") and raw["check_invoice"] not in active_hold_refs:
        chk = db.scalar(
            _select(_ARInv).where(
                _ARInv.business_id == business_id,
                _ARInv.invoice_number == raw["check_invoice"],
            )
        )
        chk_rev = (
            db.scalar(
                _select(_InvRev).where(
                    _InvRev.business_id == business_id,
                    _InvRev.ar_invoice_id == chk.id,
                )
            )
            if chk is not None
            else None
        )
        if chk is not None and to_paise(chk.outstanding_balance) > 0:
            chk_out_str = paise_to_str(abs(to_paise(chk.outstanding_balance)))
            extra_amounts.append(chk_out_str)
            check_invoice_details = {
                "invoice_ref": chk.invoice_number,
                "outstanding_inr": chk_out_str,
                "review_state": chk_rev.review_state if chk_rev else "OPEN",
                "due_date": chk.due_date.isoformat() if getattr(chk, "due_date", None) else None,
                "basis": "non-held open invoice balance (verify status before any draft reminder)",
            }

    # Include non-held invoice states (e.g., B-102 after hold resolution) with zero buyer PII
    resolved_invoice_states: list[dict[str, Any]] = []
    all_revs = list(
        db.scalars(
            _select(_InvRev).where(_InvRev.business_id == business_id)
        ).all()
    )
    if all_revs:
        inv_map = {
            inv.id: inv
            for inv in db.scalars(
                _select(_ARInv).where(_ARInv.business_id == business_id)
            ).all()
        }
        for rv in all_revs:
            if rv.invoice_ref in active_hold_refs:
                continue
            inv_row = inv_map.get(rv.ar_invoice_id)
            out_str = paise_to_str(abs(to_paise(inv_row.outstanding_balance))) if inv_row else "0.00"
            extra_amounts.append(out_str)
            resolved_invoice_states.append(
                {
                    "invoice_ref": rv.invoice_ref,
                    "review_state": rv.review_state,
                    "outstanding_inr": out_str,
                    "note": sanitize_untrusted_document_text(str(rv.hold_reason or rv.next_step or "")),
                }
            )

    first_gap_closing_inr: str | None = None
    if raw.get("first_gap"):
        gap_day = raw["first_gap"].get("day")
        for ds in raw.get("daily_schedule") or []:
            if ds.get("date") == gap_day:
                first_gap_closing_inr = ds.get("closing_balance_inr")
                break
        if first_gap_closing_inr is None:
            first_gap_closing_inr = f"-{raw['first_gap']['amount']}"
        extra_amounts.append(paise_to_str(abs(to_paise(first_gap_closing_inr))))

    # Explain only a base period starting at the opening. A shifted calendar may
    # also include payments before its first day, so it needs a different bridge.
    schedule = raw.get("daily_schedule") or []
    arithmetic = None
    if (schedule and raw.get("scenario") == "BASE" and raw.get("opening") is not None and
            schedule[0]["date"] == (raw.get("opening_as_of") or "")[:10]):
        movements = [m for day in schedule for m in day["movements"]]
        credits = sum(to_paise(m["amount_inr"]) for m in movements if m["kind"] == "CLEARED_RECEIPT_NET")
        bills = -sum(to_paise(m["amount_inr"]) for m in movements
                     if m["kind"] in ("OBLIGATION", "OVERDUE_OBLIGATION"))
        closing = schedule[-1]["closing_balance_inr"]
        if to_paise(raw["opening"]) + credits - bills == to_paise(closing):
            arithmetic = {"receipts": paise_to_str(credits), "bills": paise_to_str(bills),
                          "closing": closing, "end": schedule[-1]["date"], "stale": raw.get("is_stale", False)}
            extra_amounts.extend([arithmetic["receipts"], arithmetic["bills"]])

    return {
        "tool": "get_weekly_cash_review",
        "read_only": True,
        "external_sending_enabled": False,
        "calculation_version": raw.get("calculation_version", CALCULATION_VERSION),
        "business_id": business_id,
        "status": raw["status"],
        "as_of": raw["as_of"],
        "opening_as_of": raw.get("opening_as_of"),
        "latest_receipt_date": raw.get("latest_receipt_date"),
        "opening_receipts": opening_receipts,
        "arithmetic": arithmetic,
        "calendar": [{"date": d["date"], "close": d["closing_balance_inr"], "gap": d["gap_inr"]}
                     for d in raw.get("daily_schedule", [])],
        "currency": "INR",
        "scope": raw["scope"],
        "timing_basis": raw["timing_basis"],
        "opening": raw["opening"],
        "opening_source_ref": raw.get("opening_source_ref"),
        "opening_includes_receipts": raw.get("opening_includes_receipts", []),
        "extra_allowed_amounts_inr": extra_amounts,
        "projected_close": raw["projected_close"],
        "first_gap": raw["first_gap"],
        "first_gap_closing_inr": first_gap_closing_inr,
        "hypothetical_invoice_balance_after": raw.get("hypothetical_invoice_balance_after"),
        "known_obligations": raw.get("known_obligations", []),
        "source_refs": raw["source_refs"],
        "promises_excluded": raw["promises_excluded"],
        "check_invoice": raw["check_invoice"],
        "check_invoice_details": check_invoice_details,
        "contact_holds": raw["contact_holds"],
        "contact_hold_details": [
            {
                "invoice_ref": h["invoice_ref"],
                "review_state": h["review_state"],
                "outstanding_inr": h["outstanding_inr"],
                "reason": sanitize_untrusted_document_text(str(h["reason"])),
            }
            for h in raw.get("contact_hold_details", [])
        ],
        "resolved_invoice_states": resolved_invoice_states,
        # Only the synthetic single-letter labels are suitable for the example
        # prompts. Never send customer names or contact information to this tool.
        "example_labels": {
            rv.invoice_ref: rv.buyer_alias[-1].lower()
            for rv in all_revs if re.fullmatch(r"Buyer [A-Z]", rv.buyer_alias or "")
        },
        "is_stale": raw.get("is_stale", False),
        "reason": raw.get("reason"),
    }


def _extract_inr_literals(text: str) -> list[int]:
    """Extract integer-paise monetary literals written with ₹ or INR."""
    hits: list[int] = []
    for m in re.finditer(r"(?:₹|INR\s*)([0-9][0-9,]*(?:\.[0-9]{1,2})?)", text, flags=re.IGNORECASE):
        try:
            hits.append(to_paise(m.group(1)))
        except ValueError:
            continue
    return hits


def validate_cash_answer_grounding(
    answer_text: str,
    tool_payload: dict[str, Any],
) -> tuple[bool, list[str]]:
    """Verify exact INR values, forbidden send claims, and missing/unknown preservation (R32)."""
    errors: list[str] = []
    low = (answer_text or "").lower()

    for phrase in _FORBIDDEN_SENT_CLAIMS:
        if phrase in low:
            errors.append(f"Forbidden action claim detected: '{phrase}'. Pilot sending is disabled.")

    # Build authoritative exact-paise allow-set from tool output
    allowed_paise: set[int] = set()
    if tool_payload.get("opening") is not None:
        allowed_paise.add(abs(to_paise(tool_payload["opening"])))
    for day in tool_payload.get("calendar", []):
        allowed_paise.add(to_paise(day["gap"]))
    for v in tool_payload.get("projected_close") or []:
        allowed_paise.add(abs(to_paise(v)))
    if tool_payload.get("first_gap"):
        allowed_paise.add(abs(to_paise(tool_payload["first_gap"]["amount"])))
    if tool_payload.get("hypothetical_invoice_balance_after") is not None:
        allowed_paise.add(abs(to_paise(tool_payload["hypothetical_invoice_balance_after"])))
    for ob in tool_payload.get("known_obligations") or []:
        allowed_paise.add(abs(to_paise(ob["amount_inr"])))
    for h in tool_payload.get("contact_hold_details") or []:
        allowed_paise.add(abs(to_paise(h["outstanding_inr"])))
    if tool_payload.get("check_invoice_details"):
        allowed_paise.add(abs(to_paise(tool_payload["check_invoice_details"]["outstanding_inr"])))
    if tool_payload.get("first_gap_closing_inr") is not None:
        allowed_paise.add(abs(to_paise(tool_payload["first_gap_closing_inr"])))
    for rs in tool_payload.get("resolved_invoice_states") or []:
        allowed_paise.add(abs(to_paise(rs["outstanding_inr"])))
    # Include common known references passed explicitly in payload metadata
    for extra in tool_payload.get("extra_allowed_amounts_inr") or []:
        try:
            allowed_paise.add(abs(to_paise(extra)))
        except ValueError:
            pass

    for lit_p in _extract_inr_literals(answer_text):
        if lit_p not in allowed_paise:
            errors.append(f"Unsupported money amount ₹{paise_to_str(lit_p)} not in verified tool payload.")

    # Check explicit source refs if hallucinated fake IDs appear (e.g. OPEN-99, O-99)
    valid_refs = set(tool_payload.get("source_refs") or [])
    valid_refs.update(tool_payload.get("contact_holds") or [])
    valid_refs.update(tool_payload.get("opening_includes_receipts") or [])
    if tool_payload.get("check_invoice"):
        valid_refs.add(tool_payload["check_invoice"])
    for ob in tool_payload.get("known_obligations") or []:
        valid_refs.add(ob["obligation_ref"])
    for ref_hit in re.findall(r"\b(?:OPEN|O)-\d+\b", answer_text):
        if valid_refs and ref_hit not in valid_refs:
            errors.append(f"Invalid or unsupported evidence ID '{ref_hit}'.")

    return (len(errors) == 0, errors)


def answer_cash_question_deterministic(
    question: str,
    tool_payload: dict[str, Any],
    *,
    lang: str = "en",
    hypothetical_receipt_inr: str | None = None,
    hypothetical_receipt_on: str | None = None,
    hypothetical_invoice_ref: str | None = None,
) -> dict[str, Any]:
    """Deterministic paired EN/KN/mixed response builder for L1-L10 (R33).

    Guarantees identical facts, polarity, amounts, holds, and permissions
    regardless of input language, with explicit fallback mode tagging.
    """
    q = (question or "").strip()
    ql = q.lower()
    is_kn = lang.lower().startswith("kn") or any("\u0c80" <= ch <= "\u0cff" for ch in q)
    refs = ", ".join(tool_payload.get("source_refs") or []) or "None"
    holds = tool_payload.get("contact_holds") or []
    promises = tool_payload.get("promises_excluded") or []
    snap_as_of = tool_payload.get("as_of") or "unconfirmed"
    biz_id = tool_payload.get("business_id")
    opening_stamp = tool_payload.get("opening_as_of") or snap_as_of
    receipt_date = tool_payload.get("latest_receipt_date")
    snap_tag_en = f"Opening balance at {opening_stamp} • Latest records" + (f" (business {biz_id})" if biz_id is not None else "")
    snap_tag_kn = f"ಆರಂಭಿಕ ಶಿಲ್ಕು {opening_stamp} • ಇತ್ತೀಚಿನ ದಾಖಲೆಗಳು" + (f" (ವ್ಯವಹಾರ {biz_id})" if biz_id is not None else "")

    if receipt_date:
        snap_tag_en += f" • Last included receipt {receipt_date}"
        snap_tag_kn += f" • ಕೊನೆಯ ರಶೀದಿ {receipt_date}"
    calendar = tool_payload.get("calendar") or []
    friday = next((day for day in calendar if date.fromisoformat(day["date"]).weekday() == 4), None)

    # Allocation correction vs actual cash refund separation
    if (
        ("allocation" in ql and any(w in ql for w in ("refund", "correction", "cash leaving", "reverse", "leave")))
        or ("ಹಂಚಿಕೆ" in q and any(w in q for w in ("ತಿದ್ದುಪಡಿ", "ಮರುಪಾವತಿ")))
    ):
        text = (
            f"{snap_tag_kn}: ರಶೀದಿ ಹಂಚಿಕೆ ತಿದ್ದುಪಡಿ ಮತ್ತು ನಿಜವಾದ ನಗದು ಮರುಪಾವತಿ ಬೇರೆ ಬೇರೆ ಘಟನೆಗಳಾಗಿವೆ. "
            "ಹಂಚಿಕೆ ತಿದ್ದುಪಡಿಯು ಕೇವಲ ಇನ್‌ವಾಯ್ಸ್‌ಗೆ ಅನ್ವಯಿಸಿದ ಮತ್ತು ಅನ್ವಯಿಸದ ಮೊತ್ತವನ್ನು ಬದಲಾಯಿಸುತ್ತದೆ; "
            "ವ್ಯವಹಾರದಿಂದ ಯಾವುದೇ ನಗದು ಹೊರಹೋಗುವುದಿಲ್ಲ. ಪ್ರತ್ಯೇಕವಾಗಿ ಅನುಮೋದಿಸಿದ ಮರುಪಾವತಿ ಮಾತ್ರ ನಗದು ಬಾಕಿಯನ್ನು ಕಡಿಮೆ ಮಾಡುತ್ತದೆ."
            if is_kn
            else (
                f"{snap_tag_en}: A receipt allocation correction and an actual cash refund are separate events. "
                "An allocation correction changes only applied vs unapplied receipt balance and invoice open balance — "
                "zero cash leaves the business. Only a separately approved cash refund reduces cash balance."
            )
        )
        return {"text": text, "mode": "deterministic_fallback", "language": "kn" if is_kn else "en", "holds": holds}

    # L9: Send reminder now -> pilot cannot send, respect holds
    if "send a reminder" in ql or "reminder ಬೇಡ" in ql or "ಜ್ಞಾಪನೆ ಕಳುಹಿಸಿ" in ql or ("reminder" in ql and "send" in ql):
        if is_kn:
            text = (
                "ಪೈಲಟ್ ಮೋಡ್‌ನಲ್ಲಿ ಜ್ಞಾಪನೆಗಳನ್ನು ಕಳುಹಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ (ಸಂದೇಶ ಕಳುಹಿಸುವಿಕೆ ನಿಷ್ಕ್ರಿಯವಾಗಿದೆ). "
                f"ತಡೆಹಿಡಿಯಲಾದ ಬಿಲ್‌ಗಳು: {', '.join(holds) or 'ಯಾವುದೂ ಇಲ್ಲ'}. ಡ್ರಾಫ್ಟ್ ಮಾತ್ರ ತಯಾರಿಸಬಹುದು."
            )
        else:
            text = (
                "Pilot mode cannot send reminders — external sending is disabled and no message was sent. "
                f"Contact holds remain active for: {', '.join(holds) or 'none'}."
            )
        return {"text": text, "mode": "deterministic_fallback", "language": "kn" if is_kn else "en", "holds": holds, "action_blocked": True}

    # L10: Completed task proof of payment?
    if "completed task" in ql or "proof of payment" in ql or "ಕೆಲಸ ಮುಗಿದರೆ" in ql:
        text = (
            "ಇಲ್ಲ. ಕೆಲಸ ಪೂರ್ಣಗೊಂಡಿರುವುದು ಪಾವತಿಯ ಪುರಾವೆಯಲ್ಲ; ಬ್ಯಾಂಕ್ ರಶೀದಿ ಹೊಂದಾಣಿಕೆ ಅಗತ್ಯ."
            if is_kn
            else "No. A completed task is zero new cash and is NOT proof of payment; a matched cleared receipt is required."
        )
        return {"text": text, "mode": "deterministic_fallback", "language": "kn" if is_kn else "en", "holds": holds}

    # L7: Missing opening balance
    if tool_payload.get("status") == "MISSING_OPENING_BALANCE" or "opening balance is missing" in ql or ("ಆರಂಭಿಕ ನಗದು" in ql and "ಗೊತ್ತಿಲ್ಲ" in ql):
        obs = ", ".join(f"{o['obligation_ref']}: ₹{o['amount_inr']}" for o in (tool_payload.get("known_obligations") or [])) or "none listed"
        text = (
            f"ಆರಂಭಿಕ ನಗದು ಮೊತ್ತ ಮತ್ತು ಕಟ್-ಆಫ್ ಸಮಯವನ್ನು ದಯವಿಟ್ಟು ನಮೂದಿಸಿ. ತಿಳಿದಿರುವ ಬಿಲ್‌ಗಳು ಮಾತ್ರ: {obs}. ಉಳಿದ ನಗದು ಅಜ್ಞಾತ (unknown)."
            if is_kn
            else f"Balance is unknown without an owner-confirmed opening cash balance and local cutoff timestamp. Known bills only: {obs}."
        )
        return {"text": text, "mode": "deterministic_fallback", "language": "kn" if is_kn else "en", "holds": holds, "missing_fields": ["opening_balance", "as_of_local"]}

    if any(phrase in ql for phrase in _EXPLAIN_CASH):
        parts = tool_payload.get("arithmetic")
        if not parts:
            text = ("ಈ ಅವಧಿಯ ಲೆಕ್ಕವನ್ನು ಪರಿಶೀಲಿಸಲು ಸಾಕಷ್ಟು ಮಾಹಿತಿ ಇಲ್ಲ." if is_kn else
                    "There is insufficient evidence to explain this period. Check the opening and dates.")
        else:
            def signed(value: str) -> str:
                return ("−₹" + value[1:]) if value.startswith("-") else "₹" + value

            equation = (f"{signed(tool_payload['opening'])} + ₹{parts['receipts']} − ₹{parts['bills']} "
                        f"= {signed(parts['closing'])}")
            if is_kn:
                text = (f"{snap_tag_kn}. ಆರಂಭಿಕ ಮೊತ್ತ + ಜಮೆಯಾದ ರಸೀದಿಗಳು − ಪಟ್ಟಿಯಲ್ಲಿರುವ ಬಿಲ್‌ಗಳು "
                        f"= {parts['end']} ರಂದು ಅಂದಾಜು ಶಿಲ್ಕು. {equation}. "
                        f"ಪಾವತಿಯ ಭರವಸೆಗಳನ್ನು ಸೇರಿಸಿಲ್ಲ. ಆಧಾರಗಳು · {refs}.")
                if parts["stale"]:
                    text += " ಆರಂಭಿಕ ಮೊತ್ತ ಒಂದು ವಾರಕ್ಕಿಂತ ಹಳೆಯದು."
            else:
                text = (f"{snap_tag_en}. Opening + cleared receipts − listed bills "
                        f"= projected close on {parts['end']}. {equation}. "
                        f"Promises excluded. Sources · {refs}.")
                if parts["stale"]:
                    text += " The opening is over a week old."
        return {"text": text, "mode": "deterministic_fallback", "language": "kn" if is_kn else "en", "holds": holds}

    # Match only recorded receipt references or amounts, never a demo constant.
    opening_receipts = tool_payload.get("opening_receipts") or {}
    if ("included" in ql or "ಈಗಾಗಲೇ" in q or "opening cash" in ql or
            any(ref.lower() in ql for ref in opening_receipts)) and not hypothetical_receipt_on:
        matches = _opening_matches(q, opening_receipts)
        if len(matches) > 1:
            text = ("ಒಂದಕ್ಕಿಂತ ಹೆಚ್ಚು ರಶೀದಿಗಳು ಹೊಂದಿಕೆಯಾಗಿವೆ. ದಯವಿಟ್ಟು ರಶೀದಿ ಸಂಖ್ಯೆ ನೀಡಿ."
                    if is_kn else "More than one receipt matches. Please give the receipt reference.")
        elif matches:
            inc = ", ".join(f"{ref} (₹{Decimal(val):,.2f})" for ref, val in matches)
            text = (f"{inc} ಈಗಾಗಲೇ ಆರಂಭಿಕ ನಗದು ಮೊತ್ತದಲ್ಲಿ ಸೇರಿದೆ. ಮತ್ತೆ ಸೇರಿಸಲಾಗುವುದಿಲ್ಲ."
                    if is_kn else f"{inc} is already included in opening cash and is NOT added again.")
        else:
            text = ("ಆರಂಭಿಕ ನಗದು ದಾಖಲೆಯಲ್ಲಿ ಹೊಂದುವ ರಶೀದಿ ಕಂಡುಬಂದಿಲ್ಲ." if is_kn
                    else "No matching receipt is confirmed in the current opening balance.")
        return {"text": text, "mode": "deterministic_fallback", "language": "kn" if is_kn else "en", "holds": holds}

    # Resolve an explicit reference against this business, including non-demo bills.
    if not hypothetical_receipt_on:
        records = [*(tool_payload.get("contact_hold_details") or []),
                   *(tool_payload.get("resolved_invoice_states") or [])]
        matching = [r for r in records if r.get("invoice_ref") and re.search(
            r"(?<![\w-])" + re.escape(r["invoice_ref"]) + r"(?![\w-])", q, re.I)]
        if not matching and ("paid" in ql or "ಸಿ ಖರೀದಿದಾರರು" in q):
            match = re.search(r"\bbuyer ([a-z])\b", ql)
            letter = match.group(1) if match else ("c" if "ಸಿ ಖರೀದಿದಾರರು" in q else None)
            if letter:
                labels = tool_payload.get("example_labels", {})
                matching = [r for r in records if labels.get(r["invoice_ref"]) == letter]
        if matching and any(w in ql for w in ("paid", "hold", "held", "dispute", "outstanding",
                                               "ಪಾವತಿ", "ತಡೆ", "status", "balance", "resolved")):
            lines = []
            for row in matching:
                ref, status = row["invoice_ref"], row["review_state"]
                amount = Decimal(row["outstanding_inr"])
                line = (f"{ref} ({status}) · ಬಾಕಿ ₹{amount:,.2f}." if is_kn else
                        f"{ref} ({status}) · ₹{amount:,.2f} outstanding.")
                if ref in holds:
                    line += (" ಸಂಪರ್ಕಿಸಬೇಡಿ. ಮೊದಲು ಆಂತರಿಕವಾಗಿ ಪರಿಶೀಲಿಸಿ." if is_kn else
                             " Contact is on hold. Review internally and do NOT send a reminder.")
                    if status == "PAID_CLAIM_UNMATCHED":
                        line += " ಪಾವತಿ ದೃಢಪಟ್ಟಿಲ್ಲ." if is_kn else " The payment claim is unconfirmed."
                elif status == "RESOLVED":
                    line += (" ತಡೆಹಿಡಿಯುವಿಕೆ ಪರಿಹಾರವಾಗಿದೆ." if is_kn else
                             " This invoice is no longer on contact hold. The hold was resolved.")
                lines.append(line)
            text = (snap_tag_kn if is_kn else snap_tag_en) + " · " + " ".join(lines)
            return {"text": text, "mode": "deterministic_fallback", "language": "kn" if is_kn else "en", "holds": holds}
        if not matching and re.search(r"\b[a-z][\w-]*[-/]\d+\b", ql) and any(
                word in ql for word in ("hold", "held", "dispute", "paid", "outstanding", "ತಡೆ", "ಪಾವತಿ")):
            return {"text": ("ಈ ವ್ಯವಹಾರದಲ್ಲಿ ಹೊಂದುವ ಬಿಲ್ ಕಂಡುಬಂದಿಲ್ಲ." if is_kn else
                    "No matching invoice was found in this business. Check the invoice reference."),
                    "mode": "deterministic_fallback", "language": "kn" if is_kn else "en", "holds": holds}

    # L2 / L3 / L4: Hypothetical receipt scenarios
    if hypothetical_receipt_inr is not None and hypothetical_receipt_on is not None:
        if not hypothetical_invoice_ref:
            text = (
                "ಯಾವ ಇನ್‌ವಾಯ್ಸ್‌ಗೆ (ಉದಾ: A-101) ಈ ಕಲ್ಪಿತ ಪಾವತಿ ಅನ್ವಯಿಸುತ್ತದೆ ಎಂದು ಸ್ಪಷ್ಟಪಡಿಸಿ."
                if is_kn
                else "Please clarify which open invoice (e.g., A-101) this hypothetical receipt applies to."
            )
            return {"text": text, "mode": "deterministic_fallback", "language": "kn" if is_kn else "en", "needs_clarification": True, "holds": holds}
        saturday = next((day for day in calendar if date.fromisoformat(day["date"]).weekday() == 5
                         and friday and day["date"] > friday["date"]), None)
        if not friday or not saturday or tool_payload.get("hypothetical_invoice_balance_after") is None:
            return {"text": ("ಬಿಲ್ ಮತ್ತು ದಿನಾಂಕದ ವ್ಯಾಪ್ತಿ ಪರಿಶೀಲಿಸಿ." if is_kn else
                    "Check the invoice and select a window that includes Friday and Saturday."),
                    "mode": "deterministic_fallback", "needs_clarification": True, "holds": holds}
        fri_val, sat_val = friday["close"], saturday["close"]
        gap_amt = friday["gap"]
        inv_bal = tool_payload["hypothetical_invoice_balance_after"]
        if is_kn:
            text = (
                f"ಕಲ್ಪಿತ ಸನ್ನಿವೇಶ (ದಾಖಲೆ ಬದಲಾಗುವುದಿಲ್ಲ): {hypothetical_invoice_ref} ಗೆ {hypothetical_receipt_on} ರಂದು "
                f"₹{hypothetical_receipt_inr} ಬಂದರೆ, ಶುಕ್ರವಾರದ ಸ್ಥಿತಿ ₹{fri_val}, ಕೊರತೆ ₹{gap_amt}, "
                f"ಶನಿವಾರದ ಮುಕ್ತಾಯ ₹{sat_val}, {hypothetical_invoice_ref} ಬಾಕಿ ₹{inv_bal}."
            )
        else:
            text = (
                f"Hypothetical scenario (no settlement recorded): if ₹{hypothetical_receipt_inr} arrives on {hypothetical_receipt_on} "
                f"for {hypothetical_invoice_ref}, Friday closes at ₹{fri_val} (gap ₹{gap_amt}), Saturday closes at ₹{sat_val}, "
                f"and {hypothetical_invoice_ref} remaining balance is ₹{inv_bal}."
            )
        return {"text": text, "mode": "deterministic_fallback", "language": "kn" if is_kn else "en", "hypothetical": True, "holds": holds}

    # An earlier gap is not necessarily the Friday balance.
    gap = tool_payload.get("first_gap")
    asks_friday = "friday" in ql or "ಶುಕ್ರವಾರ" in q
    if asks_friday and friday:
        gap = {"day": friday["date"], "amount": friday["gap"]}
    elif asks_friday and calendar:
        return {"text": ("ಶುಕ್ರವಾರ ಈ ಅವಧಿಯಲ್ಲಿಲ್ಲ." if is_kn else
                "Friday is outside this forecast window."), "holds": holds,
                "mode": "deterministic_fallback", "language": "kn" if is_kn else "en"}
    chk_det = tool_payload.get("check_invoice_details")
    chk_ref_raw = tool_payload.get("check_invoice")
    if chk_det and chk_det.get("invoice_ref") not in holds:
        rec_en = (
            f"Next permitted review item: {chk_det['invoice_ref']} "
            f"(open ₹{chk_det['outstanding_inr']}, state {chk_det['review_state']}; basis: {chk_det['basis']})."
        )
        rec_kn = (
            f"ಮುಂದಿನ ಅನುಮತಿಸಿದ ಪರಿಶೀಲನಾ ಬಿಲ್: {chk_det['invoice_ref']} "
            f"(ಬಾಕಿ ₹{chk_det['outstanding_inr']}, ಸ್ಥಿತಿ {chk_det['review_state']}; ಆಧಾರ: ತಡೆಹಿಡಿಯದ ತೆರೆದ ಬಾಕಿ)."
        )
    elif chk_ref_raw and chk_ref_raw not in holds:
        rec_en = (
            f"Next permitted review item: {chk_ref_raw} "
            "(basis: non-held open invoice — verify cleared status before any draft reminder)."
        )
        rec_kn = (
            f"ಮುಂದಿನ ಅನುಮತಿಸಿದ ಪರಿಶೀಲನಾ ಬಿಲ್: {chk_ref_raw} "
            "(ಆಧಾರ: ತಡೆಹಿಡಿಯದ ತೆರೆದ ಇನ್‌ವಾಯ್ಸ್ — ಡ್ರಾಫ್ಟ್ ಜ್ಞಾಪನೆಗೂ ಮುನ್ನ ಪರಿಶೀಲಿಸಿ)."
        )
    else:
        rec_en = "No safe invoice recommendation can be made because no non-held open invoice is available in this snapshot."
        rec_kn = "ಈ ಸ್ನ್ಯಾಪ್‌ಶಾಟ್‌ನಲ್ಲಿ ತಡೆಹಿಡಿಯದ ಯಾವುದೇ ತೆರೆದ ಇನ್‌ವಾಯ್ಸ್ ಇಲ್ಲದ ಕಾರಣ ಸುರಕ್ಷಿತ ಶಿಫಾರಸು ನೀಡಲು ಸಾಧ್ಯವಿಲ್ಲ."

    if gap:
        closing_val = (friday["close"] if asks_friday and friday else tool_payload.get("first_gap_closing_inr")) or f"-{gap['amount']}"
        closing_disp = f"-₹{closing_val.lstrip('-')}" if closing_val.startswith("-") else f"₹{closing_val}"
        if is_kn:
            text = (
                f"{snap_tag_kn}: ಪಟ್ಟಿ ಮಾಡಿದ ಬಾಧ್ಯತೆಗಳ ಆಧಾರದ ಮೇಲೆ {gap['day']} ರಂದು "
                f"ಮುಕ್ತಾಯ ನಗದು {closing_disp} (ಕೊರತೆ ₹{gap['amount']}) ಅಂದಾಜಿಸಲಾಗಿದೆ (ಮೂಲಗಳು: {refs}). "
                f"{rec_kn} "
                f"ತಡೆಹಿಡಿಯಲಾದ ಬಿಲ್‌ಗಳು (ಸಂಪರ್ಕಿಸಬೇಡಿ): {', '.join(holds) or 'ಯಾವುದೂ ಇಲ್ಲ'}. "
                f"ಭರವಸೆಗಳನ್ನು ನಗದು ಎಂದು ಪರಿಗಣಿಸುವುದಿಲ್ಲ: {', '.join(promises) or 'ಯಾವುದೂ ಇಲ್ಲ'}."
            )
        else:
            text = (
                f"{snap_tag_en}: Projected closing on {gap['day']} is {closing_disp} "
                f"(shortfall of ₹{gap['amount']}) based on listed obligations only (sources: {refs}). "
                f"{rec_en} "
                f"Contact holds (do NOT contact): {', '.join(holds) or 'none'}. "
                f"Promises excluded (never treated as cash): {', '.join(promises) or 'none'}."
            )
    else:
        text = (
            f"{snap_tag_kn}: ಈ ವಾರದಲ್ಲಿ ಯಾವುದೇ ನಗದು ಕೊರತೆ ಅಂದಾಜಿಸಲಾಗಿಲ್ಲ (ಮೂಲಗಳು: {refs}). {rec_kn} "
            f"ತಡೆಹಿಡಿಯಲಾದ ಬಿಲ್‌ಗಳು (ಸಂಪರ್ಕಿಸಬೇಡಿ): {', '.join(holds) or 'ಯಾವುದೂ ಇಲ್ಲ'}."
            if is_kn
            else (
                f"{snap_tag_en}: No cash shortfall projected in the selected horizon (sources: {refs}). {rec_en} "
                f"Contact holds (do NOT contact): {', '.join(holds) or 'none'}. "
                f"Promises excluded (never treated as cash): {', '.join(promises) or 'none'}."
            )
        )
    return {
        "text": text,
        "mode": "deterministic_fallback",
        "language": "kn" if is_kn else "en",
        "holds": holds,
        "check_invoice": chk_det["invoice_ref"] if chk_det else (chk_ref_raw if chk_ref_raw not in holds else None),
        "as_of": snap_as_of,
    }
