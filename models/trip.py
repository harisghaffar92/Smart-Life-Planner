"""Trip domain model for Pakistan Trip Planner."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from typing import Any
import uuid

from utils.validators import (
    MAX_BUDGET_PKR,
    validate_days_and_nights,
    validate_non_empty_string,
    validate_non_negative_finite_number,
    validate_positive_finite_number,
    validate_travellers,
)


class Trip:
    """Stores trip parameters, calculated breakdown, feasibility, and itinerary."""

    def __init__(
        self,
        budget: float,
        travellers: int,
        destination: str,
        departure_city: str,
        days: int,
        nights: int,
        travel_category: str = "Standard",
        transport_pref: str = "Bus",
        accommodation_pref: str = "Standard Hotel",
        destination_type: str = "Any",
        emergency_rate: float = 0.10,
        trip_id: str | None = None,
        cost_breakdown: dict[str, Any] | None = None,
        feasibility_status: str = "Pending",
        shortage: float = 0.0,
        itinerary: list[str] | None = None,
        confirmed: bool = False,
        created_at: str | None = None,
    ) -> None:
        self.trip_id = (
            validate_non_empty_string(trip_id, "Trip ID")
            if trip_id
            else f"TRIP-{uuid.uuid4().hex[:8].upper()}"
        )
        self.budget = validate_positive_finite_number(
            budget, "Trip budget", max_value=MAX_BUDGET_PKR
        )
        self.travellers = validate_travellers(travellers)
        self.destination = validate_non_empty_string(destination, "Destination")
        self.departure_city = validate_non_empty_string(
            departure_city, "Departure city"
        )
        self.days, self.nights = validate_days_and_nights(days, nights)
        self.travel_category = validate_non_empty_string(
            travel_category, "Travel category"
        )
        self.transport_pref = validate_non_empty_string(
            transport_pref, "Transport preference"
        )
        self.accommodation_pref = validate_non_empty_string(
            accommodation_pref, "Accommodation preference"
        )
        self.destination_type = validate_non_empty_string(
            destination_type, "Destination type"
        )
        self.emergency_rate = validate_non_negative_finite_number(
            emergency_rate, "Emergency rate", max_value=1.0
        )

        self.cost_breakdown = deepcopy(cost_breakdown) if cost_breakdown else {}
        self.feasibility_status = feasibility_status
        self.shortage = float(shortage)
        self.itinerary = list(itinerary) if itinerary else []
        self.confirmed = bool(confirmed)
        self.created_at = created_at or datetime.now().isoformat(timespec="seconds")

    def clone(self) -> Trip:
        """Create an independent copy for safe draft editing before confirmation."""
        return Trip.from_dict(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        """Serialize trip to a dictionary."""
        return {
            "trip_id": self.trip_id,
            "budget": self.budget,
            "travellers": self.travellers,
            "destination": self.destination,
            "departure_city": self.departure_city,
            "days": self.days,
            "nights": self.nights,
            "travel_category": self.travel_category,
            "transport_pref": self.transport_pref,
            "accommodation_pref": self.accommodation_pref,
            "destination_type": self.destination_type,
            "emergency_rate": self.emergency_rate,
            "cost_breakdown": deepcopy(self.cost_breakdown),
            "feasibility_status": self.feasibility_status,
            "shortage": self.shortage,
            "itinerary": list(self.itinerary),
            "confirmed": self.confirmed,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Trip:
        """Reconstruct a Trip instance from a dictionary."""
        return cls(
            trip_id=data.get("trip_id"),
            budget=data["budget"],
            travellers=data["travellers"],
            destination=data["destination"],
            departure_city=data["departure_city"],
            days=data["days"],
            nights=data["nights"],
            travel_category=data.get("travel_category", "Standard"),
            transport_pref=data.get("transport_pref", "Bus"),
            accommodation_pref=data.get("accommodation_pref", "Standard Hotel"),
            destination_type=data.get("destination_type", "Any"),
            emergency_rate=data.get("emergency_rate", 0.10),
            cost_breakdown=data.get("cost_breakdown", {}),
            feasibility_status=data.get("feasibility_status", "Pending"),
            shortage=data.get("shortage", 0.0),
            itinerary=data.get("itinerary", []),
            confirmed=data.get("confirmed", False),
            created_at=data.get("created_at"),
        )
