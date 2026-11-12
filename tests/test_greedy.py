from shiftsmart.generator import demo_scenario
from shiftsmart.greedy import greedy_schedule
from shiftsmart.validator import score, validate


def test_greedy_on_demo_is_valid():
    s = demo_scenario()
    assert validate(s, greedy_schedule(s)) == []


def test_greedy_leaves_mon_afternoon_empty():
    s = demo_scenario()
    sched = greedy_schedule(s)
    assert "S02" not in sched.by_shift()          # Mon-afternoon
    sc = score(s, sched)
    assert 0.9 <= sc["coverage"] < 1.0


def test_greedy_respects_one_shift_per_day():
    s = demo_scenario()
    sched = greedy_schedule(s)
    shifts = {sh.shift_id: sh for sh in s.shifts}
    seen: dict[str, set[str]] = {}
    for a in sched.assignments:
        day = shifts[a.shift_id].day
        assert day not in seen.get(a.employee_id, set())
        seen.setdefault(a.employee_id, set()).add(day)