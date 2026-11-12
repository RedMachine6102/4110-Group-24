"""Rule checker and scoring for ShiftSmart schedules."""
from __future__ import annotations

from dataclasses import dataclass

from .constants import SHIFT_HOURS
from .models import Scenario, Schedule


@dataclass
class Violation:
    kind: str  # availability | max_hours | double_booking | overstaffed
               # | duplicate | unknown_employee | unknown_shift
    detail: str
    shift_id: str | None = None
    employee_id: str | None = None

    def __str__(self) -> str:
        loc = []
        if self.shift_id:
            loc.append(f"shift={self.shift_id}")
        if self.employee_id:
            loc.append(f"emp={self.employee_id}")
        prefix = f"[{self.kind}] " + (" ".join(loc) + ": " if loc else "")
        return prefix + self.detail


def validate(scenario: Scenario, schedule: Schedule) -> list[Violation]:
    violations: list[Violation] = []
    employees = {e.employee_id: e for e in scenario.employees}
    shifts = {s.shift_id: s for s in scenario.shifts}
    hours = {eid: 0.0 for eid in employees}
    days_worked: dict[str, set[str]] = {eid: set() for eid in employees}
    seen: set[tuple[str, str]] = set()
    counts: dict[str, int] = {}

    for a in schedule.assignments:
        if a.employee_id not in employees:
            violations.append(Violation(
                "unknown_employee", f"{a.employee_id!r} not in scenario",
                a.shift_id, a.employee_id))
            continue
        if a.shift_id not in shifts:
            violations.append(Violation(
                "unknown_shift", f"{a.shift_id!r} not in scenario",
                a.shift_id, a.employee_id))
            continue
        shift = shifts[a.shift_id]
        if (a.shift_id, a.employee_id) in seen:
            violations.append(Violation(
                "duplicate", "same (shift, employee) assigned twice",
                a.shift_id, a.employee_id))
            continue
        seen.add((a.shift_id, a.employee_id))
        counts[a.shift_id] = counts.get(a.shift_id, 0) + 1

        if (shift.day, shift.block) not in scenario.availability.get(a.employee_id, set()):
            violations.append(Violation(
                "availability", f"not available for {shift.day}-{shift.block}",
                a.shift_id, a.employee_id))
        if shift.day in days_worked[a.employee_id]:
            violations.append(Violation(
                "double_booking", f"already working {shift.day}",
                a.shift_id, a.employee_id))
        days_worked[a.employee_id].add(shift.day)
        hours[a.employee_id] += SHIFT_HOURS

    for eid, emp in employees.items():
        if hours[eid] > emp.max_hours + 1e-9:
            violations.append(Violation(
                "max_hours", f"{hours[eid]:g}h > max {emp.max_hours:g}h", None, eid))
    for sid, shift in shifts.items():
        if counts.get(sid, 0) > shift.required_people:
            violations.append(Violation(
                "overstaffed",
                f"{counts[sid]} assigned > required {shift.required_people}",
                sid, None))
    return violations


def score(scenario: Scenario, schedule: Schedule) -> dict:
    by_shift = schedule.by_shift()
    total_required = sum(s.required_people for s in scenario.shifts)
    filled = sum(
        min(len(by_shift.get(s.shift_id, [])), s.required_people)
        for s in scenario.shifts
    )
    coverage = (filled / total_required) if total_required else 1.0

    hours = {e.employee_id: 0.0 for e in scenario.employees}
    for a in schedule.assignments:
        if a.employee_id in hours:
            hours[a.employee_id] += SHIFT_HOURS

    # Fairness: population std-dev of hours over employees who worked > 0.
    nonzero = [h for h in hours.values() if h > 0]
    if len(nonzero) >= 2:
        mean = sum(nonzero) / len(nonzero)
        fairness = (sum((h - mean) ** 2 for h in nonzero) / len(nonzero)) ** 0.5
    else:
        fairness = 0.0

    return {
        "filled": filled,
        "total_required": total_required,
        "coverage": coverage,
        "fairness_std": fairness,
        "hours_per_employee": hours,
    }