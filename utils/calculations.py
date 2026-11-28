"""Pure math and cost-calculation helpers for Smart Life Planner."""

from __future__ import annotations

import math

from utils.validators import (
    validate_non_negative_finite_number,
    validate_non_negative_int,
    validate_positive_finite_number,
    validate_positive_int,
)


def calculate_rooms_required(travellers: int, room_capacity: int) -> int:
    """Compute required rooms using ceiling division of travellers by room capacity."""
    valid_travellers = validate_positive_int(travellers, "Travellers")
    valid_capacity = validate_positive_int(room_capacity, "Room capacity")
    return math.ceil(valid_travellers / valid_capacity)


def calculate_accommodation_cost(
    room_cost_per_night: float,
    rooms: int,
    nights: int,
) -> float:
    """Compute accommodation total; always returns 0.0 for zero-night trips."""
    valid_room_cost = validate_non_negative_finite_number(
        room_cost_per_night, "Room cost per night"
    )
    valid_rooms = validate_positive_int(rooms, "Rooms")
    valid_nights = validate_non_negative_int(nights, "Nights")
    if valid_nights == 0:
        return 0.0
    return round(valid_room_cost * valid_rooms * valid_nights, 2)


def calculate_emergency_allowance(subtotal: float, rate: float = 0.10) -> float:
    """Calculate emergency allowance as a finite percentage rate of subtotal."""
    valid_subtotal = validate_non_negative_finite_number(subtotal, "Subtotal")
    valid_rate = validate_non_negative_finite_number(rate, "Emergency rate", max_value=1.0)
    return round(valid_subtotal * valid_rate, 2)


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Divide numerator by denominator safely, returning default when denominator is 0."""
    valid_num = validate_non_negative_finite_number(numerator, "Numerator")
    valid_den = validate_non_negative_finite_number(denominator, "Denominator")
    if valid_den == 0:
        return default
    return round(valid_num / valid_den, 2)


def calculate_percentage(part: float, whole: float, default: float = 0.0) -> float:
    """Return (part / whole) * 100 rounded to 2 decimals, or default when whole <= 0."""
    if not math.isfinite(part) or not math.isfinite(whole) or whole <= 0:
        return default
    return round((part / whole) * 100.0, 2)


def format_pkr(amount: float) -> str:
    """Format a numeric PKR amount consistently for UI and PDFs."""
    valid_amount = validate_positive_finite_number(amount, "Amount") if amount > 0 else 0.0
    if amount < 0 and math.isfinite(amount):
        return f"-PKR {abs(amount):,.2f}"
    return f"PKR {valid_amount:,.2f}"
