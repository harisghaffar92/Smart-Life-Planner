"""Tests for TripCostCalculator and TripFeasibilityChecker."""

import pytest

from models.destination import Destination
from services.feasibility_checker import TripFeasibilityChecker
from services.trip_calculator import TripCostCalculator


@pytest.fixture
def murree_dest():
    return Destination(
        name="Murree",
        region="Punjab",
        destination_type="Mountains",
        transport_cost_per_person=3500,
        accommodation_cost_per_room_night=7500,
        food_cost_per_person_day=2200,
        activities_misc_cost=3000,
        room_capacity=3,
        supported_categories=["Budget", "Standard", "Premium"],
    )


def test_single_traveller_and_zero_night_trip(murree_dest):
    calc = TripCostCalculator()
    bd = calc.calculate_from_params(
        destination=murree_dest,
        budget=20000,
        travellers=1,
        days=1,
        nights=0,
        travel_category="Standard",
        transport_pref="Bus",
        accommodation_pref="Standard Hotel",
        emergency_rate=0.10,
    )
    # transport=3500, accomm=0, food=2200, activities=3000 -> subtotal=8700, emergency=870, total=9570
    assert bd.rooms_required == 1
    assert bd.accommodation_cost == 0.0
    assert bd.subtotal == 8700.0
    assert bd.emergency_allowance == 870.0
    assert bd.total_cost == 9570.0
    assert bd.cost_per_person == 9570.0


def test_emergency_allowance_pushes_cost_over_budget(murree_dest):
    calc = TripCostCalculator()
    checker = TripFeasibilityChecker()
    # 1 traveller, 1 day, 0 nights -> subtotal = 8700
    # Budget 9000 covers subtotal (8700) but fails after 10% emergency (9570)
    bd = calc.calculate_from_params(
        destination=murree_dest,
        budget=9000,
        travellers=1,
        days=1,
        nights=0,
        emergency_rate=0.10,
    )
    feas = checker.evaluate(9000, bd.total_cost)
    assert bd.subtotal < 9000 < bd.total_cost
    assert feas.status == "Over Budget"
    assert feas.is_feasible is False
    assert feas.shortage == 570.0


@pytest.mark.parametrize(
    "budget_delta,expected_status,expected_feasible,expected_shortage",
    [
        (-1.0, "Over Budget", False, 1.0),
        (0.0, "Exactly Within Budget", True, 0.0),
        (1.0, "Within Budget", True, 0.0),
    ],
)
def test_exact_budget_boundary_minus_one_and_plus_one(
    murree_dest, budget_delta, expected_status, expected_feasible, expected_shortage
):
    calc = TripCostCalculator()
    checker = TripFeasibilityChecker()
    base_bd = calc.calculate_from_params(
        destination=murree_dest,
        budget=50000,
        travellers=4,
        days=3,
        nights=2,
    )
    exact_cost = base_bd.total_cost
    test_budget = exact_cost + budget_delta
    feas = checker.evaluate(test_budget, exact_cost)
    assert feas.status == expected_status
    assert feas.is_feasible is expected_feasible
    assert feas.shortage == expected_shortage
