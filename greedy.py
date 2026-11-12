"""Greedy scheduler: chronological order, fewest-hours-first, tiebreak by id."""
from __future__ import annotations

from .constants import SHIFT_HOURS
from .models import Schedule, Scenario


def greedy_schedule(scenario: Scenario) -> Schedule:
    hours: dict[str, float] = {e.employee_id: 0.0 for e in scenario.employees}
    days_worked: dict[str, set[str]] = {e.employee_id: set() for e in scenario.employees}
    schedule = Schedule()

    for shift in sorted(scenario.shifts, key=lambda s: s.sort_key):
        slot = (shift.day, shift.block)
        candidates = [
            emp for emp in scenario.employees
            if slot in scenario.availability.get(emp.employee_id, set())
            and hours[emp.employee_id] + SHIFT_HOURS <= emp.max_hours + 1e-9
            and shift.day not in days_worked[emp.employee_id]
        ]
        # Tiebreak: fewest hours so far, then lowest employee_id (deterministic).
        candidates.sort(key=lambda e: (hours[e.employee_id], e.employee_id))
        for emp in candidates[: shift.required_people]:
            schedule.add(shift.shift_id, emp.employee_id)
            hours[emp.employee_id] += SHIFT_HOURS
            days_worked[emp.employee_id].add(shift.day)
    return schedule