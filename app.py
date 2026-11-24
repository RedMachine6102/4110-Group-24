"""ShiftSmart Streamlit demo."""
from __future__ import annotations

import tempfile
import time
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from shiftsmart import backtracking, flow
from shiftsmart.constants import all_slots
from shiftsmart.generator import demo_scenario, generate_random
from shiftsmart.greedy import greedy_schedule
from shiftsmart.loader import load_scenario
from shiftsmart.models import Schedule
from shiftsmart.validator import score, validate
from shiftsmart.visualize import plot_availability, plot_schedule

st.set_page_config(page_title="ShiftSmart", page_icon="🗓️", layout="wide")

# ---------------------------------------------------------------------------
# SIDEBAR: Data & Availability
# ---------------------------------------------------------------------------
st.sidebar.title("Configuration")
source = st.sidebar.radio(
    "Data source",
    ["Demo (8 employees)", "Random (seeded)", "Upload CSVs"],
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
        "Upload CSVs (employees, shifts, availability)",
        accept_multiple_files=True, type="csv",
    )
    names = {u.name for u in (uploads or [])}
    required = {"employees.csv", "shifts.csv", "availability.csv"}
    if not required.issubset(names):
        st.info("Upload all three CSVs to proceed.")
        st.stop()
    tmp = Path(tempfile.mkdtemp(prefix="shiftsmart_"))
    for u in uploads:
        (tmp / u.name).write_bytes(u.getvalue())
    try:
        scenario = load_scenario(tmp)
    except Exception as exc:
        st.sidebar.error(f"Could not load CSVs: {exc}")
        st.stop()
    source_key = "upload-" + "-".join(sorted(names))

# Availability Editor
slot_options = [f"{d}-{b}" for d, b in all_slots()]
with st.sidebar.expander(f"Edit Availability ({len(scenario.employees)} staff)", expanded=False):
    if len(scenario.employees) > 30:
        st.caption("Editor disabled for >30 employees.")
    else:
        edited: dict[str, set[tuple[str, str]]] = {}
        for emp in scenario.employees:
            current = {f"{d}-{b}" for (d, b) in scenario.availability.get(emp.employee_id, set())}
            default = [s for s in slot_options if s in current]
            chosen = st.multiselect(
                f"{emp.name} (max {emp.max_hours:g}h)",
                options=slot_options,
                default=default,
                key=f"avail-{source_key}-{emp.employee_id}",
            )
            edited[emp.employee_id] = {tuple(s.split("-", 1)) for s in chosen}
        scenario.availability = edited

# ---------------------------------------------------------------------------
# MAIN UI
# ---------------------------------------------------------------------------
st.title("🗓️ ShiftSmart — Employee Shift Scheduling")

tab_run, tab_compare, tab_bench = st.tabs(
    ["Single Algorithm Run", "Algorithm Comparison", "Benchmark Results"]
)

# ---------------------------------------------------------------------------
# TAB 1: SINGLE RUN
# ---------------------------------------------------------------------------
with tab_run:
    col1, col2 = st.columns([1, 3])
    with col1:
        algorithm = st.selectbox("Scheduler", ["Greedy", "Max-Flow", "Backtracking"])
    with col2:
        if algorithm == "Backtracking":
            bt_limit = st.slider("Time limit (seconds)", 0.5, 10.0, 2.0, 0.5)
        else:
            st.write("") # spacing

    # Run Scheduler
    schedule = Schedule()
    elapsed = 0.0
    extra_info = None

    if algorithm == "Greedy":
        t0 = time.perf_counter()
        schedule = greedy_schedule(scenario)
        elapsed = time.perf_counter() - t0
    elif algorithm == "Max-Flow":
        t0 = time.perf_counter()
        res = flow.solve(scenario)
        schedule = res.schedule
        elapsed = time.perf_counter() - t0
        extra_info = f"Max flow value: {res.max_flow} (via {res.augmenting_paths} augmenting paths)"
    elif algorithm == "Backtracking":
        t0 = time.perf_counter()
        res = backtracking.solve(scenario, time_limit=bt_limit)
        schedule = res.schedule
        elapsed = time.perf_counter() - t0
        if res.timed_out:
            extra_info = f"⚠️ Timed out after {bt_limit}s. Showing best found."
        else:
            extra_info = f"✅ Proved optimal in {res.nodes_explored:,} nodes."

    # Evaluate
    violations = validate(scenario, schedule)
    s = score(scenario, schedule)

    # Metrics Row
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Coverage", f"{s['coverage'] * 100:.1f}%")
    m2.metric("Slots Filled", f"{s['filled']} / {s['total_required']}")
    m3.metric("Fairness (std hours)", f"{s['fairness_std']:.2f}")
    m4.metric("Runtime", f"{elapsed * 1000:.1f} ms")

    if extra_info:
        if "✅" in extra_info:
            st.success(extra_info)
        else:
            st.warning(extra_info)

    # Hard Rule / Gap Reporting
    unfilled_shifts = [
        sh for sh in scenario.shifts
        if len(schedule.by_shift().get(sh.shift_id, [])) < sh.required_people
    ]
    
    if violations:
        st.error(f"❌ {len(violations)} rule violation(s) detected.")
    elif unfilled_shifts:
        st.error(f"⚠️ **{len(unfilled_shifts)} shift(s) are unfilled.** (Missing: {', '.join([sh.shift_id for sh in unfilled_shifts])})")
    else:
        st.success("✅ Schedule passes all hard rules and fills 100% of required slots.")

    # Grids
    st.divider()
    c_avail, c_sched = st.columns(2)
    with c_avail:
        st.subheader("Availability")
        fig = plot_availability(scenario)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)
    with c_sched:
        st.subheader(f"{algorithm} Schedule")
        fig = plot_schedule(scenario, schedule)
        st.pyplot(fig, use_container_width=True)
        plt.close(fig)

    # Data Table
    st.subheader("Hours per Employee")
    df_hours = pd.DataFrame([
        {"Name": e.name, "Scheduled Hours": s["hours_per_employee"].get(e.employee_id, 0.0), "Max Hours": e.max_hours}
        for e in scenario.employees
    ]).sort_values("Scheduled Hours", ascending=False)
    st.dataframe(df_hours, use_container_width=True)

