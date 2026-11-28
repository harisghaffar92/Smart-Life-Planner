"""Budget domain model for Monthly Budget Manager."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from models.expense import Expense
from utils.validators import (
    MAX_BUDGET_PKR,
    validate_non_empty_string,
    validate_non_negative_finite_number,
    validate_positive_finite_number,
)


class Budget:
    """Represents a monthly household or personal budget with planned allocations and expenses."""

    def __init__(
        self,
        month: str,
        budget_type: str,
        total_amount: float,
        category_planned: dict[str, float] | None = None,
        expenses: list[Expense] | None = None,
        custom_categories: set[str] | list[str] | None = None,
        confirmed: bool = False,
    ) -> None:
        self.month = validate_non_empty_string(month, "Budget month")
        self.budget_type = validate_non_empty_string(budget_type, "Budget type")
        self.total_amount = validate_positive_finite_number(
            total_amount, "Monthly budget total", max_value=MAX_BUDGET_PKR
        )
        self.category_planned: dict[str, float] = {}
        for cat, amt in (category_planned or {}).items():
            clean_cat = validate_non_empty_string(cat, "Category name")
            self.category_planned[clean_cat] = validate_non_negative_finite_number(
                amt, f"Planned amount for {clean_cat}", max_value=MAX_BUDGET_PKR
            )

        self.expenses: list[Expense] = list(expenses) if expenses else []
        self.custom_categories: set[str] = {
            validate_non_empty_string(c, "Custom category")
            for c in (custom_categories or set())
        }
        self.confirmed = bool(confirmed)

    def clone(self) -> Budget:
        """Create an independent copy for safe editing before confirmation."""
        return Budget.from_dict(self.to_dict())

    def to_dict(self) -> dict[str, Any]:
        """Serialize budget to a JSON-ready dictionary."""
        return {
            "month": self.month,
            "budget_type": self.budget_type,
            "total_amount": self.total_amount,
            "category_planned": deepcopy(self.category_planned),
            "expenses": [exp.to_dict() for exp in self.expenses],
            "custom_categories": sorted(self.custom_categories),
            "confirmed": self.confirmed,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Budget:
        """Reconstruct a Budget instance from a dictionary."""
        expenses = [Expense.from_dict(e) for e in data.get("expenses", [])]
        return cls(
            month=data["month"],
            budget_type=data["budget_type"],
            total_amount=data["total_amount"],
            category_planned=data.get("category_planned", {}),
            expenses=expenses,
            custom_categories=data.get("custom_categories", []),
            confirmed=data.get("confirmed", False),
        )
