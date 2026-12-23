"""Validate user input before it reaches ledger calculations or staged files."""
from datetime import date, datetime
from decimal import Decimal
import re
from typing import Any

_INR = re.compile(
    r"(?:₹|INR)?[ \t]*-?(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,2}(?:,[0-9]{2})+,[0-9]{3})(?:\.[0-9]{1,2})?",
    re.I,
)
_DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}(?:[T ][0-9]{2}:[0-9]{2}(?::[0-9]{2}(?:\.[0-9]{1,6})?)?(?:Z|[+-][0-9]{2}:[0-9]{2})?)?")


def input_paise(raw: Any) -> int:
    """Allow ungrouped INR, western grouping and Indian digit grouping. Never round a user's input."""
    value = str(raw).strip()
    if len(value) > 48 or not _INR.fullmatch(value):
        raise ValueError("Enter an INR amount with valid comma grouping and at most two decimal places.")
    amount = Decimal(re.sub(r"^(?:₹|INR)", "", value, flags=re.I).strip().replace(",", ""))
    if amount.copy_abs() >= Decimal("1e16"):
        raise ValueError("Amount exceeds the supported INR range.")
    return int(amount * 100)


def input_day(raw: Any) -> date:
    """Preserve the local calendar date of a complete ISO date or timestamp."""
    value = str(raw).strip()
    if not _DAY.fullmatch(value):
        raise ValueError("Supply YYYY-MM-DD or a complete ISO timestamp.")
    if len(value) == 10:
        return date.fromisoformat(value)
    if value[-6:-5] in ("+", "-") and int(value[-2:]) > 59:
        raise ValueError("Invalid UTC offset.")
    return datetime.fromisoformat(value).date()
