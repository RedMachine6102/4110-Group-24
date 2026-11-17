"""Benchmark runner  (Graylon)

Runs greedy, backtracking, and max-flow at sizes 10 / 50 / 100 / 500 / 1000,
with repeated seeded trials, recording runtime, coverage, fairness, and peak
memory. Writes a results CSV, a summary CSV, and three matplotlib charts.

    python -m shiftsmart.benchmark                          # full run (~3 min)
    python -m shiftsmart.benchmark --sizes 10 50 --seeds 1 --no-memory   # quick

Every schedule is checked with validator.validate(); the run stops if any
algorithm breaks a hard rule, so no invalid schedule becomes a data point.

DEMAND SCALING: generate_random's default required_range (1, 3) gives about
45 slots no matter how many employees there are, so at 50+ employees every
algorithm fills everything and the comparison says nothing. benchmark_scenario
scales required_people with staff size so total demand stays near 90% of
total staff capacity at every size -- tight enough that assignment choices
matter, which is what the comparison is about.
"""
from __future__ import annotations

import argparse
import time
import tracemalloc
from pathlib import Path

import pandas as pd

from . import backtracking, flow
from .generator import generate_random
from .greedy import greedy_schedule
from .validator import score, validate

SIZES: tuple[int, ...] = (10, 50, 100, 500, 1000)
SEEDS: tuple[int, ...] = (1, 2, 3)
ALGORITHMS: tuple[str, ...] = ("maxflow", "greedy", "backtracking")  # maxflow first: gives the optimum


def benchmark_scenario(seed: int, n_employees: int):
    """generate_random with required_people scaled to staff size (see module docstring).

    With availability_p = 0.6 and 1-5 max shifts, each employee can work about
    3 shifts a week, so total capacity is about 3n over 21 shifts. Averaging
    0.13n people per shift puts demand near 90% of capacity.
    """
    lo = max(1, round(0.08 * n_employees))
    hi = max(lo, round(0.18 * n_employees))
    return generate_random(seed, n_employees, required_range=(lo, hi))


def _run_one(name: str, scenario, bt_limit: float):
    """Run one scheduler; return (schedule, extra stats)."""
    if name == "greedy":
        return greedy_schedule(scenario), {}
    if name == "maxflow":
        r = flow.solve(scenario)
        return r.schedule, {"augmenting_paths": r.augmenting_paths,
                            "net_nodes": r.num_nodes, "net_edges": r.num_edges}
    r = backtracking.solve(scenario, time_limit=bt_limit)
    return r.schedule, {"timed_out": r.timed_out, "nodes_explored": r.nodes_explored}


def _peak_memory_mb(name: str, scenario, bt_limit: float) -> float:
    """Peak Python memory for one run. Separate from the timed run, because
    tracemalloc slows everything down while it's on."""
    tracemalloc.start()
    _run_one(name, scenario, bt_limit)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return peak / (1024 * 1024)


