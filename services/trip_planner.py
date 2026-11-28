"""Trip planning coordinator with safe draft/confirm/cancel workflow and itinerary builder."""

from __future__ import annotations

from collections import deque
from typing import Any

from models.destination import Destination
from models.trip import Trip
from services.feasibility_checker import TripFeasibilityChecker
from services.trip_calculator import TripCostCalculator
from services.trip_optimizer import TripOptimizer
from utils.data_manager import DataManager
from utils.validators import ValidationError, validate_non_empty_string


class TripPlanner:
    """Coordinates destination lookup, dynamic edits, confirmation workflow, and persistence."""

    def __init__(self, data_manager: DataManager | None = None) -> None:
        self.data_manager = data_manager or DataManager()
        self.calculator = TripCostCalculator()
        self.feasibility_checker = TripFeasibilityChecker()
        self.optimizer = TripOptimizer(self.calculator, self.feasibility_checker)
        self.action_history: deque[str] = deque(maxlen=20)

        dest_payload = self.data_manager.load_destinations()
        self.cost_disclaimer: str = dest_payload.get(
            "note",
            "All figures are PKR estimates, not guaranteed market prices.",
        )
        self.destinations: list[Destination] = [
            Destination.from_dict(item) for item in dest_payload.get("destinations", [])
        ]
        self.confirmed_trip: Trip | None = None
        self.draft_trip: Trip | None = None

    def get_destination(self, name: str) -> Destination:
        """Look up a destination by name (case-insensitive) or raise ValidationError."""
        cleaned = validate_non_empty_string(name, "Destination name").lower()
        for dest in self.destinations:
            if dest.name.lower() == cleaned:
                return dest
        available = ", ".join(d.name for d in self.destinations)
        raise ValidationError(
            f"Destination '{name}' not found. Available destinations: {available}."
        )

    def create_trip(
        self,
        budget: float,
        travellers: int,
        destination_name: str,
        departure_city: str,
        days: int,
        nights: int,
        travel_category: str = "Standard",
        transport_pref: str = "Bus",
        accommodation_pref: str = "Standard Hotel",
        destination_type: str = "Any",
        emergency_rate: float = 0.10,
    ) -> Trip:
        """Create and evaluate a new draft trip without committing until confirmed."""
        dest = self.get_destination(destination_name)
        trip = Trip(
            budget=budget,
            travellers=travellers,
            destination=dest.name,
            departure_city=departure_city,
            days=days,
            nights=nights,
            travel_category=travel_category,
            transport_pref=transport_pref,
            accommodation_pref=accommodation_pref,
            destination_type=destination_type,
            emergency_rate=emergency_rate,
            confirmed=False,
        )
        self._evaluate_trip(trip, dest)
        self.draft_trip = trip
        self.action_history.append(
            f"Created draft trip {trip.trip_id} to {dest.name} ({trip.days}D/{trip.nights}N)"
        )
        return trip

    def modify_trip(self, **updates: Any) -> Trip:
        """Modify parameters of the active draft trip dynamically without restarting."""
        if self.draft_trip is None:
            if self.confirmed_trip is not None:
                self.draft_trip = self.confirmed_trip.clone()
                self.draft_trip.confirmed = False
            else:
                raise ValidationError("No active trip to modify. Create a trip first.")

        candidate_data = self.draft_trip.to_dict()
        for key, value in updates.items():
            if value is not None and key in candidate_data:
                candidate_data[key] = value
        candidate_data["confirmed"] = False

        dest = self.get_destination(candidate_data["destination"])
        candidate_data["destination"] = dest.name
        updated_trip = Trip.from_dict(candidate_data)
        self._evaluate_trip(updated_trip, dest)
        self.draft_trip = updated_trip
        self.action_history.append(
            f"Modified draft trip {updated_trip.trip_id}: {', '.join(updates.keys())}"
        )
        return updated_trip

    def get_alternatives(self, trip: Trip | None = None) -> dict[str, object]:
        """Evaluate budget-saving alternatives for the provided or draft trip."""
        target = trip or self.draft_trip or self.confirmed_trip
        if target is None:
            raise ValidationError("No trip available for alternative analysis.")
        dest = self.get_destination(target.destination)
        return self.optimizer.generate_alternatives(target, dest, self.destinations)

    def confirm_trip(self) -> Trip:
        """Confirm the draft trip and persist it to trips.json."""
        if self.draft_trip is None:
            raise ValidationError("No draft trip to confirm.")
        self.draft_trip.confirmed = True
        self.confirmed_trip = self.draft_trip.clone()
        self.draft_trip = self.confirmed_trip.clone()

        trips = self.data_manager.load_trips()
        trips = [t for t in trips if t.get("trip_id") != self.confirmed_trip.trip_id]
        trips.append(self.confirmed_trip.to_dict())
        self.data_manager.save_trips(trips)

        self.action_history.append(
            f"Confirmed and saved trip {self.confirmed_trip.trip_id} to {self.confirmed_trip.destination}"
        )
        return self.confirmed_trip

    def cancel_draft(self) -> Trip | None:
        """Discard uncommitted draft changes without altering any confirmed trip."""
        if self.confirmed_trip is not None:
            self.draft_trip = self.confirmed_trip.clone()
            self.action_history.append(
                f"Cancelled draft edits; restored confirmed trip {self.confirmed_trip.trip_id}"
            )
            return self.confirmed_trip
        self.draft_trip = None
        self.action_history.append("Cancelled unconfirmed draft trip")
        return None

    def load_saved_trips(self) -> list[Trip]:
        """Load all saved trips from JSON storage."""
        return [Trip.from_dict(t) for t in self.data_manager.load_trips()]

    def select_saved_trip(self, trip_id: str) -> Trip:
        """Load a saved trip by ID into active confirmed/draft state."""
        cleaned = validate_non_empty_string(trip_id, "Trip ID").upper()
        for trip in self.load_saved_trips():
            if trip.trip_id.upper() == cleaned:
                self.confirmed_trip = trip.clone() if trip.confirmed else None
                self.draft_trip = trip.clone()
                self.action_history.append(f"Loaded saved trip {trip.trip_id}")
                return trip
        raise ValidationError(f"Saved trip '{trip_id}' not found.")

    def _evaluate_trip(self, trip: Trip, dest: Destination) -> None:
        """Compute cost breakdown, feasibility, and day-wise itinerary on trip."""
        breakdown = self.calculator.calculate(trip, dest)
        feasibility = self.feasibility_checker.evaluate(trip.budget, breakdown.total_cost)
        trip.cost_breakdown = breakdown._asdict()
        trip.feasibility_status = feasibility.status
        trip.shortage = feasibility.shortage
        trip.itinerary = self.generate_itinerary(trip, dest)

    @staticmethod
    def generate_itinerary(trip: Trip, dest: Destination) -> list[str]:
        """Generate a realistic day-wise itinerary tailored to exact days and nights."""
        highlights = dest.highlights or [
            f"{dest.name} main sightseeing spots",
            f"Local bazaar and regional cuisine in {dest.name}",
            f"Scenic photography & nature exploration in {dest.region}",
        ]
        itinerary: list[str] = []

        if trip.days == 1 and trip.nights == 0:
            spot = highlights[0]
            itinerary.append(
                f"Day 1 (Day Trip - 0 Nights): Early departure from {trip.departure_city} to "
                f"{dest.name} by {trip.transport_pref}; visit {spot}, enjoy local meals, "
                f"and return to {trip.departure_city} by night."
            )
            return itinerary

        if trip.days == 1 and trip.nights == 1:
            spot = highlights[0]
            itinerary.append(
                f"Day 1 (Overnight - 1 Night): Depart {trip.departure_city} for {dest.name} "
                f"by {trip.transport_pref}; explore {spot}, dinner, and overnight stay at "
                f"{trip.accommodation_pref}."
            )
            return itinerary

        for day_num in range(1, trip.days + 1):
            spot = highlights[(day_num - 1) % len(highlights)]
            stay_note = (
                f"Overnight stay at {trip.accommodation_pref}."
                if day_num <= trip.nights
                else f"Return journey to {trip.departure_city}."
            )
            if day_num == 1:
                itinerary.append(
                    f"Day 1: Depart {trip.departure_city} for {dest.name} ({dest.region}) via "
                    f"{trip.transport_pref}. Check-in, light local sightseeing ({spot}). {stay_note}"
                )
            elif day_num == trip.days:
                itinerary.append(
                    f"Day {day_num}: Breakfast, final visit/shopping ({spot}), and departure "
                    f"back to {trip.departure_city}. {stay_note}"
                )
            else:
                itinerary.append(
                    f"Day {day_num}: Full-day exploration in {dest.name} featuring {spot} "
                    f"and local food stops. {stay_note}"
                )
        return itinerary
