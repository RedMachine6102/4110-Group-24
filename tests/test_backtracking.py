"""Tests for backtracking.py."""
import pytest

from shiftsmart import backtracking, flow
from shiftsmart.benchmark import benchmark_scenario
from shiftsmart.generator import demo_scenario
from shiftsmart.models import Scenario, Shift
from shiftsmart.validator import score, validate
from tests.helpers_graylon import ana_ben, emp


def test_ana_ben_fills_both_shifts():
    r = backtracking.solve(ana_ben())
    assert r.filled == 2 and r.proven_optimal
    assert r.schedule.by_shift() == {"MON": ["Ben"], "TUE": ["Ana"]}


def test_impossible_slots_left_empty():
    sc = Scenario([emp("Ana", 1)], [Shift("S1", "Mon", "morning", 3)],
                  {"Ana": {("Mon", "morning")}})
    r = backtracking.solve(sc)
    assert r.filled == 1 and r.proven_optimal


def test_no_employees():
    sc = Scenario([], [Shift("S1", "Mon", "morning", 1)], {})
    r = backtracking.solve(sc)
    assert r.filled == 0 and r.schedule.assignments == []


def test_demo_fills_everything():
    sc = demo_scenario()
    r = backtracking.solve(sc)
    assert validate(sc, r.schedule) == []
    assert score(sc, r.schedule)["coverage"] == 1.0


def test_time_limit_returns_valid_best_so_far():
    sc = benchmark_scenario(1, 200)
    r = backtracking.solve(sc, time_limit=0.5)
    assert validate(sc, r.schedule) == []
    assert r.filled > 0


# Cases the search is known to finish quickly on (a few others at these sizes
# hit the time limit, which is the exponential behaviour the benchmark shows).
FINISHING = [(8, 1), (8, 3), (10, 1), (10, 3), (15, 1), (15, 2), (15, 3), (20, 3), (100, 2), (100, 3)]


@pytest.mark.parametrize("n,seed", FINISHING)
def test_matches_maxflow(n, seed):
    """Two completely different exact methods must agree on the optimum."""
    sc = benchmark_scenario(seed, n)
    bt = backtracking.solve(sc, time_limit=30)
    assert bt.proven_optimal
    assert validate(sc, bt.schedule) == []
    assert bt.filled == flow.solve(sc).max_flow
