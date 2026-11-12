"""ShiftSmart Streamlit demo."""
from __future__ import annotations

import tempfile
import time
from pathlib import Path

import matplotlib.pyplot as plt
import streamlit as st

from shiftsmart.constants import all_slots
from shiftsmart.generator import demo_scenario, generate_random
from shiftsmart.greedy import greedy_schedule
from shiftsmart.loader import load_scenario
from shiftsmart.models import Schedule
from shiftsmart.validator import score, validate
from shiftsmart.visualize import plot_availability, plot_schedule

st.set_page_config(page_title="ShiftSmart", page_icon="🗓️", layout="wide")
st.title("ShiftSmart — Employee Shift Scheduling")

# --- data source ---
st.sidebar.header("Data source")
source = st.sidebar.radio(
    "Choose data",
    ["Demo (8 employees)", "Random (seeded)", "Upload CSVs"],
    label_visibility="collapsed",
)

if source == "Demo (8 employees)":
    scenario = demo_scenario()
    source_key = "demo"
elif source == "Random (seeded)":
    seed = st.sidebar.number_input("Seed", value=42, min_value=0, step=1)
    n_emp = st.sidebar.number_input("Employees", value=20, min_value=1, step=1)
    scenario = generate_random(seed=int(seed), n_employees=int(n_emp))
    source_key = f"rand-{seed}-{n_emp}"
else:
    uploads = st.sidebar.file_uploader(
        "Upload employees.csv, shifts.csv, availability.csv",
        accept_multiple_files=True, type="csv",
    )
    names = {u.name for u in (uploads or [])}
    required = {"employees.csv", "shifts.csv", "availability.csv"}
    if not required.issubset(names):
        st.info("Upload all three CSVs: employees.csv, shifts.csv, availability.csv.")
        st.stop()
    tmp = Path(tempfile.mkdtemp(prefix="shiftsmart_"))
    for u in uploads:
        (tmp / u.name).write_bytes(u.getvalue())
    try:
        scenario = load_scenario(tmp)
    except Exception as exc:
        st.error(f"Could not load CSVs: {exc}")
        st.stop()
    source_key = "upload-" + "-".join(sorted(names))

# --- algorithm ---
st.sidebar.header("Algorithm")
algorithm = st.sidebar.selectbox(
    "Scheduler",
    ["Greedy", "Backtracking (not implemented)", "Max-Flow (not implemented)"],
)

# --- availability editor ---
slot_options = [f"{d}-{b}" for d, b in all_slots()]
with st.expander(f"Edit availability ({len(scenario.employees)} employees)", expanded=False):
    if len(scenario.employees) > 30:
        st.caption("Editor disabled for scenarios larger than 30 employees.")
    else:
        edited: dict[str, set[tuple[str, str]]] = {}
        for emp in scenario.employees:
            current = {f"{d}-{b}" for (d, b) in scenario.availability.get(emp.employee_id, set())}
            default = [s for s in slot_options if s in current]
            chosen = st.multiselect(
                f"{emp.name} ({emp.employee_id}) — max {emp.max_hours:g}h",
                options=slot_options,
                default=default,
                key=f"avail-{source_key}-{emp.employee_id}",
            )
            edited[emp.employee_id] = {tuple(s.split("-", 1)) for s in chosen}
        scenario.availability = edited

# --- run scheduler ---
if algorithm.startswith("Greedy"):
    t0 = time.perf_counter()
    schedule = greedy_schedule(scenario)
    elapsed = time.perf_counter() - t0
else:
    st.warning("This algorithm is not implemented yet (Graylon's TODO). Showing empty schedule.")
    schedule = Schedule()
    elapsed = 0.0

# --- metrics ---
violations = validate(scenario, schedule)
s = score(scenario, schedule)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Coverage", f"{s['coverage'] * 100:.1f}%")
c2.metric("Filled / Required", f"{s['filled']} / {s['total_required']}")
c3.metric("Fairness (std hours)", f"{s['fairness_std']:.2f}")
c4.metric("Runtime", f"{elapsed * 1000:.1f} ms")

if violations:
    st.error(f"{len(violations)} rule violation(s).")
    with st.expander("Show violations"):
        for v in violations:
            st.write(str(v))
else:
    st.success("Schedule passes all hard rules (availability, max hours, one shift per day).")

# --- figures ---
col_a, col_b = st.columns(2)
with col_a:
    st.subheader("Availability")
    fig = plot_availability(scenario)
    st.pyplot(fig)
    plt.close(fig)
with col_b:
    st.subheader("Schedule")
    fig = plot_schedule(scenario, schedule)
    st.pyplot(fig)
    plt.close(fig)

# --- hours table ---
st.subheader("Hours per employee")
st.dataframe(
    [
        {"employee_id": e.employee_id, "name": e.name,
         "hours": s["hours_per_employee"].get(e.employee_id, 0.0),
         "max_hours": e.max_hours}
        for e in scenario.employees
    ],
    use_container_width=True,
)