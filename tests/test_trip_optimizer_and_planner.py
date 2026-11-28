"""Tests for TripOptimizer and TripPlanner dynamic edit/confirm/cancel workflow."""

from services.trip_planner import TripPlanner
from utils.data_manager import DataManager


def test_trip_optimizer_finds_genuine_alternatives_only(tmp_path):
    dm = DataManager(base_dir=tmp_path)
    planner = TripPlanner(dm)

    # Expensive Hunza trip that exceeds PKR 60,000 for 4 travellers, 4 days, 3 nights
    trip = planner.create_trip(
        budget=60000,
        travellers=4,
        destination_name="Hunza",
        departure_city="Lahore",
        days=4,
        nights=3,
        travel_category="Standard",
        transport_pref="Bus",
        accommodation_pref="Standard Hotel",
    )
    assert trip.feasibility_status == "Over Budget"
    assert trip.shortage > 0

    opt_result = planner.get_alternatives(trip)
    alts = opt_result["alternatives"]
    assert len(alts) > 0
    for alt in alts:
        if alt.strategy != "Increase Budget":
            assert alt.estimated_cost <= trip.budget
            assert alt.extra_budget_needed == 0.0
        else:
            assert alt.extra_budget_needed == trip.shortage


def test_trip_optimizer_no_affordable_destination_under_tiny_budget(tmp_path):
    dm = DataManager(base_dir=tmp_path)
    planner = TripPlanner(dm)

    trip = planner.create_trip(
        budget=1000,
        travellers=4,
        destination_name="Skardu",
        departure_city="Lahore",
        days=5,
        nights=4,
    )
    opt_result = planner.get_alternatives(trip)
    assert opt_result["affordable_count"] == 0
    assert len(opt_result["alternatives"]) == 1
    assert opt_result["alternatives"][0].strategy == "Increase Budget"


def test_dynamic_edit_confirm_vs_cancel_preserves_confirmed_trip(tmp_path):
    dm = DataManager(base_dir=tmp_path)
    planner = TripPlanner(dm)

    planner.create_trip(
        budget=40000,
        travellers=2,
        destination_name="Murree",
        departure_city="Islamabad",
        days=2,
        nights=1,
    )
    confirmed = planner.confirm_trip()
    assert confirmed.confirmed is True
    assert confirmed.destination == "Murree"

    # Dynamically edit draft without confirming
    edited = planner.modify_trip(destination="Skardu", days=5, nights=4)
    assert edited.destination == "Skardu"
    assert edited.confirmed is False
    assert planner.confirmed_trip.destination == "Murree"

    # Cancel draft -> must restore confirmed Murree trip
    restored = planner.cancel_draft()
    assert restored is not None
    assert restored.destination == "Murree"
    assert restored.days == 2
    assert len(planner.action_history) >= 3


def test_itinerary_for_zero_night_and_multiday_trips(tmp_path):
    dm = DataManager(base_dir=tmp_path)
    planner = TripPlanner(dm)

    day_trip = planner.create_trip(
        budget=30000,
        travellers=2,
        destination_name="Lahore",
        departure_city="Sahiwal",
        days=1,
        nights=0,
    )
    assert len(day_trip.itinerary) == 1
    assert "0 Nights" in day_trip.itinerary[0]
    assert "Sahiwal" in day_trip.itinerary[0]

    multi = planner.create_trip(
        budget=150000,
        travellers=2,
        destination_name="Hunza",
        departure_city="Lahore",
        days=4,
        nights=3,
    )
    assert len(multi.itinerary) == 4
    assert "Day 1" in multi.itinerary[0]
    assert "Day 4" in multi.itinerary[-1]
