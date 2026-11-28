"""Safe JSON persistence layer with graceful fallback for missing/corrupted files."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_DEVELOPER_CONFIG: dict[str, str] = {
    "developer_name": "Haris",
    "github_username": "harisghaffar92",
    "email": "hghaffar9292@gmail.com",
}

DEFAULT_DESTINATIONS_SEED: dict[str, Any] = {
    "note": (
        "All cost figures are approximate planning estimates in Pakistani Rupees (PKR), "
        "not guaranteed market prices."
    ),
    "currency": "PKR",
    "destinations": [
        {
            "name": "Murree",
            "region": "Punjab (Galyat)",
            "destination_type": "Mountains",
            "transport_cost_per_person": 3500,
            "accommodation_cost_per_room_night": 7500,
            "food_cost_per_person_day": 2200,
            "activities_misc_cost": 3000,
            "room_capacity": 3,
            "supported_categories": ["Budget", "Standard", "Premium"],
            "highlights": ["Mall Road walk", "Patriata chairlift", "Kashmir Point"],
        },
        {
            "name": "Nathiagali",
            "region": "Khyber Pakhtunkhwa (Galyat)",
            "destination_type": "Mountains",
            "transport_cost_per_person": 4200,
            "accommodation_cost_per_room_night": 9000,
            "food_cost_per_person_day": 2400,
            "activities_misc_cost": 3500,
            "room_capacity": 3,
            "supported_categories": ["Budget", "Standard", "Premium"],
            "highlights": ["Pipeline Track", "Mushkpuri Top hike", "Pine forest trails"],
        },
        {
            "name": "Swat",
            "region": "Khyber Pakhtunkhwa",
            "destination_type": "Mountains",
            "transport_cost_per_person": 6500,
            "accommodation_cost_per_room_night": 8000,
            "food_cost_per_person_day": 2200,
            "activities_misc_cost": 4500,
            "room_capacity": 3,
            "supported_categories": ["Budget", "Standard", "Premium"],
            "highlights": ["Malam Jabba", "Swat Museum", "Fizagat Park"],
        },
        {
            "name": "Kalam",
            "region": "Khyber Pakhtunkhwa (Upper Swat)",
            "destination_type": "Lakes & Nature",
            "transport_cost_per_person": 8500,
            "accommodation_cost_per_room_night": 9500,
            "food_cost_per_person_day": 2500,
            "activities_misc_cost": 5500,
            "room_capacity": 3,
            "supported_categories": ["Budget", "Standard", "Premium"],
            "highlights": ["Mahodand Lake", "Ushu Forest", "Kalam River"],
        },
        {
            "name": "Hunza",
            "region": "Gilgit-Baltistan",
            "destination_type": "Mountains",
            "transport_cost_per_person": 16000,
            "accommodation_cost_per_room_night": 11500,
            "food_cost_per_person_day": 2800,
            "activities_misc_cost": 7500,
            "room_capacity": 2,
            "supported_categories": ["Budget", "Standard", "Premium"],
            "highlights": ["Baltit Fort", "Attabad Lake", "Eagle's Nest"],
        },
        {
            "name": "Skardu",
            "region": "Gilgit-Baltistan",
            "destination_type": "Lakes & Nature",
            "transport_cost_per_person": 18500,
            "accommodation_cost_per_room_night": 12000,
            "food_cost_per_person_day": 3000,
            "activities_misc_cost": 8500,
            "room_capacity": 2,
            "supported_categories": ["Budget", "Standard", "Premium"],
            "highlights": ["Shangrila Resort", "Upper Kachura Lake", "Deosai Plains"],
        },
        {
            "name": "Naran",
            "region": "Khyber Pakhtunkhwa (Kaghan Valley)",
            "destination_type": "Lakes & Nature",
            "transport_cost_per_person": 7500,
            "accommodation_cost_per_room_night": 9000,
            "food_cost_per_person_day": 2500,
            "activities_misc_cost": 6000,
            "room_capacity": 3,
            "supported_categories": ["Budget", "Standard", "Premium"],
            "highlights": ["Lake Saif-ul-Mulook", "Babusar Top", "Kunhar River"],
        },
        {
            "name": "Lahore",
            "region": "Punjab",
            "destination_type": "Historical Places",
            "transport_cost_per_person": 4000,
            "accommodation_cost_per_room_night": 8500,
            "food_cost_per_person_day": 2600,
            "activities_misc_cost": 3500,
            "room_capacity": 2,
            "supported_categories": ["Budget", "Standard", "Premium"],
            "highlights": ["Badshahi Mosque", "Lahore Fort", "Shalimar Gardens"],
        },
        {
            "name": "Islamabad",
            "region": "Islamabad Capital Territory",
            "destination_type": "Historical Places",
            "transport_cost_per_person": 4500,
            "accommodation_cost_per_room_night": 10000,
            "food_cost_per_person_day": 2700,
            "activities_misc_cost": 3500,
            "room_capacity": 2,
            "supported_categories": ["Budget", "Standard", "Premium"],
            "highlights": ["Faisal Mosque", "Daman-e-Koh", "Pakistan Monument"],
        },
    ],
}


class DataManager:
    """Manages reading and writing JSON files for Smart Life Planner."""

    def __init__(self, base_dir: str | Path | None = None) -> None:
        self.base_dir = Path(base_dir) if base_dir else Path(__file__).resolve().parent.parent
        self.data_dir = self.base_dir / "data"
        self.config_dir = self.base_dir / "config"
        self.reports_dir = self.base_dir / "reports"

        self.destinations_file = self.data_dir / "destinations.json"
        self.trips_file = self.data_dir / "trips.json"
        self.budgets_file = self.data_dir / "budgets.json"
        self.reports_file = self.data_dir / "reports.json"
        self.developer_file = self.config_dir / "developer.json"

    def ensure_reports_dir(self) -> Path:
        """Create reports directory if missing and return its Path."""
        os.makedirs(self.reports_dir, exist_ok=True)
        return self.reports_dir

    def load_json(self, file_path: Path, default: Any) -> Any:
        """Load JSON safely, returning default when missing, empty, or corrupted."""
        if not file_path.exists():
            return self._clone_default(default)

        try:
            raw = file_path.read_text(encoding="utf-8").strip()
            if not raw:
                logger.warning("JSON file %s is empty; using safe default.", file_path)
                return self._clone_default(default)
            parsed = json.loads(raw)
            if type(parsed) is not type(default):
                logger.warning(
                    "Unexpected JSON structure in %s; using safe default.", file_path
                )
                return self._clone_default(default)
            return parsed
        except (json.JSONDecodeError, OSError) as exc:
            logger.warning(
                "Could not read JSON file %s (%s); falling back to safe default.",
                file_path,
                exc,
            )
            return self._clone_default(default)

    def save_json(self, file_path: Path, payload: Any) -> bool:
        """Persist payload as formatted JSON, creating parent folders if needed."""
        try:
            os.makedirs(file_path.parent, exist_ok=True)
            file_path.write_text(
                json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            return True
        except (OSError, TypeError, ValueError) as exc:
            logger.warning("Failed to save JSON to %s: %s", file_path, exc)
            return False

    def load_destinations(self) -> dict[str, Any]:
        """Load destinations data, seeding defaults if the file is missing."""
        if not self.destinations_file.exists():
            seeded = self._clone_default(DEFAULT_DESTINATIONS_SEED)
            self.save_json(self.destinations_file, seeded)
            return seeded
        data = self.load_json(self.destinations_file, DEFAULT_DESTINATIONS_SEED)
        if "destinations" not in data or not isinstance(data["destinations"], list):
            logger.warning("Missing 'destinations' list; falling back to default seed.")
            return self._clone_default(DEFAULT_DESTINATIONS_SEED)
        return data

    def load_trips(self) -> list[dict[str, Any]]:
        """Load saved trip records list safely."""
        data = self.load_json(self.trips_file, {"trips": []})
        trips = data.get("trips", [])
        return trips if isinstance(trips, list) else []

    def save_trips(self, trips: list[dict[str, Any]]) -> bool:
        """Save trip records list to trips.json."""
        return self.save_json(self.trips_file, {"trips": trips})

    def load_budgets(self) -> list[dict[str, Any]]:
        """Load saved monthly budget records list safely."""
        data = self.load_json(self.budgets_file, {"budgets": []})
        budgets = data.get("budgets", [])
        return budgets if isinstance(budgets, list) else []

    def save_budgets(self, budgets: list[dict[str, Any]]) -> bool:
        """Save monthly budget records list to budgets.json."""
        return self.save_json(self.budgets_file, {"budgets": budgets})

    def load_reports_history(self) -> list[dict[str, Any]]:
        """Load saved report metadata records safely."""
        data = self.load_json(self.reports_file, {"reports": []})
        reports = data.get("reports", [])
        return reports if isinstance(reports, list) else []

    def save_reports_history(self, reports: list[dict[str, Any]]) -> bool:
        """Save report metadata records to reports.json."""
        return self.save_json(self.reports_file, {"reports": reports})

    def load_developer_config(self) -> dict[str, str]:
        """Load developer config safely with non-empty fallback values."""
        data = self.load_json(self.developer_file, DEFAULT_DEVELOPER_CONFIG)
        merged = dict(DEFAULT_DEVELOPER_CONFIG)
        for key in DEFAULT_DEVELOPER_CONFIG:
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                merged[key] = value.strip()
        return merged

    @staticmethod
    def _clone_default(default: Any) -> Any:
        return json.loads(json.dumps(default))
