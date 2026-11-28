"""Tests for OOP domain models in models/."""

import math
import pytest

from models import Budget, Destination, Expense, Trip
from utils.validators import ValidationError


def test_destination_model_matching_and_serialization():
    dest = Destination(
        name="Hunza",
        region="Gilgit-Baltistan",
        destination_type="Mountains",
        transport_cost_per_person=16000,
        accommodation_cost_per_room_night=11500,
        food_cost_per_person_day=2800,
        activities_misc_cost=7500,
        room_capacity=2,
        supported_categories=["Budget", "Standard", "Premium"],
        highlights=["Baltit Fort"],
    )
    assert dest.supports_category("standard")
    assert not dest.supports_category("Ultra")
    assert dest.matches_type("Any")
    assert dest.matches_type("mountains")
    assert not dest.matches_type("Historical Places")

    rebuilt = Destination.from_dict(dest.to_dict())
    assert rebuilt.name == "Hunza"
    assert rebuilt.room_capacity == 2


def test_trip_model_rejects_invalid_boundaries():
    with pytest.raises(ValidationError):
        Trip(
            budget=math.nan,
            travellers=2,
            destination="Murree",
            departure_city="Lahore",
            days=2,
            nights=1,
        )
    with pytest.raises(ValidationError):
        Trip(
            budget=50000,
            travellers=2,
            destination="Murree",
            departure_city="Lahore",
            days=2,
            nights=3,  # nights > days
        )


def test_expense_and_budget_models_roundtrip():
    exp = Expense(
        expense_id=1,
        category="Groceries",
        amount=4500.0,
        description="Monthly flour and rice",
        date="2026-11-05",
    )
    budget = Budget(
        month="2026-11",
        budget_type="Home & Kitchen",
        total_amount=80000.0,
        category_planned={"Groceries": 30000.0},
        expenses=[exp],
        custom_categories={"Tea & Snacks"},
        confirmed=True,
    )
    rebuilt = Budget.from_dict(budget.to_dict())
    assert rebuilt.month == "2026-11"
    assert rebuilt.expenses[0].expense_id == 1
    assert "Tea & Snacks" in rebuilt.custom_categories
