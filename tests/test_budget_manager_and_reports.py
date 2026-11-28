"""Tests for MonthlyBudgetManager and ReportGenerator."""

import pytest

from services.budget_manager import MonthlyBudgetManager
from services.report_generator import ReportGenerator
from utils.data_manager import DataManager
from utils.validators import ValidationError


def test_budget_categories_expenses_overspending_and_savings(tmp_path):
    dm = DataManager(base_dir=tmp_path)
    mgr = MonthlyBudgetManager(dm)
    mgr.create_budget("2026-11", "Home & Kitchen", 50000)

    mgr.update_category_planned("Groceries", 20000)
    mgr.update_category_planned("Utilities", 10000)
    mgr.add_category("Bakery", 2000)

    # Duplicate category rejected (case-insensitive)
    with pytest.raises(ValidationError):
        mgr.add_category("groceries", 5000)

    mgr.add_expense(1, "Groceries", 18000, "Monthly ration", "2026-11-02")
    mgr.add_expense(2, "Utilities", 12500, "Electricity bill", "2026-11-10")

    # Duplicate expense ID rejected
    with pytest.raises(ValidationError):
        mgr.add_expense(1, "Bakery", 500, "Bread", "2026-11-11")

    # Missing expense ID rejected on update/delete
    with pytest.raises(ValidationError):
        mgr.delete_expense(999)

    # Blank filter rejected
    with pytest.raises(ValidationError):
        mgr.get_expenses("   ")

    assert len(mgr.get_expenses("Utilities")) == 1
    assert "Groceries" in mgr.group_expenses_by_category()

    summary = mgr.get_summary()
    assert summary["total_actual"] == 30500.0
    assert summary["remaining_balance"] == 19500.0
    assert summary["savings"] == 19500.0
    assert summary["savings_percentage"] == 39.0
    assert summary["overall_overspending"] is False
    assert "Utilities" in summary["overspent_categories"]

    # Overspend overall budget
    mgr.add_expense(3, "Bakery", 25000, "Large catering order", "2026-11-15")
    over_summary = mgr.get_summary()
    assert over_summary["overall_overspending"] is True
    assert over_summary["remaining_balance"] == -5500.0
    assert over_summary["savings"] == 0.0
    assert over_summary["savings_percentage"] == 0.0


def test_budget_confirm_cancel_and_report_counts(tmp_path):
    dm = DataManager(base_dir=tmp_path)
    mgr = MonthlyBudgetManager(dm)
    mgr.create_budget("2026-11", "Personal Finance", 60000)
    mgr.add_expense(1, "Transport", 8000, "Fuel", "2026-11-04")
    confirmed = mgr.confirm_budget()
    assert confirmed.confirmed is True

    # Unconfirmed draft edit then cancel
    mgr.add_expense(2, "Education", 10000, "Books", "2026-11-06")
    assert len(mgr.get_expenses()) == 2
    mgr.cancel_draft()
    assert len(mgr.get_expenses()) == 1

    rg = ReportGenerator(dm)
    rg.record_saved_report("budget", "Nov Budget", "reports/b1.pdf", "summary")
    rg.record_saved_report("trip", "Hunza Trip", "reports/t1.pdf", "summary")
    counts = rg.get_report_counts_by_type()
    assert counts["budget"] == 1
    assert counts["trip"] == 1