def run_benchmark(
    sizes: tuple[int, ...] = SIZES,
    seeds: tuple[int, ...] = SEEDS,
    out_dir: str = "benchmark_out",
    bt_limit: float = 5.0,
    memory: bool = True,
) -> str:
    """Run all algorithms on all (size, seed) pairs, write results CSV, return its path."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    rows = []
    for n in sizes:
        for i, seed in enumerate(seeds):
            scenario = benchmark_scenario(seed, n)
            optimum = None
            for name in ALGORITHMS:
                t0 = time.perf_counter()
                schedule, extra = _run_one(name, scenario, bt_limit)
                ms = (time.perf_counter() - t0) * 1000

                problems = validate(scenario, schedule)
                if problems:
                    raise AssertionError(f"{name} broke a rule: {[str(p) for p in problems[:3]]}")
                s = score(scenario, schedule)
                if name == "maxflow":
                    optimum = s["filled"]

                row = {
                    "algorithm": name, "size": n, "seed": seed,
                    "runtime_ms": round(ms, 3),
                    "filled": s["filled"], "total_required": s["total_required"],
                    "coverage": s["coverage"], "fairness_std": s["fairness_std"],
                    "gap_to_optimal": optimum - s["filled"],
                    **extra,
                }
                if memory and i == 0:      # memory once per size (first seed) to save time
                    row["peak_mem_mb"] = round(_peak_memory_mb(name, scenario, bt_limit), 3)
                rows.append(row)
                print(f"n={n:<5} seed={seed} {name:<12} {ms:10.1f} ms  "
                      f"filled {s['filled']}/{s['total_required']}"
                      f"{'  (timed out)' if extra.get('timed_out') else ''}", flush=True)

    raw = pd.DataFrame(rows)
    results_csv = out / "benchmark_results.csv"
    raw.to_csv(results_csv, index=False)

    agg = {"runtime_ms": "mean", "coverage": "mean", "gap_to_optimal": "mean",
           "fairness_std": "mean", "total_required": "mean"}
    if "peak_mem_mb" in raw:
        agg["peak_mem_mb"] = "max"
    summary = raw.groupby(["size", "algorithm"]).agg(agg).reset_index()
    if "timed_out" in raw:
        bt = raw[raw.algorithm == "backtracking"]
        timeouts = bt.groupby("size")["timed_out"].apply(
            lambda col: f"{int(col.astype(bool).sum())}/{len(col)}")
        summary["bt_timeouts"] = [
            timeouts.get(r.size, "") if r.algorithm == "backtracking" else ""
            for r in summary.itertuples()]
    summary.to_csv(out / "benchmark_summary.csv", index=False)
    print("\n" + summary.to_string(index=False))

    plot_benchmarks(str(results_csv), out_dir, bt_limit)
    return str(results_csv)


# ------------------------------------------------------------------ charts
COLORS = {"greedy": "#2a78d6", "backtracking": "#eb6834", "maxflow": "#1baf7a"}
LABELS = {"greedy": "Greedy", "backtracking": "Backtracking", "maxflow": "Max-flow"}


def plot_benchmarks(results_csv: str, out_dir: str = "benchmark_out", bt_limit: float | None = None) -> None:
    """Read the CSV produced by run_benchmark and save the three benchmark charts."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import NullLocator

    out = Path(out_dir)
    raw = pd.read_csv(results_csv)
    summary = raw.groupby(["size", "algorithm"]).agg(
        {"runtime_ms": "mean", "coverage": "mean", "fairness_std": "mean"}).reset_index()
    sizes = sorted(summary["size"].unique())

    charts = [
        ("runtime_ms", "Runtime as staff grows (log scale)", "Milliseconds", "runtime.png", True),
        ("coverage", "Share of slots filled", "Coverage (%)", "coverage.png", False),
        ("fairness_std", "Fairness: spread of weekly hours (lower is fairer)",
         "Std-dev of hours", "fairness.png", False),
    ]
    for col, title, ylabel, fname, logy in charts:
        fig, ax = plt.subplots(figsize=(7, 4.2), dpi=150)
        fig.patch.set_facecolor("#fcfcfb")
        ax.set_facecolor("#fcfcfb")
        for algo in ("greedy", "backtracking", "maxflow"):
            d = summary[summary.algorithm == algo].sort_values("size")
            if d.empty:
                continue
            y = d[col] * (100 if col == "coverage" else 1)
            ax.plot(d["size"], y, color=COLORS[algo], linewidth=2, marker="o",
                    markersize=5, label=LABELS[algo])
        ax.set_xscale("log")
        if logy:
            ax.set_yscale("log")
            if bt_limit:
                ax.axhline(bt_limit * 1000, color="#8a8984", linestyle=":", linewidth=1)
                ax.annotate(f"backtracking time limit ({bt_limit:g} s)", (sizes[0], bt_limit * 1000),
                            xytext=(0, 4), textcoords="offset points", fontsize=8, color="#52514e")
        ax.set_title(title, loc="left", fontsize=12, color="#0b0b0b")
        ax.set_xlabel("Employees", color="#52514e")
        ax.set_ylabel(ylabel, color="#52514e")
        ax.set_xticks(sizes)
        ax.set_xticklabels([f"{n:,}" for n in sizes])
        ax.xaxis.set_minor_locator(NullLocator())
        ax.grid(axis="y", color="#e6e5e0", linewidth=0.8)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        for side in ("left", "bottom"):
            ax.spines[side].set_color("#c3c2b7")
        ax.tick_params(colors="#52514e")
        ax.legend(frameon=False, fontsize=8, loc="best")
        fig.tight_layout()
        fig.savefig(out / fname, facecolor=fig.get_facecolor())
        plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description="Benchmark greedy, backtracking, and max-flow.")
    ap.add_argument("--sizes", type=int, nargs="+", default=list(SIZES))
    ap.add_argument("--seeds", type=int, nargs="+", default=list(SEEDS))
    ap.add_argument("--bt-limit", type=float, default=5.0,
                    help="seconds before backtracking gives up and returns its best so far")
    ap.add_argument("--no-memory", action="store_true", help="skip the memory runs (faster)")
    ap.add_argument("--out", default="benchmark_out")
    args = ap.parse_args()
    run_benchmark(tuple(args.sizes), tuple(args.seeds), args.out, args.bt_limit, not args.no_memory)


if __name__ == "__main__":
    main()
