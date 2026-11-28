"""Dynamic trip optimization service for over-budget plans."""

from __future__ import annotations

from collections import Counter, defaultdict, namedtuple

from models.destination import Destination
from models.trip import Trip
from services.feasibility_checker import TripFeasibilityChecker
from services.trip_calculator import (
    ACCOMMODATION_MULTIPLIERS,
    CATEGORY_MULTIPLIERS,
    TRANSPORT_MULTIPLIERS,
    TripCostCalculator,
)

TripAlternative = namedtuple(
    "TripAlternative",
    [
        "strategy",
        "description",
        "destination",
        "travellers",
        "days",
        "nights",
        "travel_category",
        "transport_pref",
        "accommodation_pref",
        "required_budget",
        "estimated_cost",
        "remaining_budget",
        "extra_budget_needed",
        "score",
    ],
)


class TripOptimizer:
    """Evaluates genuinely feasible alternatives when a trip exceeds budget."""

    def __init__(
        self,
        calculator: TripCostCalculator | None = None,
        feasibility_checker: TripFeasibilityChecker | None = None,
    ) -> None:
        self.calculator = calculator or TripCostCalculator()
        self.feasibility_checker = feasibility_checker or TripFeasibilityChecker()

    def generate_alternatives(
        self,
        trip: Trip,
        current_destination: Destination,
        all_destinations: list[Destination],
    ) -> dict[str, object]:
        """Compute, group, and rank genuine alternatives for an over-budget trip."""
        current_breakdown = self.calculator.calculate(trip, current_destination)
        current_status = self.feasibility_checker.evaluate(
            trip.budget, current_breakdown.total_cost
        )
        if current_status.is_feasible:
            return {
                "alternatives": [],
                "grouped_by_strategy": {},
                "strategy_counts": Counter(),
                "affordable_count": 0,
                "message": "Trip is already within budget; no alternatives needed.",
            }

        candidates: list[TripAlternative] = []
        grouped: defaultdict[str, list[TripAlternative]] = defaultdict(list)

        # 1. Increase Budget (always reflects exact required budget)
        inc_alt = TripAlternative(
            strategy="Increase Budget",
            description=(
                f"Increase budget to PKR {current_breakdown.total_cost:,.2f} "
                f"(+PKR {current_status.shortage:,.2f} extra needed)"
            ),
            destination=current_destination.name,
            travellers=trip.travellers,
            days=trip.days,
            nights=trip.nights,
            travel_category=trip.travel_category,
            transport_pref=trip.transport_pref,
            accommodation_pref=trip.accommodation_pref,
            required_budget=current_breakdown.total_cost,
            estimated_cost=current_breakdown.total_cost,
            remaining_budget=0.0,
            extra_budget_needed=current_status.shortage,
            score=10.0,
        )
        candidates.append(inc_alt)
        grouped[inc_alt.strategy].append(inc_alt)

        # 2. Reduce Travellers (maximum feasible count >= 1)
        for t_count in range(trip.travellers - 1, 0, -1):
            bd = self.calculator.calculate_from_params(
                destination=current_destination,
                budget=trip.budget,
                travellers=t_count,
                days=trip.days,
                nights=trip.nights,
                travel_category=trip.travel_category,
                transport_pref=trip.transport_pref,
                accommodation_pref=trip.accommodation_pref,
                emergency_rate=trip.emergency_rate,
            )
            feas = self.feasibility_checker.evaluate(trip.budget, bd.total_cost)
            if feas.is_feasible:
                alt = self._build_affordable_alt(
                    strategy="Reduce Travellers",
                    description=(
                        f"Reduce travellers from {trip.travellers} to {t_count} "
                        f"(Est. PKR {bd.total_cost:,.2f})"
                    ),
                    destination=current_destination.name,
                    travellers=t_count,
                    days=trip.days,
                    nights=trip.nights,
                    travel_category=trip.travel_category,
                    transport_pref=trip.transport_pref,
                    accommodation_pref=trip.accommodation_pref,
                    estimated_cost=bd.total_cost,
                    remaining_budget=feas.remaining_budget,
                    original_trip=trip,
                    dest_match=True,
                )
                candidates.append(alt)
                grouped[alt.strategy].append(alt)
                break

        # 3. Reduce Duration (feasible days & nights pairs, including 0 nights)
        best_duration_alt = self._find_best_duration_alt(trip, current_destination)
        if best_duration_alt is not None:
            candidates.append(best_duration_alt)
            grouped[best_duration_alt.strategy].append(best_duration_alt)

        # 4. Change Destination (only destinations that genuinely fit current budget)
        for dest in all_destinations:
            if dest.name.lower() == current_destination.name.lower():
                continue
            if not dest.supports_category(trip.travel_category):
                continue
            bd = self.calculator.calculate_from_params(
                destination=dest,
                budget=trip.budget,
                travellers=trip.travellers,
                days=trip.days,
                nights=trip.nights,
                travel_category=trip.travel_category,
                transport_pref=trip.transport_pref,
                accommodation_pref=trip.accommodation_pref,
                emergency_rate=trip.emergency_rate,
            )
            feas = self.feasibility_checker.evaluate(trip.budget, bd.total_cost)
            if feas.is_feasible:
                type_match = dest.matches_type(trip.destination_type)
                alt = self._build_affordable_alt(
                    strategy="Change Destination",
                    description=(
                        f"Switch to {dest.name} ({dest.destination_type}) "
                        f"for PKR {bd.total_cost:,.2f}"
                    ),
                    destination=dest.name,
                    travellers=trip.travellers,
                    days=trip.days,
                    nights=trip.nights,
                    travel_category=trip.travel_category,
                    transport_pref=trip.transport_pref,
                    accommodation_pref=trip.accommodation_pref,
                    estimated_cost=bd.total_cost,
                    remaining_budget=feas.remaining_budget,
                    original_trip=trip,
                    dest_match=type_match,
                )
                candidates.append(alt)
                grouped[alt.strategy].append(alt)

        # 5. Adjust Preferences (cheaper category / transport / accommodation)
        pref_alts = self._find_preference_alts(trip, current_destination)
        for alt in pref_alts:
            candidates.append(alt)
            grouped[alt.strategy].append(alt)

        affordable = [c for c in candidates if c.extra_budget_needed == 0.0]
        affordable.sort(key=lambda a: a.score, reverse=True)
        budget_increase = [c for c in candidates if c.extra_budget_needed > 0.0]
        ranked = affordable + budget_increase

        strategy_counts = Counter(alt.strategy for alt in ranked)
        return {
            "alternatives": ranked,
            "grouped_by_strategy": dict(grouped),
            "strategy_counts": strategy_counts,
            "affordable_count": len(affordable),
            "message": (
                f"Found {len(affordable)} affordable alternative(s) within PKR {trip.budget:,.2f}."
                if affordable
                else (
                    f"No option fits within PKR {trip.budget:,.2f} under current constraints; "
                    f"minimum budget increase required is PKR {current_status.shortage:,.2f}."
                )
            ),
        }

    def _find_best_duration_alt(
        self, trip: Trip, destination: Destination
    ) -> TripAlternative | None:
        """Find the longest feasible (days, nights) duration shorter than the original."""
        for d in range(trip.days, 0, -1):
            max_n = min(trip.nights, d)
            for n in range(max_n, -1, -1):
                if d == trip.days and n == trip.nights:
                    continue
                bd = self.calculator.calculate_from_params(
                    destination=destination,
                    budget=trip.budget,
                    travellers=trip.travellers,
                    days=d,
                    nights=n,
                    travel_category=trip.travel_category,
                    transport_pref=trip.transport_pref,
                    accommodation_pref=trip.accommodation_pref,
                    emergency_rate=trip.emergency_rate,
                )
                feas = self.feasibility_checker.evaluate(trip.budget, bd.total_cost)
                if feas.is_feasible:
                    return self._build_affordable_alt(
                        strategy="Reduce Duration",
                        description=(
                            f"Shorten trip to {d} day(s) / {n} night(s) "
                            f"(Est. PKR {bd.total_cost:,.2f})"
                        ),
                        destination=destination.name,
                        travellers=trip.travellers,
                        days=d,
                        nights=n,
                        travel_category=trip.travel_category,
                        transport_pref=trip.transport_pref,
                        accommodation_pref=trip.accommodation_pref,
                        estimated_cost=bd.total_cost,
                        remaining_budget=feas.remaining_budget,
                        original_trip=trip,
                        dest_match=True,
                    )
        return None

    def _find_preference_alts(
        self, trip: Trip, destination: Destination
    ) -> list[TripAlternative]:
        """Try cheaper supported categories, transport, and accommodation options."""
        results: list[TripAlternative] = []
        seen_combos: set[tuple[str, str, str]] = set()

        categories = sorted(
            [c for c in destination.supported_categories if c.lower() in CATEGORY_MULTIPLIERS],
            key=lambda c: CATEGORY_MULTIPLIERS[c.lower()],
        )
        transports = sorted(
            ["Bus", "Train", "Private Car", "Air"],
            key=lambda t: TRANSPORT_MULTIPLIERS[t.lower()],
        )
        accomms = sorted(
            ["Guesthouse", "Standard Hotel", "Luxury"],
            key=lambda a: ACCOMMODATION_MULTIPLIERS[a.lower()],
        )

        # Evaluate single-change and combined-cheapest options
        trial_combos: list[tuple[str, str, str]] = []
        for cat in categories:
            trial_combos.append((cat, trip.transport_pref, trip.accommodation_pref))
        for tr in transports:
            trial_combos.append((trip.travel_category, tr, trip.accommodation_pref))
        for ac in accomms:
            trial_combos.append((trip.travel_category, trip.transport_pref, ac))
        if categories:
            trial_combos.append((categories[0], transports[0], accomms[0]))

        orig_combo = (
            trip.travel_category.lower(),
            trip.transport_pref.lower(),
            trip.accommodation_pref.lower(),
        )

        for cat, tr, ac in trial_combos:
            key = (cat.lower(), tr.lower(), ac.lower())
            if key == orig_combo or key in seen_combos:
                continue
            seen_combos.add(key)
            if not destination.supports_category(cat):
                continue
            bd = self.calculator.calculate_from_params(
                destination=destination,
                budget=trip.budget,
                travellers=trip.travellers,
                days=trip.days,
                nights=trip.nights,
                travel_category=cat,
                transport_pref=tr,
                accommodation_pref=ac,
                emergency_rate=trip.emergency_rate,
            )
            feas = self.feasibility_checker.evaluate(trip.budget, bd.total_cost)
            if feas.is_feasible:
                results.append(
                    self._build_affordable_alt(
                        strategy="Adjust Preferences",
                        description=(
                            f"Use {cat} / {tr} / {ac} at {destination.name} "
                            f"(Est. PKR {bd.total_cost:,.2f})"
                        ),
                        destination=destination.name,
                        travellers=trip.travellers,
                        days=trip.days,
                        nights=trip.nights,
                        travel_category=cat,
                        transport_pref=tr,
                        accommodation_pref=ac,
                        estimated_cost=bd.total_cost,
                        remaining_budget=feas.remaining_budget,
                        original_trip=trip,
                        dest_match=True,
                    )
                )

        # Keep at most top 2 preference combinations to avoid clutter
        results.sort(key=lambda a: a.score, reverse=True)
        return results[:2]

    @staticmethod
    def _build_affordable_alt(
        strategy: str,
        description: str,
        destination: str,
        travellers: int,
        days: int,
        nights: int,
        travel_category: str,
        transport_pref: str,
        accommodation_pref: str,
        estimated_cost: float,
        remaining_budget: float,
        original_trip: Trip,
        dest_match: bool,
    ) -> TripAlternative:
        """Compute composite ranking score preserving travellers, days, match, and affordability."""
        traveller_ratio = travellers / original_trip.travellers
        days_ratio = days / original_trip.days
        affordability_ratio = (
            remaining_budget / original_trip.budget if original_trip.budget > 0 else 0.0
        )
        same_dest_bonus = 15.0 if destination == original_trip.destination else 0.0
        type_match_bonus = 10.0 if dest_match else 0.0
        score = round(
            (traveller_ratio * 35.0)
            + (days_ratio * 25.0)
            + (affordability_ratio * 15.0)
            + same_dest_bonus
            + type_match_bonus,
            2,
        )
        return TripAlternative(
            strategy=strategy,
            description=description,
            destination=destination,
            travellers=travellers,
            days=days,
            nights=nights,
            travel_category=travel_category,
            transport_pref=transport_pref,
            accommodation_pref=accommodation_pref,
            required_budget=original_trip.budget,
            estimated_cost=estimated_cost,
            remaining_budget=remaining_budget,
            extra_budget_needed=0.0,
            score=score,
        )
