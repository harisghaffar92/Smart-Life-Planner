"""Trip cost calculation service in PKR."""

from __future__ import annotations

from collections import namedtuple

from models.destination import Destination
from models.trip import Trip
from utils.calculations import (
    calculate_accommodation_cost,
    calculate_emergency_allowance,
    calculate_rooms_required,
    safe_divide,
)
from utils.validators import ValidationError

CostBreakdown = namedtuple(
    "CostBreakdown",
    [
        "destination_name",
        "travellers",
        "days",
        "nights",
        "rooms_required",
        "transport_cost",
        "accommodation_cost",
        "food_cost",
        "activities_misc_cost",
        "subtotal",
        "emergency_rate",
        "emergency_allowance",
        "total_cost",
        "cost_per_person",
        "budget_difference",
    ],
)

CATEGORY_MULTIPLIERS: dict[str, float] = {
    "budget": 0.85,
    "standard": 1.00,
    "premium": 1.40,
}

TRANSPORT_MULTIPLIERS: dict[str, float] = {
    "bus": 1.00,
    "train": 1.10,
    "private car": 1.35,
    "air": 1.85,
}

ACCOMMODATION_MULTIPLIERS: dict[str, float] = {
    "guesthouse": 0.80,
    "standard hotel": 1.00,
    "luxury": 1.50,
}


class TripCostCalculator:
    """Computes detailed PKR trip cost breakdowns."""

    @staticmethod
    def _lookup_multiplier(table: dict[str, float], value: str, label: str) -> float:
        key = value.strip().lower()
        if key not in table:
            valid = ", ".join(k.title() for k in table)
            raise ValidationError(f"Unsupported {label} '{value}'. Valid options: {valid}.")
        return table[key]

    def calculate_from_params(
        self,
        destination: Destination,
        budget: float,
        travellers: int,
        days: int,
        nights: int,
        travel_category: str = "Standard",
        transport_pref: str = "Bus",
        accommodation_pref: str = "Standard Hotel",
        emergency_rate: float = 0.10,
    ) -> CostBreakdown:
        """Compute CostBreakdown for explicit trip parameters."""
        if not destination.supports_category(travel_category):
            raise ValidationError(
                f"{destination.name} does not support '{travel_category}' category. "
                f"Supported: {', '.join(destination.supported_categories)}."
            )

        cat_mult = self._lookup_multiplier(
            CATEGORY_MULTIPLIERS, travel_category, "travel category"
        )
        trans_mult = self._lookup_multiplier(
            TRANSPORT_MULTIPLIERS, transport_pref, "transport preference"
        )
        accomm_mult = self._lookup_multiplier(
            ACCOMMODATION_MULTIPLIERS, accommodation_pref, "accommodation preference"
        )

        rooms_required = calculate_rooms_required(travellers, destination.room_capacity)
        transport_cost = round(
            destination.transport_cost_per_person * trans_mult * travellers, 2
        )
        effective_room_rate = round(
            destination.accommodation_cost_per_room_night * cat_mult * accomm_mult, 2
        )
        accommodation_cost = calculate_accommodation_cost(
            effective_room_rate, rooms_required, nights
        )
        food_cost = round(
            destination.food_cost_per_person_day * cat_mult * travellers * days, 2
        )
        activities_misc_cost = round(destination.activities_misc_cost * cat_mult, 2)

        subtotal = round(
            transport_cost + accommodation_cost + food_cost + activities_misc_cost, 2
        )
        emergency_allowance = calculate_emergency_allowance(subtotal, emergency_rate)
        total_cost = round(subtotal + emergency_allowance, 2)
        cost_per_person = safe_divide(total_cost, travellers)
        budget_difference = round(budget - total_cost, 2)

        return CostBreakdown(
            destination_name=destination.name,
            travellers=travellers,
            days=days,
            nights=nights,
            rooms_required=rooms_required,
            transport_cost=transport_cost,
            accommodation_cost=accommodation_cost,
            food_cost=food_cost,
            activities_misc_cost=activities_misc_cost,
            subtotal=subtotal,
            emergency_rate=emergency_rate,
            emergency_allowance=emergency_allowance,
            total_cost=total_cost,
            cost_per_person=cost_per_person,
            budget_difference=budget_difference,
        )

    def calculate(self, trip: Trip, destination: Destination) -> CostBreakdown:
        """Compute CostBreakdown for a Trip model instance."""
        return self.calculate_from_params(
            destination=destination,
            budget=trip.budget,
            travellers=trip.travellers,
            days=trip.days,
            nights=trip.nights,
            travel_category=trip.travel_category,
            transport_pref=trip.transport_pref,
            accommodation_pref=trip.accommodation_pref,
            emergency_rate=trip.emergency_rate,
        )
