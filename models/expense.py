"""Expense domain model for Monthly Budget Manager."""

from __future__ import annotations

from typing import Any

from utils.validators import (
    validate_date_string,
    validate_non_empty_string,
    validate_positive_finite_number,
    validate_positive_int,
)


class Expense:
    """Represents a single monthly expense record."""

    def __init__(
        self,
        expense_id: int,
        category: str,
        amount: float,
        description: str,
        date: str,
    ) -> None:
        self.expense_id = validate_positive_int(expense_id, "Expense ID")
        self.category = validate_non_empty_string(category, "Expense category")
        self.amount = validate_positive_finite_number(amount, "Expense amount")
        self.description = validate_non_empty_string(description, "Expense description")
        self.date = validate_date_string(date, "Expense date")

    def to_dict(self) -> dict[str, Any]:
        """Serialize expense to a dictionary."""
        return {
            "expense_id": self.expense_id,
            "category": self.category,
            "amount": self.amount,
            "description": self.description,
            "date": self.date,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Expense:
        """Reconstruct Expense from a dictionary."""
        return cls(
            expense_id=data["expense_id"],
            category=data["category"],
            amount=data["amount"],
            description=data["description"],
            date=data["date"],
        )
