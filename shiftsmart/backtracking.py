"""Backtracking scheduler (TODO: Graylon).

Fill hardest-to-cover shift first (MRV heuristic); recurse one slot at a time,
undoing assignments when a hard rule breaks. Exponential worst case.

Signature must stay in sync with `greedy_schedule` / `max_flow_schedule`
so the Streamlit app and benchmark runner can swap algorithms.
"""
from __future__ import annotations

from .models import Scenario, Schedule


def backtracking_schedule(scenario: Scenario) -> Schedule:
    """Return a Schedule maximizing filled slots (ties broken arbitrarily)."""
    # TODO(Graylon):
    #  1. Precompute availability + remaining_shifts per employee.
    #  2. Order shifts by MRV: fewest current candidate employees first.
    #  3. Recursive search with pruning on (max_hours, one-shift-per-day).
    #  4. Return a Schedule assembled from the best assignment found.
    raise NotImplementedError("TODO: implement MRV backtracking search")