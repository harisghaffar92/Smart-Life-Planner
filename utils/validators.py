"""Strict input and boundary validation helpers for Smart Life Planner."""

from __future__ import annotations

from datetime import datetime
import math
from typing import Iterable

MAX_TRAVELLERS = 50
MAX_TRIP_DAYS = 30
MAX_BUDGET_PKR = 50_000_000.0


class ValidationError(ValueError):
    """Raised when user input or model data violates domain constraints."""


def is_valid_finite_number(val: object) -> bool:
    """Return True if val is a real int/float (not bool) and is finite."""
    if isinstance(val, bool):
        return False
    if not isinstance(val, (int, float)):
        return False
    return math.isfinite(val)


def validate_positive_finite_number(
    val: object,
    name: str = "Value",
    max_value: float | None = None,
) -> float:
    """Validate that val is a finite number strictly greater than zero."""
    if not is_valid_finite_number(val):
        raise ValidationError(f"{name} must be a valid finite number.")
    num = float(val)
    if num <= 0:
        raise ValidationError(f"{name} must be greater than zero.")
    if max_value is not None and num > max_value:
        raise ValidationError(f"{name} cannot exceed {max_value:,.0f}.")
    return num


def validate_non_negative_finite_number(
    val: object,
    name: str = "Value",
    max_value: float | None = None,
) -> float:
    """Validate that val is a finite number >= 0."""
    if not is_valid_finite_number(val):
        raise ValidationError(f"{name} must be a valid finite number.")
    num = float(val)
    if num < 0:
        raise ValidationError(f"{name} cannot be negative.")
    if max_value is not None and num > max_value:
        raise ValidationError(f"{name} cannot exceed {max_value:,.0f}.")
    return num


def validate_positive_int(
    val: object,
    name: str = "Value",
    max_value: int | None = None,
) -> int:
    """Validate that val is an integer strictly greater than zero (rejects bool/float)."""
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValidationError(f"{name} must be a positive integer.")
    if val <= 0:
        raise ValidationError(f"{name} must be greater than zero.")
    if max_value is not None and val > max_value:
        raise ValidationError(f"{name} cannot exceed {max_value}.")
    return val


def validate_non_negative_int(
    val: object,
    name: str = "Value",
    max_value: int | None = None,
) -> int:
    """Validate that val is an integer >= 0 (rejects bool/float)."""
    if isinstance(val, bool) or not isinstance(val, int):
        raise ValidationError(f"{name} must be a non-negative integer.")
    if val < 0:
        raise ValidationError(f"{name} cannot be negative.")
    if max_value is not None and val > max_value:
        raise ValidationError(f"{name} cannot exceed {max_value}.")
    return val


def validate_non_empty_string(val: object, name: str = "Text") -> str:
    """Validate that val is a string with non-whitespace content and return trimmed value."""
    if not isinstance(val, str):
        raise ValidationError(f"{name} must be a text string.")
    cleaned = val.strip()
    if not cleaned:
        raise ValidationError(f"{name} cannot be empty or blank.")
    return cleaned


def validate_menu_choice(val: object, valid_choices: Iterable[str]) -> str:
    """Validate that val matches one of the allowed menu choice strings."""
    cleaned = validate_non_empty_string(val, "Menu choice")
    allowed = list(valid_choices)
    if cleaned not in allowed:
        raise ValidationError(
            f"Invalid choice '{cleaned}'. Expected one of: {', '.join(allowed)}."
        )
    return cleaned


def validate_days_and_nights(
    days: object,
    nights: object,
    max_days: int = MAX_TRIP_DAYS,
) -> tuple[int, int]:
    """Validate trip duration: 1 <= days <= max_days and 0 <= nights <= days."""
    valid_days = validate_positive_int(days, "Days", max_value=max_days)
    valid_nights = validate_non_negative_int(nights, "Nights", max_value=max_days)
    if valid_nights > valid_days:
        raise ValidationError(
            f"Nights ({valid_nights}) cannot exceed Days ({valid_days})."
        )
    return valid_days, valid_nights


def validate_travellers(
    travellers: object,
    max_travellers: int = MAX_TRAVELLERS,
) -> int:
    """Validate traveller count within supported caps."""
    return validate_positive_int(travellers, "Travellers", max_value=max_travellers)


def validate_date_string(date_str: object, name: str = "Date") -> str:
    """Validate a date string in YYYY-MM-DD format."""
    cleaned = validate_non_empty_string(date_str, name)
    try:
        datetime.strptime(cleaned, "%Y-%m-%d")
    except ValueError as exc:
        raise ValidationError(f"{name} must be in YYYY-MM-DD format.") from exc
    return cleaned
