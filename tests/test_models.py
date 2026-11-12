from shiftsmart.models import Assignment, Employee, Schedule, Shift


def test_max_shifts():
    assert Employee("E01", "Alice", 21.0).max_shifts == 3
    assert Employee("E01", "Alice", 7.0).max_shifts == 1
    assert Employee("E01", "Alice", 0.0).max_shifts == 0


def test_shift_sort_key_is_chronological():
    a = Shift("S1", "Mon", "morning", 1)
    b = Shift("S2", "Mon", "evening", 1)
    c = Shift("S3", "Tue", "morning", 1)
    assert a.sort_key < b.sort_key < c.sort_key


def test_schedule_indexes():
    sch = Schedule([Assignment("S1", "E01"), Assignment("S1", "E02"), Assignment("S2", "E01")])
    assert sch.by_shift() == {"S1": ["E01", "E02"], "S2": ["E01"]}
    assert sch.by_employee() == {"E01": ["S1", "S2"], "E02": ["S1"]}