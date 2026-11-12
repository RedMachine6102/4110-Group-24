"""Flow network builder and Edmonds-Karp max-flow solver (TODO: Graylon).

Network (from proposal section 5):
  source -> employee            cap = max_shifts
  employee -> employee-day       cap = 1           (no double-booking a day)
  employee-day -> shift          cap = 1           (only for available shifts)
  shift -> sink                  cap = required_people

Max-flow value equals the largest number of coverable slots.
"""
from __future__ import annotations

from .models import Scenario, Schedule


def edmonds_karp(capacity: dict[str, dict[str, int]], source: str, sink: str) -> int:
    """Return the max-flow value on the given capacity graph (mutated in place)."""
    # TODO(Graylon): BFS for augmenting paths, track residual capacities.
    raise NotImplementedError("TODO: implement Edmonds-Karp")


def max_flow_schedule(scenario: Scenario) -> Schedule:
    """Build the network, run Edmonds-Karp, and translate the flow to a Schedule."""
    # TODO(Graylon):
    #  1. Build the layered network described above.
    #  2. Run edmonds_karp.
    #  3. Walk the residual to recover assignments -> Schedule.
    raise NotImplementedError("TODO: implement flow network + max-flow scheduler")