# ---------------------------------------------------------------------------
# TAB 2: COMPARISON
# ---------------------------------------------------------------------------
with tab_compare:
    st.markdown("Run all three algorithms on the current data to compare speed, coverage, and fairness.")
    
    if st.button("Run All Algorithms", type="primary"):
        with st.spinner("Running..."):
            results = []
            
            # Greedy
            t0 = time.perf_counter()
            g_sched = greedy_schedule(scenario)
            g_time = (time.perf_counter() - t0) * 1000
            g_score = score(scenario, g_sched)
            results.append({"Algorithm": "Greedy", "Runtime (ms)": f"{g_time:.1f}", 
                            "Coverage": f"{g_score['coverage']*100:.1f}%", "Filled": g_score['filled'],
                            "Fairness (std)": f"{g_score['fairness_std']:.2f}"})
            
            # Max Flow
            t0 = time.perf_counter()
            m_sched = flow.solve(scenario).schedule
            m_time = (time.perf_counter() - t0) * 1000
            m_score = score(scenario, m_sched)
            results.append({"Algorithm": "Max-Flow", "Runtime (ms)": f"{m_time:.1f}", 
                            "Coverage": f"{m_score['coverage']*100:.1f}%", "Filled": m_score['filled'],
                            "Fairness (std)": f"{m_score['fairness_std']:.2f}"})
            
            # Backtracking (cap at 2s for demo speed)
            t0 = time.perf_counter()
            bt_res = backtracking.solve(scenario, time_limit=2.0)
            bt_time = (time.perf_counter() - t0) * 1000
            bt_score = score(scenario, bt_res.schedule)
            bt_name = "Backtracking*" if bt_res.timed_out else "Backtracking"
            results.append({"Algorithm": bt_name, "Runtime (ms)": f"{bt_time:.1f}", 
                            "Coverage": f"{bt_score['coverage']*100:.1f}%", "Filled": bt_score['filled'],
                            "Fairness (std)": f"{bt_score['fairness_std']:.2f}"})
            
            st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)
            st.caption("* Backtracking was capped at 2.0s. If it timed out, the numbers reflect the best schedule found before the limit.")
            
            st.info(f"**Observation:** Max-Flow found the optimal {m_score['filled']} filled slots. Greedy filled {g_score['filled']}. "
                    f"Note that Greedy's fairness score ({g_score['fairness_std']:.2f}) is often better (lower) than Max-Flow's "
                    f"({m_score['fairness_std']:.2f}) because Greedy actively balances hours!")

# ---------------------------------------------------------------------------
# TAB 3: BENCHMARKS
# ---------------------------------------------------------------------------
with tab_bench:
    st.markdown("### Benchmark Charts")
    st.markdown("These charts are generated by running `python -m shiftsmart.benchmark`.")
    
    out_dir = Path("benchmark_out")
    charts = {
        "Runtime": "runtime.png",
        "Coverage": "coverage.png",
        "Fairness": "fairness.png"
    }
    
    if not out_dir.exists():
        st.warning("Benchmark folder not found. Run `python -m shiftsmart.benchmark` in your terminal first.")
    else:
        cols = st.columns(3)
        for col, (title, filename) in zip(cols, charts.items()):
            img_path = out_dir / filename
            with col:
                st.subheader(title)
                if img_path.exists():
                    st.image(str(img_path), use_container_width=True)
                else:
                    st.write(f"Missing `{filename}`")