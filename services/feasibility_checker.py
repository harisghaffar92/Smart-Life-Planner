"""Trip budget feasibility checker service."""

from __future__ import annotations

from collections import namedtuple

FeasibilityResult = namedtuple(
    "FeasibilityResult",
    ["status", "is_feasible", "budget", "total_cost", "shortage", "remaining_budget"],
)


class TripFeasibilityChecker:
    """Evaluates whether an estimated trip cost fits within the user's PKR budget."""

    def evaluate(self, budget: float, total_cost: float) -> FeasibilityResult:
        """Classify plan as Within Budget, Exactly Within Budget, or Over Budget."""
        rounded_budget = round(float(budget), 2)
        rounded_cost = round(float(total_cost), 2)

        if rounded_cost < rounded_budget:
            return FeasibilityResult(
                status="Within Budget",
                is_feasible=True,
                budget=rounded_budget,
                total_cost=rounded_cost,
                shortage=0.0,
                remaining_budget=round(rounded_budget - rounded_cost, 2),
            )
        if rounded_cost == rounded_budget:
            return FeasibilityResult(
                status="Exactly Within Budget",
                is_feasible=True,
                budget=rounded_budget,
                total_cost=rounded_cost,
                shortage=0.0,
                remaining_budget=0.0,
            )
        return FeasibilityResult(
            status="Over Budget",
            is_feasible=False,
            budget=rounded_budget,
            total_cost=rounded_cost,
            shortage=round(rounded_cost - rounded_budget, 2),
            remaining_budget=0.0,
        )
