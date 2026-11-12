from shiftsmart.generator import demo_scenario, generate_random


def test_demo_shape():
    s = demo_scenario()
    assert len(s.employees) == 8
    assert len(s.shifts) == 21
    assert sum(sh.required_people for sh in s.shifts) == 22


def test_random_seeded_is_reproducible():
    a = generate_random(seed=7, n_employees=10)
    b = generate_random(seed=7, n_employees=10)
    assert [(e.employee_id, e.max_hours) for e in a.employees] == \
           [(e.employee_id, e.max_hours) for e in b.employees]
    assert [(s.shift_id, s.required_people) for s in a.shifts] == \
           [(s.shift_id, s.required_people) for s in b.shifts]
    assert a.availability == b.availability


def test_random_different_seeds_differ():
    a = generate_random(seed=1, n_employees=10)
    b = generate_random(seed=2, n_employees=10)
    assert a.availability != b.availability