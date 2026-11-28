"""Tests for strict input and boundary validation in utils/validators.py."""

import math
import pytest

from utils.validators import (
    ValidationError,
    validate_date_string,
    validate_days_and_nights,
    validate_menu_choice,
    validate_non_empty_string,
    validate_non_negative_finite_number,
    validate_positive_finite_number,
    validate_positive_int,
    validate_travellers,
)


@pytest.mark.parametrize(
    "bad_val",
    [0, -1, -0.01, math.nan, math.inf, -math.inf, "100", None, True, False],
)
def test_validate_positive_finite_number_rejects_invalid(bad_val):
    with pytest.raises(ValidationError):
        validate_positive_finite_number(bad_val, "Budget")


@pytest.mark.parametrize(
    "bad_val",
    [-0.5, -100, math.nan, math.inf, -math.inf, "0", None, True],
)
def test_validate_non_negative_finite_number_rejects_invalid(bad_val):
    with pytest.raises(ValidationError):
        validate_non_negative_finite_number(bad_val, "Amount")


def test_validate_non_negative_finite_number_accepts_zero():
    assert validate_non_negative_finite_number(0, "Nights") == 0.0
    assert validate_non_negative_finite_number(2500.5, "Amount") == 2500.5


@pytest.mark.parametrize("bad_int", [0, -5, 1.5, "3", None, True, False])
def test_validate_positive_int_rejects_invalid(bad_int):
    with pytest.raises(ValidationError):
        validate_positive_int(bad_int, "ID")


@pytest.mark.parametrize("blank", ["", "   ", "\t\n", None, 123])
def test_validate_non_empty_string_rejects_blank_and_non_str(blank):
    with pytest.raises(ValidationError):
        validate_non_empty_string(blank, "Search Query")


def test_validate_non_empty_string_trims_whitespace():
    assert validate_non_empty_string("  Hunza  ", "Destination") == "Hunza"


@pytest.mark.parametrize(
    "days,nights",
    [
        (1, 0),
        (1, 1),
        (5, 4),
        (30, 30),
    ],
)
def test_validate_days_and_nights_valid(days, nights):
    assert validate_days_and_nights(days, nights) == (days, nights)


@pytest.mark.parametrize(
    "days,nights",
    [
        (0, 0),
        (-2, 0),
        (3, 4),  # nights > days
        (2, -1),  # negative nights
        (31, 5),  # exceeds MAX_TRIP_DAYS
    ],
)
def test_validate_days_and_nights_rejects_invalid(days, nights):
    with pytest.raises(ValidationError):
        validate_days_and_nights(days, nights)


def test_validate_travellers_caps():
    assert validate_travellers(1) == 1
    assert validate_travellers(50) == 50
    with pytest.raises(ValidationError):
        validate_travellers(0)
    with pytest.raises(ValidationError):
        validate_travellers(51)


def test_validate_menu_choice_and_date():
    assert validate_menu_choice(" 2 ", ["1", "2", "3"]) == "2"
    with pytest.raises(ValidationError):
        validate_menu_choice("9", ["1", "2", "3"])
    assert validate_date_string("2026-11-28") == "2026-11-28"
    with pytest.raises(ValidationError):
        validate_date_string("28-11-2026")
