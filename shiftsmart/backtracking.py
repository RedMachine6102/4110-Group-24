"""Backtracking scheduler  (Graylon)

BIG IDEA
--------
Build the schedule one decision at a time. If a branch can't possibly beat the
best schedule found so far, give up on it and UNDO the last decision (the
"backtrack"). Because it can explore every possibility, it finds the true best
schedule -- if it has time. Since we want the MOST slots filled, this is really
branch and bound: backtracking + a bound that prunes hopeless branches.

THE SEARCH
----------
At each step we pick ONE open shift (MRV, below) and branch:
    - Branch A, B, C...: put one more valid person in that shift
    - Last branch:       "close" the shift -- leave its remaining slots empty
Then recurse. When we return from a branch we undo it exactly.

THREE TRICKS THAT KEEP IT FROM EXPLODING
----------------------------------------
1. MRV (Minimum Remaining Values): always work on the shift with the FEWEST
   valid candidates left. Hard shifts get decided first.
2. Bound (pruning): filled_so_far + sum over open shifts of
   min(slots left, valid candidates). If that can't beat the best, skip.
3. Symmetry breaking: people join a shift only in increasing index order, so
   each group of people is tried once instead of in every order.

Worst case is exponential, so the search takes a time limit and returns the
best schedule found so far if it runs out (timed_out=True).

Signature matches `greedy_schedule` / `max_flow_schedule` so the Streamlit app
and benchmark runner can swap algorithms.
"""
from __future__ import annotations

import sys
import time
from dataclasses import dataclass

from .models import Scenario, Schedule


class _OutOfTime(Exception):
    pass


class _FoundPerfect(Exception):
    pass


@dataclass
class BacktrackResult:
    schedule: Schedule
    filled: int
    nodes_explored: int     # how many search-tree nodes we visited
    timed_out: bool         # True -> stopped early; schedule is best-so-far
    proven_optimal: bool    # True -> search finished (or hit a perfect schedule)


def solve(scenario: Scenario, time_limit: float = 10.0) -> BacktrackResult:
    emp_list = sorted(scenario.employees, key=lambda e: e.employee_id)
    shift_list = sorted(scenario.shifts, key=lambda s: (s.sort_key, s.shift_id))
    max_shifts = [e.max_shifts for e in emp_list]
    n_slots = sum(s.required_people for s in shift_list)

    # candidates[si] = indexes (into emp_list) of everyone available for shift si
    candidates = [
        [i for i, e in enumerate(emp_list)
         if (s.day, s.block) in scenario.availability.get(e.employee_id, set())]
        for s in shift_list
    ]

    # --- search state (changed on the way down, restored on the way up) ----
    remaining = [s.required_people for s in shift_list]   # slots still open per shift
    last_idx = [-1] * len(shift_list)                     # symmetry breaking (trick 3)
    is_open = [s.required_people > 0 for s in shift_list]
    assigned = [[] for _ in shift_list]                   # emp indexes per shift
    shifts_worked = [0] * len(emp_list)
    days_used = [set() for _ in emp_list]

    best = {"filled": -1, "assigned": None}
    stats = {"nodes": 0, "filled": 0}
    deadline = time.perf_counter() + time_limit

    def valid_people(si):
        """People who could still be added to shift si right now."""
        s = shift_list[si]
        return [
            i for i in candidates[si]
            if i > last_idx[si]                              # trick 3
            and shifts_worked[i] < max_shifts[i]             # max hours
            and s.day not in days_used[i]                    # one shift per day
        ]

    def search():
        stats["nodes"] += 1
        if stats["nodes"] % 2000 == 0 and time.perf_counter() > deadline:
            raise _OutOfTime

        # Record a new best whenever we beat it.
        if stats["filled"] > best["filled"]:
            best["filled"] = stats["filled"]
            best["assigned"] = [list(a) for a in assigned]
            if best["filled"] == n_slots:
                raise _FoundPerfect          # can't do better than every slot

        # Gather open shifts that can still take someone.
        options = []
        bound = stats["filled"]
        for si in range(len(shift_list)):
            if not is_open[si] or remaining[si] == 0:
                continue
            people = valid_people(si)
            if people:
                options.append((len(people), si, people))
                bound += min(remaining[si], len(people))

        # Trick 2: prune if even the optimistic bound can't beat the best.
        if not options or bound <= best["filled"]:
            return

        # Trick 1 (MRV): the shift with the fewest valid people goes first.
        _, si, people = min(options)
        s = shift_list[si]

        # Branches A, B, C...: add one more person to shift si.
        for i in people:
            prev_last = last_idx[si]
            assigned[si].append(i); remaining[si] -= 1; last_idx[si] = i
            shifts_worked[i] += 1; days_used[i].add(s.day); stats["filled"] += 1

            search()

            # undo -- put everything back exactly how it was
            stats["filled"] -= 1; days_used[i].discard(s.day); shifts_worked[i] -= 1
            last_idx[si] = prev_last; remaining[si] += 1; assigned[si].pop()

        # Last branch: close this shift (leave its remaining slots empty).
        is_open[si] = False
        search()
        is_open[si] = True

    old_limit = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old_limit, 2 * n_slots + 2 * len(shift_list) + 1000))
    timed_out = False
    finished = True
    try:
        search()
    except _FoundPerfect:
        pass
    except _OutOfTime:
        timed_out, finished = True, False
    finally:
        sys.setrecursionlimit(old_limit)

    schedule = Schedule()
    if best["assigned"]:
        for si, people in enumerate(best["assigned"]):
            for i in people:
                schedule.add(shift_list[si].shift_id, emp_list[i].employee_id)

    return BacktrackResult(schedule, max(best["filled"], 0), stats["nodes"], timed_out, finished)


def backtracking_schedule(scenario: Scenario, time_limit: float = 10.0) -> Schedule:
    """Return a Schedule maximizing filled slots (best found within time_limit)."""
    return solve(scenario, time_limit).schedule
