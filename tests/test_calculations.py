"""Tests for math and PKR calculation helpers in utils/calculations.py."""

import pytest

from utils.calculations import (
    calculate_accommodation_cost,
    calculate_emergency_allowance,
    calculate_percentage,
    calculate_rooms_required,
    format_pkr,
    safe_divide,
)
from utils.validators import ValidationError


@pytest.mark.parametrize(
    "travellers,capacity,expected_rooms",
    [
        (1, 2, 1),
        (2, 2, 1),
        (3, 2, 2),
        (4, 3, 2),
        (7, 3, 3),
    ],
)
def test_calculate_rooms_required_ceiling_math(travellers, capacity, expected_rooms):
    assert calculate_rooms_required(travellers, capacity) == expected_rooms


def test_zero_night_trip_accommodation_is_zero():
    assert calculate_accommodation_cost(10000, rooms=3, nights=0) == 0.0
    assert calculate_accommodation_cost(10000, rooms=2, nights=3) == 60000.0


def test_emergency_allowance_and_safe_division():
    assert calculate_emergency_allowance(100000, 0.10) == 10000.0
    assert calculate_emergency_allowance(50000, 0.0) == 0.0
    assert safe_divide(10000, 0, default=0.0) == 0.0
    assert safe_divide(10000, 3) == 3333.33
    assert calculate_percentage(25000, 100000) == 25.0
    assert calculate_percentage(500, 0) == 0.0


def test_format_pkr_and_invalid_inputs():
    assert format_pkr(12500) == "PKR 12,500.00"
    assert format_pkr(-500) == "-PKR 500.00"
    with pytest.raises(ValidationError):
        calculate_rooms_required(0, 2)
