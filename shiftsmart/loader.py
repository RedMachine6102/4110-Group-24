"""CSV loading for ShiftSmart.

Schema (all files live in one scenario directory):
  employees.csv     : employee_id, name, max_hours
  shifts.csv        : shift_id, day, block, required_people
  availability.csv  : employee_id, day, block, available   (1/0 or true/false)
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .constants import BLOCKS, DAYS
from .models import Employee, Scenario, Shift

EMPLOYEES_COLUMNS = ["employee_id", "name", "max_hours"]
SHIFTS_COLUMNS = ["shift_id", "day", "block", "required_people"]
AVAILABILITY_COLUMNS = ["employee_id", "day", "block", "available"]

EMPLOYEES_FILE = "employees.csv"
SHIFTS_FILE = "shifts.csv"
AVAILABILITY_FILE = "availability.csv"


def _read_csv(path: Path, columns: list[str]) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")
    df = pd.read_csv(path)
    missing = [c for c in columns if c not in df.columns]
    if missing:
        raise ValueError(f"{path.name}: missing columns {missing}; found {list(df.columns)}")
    return df


def _check_day_block(day: str, block: str, path: Path) -> None:
    if day not in DAYS:
        raise ValueError(f"{path.name}: unknown day {day!r}; expected one of {DAYS}")
    if block not in BLOCKS:
        raise ValueError(f"{path.name}: unknown block {block!r}; expected one of {BLOCKS}")


def _parse_available(value: object) -> bool:
    if isinstance(value, bool):
        return value
    s = str(value).strip().lower()
    if s in {"1", "true", "t", "yes", "y"}:
        return True
    if s in {"0", "false", "f", "no", "n"}:
        return False
    raise ValueError(f"Cannot parse availability value {value!r}")


def load_employees(path: str | Path) -> list[Employee]:
    path = Path(path)
    df = _read_csv(path, EMPLOYEES_COLUMNS)
    out: list[Employee] = []
    seen: set[str] = set()
    for row in df.itertuples(index=False):
        eid = str(row.employee_id).strip()
        if not eid:
            raise ValueError(f"{path.name}: empty employee_id")
        if eid in seen:
            raise ValueError(f"{path.name}: duplicate employee_id {eid!r}")
        seen.add(eid)
        out.append(Employee(eid, str(row.name).strip(), float(row.max_hours)))
    return out


def load_shifts(path: str | Path) -> list[Shift]:
    path = Path(path)
    df = _read_csv(path, SHIFTS_COLUMNS)
    out: list[Shift] = []
    seen: set[str] = set()
    for row in df.itertuples(index=False):
        sid = str(row.shift_id).strip()
        if not sid:
            raise ValueError(f"{path.name}: empty shift_id")
        if sid in seen:
            raise ValueError(f"{path.name}: duplicate shift_id {sid!r}")
        seen.add(sid)
        day, block = str(row.day).strip(), str(row.block).strip()
        _check_day_block(day, block, path)
        req = int(row.required_people)
        if req < 0:
            raise ValueError(f"{path.name}: negative required_people for shift {sid!r}")
        out.append(Shift(sid, day, block, req))
    return out


def load_availability(
    path: str | Path, employees: list[Employee]
) -> dict[str, set[tuple[str, str]]]:
    path = Path(path)
    df = _read_csv(path, AVAILABILITY_COLUMNS)
    known = {e.employee_id for e in employees}
    out: dict[str, set[tuple[str, str]]] = {eid: set() for eid in known}
    for row in df.itertuples(index=False):
        eid = str(row.employee_id).strip()
        if eid not in known:
            raise ValueError(f"{path.name}: employee_id {eid!r} not in employees.csv")
        day, block = str(row.day).strip(), str(row.block).strip()
        _check_day_block(day, block, path)
        if _parse_available(row.available):
            out[eid].add((day, block))
    return out


def load_scenario(directory: str | Path) -> Scenario:
    directory = Path(directory)
    employees = load_employees(directory / EMPLOYEES_FILE)
    shifts = load_shifts(directory / SHIFTS_FILE)
    availability = load_availability(directory / AVAILABILITY_FILE, employees)
    return Scenario(employees, shifts, availability)