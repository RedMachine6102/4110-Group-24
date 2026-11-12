from shiftsmart.generator import demo_scenario, write_csvs
from shiftsmart.loader import load_scenario


def test_roundtrip(tmp_path):
    original = demo_scenario()
    write_csvs(original, tmp_path)
    loaded = load_scenario(tmp_path)
    assert [e.employee_id for e in loaded.employees] == \
           [e.employee_id for e in original.employees]
    assert [(s.shift_id, s.required_people) for s in loaded.shifts] == \
           [(s.shift_id, s.required_people) for s in original.shifts]
    assert loaded.availability == original.availability