"""Monthly Budget Manager service for Home & Kitchen, Personal Finance, and custom budgets."""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from typing import Any

from models.budget import Budget
from models.expense import Expense
from utils.calculations import calculate_percentage
from utils.data_manager import DataManager
from utils.validators import (
    MAX_BUDGET_PKR,
    ValidationError,
    validate_non_empty_string,
    validate_non_negative_finite_number,
    validate_positive_finite_number,
)

STANDARD_BUDGET_CATEGORIES: dict[str, list[str]] = {
    "Home & Kitchen": [
        "Groceries",
        "Utilities",
        "Rent & Maintenance",
        "Gas & Electricity",
        "Household Supplies",
        "Dining Out",
    ],
    "Personal Finance": [
        "Transport",
        "Healthcare",
        "Education",
        "Personal Care",
        "Entertainment",
        "Savings & Investments",
    ],
}


class MonthlyBudgetManager:
    """Manages monthly budgets, categories, expenses, overspending checks, and persistence."""

    def __init__(self, data_manager: DataManager | None = None) -> None:
        self.data_manager = data_manager or DataManager()
        self.action_history: deque[str] = deque(maxlen=20)
        self.active_budget: Budget | None = None
        self.confirmed_budget: Budget | None = None

    def create_budget(
        self,
        month: str,
        budget_type: str,
        total_amount: float,
        initial_planned: dict[str, float] | None = None,
    ) -> Budget:
        """Initialize a new monthly budget with pre-populated standard categories."""
        clean_type = validate_non_empty_string(budget_type, "Budget type")
        planned: dict[str, float] = {}

        for std_type, cats in STANDARD_BUDGET_CATEGORIES.items():
            if std_type.lower() == clean_type.lower():
                clean_type = std_type
                for cat in cats:
                    planned[cat] = 0.0
                break

        if initial_planned:
            for cat, amt in initial_planned.items():
                clean_cat = validate_non_empty_string(cat, "Category name")
                planned[clean_cat] = validate_non_negative_finite_number(
                    amt, f"Planned amount for {clean_cat}", max_value=MAX_BUDGET_PKR
                )

        budget = Budget(
            month=month,
            budget_type=clean_type,
            total_amount=total_amount,
            category_planned=planned,
            expenses=[],
            custom_categories=set(),
            confirmed=False,
        )
        self.active_budget = budget
        self.action_history.append(
            f"Created draft budget for {budget.month} ({budget.budget_type})"
        )
        return budget

    def add_category(self, category_name: str, planned_amount: float = 0.0) -> None:
        """Add a custom category while preventing case-insensitive duplicates."""
        budget = self._require_active_budget()
        clean_name = validate_non_empty_string(category_name, "Category name")
        valid_amount = validate_non_negative_finite_number(
            planned_amount, f"Planned amount for {clean_name}", max_value=MAX_BUDGET_PKR
        )
        if any(existing.lower() == clean_name.lower() for existing in budget.category_planned):
            raise ValidationError(f"Category '{clean_name}' already exists.")

        budget.category_planned[clean_name] = valid_amount
        budget.custom_categories.add(clean_name)
        budget.confirmed = False
        self.action_history.append(f"Added category '{clean_name}' (PKR {valid_amount:,.2f})")

    def update_category_planned(self, category_name: str, planned_amount: float) -> None:
        """Update the planned PKR allocation of an existing category."""
        budget = self._require_active_budget()
        matched_key = self._resolve_category_key(category_name)
        valid_amount = validate_non_negative_finite_number(
            planned_amount, f"Planned amount for {matched_key}", max_value=MAX_BUDGET_PKR
        )
        budget.category_planned[matched_key] = valid_amount
        budget.confirmed = False
        self.action_history.append(
            f"Updated planned allocation for '{matched_key}' to PKR {valid_amount:,.2f}"
        )

    def remove_category(self, category_name: str) -> None:
        """Remove a category if it has no recorded expenses."""
        budget = self._require_active_budget()
        matched_key = self._resolve_category_key(category_name)
        if any(exp.category.lower() == matched_key.lower() for exp in budget.expenses):
            raise ValidationError(
                f"Cannot remove category '{matched_key}' because expenses are recorded under it."
            )
        del budget.category_planned[matched_key]
        budget.custom_categories.discard(matched_key)
        budget.confirmed = False
        self.action_history.append(f"Removed category '{matched_key}'")

    def add_expense(
        self,
        expense_id: int,
        category: str,
        amount: float,
        description: str,
        date: str,
    ) -> Expense:
        """Record a new actual expense after checking category existence and duplicate IDs."""
        budget = self._require_active_budget()
        matched_cat = self._resolve_category_key(category)
        expense = Expense(
            expense_id=expense_id,
            category=matched_cat,
            amount=amount,
            description=description,
            date=date,
        )
        if any(exp.expense_id == expense.expense_id for exp in budget.expenses):
            raise ValidationError(f"Expense ID {expense.expense_id} already exists.")

        budget.expenses.append(expense)
        budget.confirmed = False
        self.action_history.append(
            f"Added expense #{expense.expense_id} ({matched_cat}: PKR {expense.amount:,.2f})"
        )
        return expense

    def update_expense(
        self,
        expense_id: int,
        category: str | None = None,
        amount: float | None = None,
        description: str | None = None,
        date: str | None = None,
    ) -> Expense:
        """Update an existing expense by ID."""
        budget = self._require_active_budget()
        target = self._find_expense(expense_id)
        new_cat = self._resolve_category_key(category) if category is not None else target.category
        new_amt = (
            validate_positive_finite_number(amount, "Expense amount")
            if amount is not None
            else target.amount
        )
        new_desc = (
            validate_non_empty_string(description, "Expense description")
            if description is not None
            else target.description
        )
        new_date = date if date is not None else target.date

        updated = Expense(
            expense_id=target.expense_id,
            category=new_cat,
            amount=new_amt,
            description=new_desc,
            date=new_date,
        )
        idx = budget.expenses.index(target)
        budget.expenses[idx] = updated
        budget.confirmed = False
        self.action_history.append(f"Updated expense #{updated.expense_id}")
        return updated

    def delete_expense(self, expense_id: int) -> None:
        """Delete an expense record by ID."""
        budget = self._require_active_budget()
        target = self._find_expense(expense_id)
        budget.expenses.remove(target)
        budget.confirmed = False
        self.action_history.append(f"Deleted expense #{expense_id}")

    def get_expenses(self, category_filter: str | None = None) -> list[Expense]:
        """Return all expenses or expenses filtered by a non-blank category name."""
        budget = self._require_active_budget()
        if category_filter is None:
            return list(budget.expenses)
        cleaned = validate_non_empty_string(category_filter, "Category filter")
        return [
            exp for exp in budget.expenses if exp.category.lower() == cleaned.lower()
        ]

    def group_expenses_by_category(self) -> dict[str, list[Expense]]:
        """Group expenses by category using defaultdict."""
        budget = self._require_active_budget()
        grouped: defaultdict[str, list[Expense]] = defaultdict(list)
        for exp in budget.expenses:
            grouped[exp.category].append(exp)
        return dict(grouped)

    def get_summary(self) -> dict[str, Any]:
        """Calculate category totals, remaining balance, overspending flags, and savings."""
        budget = self._require_active_budget()

        actual_by_category: Counter[str] = Counter()
        for exp in budget.expenses:
            actual_by_category[exp.category] += exp.amount

        total_planned = round(sum(budget.category_planned.values()), 2)
        total_actual = round(sum(actual_by_category.values()), 2)
        remaining_balance = round(budget.total_amount - total_actual, 2)

        # Savings rule: unspent positive balance out of total monthly budget
        savings = round(max(0.0, budget.total_amount - total_actual), 2)
        savings_percentage = calculate_percentage(savings, budget.total_amount)
        overall_overspending = total_actual > budget.total_amount

        category_breakdown: dict[str, dict[str, Any]] = {}
        overspent_categories: list[str] = []
        all_categories = list(budget.category_planned.keys())
        for cat in actual_by_category:
            if cat not in budget.category_planned:
                all_categories.append(cat)

        for cat in all_categories:
            planned = round(budget.category_planned.get(cat, 0.0), 2)
            actual = round(actual_by_category.get(cat, 0.0), 2)
            diff = round(planned - actual, 2)
            is_over = actual > planned
            if is_over:
                overspent_categories.append(cat)
            category_breakdown[cat] = {
                "planned": planned,
                "actual": actual,
                "difference": diff,
                "overspent": is_over,
            }

        return {
            "month": budget.month,
            "budget_type": budget.budget_type,
            "total_budget": round(budget.total_amount, 2),
            "total_planned": total_planned,
            "total_actual": total_actual,
            "remaining_balance": remaining_balance,
            "savings": savings,
            "savings_percentage": savings_percentage,
            "overall_overspending": overall_overspending,
            "overspent_categories": overspent_categories,
            "category_breakdown": category_breakdown,
            "confirmed": budget.confirmed,
        }

    def confirm_budget(self) -> Budget:
        """Confirm the active budget and persist it to budgets.json."""
        budget = self._require_active_budget()
        budget.confirmed = True
        self.confirmed_budget = budget.clone()

        budgets = self.data_manager.load_budgets()
        budgets = [
            b
            for b in budgets
            if not (
                b.get("month", "").lower() == budget.month.lower()
                and b.get("budget_type", "").lower() == budget.budget_type.lower()
            )
        ]
        budgets.append(self.confirmed_budget.to_dict())
        self.data_manager.save_budgets(budgets)
        self.action_history.append(
            f"Confirmed and saved budget for {budget.month} ({budget.budget_type})"
        )
        return self.confirmed_budget

    def cancel_draft(self) -> Budget | None:
        """Revert unconfirmed edits back to the last confirmed budget if available."""
        if self.confirmed_budget is not None:
            self.active_budget = self.confirmed_budget.clone()
            self.action_history.append(
                f"Cancelled draft edits for {self.confirmed_budget.month}"
            )
            return self.active_budget
        self.active_budget = None
        self.action_history.append("Cleared unconfirmed budget draft")
        return None

    def load_saved_budgets(self) -> list[Budget]:
        """Load all saved budgets from JSON storage."""
        return [Budget.from_dict(b) for b in self.data_manager.load_budgets()]

    def select_saved_budget(self, month: str, budget_type: str) -> Budget:
        """Load a saved budget by month and budget_type."""
        clean_month = validate_non_empty_string(month, "Month").lower()
        clean_type = validate_non_empty_string(budget_type, "Budget type").lower()
        for b in self.load_saved_budgets():
            if b.month.lower() == clean_month and b.budget_type.lower() == clean_type:
                self.confirmed_budget = b.clone() if b.confirmed else None
                self.active_budget = b.clone()
                self.action_history.append(f"Loaded saved budget {b.month} ({b.budget_type})")
                return b
        raise ValidationError(f"Budget for '{month}' ({budget_type}) not found.")

    def _require_active_budget(self) -> Budget:
        if self.active_budget is None:
            raise ValidationError("No active monthly budget. Create or load a budget first.")
        return self.active_budget

    def _resolve_category_key(self, category_name: str) -> str:
        budget = self._require_active_budget()
        cleaned = validate_non_empty_string(category_name, "Category name").lower()
        for existing in budget.category_planned:
            if existing.lower() == cleaned:
                return existing
        raise ValidationError(f"Category '{category_name}' does not exist in this budget.")

    def _find_expense(self, expense_id: int) -> Expense:
        budget = self._require_active_budget()
        for exp in budget.expenses:
            if exp.expense_id == expense_id:
                return exp
        raise ValidationError(f"Expense ID {expense_id} not found.")
