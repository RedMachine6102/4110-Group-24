import pytest

from shiftsmart.backtracking import backtracking_schedule
from shiftsmart.flow import max_flow_schedule
from shiftsmart.generator import demo_scenario
from shiftsmart.validator import score, validate


@pytest.mark.skip(reason="TODO: backtracking scheduler (Graylon)")
def test_backtracking_fills_demo_fully():
    s = demo_scenario()
    sch = backtracking_schedule(s)
    assert validate(s, sch) == []
    assert score(s, sch)["coverage"] == 1.0


@pytest.mark.skip(reason="TODO: max-flow scheduler (Graylon)")
def test_maxflow_fills_demo_fully():
    s = demo_scenario()
    sch = max_flow_schedule(s)
    assert validate(s, sch) == []
    assert score(s, sch)["coverage"] == 1.0


@pytest.mark.skip(reason="TODO: cross-check once backtracking + flow are implemented")
def test_backtracking_matches_maxflow_on_demo():
    s = demo_scenario()
    assert backtracking_schedule(s).by_shift() == max_flow_schedule(s).by_shift()