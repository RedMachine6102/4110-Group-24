"""Benchmark runner (TODO: Graylon).

Runs greedy, backtracking, and max-flow at sizes 10 / 50 / 100 / 500 / 1000+,
with repeated seeded trials, recording runtime, coverage, fairness, and peak
memory. Writes results CSV and matplotlib charts into the output directory.
"""
from __future__ import annotations

from .generator import generate_random

SIZES: tuple[int, ...] = (10, 50, 100, 500, 1000)
SEEDS: tuple[int, ...] = (1, 2, 3)


def run_benchmark(
    sizes: tuple[int, ...] = SIZES,
    seeds: tuple[int, ...] = SEEDS,
    out_dir: str = "benchmark_out",
) -> str:
    """Run all algorithms on all (size, seed) pairs, write results CSV, return path."""
    # TODO(Graylon):
    #  - Loop over sizes x seeds, call generate_random(seed, n).
    #  - Time each algorithm with time.perf_counter() around the call.
    #  - Validate + score; skip/cap backtracking if it exceeds a per-run timeout.
    #  - Write CSV: algorithm, size, seed, runtime_ms, coverage, fairness_std, peak_mem_mb.
    #  - Produce plots: runtime vs size, coverage vs size, fairness vs size.
    raise NotImplementedError("TODO: implement benchmark loop")


def plot_benchmarks(results_csv: str, out_dir: str = "benchmark_out") -> None:
    """Read the CSV produced by run_benchmark and save the three benchmark charts."""
    raise NotImplementedError("TODO: implement benchmark charts")