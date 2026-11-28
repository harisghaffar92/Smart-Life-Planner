"""Interactive CLI entry point for Smart Life Planner."""

from __future__ import annotations

from typing import Callable

from pdf.pdf_generator import PDFGenerator
from services.budget_manager import MonthlyBudgetManager, STANDARD_BUDGET_CATEGORIES
from services.report_generator import ReportGenerator
from services.trip_planner import TripPlanner
from utils.data_manager import DataManager
from utils.validators import (
    ValidationError,
    validate_date_string,
    validate_menu_choice,
    validate_non_empty_string,
    validate_non_negative_finite_number,
    validate_non_negative_int,
    validate_positive_finite_number,
    validate_positive_int,
)

TRAVEL_CATEGORIES = ["Budget", "Standard", "Premium"]
TRANSPORT_OPTIONS = ["Bus", "Train", "Private Car", "Air"]
ACCOMMODATION_OPTIONS = ["Guesthouse", "Standard Hotel", "Luxury"]
DESTINATION_TYPES = ["Any", "Mountains", "Lakes & Nature", "Historical Places"]


class SmartLifePlannerCLI:
    """Menu-driven CLI for Pakistan Trip Planner, Monthly Budget Manager, and Reports."""

    def __init__(
        self,
        data_manager: DataManager | None = None,
        input_func: Callable[[str], str] = input,
        output_func: Callable[[str], None] = print,
    ) -> None:
        self.data_manager = data_manager or DataManager()
        self.trip_planner = TripPlanner(self.data_manager)
        self.budget_manager = MonthlyBudgetManager(self.data_manager)
        self.report_generator = ReportGenerator(self.data_manager)
        self.pdf_generator = PDFGenerator(self.data_manager, self.report_generator)
        self.input_func = input_func
        self.output_func = output_func

    def run(self) -> None:
        """Main interactive loop."""
        self.output_func("\n=== Welcome to Smart Life Planner (PKR) ===")
        self.output_func(self.trip_planner.cost_disclaimer)

        while True:
            self.output_func(
                "\n--- Main Menu ---\n"
                "1. Pakistan Trip Planner\n"
                "2. Monthly Budget Manager\n"
                "3. View Previous Reports\n"
                "4. Developer Information\n"
                "5. Exit"
            )
            try:
                choice = validate_menu_choice(
                    self.input_func("Select an option (1-5): "),
                    ["1", "2", "3", "4", "5"],
                )
                if choice == "1":
                    self._trip_menu()
                elif choice == "2":
                    self._budget_menu()
                elif choice == "3":
                    self._view_reports()
                elif choice == "4":
                    self._show_developer_info()
                elif choice == "5":
                    self.output_func("Thank you for using Smart Life Planner. Goodbye!")
                    break
            except ValidationError as exc:
                self.output_func(f"Input Error: {exc}")
            except Exception as exc:
                self.output_func(f"Unexpected Error: {exc}")

    def _trip_menu(self) -> None:
        """Submenu for planning, modifying, confirming, and exporting Pakistan trips."""
        while True:
            self.output_func(
                "\n--- Pakistan Trip Planner ---\n"
                "1. Plan a New Trip\n"
                "2. Modify Draft Trip Parameters\n"
                "3. View Current Trip Breakdown & Itinerary\n"
                "4. View Budget-Saving Alternatives\n"
                "5. Confirm & Save Trip\n"
                "6. Cancel Draft Changes\n"
                "7. Export Confirmed Trip to PDF\n"
                "8. Load Saved Trip\n"
                "9. Back to Main Menu"
            )
            try:
                choice = validate_menu_choice(
                    self.input_func("Select Trip option (1-9): "),
                    [str(i) for i in range(1, 10)],
                )
                if choice == "1":
                    self._handle_new_trip()
                elif choice == "2":
                    self._handle_modify_trip()
                elif choice == "3":
                    self._handle_view_trip()
                elif choice == "4":
                    self._handle_trip_alternatives()
                elif choice == "5":
                    confirmed = self.trip_planner.confirm_trip()
                    self.output_func(
                        f"Trip {confirmed.trip_id} to {confirmed.destination} confirmed and saved."
                    )
                elif choice == "6":
                    restored = self.trip_planner.cancel_draft()
                    if restored:
                        self.output_func(f"Reverted to confirmed trip {restored.trip_id}.")
                    else:
                        self.output_func("Unconfirmed draft trip discarded.")
                elif choice == "7":
                    target = self.trip_planner.confirmed_trip or self.trip_planner.draft_trip
                    if target is None:
                        raise ValidationError("No confirmed trip available to export.")
                    pdf_path = self.pdf_generator.generate_trip_pdf(
                        target, self.trip_planner.cost_disclaimer
                    )
                    self.output_func(f"Trip PDF exported successfully: {pdf_path}")
                elif choice == "8":
                    self._handle_load_trip()
                elif choice == "9":
                    break
            except ValidationError as exc:
                self.output_func(f"Validation Error: {exc}")
            except Exception as exc:
                self.output_func(f"Error: {exc}")

    def _handle_new_trip(self) -> None:
        self.output_func("\nAvailable Destinations:")
        for d in self.trip_planner.destinations:
            self.output_func(f" - {d.name} ({d.region} | {d.destination_type})")

        budget = self._prompt_float("Total Budget (PKR): ", positive=True)
        travellers = self._prompt_int("Number of Travellers: ", positive=True)
        destination = self._prompt_str("Destination Name: ")
        departure = self._prompt_str("Departure City (e.g., Lahore, Islamabad, Sahiwal): ")
        days = self._prompt_int("Trip Days (>= 1): ", positive=True)
        nights = self._prompt_int("Trip Nights (0 for day trip, <= days): ", positive=False)
        category = self._prompt_option("Travel Category", TRAVEL_CATEGORIES, "Standard")
        transport = self._prompt_option("Transport Preference", TRANSPORT_OPTIONS, "Bus")
        accommodation = self._prompt_option(
            "Accommodation Preference", ACCOMMODATION_OPTIONS, "Standard Hotel"
        )
        dest_type = self._prompt_option("Preferred Destination Type", DESTINATION_TYPES, "Any")

        trip = self.trip_planner.create_trip(
            budget=budget,
            travellers=travellers,
            destination_name=destination,
            departure_city=departure,
            days=days,
            nights=nights,
            travel_category=category,
            transport_pref=transport,
            accommodation_pref=accommodation,
            destination_type=dest_type,
        )
        self._print_trip_summary(trip)

    def _handle_modify_trip(self) -> None:
        if self.trip_planner.draft_trip is None and self.trip_planner.confirmed_trip is None:
            raise ValidationError("No active trip. Please plan or load a trip first.")
        self.output_func("Leave any field blank to keep its current value.")
        updates: dict[str, object] = {}

        raw_budget = self.input_func("New Budget (PKR): ").strip()
        if raw_budget:
            updates["budget"] = self._parse_float(raw_budget, "Budget", positive=True)
        raw_trav = self.input_func("New Travellers: ").strip()
        if raw_trav:
            updates["travellers"] = self._parse_int(raw_trav, "Travellers", positive=True)
        raw_dest = self.input_func("New Destination: ").strip()
        if raw_dest:
            updates["destination"] = raw_dest
        raw_days = self.input_func("New Days: ").strip()
        if raw_days:
            updates["days"] = self._parse_int(raw_days, "Days", positive=True)
        raw_nights = self.input_func("New Nights: ").strip()
        if raw_nights:
            updates["nights"] = self._parse_int(raw_nights, "Nights", positive=False)
        raw_cat = self.input_func(f"New Category ({'/'.join(TRAVEL_CATEGORIES)}): ").strip()
        if raw_cat:
            updates["travel_category"] = raw_cat

        updated = self.trip_planner.modify_trip(**updates)
        self.output_func("Draft trip updated (not yet confirmed).")
        self._print_trip_summary(updated)

    def _handle_view_trip(self) -> None:
        trip = self.trip_planner.draft_trip or self.trip_planner.confirmed_trip
        if trip is None:
            raise ValidationError("No active trip selected.")
        self._print_trip_summary(trip)

    def _handle_trip_alternatives(self) -> None:
        result = self.trip_planner.get_alternatives()
        self.output_func(f"\n{result['message']}")
        for idx, alt in enumerate(result["alternatives"], start=1):
            self.output_func(
                f"{idx}. [{alt.strategy}] {alt.description} | Score: {alt.score}"
            )

    def _handle_load_trip(self) -> None:
        trips = self.trip_planner.load_saved_trips()
        if not trips:
            self.output_func("No saved trips found.")
            return
        for t in trips:
            self.output_func(
                f" - {t.trip_id}: {t.departure_city} -> {t.destination} "
                f"({t.days}D/{t.nights}N, PKR {t.budget:,.2f})"
            )
        trip_id = self._prompt_str("Enter Trip ID to load: ")
        loaded = self.trip_planner.select_saved_trip(trip_id)
        self._print_trip_summary(loaded)

    def _print_trip_summary(self, trip) -> None:
        cb = trip.cost_breakdown
        self.output_func(
            f"\n=== Trip Summary [{trip.trip_id}] ({'CONFIRMED' if trip.confirmed else 'DRAFT'}) ==="
        )
        self.output_func(
            f"Route: {trip.departure_city} -> {trip.destination} | "
            f"{trip.days} Day(s) / {trip.nights} Night(s) | {trip.travellers} Traveller(s)"
        )
        self.output_func(
            f"Preferences: {trip.travel_category} | {trip.transport_pref} | {trip.accommodation_pref}"
        )
        self.output_func(
            f"Rooms: {cb.get('rooms_required')} | Transport: PKR {cb.get('transport_cost', 0):,.2f} | "
            f"Accommodation: PKR {cb.get('accommodation_cost', 0):,.2f}"
        )
        self.output_func(
            f"Food: PKR {cb.get('food_cost', 0):,.2f} | "
            f"Activities: PKR {cb.get('activities_misc_cost', 0):,.2f} | "
            f"Emergency: PKR {cb.get('emergency_allowance', 0):,.2f}"
        )
        self.output_func(
            f"Total Estimated Cost: PKR {cb.get('total_cost', 0):,.2f} | "
            f"Budget: PKR {trip.budget:,.2f} | Status: {trip.feasibility_status}"
        )
        if trip.shortage > 0:
            self.output_func(f"Budget Shortage: PKR {trip.shortage:,.2f}")
        self.output_func("Day-Wise Itinerary:")
        for line in trip.itinerary:
            self.output_func(f"  * {line}")
        self.output_func(self.trip_planner.cost_disclaimer)

    def _budget_menu(self) -> None:
        """Submenu for Monthly Budget Manager."""
        while True:
            self.output_func(
                "\n--- Monthly Budget Manager ---\n"
                "1. Create New Monthly Budget\n"
                "2. Load Saved Monthly Budget\n"
                "3. Manage Categories (Add/Update/Remove)\n"
                "4. Add Expense\n"
                "5. Update / Delete Expense\n"
                "6. View Expenses (All or Filtered)\n"
                "7. View Budget Summary & Overspending Alerts\n"
                "8. Confirm & Save Monthly Budget\n"
                "9. Cancel Draft Changes\n"
                "10. Export Confirmed Budget to PDF\n"
                "11. Back to Main Menu"
            )
            try:
                choice = validate_menu_choice(
                    self.input_func("Select Budget option (1-11): "),
                    [str(i) for i in range(1, 12)],
                )
                if choice == "1":
                    self._handle_new_budget()
                elif choice == "2":
                    self._handle_load_budget()
                elif choice == "3":
                    self._handle_manage_categories()
                elif choice == "4":
                    self._handle_add_expense()
                elif choice == "5":
                    self._handle_modify_expense()
                elif choice == "6":
                    self._handle_view_expenses()
                elif choice == "7":
                    self._print_budget_summary()
                elif choice == "8":
                    saved = self.budget_manager.confirm_budget()
                    self.output_func(
                        f"Budget for {saved.month} ({saved.budget_type}) confirmed and saved."
                    )
                elif choice == "9":
                    self.budget_manager.cancel_draft()
                    self.output_func("Reverted unconfirmed budget changes.")
                elif choice == "10":
                    pdf_path = self.pdf_generator.generate_budget_pdf(self.budget_manager)
                    self.output_func(f"Monthly Budget PDF exported: {pdf_path}")
                elif choice == "11":
                    break
            except ValidationError as exc:
                self.output_func(f"Validation Error: {exc}")
            except Exception as exc:
                self.output_func(f"Error: {exc}")

    def _handle_new_budget(self) -> None:
        month = self._prompt_str("Budget Month (e.g., 2026-11): ")
        self.output_func(
            "Budget Types: Home & Kitchen, Personal Finance, or enter a custom type"
        )
        budget_type = self._prompt_str("Budget Type: ")
        total_amount = self._prompt_float("Total Monthly Budget (PKR): ", positive=True)
        budget = self.budget_manager.create_budget(month, budget_type, total_amount)
        self.output_func(
            f"Created draft {budget.budget_type} budget for {budget.month} "
            f"with categories: {', '.join(budget.category_planned.keys()) or 'None yet'}."
        )

    def _handle_load_budget(self) -> None:
        budgets = self.budget_manager.load_saved_budgets()
        if not budgets:
            self.output_func("No saved budgets found.")
            return
        for b in budgets:
            self.output_func(f" - {b.month} | {b.budget_type} | PKR {b.total_amount:,.2f}")
        month = self._prompt_str("Month to load: ")
        b_type = self._prompt_str("Budget Type to load: ")
        self.budget_manager.select_saved_budget(month, b_type)
        self._print_budget_summary()

    def _handle_manage_categories(self) -> None:
        action = validate_menu_choice(
            self.input_func("Category action (add/update/remove): ").strip().lower(),
            ["add", "update", "remove"],
        )
        cat = self._prompt_str("Category Name: ")
        if action == "add":
            amt = self._prompt_float("Planned Amount (PKR): ", positive=False)
            self.budget_manager.add_category(cat, amt)
            self.output_func(f"Added category '{cat}'.")
        elif action == "update":
            amt = self._prompt_float("New Planned Amount (PKR): ", positive=False)
            self.budget_manager.update_category_planned(cat, amt)
            self.output_func(f"Updated category '{cat}'.")
        else:
            self.budget_manager.remove_category(cat)
            self.output_func(f"Removed category '{cat}'.")

    def _handle_add_expense(self) -> None:
        exp_id = self._prompt_int("Expense ID (positive integer): ", positive=True)
        cat = self._prompt_str("Category: ")
        amount = self._prompt_float("Amount (PKR): ", positive=True)
        desc = self._prompt_str("Description: ")
        date_str = validate_date_string(self.input_func("Date (YYYY-MM-DD): "), "Date")
        self.budget_manager.add_expense(exp_id, cat, amount, desc, date_str)
        self.output_func(f"Recorded expense #{exp_id}.")

    def _handle_modify_expense(self) -> None:
        action = validate_menu_choice(
            self.input_func("Expense action (update/delete): ").strip().lower(),
            ["update", "delete"],
        )
        exp_id = self._prompt_int("Expense ID: ", positive=True)
        if action == "delete":
            self.budget_manager.delete_expense(exp_id)
            self.output_func(f"Deleted expense #{exp_id}.")
            return
        raw_amt = self.input_func("New Amount (leave blank to keep): ").strip()
        raw_desc = self.input_func("New Description (leave blank to keep): ").strip()
        raw_date = self.input_func("New Date YYYY-MM-DD (leave blank to keep): ").strip()
        self.budget_manager.update_expense(
            expense_id=exp_id,
            amount=self._parse_float(raw_amt, "Amount", positive=True) if raw_amt else None,
            description=raw_desc or None,
            date=raw_date or None,
        )
        self.output_func(f"Updated expense #{exp_id}.")

    def _handle_view_expenses(self) -> None:
        raw_filter = self.input_func("Filter by category (press Enter for all): ")
        if raw_filter == "":
            expenses = self.budget_manager.get_expenses()
        else:
            expenses = self.budget_manager.get_expenses(raw_filter)
        if not expenses:
            self.output_func("No matching expenses found.")
            return
        for e in expenses:
            self.output_func(
                f"  #{e.expense_id} | {e.date} | {e.category} | PKR {e.amount:,.2f} | {e.description}"
            )

    def _print_budget_summary(self) -> None:
        summary = self.budget_manager.get_summary()
        self.output_func(
            f"\n=== Budget Summary: {summary['month']} ({summary['budget_type']}) ==="
        )
        self.output_func(
            f"Total Budget: PKR {summary['total_budget']:,.2f} | "
            f"Planned: PKR {summary['total_planned']:,.2f} | "
            f"Actual: PKR {summary['total_actual']:,.2f}"
        )
        self.output_func(
            f"Remaining Balance: PKR {summary['remaining_balance']:,.2f} | "
            f"Savings: PKR {summary['savings']:,.2f} ({summary['savings_percentage']:.2f}%)"
        )
        if summary["overall_overspending"]:
            self.output_func("WARNING: Overall monthly spending exceeds total budget!")
        if summary["overspent_categories"]:
            self.output_func(
                f"Overspent Categories: {', '.join(summary['overspent_categories'])}"
            )
        for cat, stats in summary["category_breakdown"].items():
            flag = " [OVERSPENT]" if stats["overspent"] else ""
            self.output_func(
                f"  - {cat}: Planned PKR {stats['planned']:,.2f} | "
                f"Actual PKR {stats['actual']:,.2f} | Diff PKR {stats['difference']:,.2f}{flag}"
            )

    def _view_reports(self) -> None:
        reports = self.report_generator.get_saved_reports()
        counts = self.report_generator.get_report_counts_by_type()
        self.output_func("\n--- Previously Exported Reports ---")
        if not reports:
            self.output_func("No PDF reports have been generated yet.")
            return
        self.output_func(
            f"Counts -> Trip: {counts.get('trip', 0)} | Budget: {counts.get('budget', 0)}"
        )
        for r in reports:
            self.output_func(
                f" - [{r.get('report_id')}] {r.get('title')} -> {r.get('file_path')} ({r.get('created_at')})"
            )

    def _show_developer_info(self) -> None:
        dev = self.data_manager.load_developer_config()
        self.output_func("\n--- Developer Information ---")
        self.output_func(f"Name   : {dev['developer_name']}")
        self.output_func(f"GitHub : https://github.com/{dev['github_username']}")
        self.output_func(f"Email  : {dev['email']}")

    def _prompt_str(self, prompt: str) -> str:
        return validate_non_empty_string(self.input_func(prompt), prompt.rstrip(": "))

    def _prompt_float(self, prompt: str, positive: bool) -> float:
        return self._parse_float(self.input_func(prompt), prompt.rstrip(": "), positive)

    def _prompt_int(self, prompt: str, positive: bool) -> int:
        return self._parse_int(self.input_func(prompt), prompt.rstrip(": "), positive)

    def _prompt_option(self, label: str, options: list[str], default: str) -> str:
        raw = self.input_func(f"{label} ({'/'.join(options)}) [default: {default}]: ").strip()
        if not raw:
            return default
        for opt in options:
            if opt.lower() == raw.lower():
                return opt
        raise ValidationError(f"Invalid {label}. Choose from: {', '.join(options)}.")

    @staticmethod
    def _parse_float(raw: str, label: str, positive: bool) -> float:
        try:
            num = float(raw)
        except ValueError as exc:
            raise ValidationError(f"{label} must be numeric.") from exc
        if positive:
            return validate_positive_finite_number(num, label)
        return validate_non_negative_finite_number(num, label)

    @staticmethod
    def _parse_int(raw: str, label: str, positive: bool) -> int:
        try:
            if "." in raw:
                raise ValueError
            num = int(raw)
        except ValueError as exc:
            raise ValidationError(f"{label} must be a whole integer.") from exc
        if positive:
            return validate_positive_int(num, label)
        return validate_non_negative_int(num, label)


def main() -> None:
    """Application entry point."""
    cli = SmartLifePlannerCLI()
    cli.run()


if __name__ == "__main__":
    main()
