# ShiftSmart — Employee Shift Scheduling

One-week, 3-blocks-per-day (morning / afternoon / evening), 7-hour shifts.
An employee can work at most one block per day. Availability is per
`(employee, day, block)`.

## Quick start

```bash
pip install -r requirements.txt
python -m streamlit run app.py
```

Demo tab uses the 8-employee hand-built scenario. Greedy leaves one slot empty
(Mon-afternoon). The Max-Flow and Backtracking tabs fill it.

## CSV schema

`employees.csv`      `employee_id, name, max_hours`
`shifts.csv`         `shift_id, day, block, required_people`
`availability.csv`   `employee_id, day, block, available`

`max_hours` should be a multiple of `SHIFT_HOURS = 7.0`. Days are
`Mon..Sun`; blocks are `morning, afternoon, evening`.

## Layout

| module | purpose | owner |
| --- | --- | --- |
| `shiftsmart/models.py` | dataclasses + `Scenario` | Murphy |
| `shiftsmart/loader.py` | CSV loading + validation | Murphy |
| `shiftsmart/generator.py` | demo + seeded random scenarios | Murphy |
| `shiftsmart/greedy.py` | greedy scheduler | Murphy |
| `shiftsmart/validator.py` | hard-rule checks + coverage / fairness scoring | Murphy |
| `shiftsmart/visualize.py` | matplotlib grids (used by app + report) | Murphy |
| `shiftsmart/backtracking.py` | MRV backtracking with time limit | Graylon |
| `shiftsmart/flow.py` | flow network + Edmonds-Karp | Graylon |
| `shiftsmart/benchmark.py` | benchmark runner | Graylon |
| `app.py` | Streamlit demo | Murphy |

## Scoring definitions

* **Coverage** = filled slots / required slots, capped at `required_people` per shift.
* **Fairness** = population standard deviation of scheduled hours across
  employees who worked at least one shift (zero-hour employees excluded).

## Tests

```bash
python -m pytest
```

All algorithms are fully tested. Flow is cross-checked against NetworkX on multiple sizes. Backtracking is cross-checked against Flow on small inputs. 

## Generating CSVs from the command line

```bash
python -m shiftsmart.generator
# writes data/demo/ and data/random_seed42/
```

## Running the Benchmarks

```bash
python -m shiftsmart.benchmark
# outputs to benchmark_out/ (results CSV, summary CSV, and charts)
```