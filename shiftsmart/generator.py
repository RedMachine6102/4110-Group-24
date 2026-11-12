"""Synthetic data generation for ShiftSmart."""
from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

from .constants import DAYS, BLOCKS, SHIFT_HOURS, all_slots
from .models import Employee, Scenario, Shift


def demo_scenario() -> Scenario:
    """8-employee hand-built scenario with a tricky Mon-afternoon gap.

    Alice (E01) is available for Mon-morning and Mon-afternoon; Bob (E02) only
    for Mon-morning; Carol..Heidi cover everything except Mon-afternoon.
    Alice and Bob are capped at 1 shift each.

    Greedy fills Mon-morning with Alice (tiebreak on lowest id, both 0h) and
    then has nobody left for Mon-afternoon -> 21/22 slots filled. Max-flow and
    backtracking fill 22/22 by giving Mon-morning to Bob and Mon-afternoon to
    Alice. This is the exact failure the demo video calls out.
    """
    employees = [
        Employee("E01", "Alice", 7.0),
        Employee("E02", "Bob", 7.0),
        Employee("E03", "Carol", 28.0),
        Employee("E04", "Dave", 28.0),
        Employee("E05", "Erin", 28.0),
        Employee("E06", "Frank", 28.0),
        Employee("E07", "Grace", 28.0),
        Employee("E08", "Heidi", 28.0),
    ]
    shifts: list[Shift] = []
    for i, (day, block) in enumerate(all_slots(), start=1):
        required = 2 if (day, block) == ("Sun", "evening") else 1
        shifts.append(Shift(f"S{i:02d}", day, block, required))

    every_slot = set(all_slots())
    availability: dict[str, set[tuple[str, str]]] = {
        "E01": {("Mon", "morning"), ("Mon", "afternoon")},
        "E02": {("Mon", "morning")},
    }
    for emp in employees[2:]:
        availability[emp.employee_id] = every_slot - {("Mon", "afternoon")}
    return Scenario(employees, shifts, availability)


def generate_random(
    seed: int,
    n_employees: int = 20,
    availability_p: float = 0.6,
    max_shifts_range: tuple[int, int] = (1, 5),
    required_range: tuple[int, int] = (1, 3),
) -> Scenario:
    """Deterministic random scenario of a one-week horizon."""
    rng = random.Random(seed)
    employees = [
        Employee(
            f"E{i + 1:03d}",
            f"Employee {i + 1}",
            rng.randint(*max_shifts_range) * SHIFT_HOURS,
        )
        for i in range(n_employees)
    ]
    slots = all_slots()
    shifts = [
        Shift(f"S{j + 1:03d}", d, b, rng.randint(*required_range))
        for j, (d, b) in enumerate(slots)
    ]
    availability = {
        emp.employee_id: {slot for slot in slots if rng.random() < availability_p}
        for emp in employees
    }
    return Scenario(employees, shifts, availability)


def write_csvs(scenario: Scenario, out_dir: str | Path) -> Path:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    pd.DataFrame(
        [{"employee_id": e.employee_id, "name": e.name, "max_hours": e.max_hours}
         for e in scenario.employees]
    ).to_csv(out_dir / "employees.csv", index=False)

    pd.DataFrame(
        [{"shift_id": s.shift_id, "day": s.day, "block": s.block,
          "required_people": s.required_people}
         for s in scenario.shifts]
    ).to_csv(out_dir / "shifts.csv", index=False)

    avail_rows = []
    for emp in scenario.employees:
        slots = scenario.availability.get(emp.employee_id, set())
        for (d, b) in all_slots():
            avail_rows.append({
                "employee_id": emp.employee_id,
                "day": d,
                "block": b,
                "available": int((d, b) in slots),
            })
    pd.DataFrame(avail_rows).to_csv(out_dir / "availability.csv", index=False)
    return out_dir


if __name__ == "__main__":
    here = Path(__file__).resolve().parent.parent / "data"
    print("Wrote demo scenario to", write_csvs(demo_scenario(), here / "demo"))
    print("Wrote random seed=42 scenario to", write_csvs(generate_random(42, 20), here / "random_seed42"))