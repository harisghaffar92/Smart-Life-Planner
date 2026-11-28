"""Report summary builder and saved report history manager."""

from __future__ import annotations

from collections import Counter, namedtuple
from datetime import datetime
from typing import Any
import uuid

from models.trip import Trip
from services.budget_manager import MonthlyBudgetManager
from utils.data_manager import DataManager

ReportEntry = namedtuple(
    "ReportEntry",
    ["report_id", "report_type", "title", "file_path", "created_at", "summary"],
)


class ReportGenerator:
    """Builds structured report payloads and tracks exported PDF metadata."""

    def __init__(self, data_manager: DataManager | None = None) -> None:
        self.data_manager = data_manager or DataManager()

    def build_trip_report_data(self, trip: Trip) -> dict[str, Any]:
        """Build structured summary data for a confirmed Trip."""
        return {
            "report_type": "trip",
            "title": f"Pakistan Trip Plan - {trip.destination} ({trip.days}D/{trip.nights}N)",
            "trip_id": trip.trip_id,
            "destination": trip.destination,
            "departure_city": trip.departure_city,
            "travellers": trip.travellers,
            "days": trip.days,
            "nights": trip.nights,
            "travel_category": trip.travel_category,
            "transport_pref": trip.transport_pref,
            "accommodation_pref": trip.accommodation_pref,
            "budget": trip.budget,
            "feasibility_status": trip.feasibility_status,
            "shortage": trip.shortage,
            "cost_breakdown": dict(trip.cost_breakdown),
            "itinerary": list(trip.itinerary),
            "confirmed": trip.confirmed,
        }

    def build_budget_report_data(self, manager: MonthlyBudgetManager) -> dict[str, Any]:
        """Build structured summary data for the active confirmed Monthly Budget."""
        summary = manager.get_summary()
        expenses = [exp.to_dict() for exp in manager.get_expenses()]
        return {
            "report_type": "budget",
            "title": f"Monthly Budget Report - {summary['month']} ({summary['budget_type']})",
            "summary": summary,
            "expenses": expenses,
        }

    def record_saved_report(
        self, report_type: str, title: str, file_path: str, summary: str
    ) -> ReportEntry:
        """Persist metadata for a generated PDF report to reports.json."""
        entry = ReportEntry(
            report_id=f"RPT-{uuid.uuid4().hex[:8].upper()}",
            report_type=report_type,
            title=title,
            file_path=file_path,
            created_at=datetime.now().isoformat(timespec="seconds"),
            summary=summary,
        )
        history = self.data_manager.load_reports_history()
        history.append(entry._asdict())
        self.data_manager.save_reports_history(history)
        return entry

    def get_saved_reports(self) -> list[dict[str, Any]]:
        """Retrieve all recorded report entries."""
        return self.data_manager.load_reports_history()

    def get_report_counts_by_type(self) -> Counter[str]:
        """Count generated reports grouped by type ('trip', 'budget')."""
        return Counter(
            entry.get("report_type", "unknown") for entry in self.get_saved_reports()
        )
