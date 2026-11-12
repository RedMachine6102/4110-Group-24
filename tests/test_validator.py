from shiftsmart.generator import demo_scenario
from shiftsmart.models import Assignment, Schedule
from shiftsmart.validator import score, validate


def test_empty_schedule_scores_zero_coverage():
    s = demo_scenario()
    sch = Schedule()
    sc = score(s, sch)
    assert sc["filled"] == 0
    assert sc["coverage"] == 0.0
    assert sc["fairness_std"] == 0.0
    assert validate(s, sch) == []


def test_availability_violation():
    s = demo_scenario()
    # Bob (E02) is only available Mon-morning, not Mon-afternoon.
    sch = Schedule([Assignment("S02", "E02")])
    assert "availability" in {v.kind for v in validate(s, sch)}


def test_max_hours_and_double_booking():
    s = demo_scenario()
    # Alice (E01) has max 7h and can only work Monday once.
    sch = Schedule([Assignment("S01", "E01"), Assignment("S02", "E01")])
    kinds = {v.kind for v in validate(s, sch)}
    assert "double_booking" in kinds
    assert "max_hours" in kinds


def test_overstaffed_violation():
    s = demo_scenario()
    # S01 requires 1 person; assign 2.
    sch = Schedule([Assignment("S01", "E01"), Assignment("S01", "E02")])
    assert "overstaffed" in {v.kind for v in validate(s, sch)}