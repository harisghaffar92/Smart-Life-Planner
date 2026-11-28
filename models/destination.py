"""Destination domain model for Pakistan Trip Planner."""

from __future__ import annotations

from typing import Any

from utils.validators import (
    ValidationError,
    validate_non_empty_string,
    validate_non_negative_finite_number,
    validate_positive_int,
)


class Destination:
    """Represents a Pakistani travel destination with base PKR cost estimates."""

    def __init__(
        self,
        name: str,
        region: str,
        destination_type: str,
        transport_cost_per_person: float,
        accommodation_cost_per_room_night: float,
        food_cost_per_person_day: float,
        activities_misc_cost: float,
        room_capacity: int,
        supported_categories: list[str],
        highlights: list[str] | None = None,
    ) -> None:
        self.name = validate_non_empty_string(name, "Destination name")
        self.region = validate_non_empty_string(region, "Region")
        self.destination_type = validate_non_empty_string(
            destination_type, "Destination type"
        )
        self.transport_cost_per_person = validate_non_negative_finite_number(
            transport_cost_per_person, "Transport cost per person"
        )
        self.accommodation_cost_per_room_night = validate_non_negative_finite_number(
            accommodation_cost_per_room_night, "Accommodation cost per room night"
        )
        self.food_cost_per_person_day = validate_non_negative_finite_number(
            food_cost_per_person_day, "Food cost per person day"
        )
        self.activities_misc_cost = validate_non_negative_finite_number(
            activities_misc_cost, "Activities & misc cost"
        )
        self.room_capacity = validate_positive_int(room_capacity, "Room capacity", max_value=10)

        if not supported_categories or not isinstance(supported_categories, list):
            raise ValidationError("Supported categories must be a non-empty list.")
        self.supported_categories = [
            validate_non_empty_string(cat, "Travel category")
            for cat in supported_categories
        ]
        self.highlights = [
            validate_non_empty_string(h, "Highlight") for h in (highlights or [])
        ]

    def supports_category(self, category: str) -> bool:
        """Check whether the destination supports a travel category (case-insensitive)."""
        cleaned = category.strip().lower()
        return any(cat.lower() == cleaned for cat in self.supported_categories)

    def matches_type(self, dest_type: str | None) -> bool:
        """Check if destination matches a preferred type ('Any' or None matches all)."""
        if dest_type is None or dest_type.strip().lower() in ("", "any"):
            return True
        return self.destination_type.lower() == dest_type.strip().lower()

    def to_dict(self) -> dict[str, Any]:
        """Serialize destination to a dictionary."""
        return {
            "name": self.name,
            "region": self.region,
            "destination_type": self.destination_type,
            "transport_cost_per_person": self.transport_cost_per_person,
            "accommodation_cost_per_room_night": self.accommodation_cost_per_room_night,
            "food_cost_per_person_day": self.food_cost_per_person_day,
            "activities_misc_cost": self.activities_misc_cost,
            "room_capacity": self.room_capacity,
            "supported_categories": list(self.supported_categories),
            "highlights": list(self.highlights),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Destination:
        """Create a Destination instance from a JSON-parsed dictionary."""
        return cls(
            name=data["name"],
            region=data["region"],
            destination_type=data["destination_type"],
            transport_cost_per_person=data["transport_cost_per_person"],
            accommodation_cost_per_room_night=data["accommodation_cost_per_room_night"],
            food_cost_per_person_day=data["food_cost_per_person_day"],
            activities_misc_cost=data["activities_misc_cost"],
            room_capacity=data["room_capacity"],
            supported_categories=data["supported_categories"],
            highlights=data.get("highlights", []),
        )
