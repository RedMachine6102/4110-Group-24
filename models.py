"""Core data model for ShiftSmart."""
from __future__ import annotations

from dataclasses import dataclass, field

from .constants import BLOCKS, DAYS, SHIFT_HOURS


@dataclass(frozen=True)
class Employee:
    employee_id: str
    name: str
    max_hours: float

    @property
    def max_shifts(self) -> int:
        # All shifts are SHIFT_HOURS long, so max shifts is deterministic.
        return int(self.max_hours // SHIFT_HOURS)


@dataclass(frozen=True)
class Shift:
    shift_id: str
    day: str
    block: str
    required_people: int

    @property
    def sort_key(self) -> tuple[int, int]:
        return (DAYS.index(self.day), BLOCKS.index(self.block))


@dataclass(frozen=True)
class Assignment:
    shift_id: str
    employee_id: str


@dataclass
class Schedule:
    assignments: list[Assignment] = field(default_factory=list)

    def add(self, shift_id: str, employee_id: str) -> None:
        self.assignments.append(Assignment(shift_id, employee_id))

    def by_shift(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for a in self.assignments:
            out.setdefault(a.shift_id, []).append(a.employee_id)
        return out

    def by_employee(self) -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for a in self.assignments:
            out.setdefault(a.employee_id, []).append(a.shift_id)
        return out


@dataclass
class Scenario:
    employees: list[Employee]
    shifts: list[Shift]
    # availability[employee_id] = set of (day, block) the employee can work
    availability: dict[str, set[tuple[str, str]]]