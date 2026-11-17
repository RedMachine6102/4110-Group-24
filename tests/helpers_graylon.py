"""Tiny hand-built scenarios for the flow / backtracking tests."""
from shiftsmart.constants import SHIFT_HOURS
from shiftsmart.models import Employee, Scenario, Shift


def emp(eid, max_shifts):
    return Employee(eid, eid, max_shifts * SHIFT_HOURS)


def ana_ben():
    """Ana: Mon or Tue morning, max 1 shift. Ben: Mon morning only, max 1.
    Each shift needs 1. Best: Ben -> Mon, Ana -> Tue (both filled).
    Greedy puts Ana on Mon (lower id) and leaves Tue empty."""
    return Scenario(
        employees=[emp("Ana", 1), emp("Ben", 1)],
        shifts=[Shift("MON", "Mon", "morning", 1), Shift("TUE", "Tue", "morning", 1)],
        availability={"Ana": {("Mon", "morning"), ("Tue", "morning")},
                      "Ben": {("Mon", "morning")}},
    )
