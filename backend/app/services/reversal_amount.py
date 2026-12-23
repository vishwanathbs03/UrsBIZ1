"""Exact monetary input for queued and directly executed allocation corrections."""
from decimal import Context, Decimal, InvalidOperation
import json


class InvalidJobPayload(ValueError):
    """An invalid stored job cannot be repaired by another claim."""


def reversal_amount(raw):
    if isinstance(raw, bool) or not isinstance(raw, (str, int, float, Decimal)):
        raise InvalidJobPayload("Expected a decimal INR amount.")
    try:
        amount = Decimal(str(raw))
    except InvalidOperation as exc:
        raise InvalidJobPayload("Invalid INR amount.") from exc
    if not amount.is_finite() or not 0 < amount <= Decimal("9999999999999999.99"):
        raise InvalidJobPayload("Amount outside the positive NUMERIC(18,2) range.")
    cents = amount.quantize(Decimal("0.01"), context=Context(prec=18))
    if cents != amount:
        raise InvalidJobPayload("Fractional paise not permitted.")
    return cents


def encode_payload(job_type, payload):
    if not isinstance(payload, dict):
        raise InvalidJobPayload("Expected a job object.")
    if job_type in ("AR_REVERSAL", "AP_REVERSAL"):
        payload = {**payload, "reversed_amount": str(reversal_amount(payload.get("reversed_amount")))}
    return json.dumps(payload, allow_nan=False)


def read_payload(job_type, raw):
    try:
        payload = json.loads(raw, parse_float=Decimal) if isinstance(raw, str) else raw
    except (ValueError, InvalidOperation) as exc:
        raise InvalidJobPayload("Invalid stored job JSON.") from exc
    if not isinstance(payload, dict):
        raise InvalidJobPayload("Expected a stored job object.")
    if job_type in ("AR_REVERSAL", "AP_REVERSAL"):
        return {**payload, "reversed_amount": reversal_amount(payload.get("reversed_amount"))}
    return payload
