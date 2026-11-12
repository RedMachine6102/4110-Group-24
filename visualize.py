"""Matplotlib renderers used by both the Streamlit app and report figures."""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap

from .constants import BLOCKS, DAYS, all_slots
from .models import Scenario, Schedule


def _slot_axis_labels() -> list[str]:
    return [f"{d}\n{b[:3].title()}" for d, b in all_slots()]


def plot_availability(scenario: Scenario, ax=None) -> plt.Figure:
    emp_list = scenario.employees
    n = len(emp_list)
    slots = all_slots()
    M = np.zeros((n, len(slots)), dtype=int)
    for i, emp in enumerate(emp_list):
        avail = scenario.availability.get(emp.employee_id, set())
        for j, slot in enumerate(slots):
            if slot in avail:
                M[i, j] = 1

    if ax is None:
        fig, ax = plt.subplots(figsize=(max(6.0, 0.32 * len(slots)),
                                       max(2.0, 0.28 * n + 1.2)))
    else:
        fig = ax.figure

    ax.imshow(M, cmap=ListedColormap(["#ececec", "#5cb85c"]),
              vmin=0, vmax=1, aspect="auto")
    ax.set_yticks(range(n))
    ax.set_yticklabels([e.name for e in emp_list], fontsize=8)
    ax.set_xticks(range(len(slots)))
    ax.set_xticklabels(_slot_axis_labels(), fontsize=6)
    ax.set_title("Availability (green = available)", fontsize=10)
    fig.tight_layout()
    return fig


def plot_schedule(scenario: Scenario, schedule: Schedule, ax=None) -> plt.Figure:
    emp_list = scenario.employees
    n = len(emp_list)
    slots = all_slots()
    emp_index = {e.employee_id: i for i, e in enumerate(emp_list)}
    shift_by_slot = {(s.day, s.block): s for s in scenario.shifts}
    by_shift = schedule.by_shift()

    M = np.zeros((n, len(slots)), dtype=int)
    for j, slot in enumerate(slots):
        shift = shift_by_slot.get(slot)
        if shift is None:
            continue
        for eid in by_shift.get(shift.shift_id, []):
            if eid in emp_index:
                M[emp_index[eid], j] = 1

    if ax is None:
        fig, ax = plt.subplots(figsize=(max(6.0, 0.32 * len(slots)),
                                       max(2.2, 0.28 * n + 1.5)))
    else:
        fig = ax.figure

    ax.imshow(M, cmap=ListedColormap(["#ffffff", "#1f6fd1"]),
              vmin=0, vmax=1, aspect="auto")
    ax.set_ylim(n - 0.5, -1.5)  # room for the status row at y=-1

    for j, slot in enumerate(slots):
        shift = shift_by_slot.get(slot)
        if shift is None:
            continue
        filled = len(by_shift.get(shift.shift_id, []))
        req = shift.required_people
        ok = filled >= req
        ax.text(j, -1, f"{filled}/{req}", ha="center", va="center",
                fontsize=6, color=("#1a7f37" if ok else "#c0392b"),
                fontweight="normal" if ok else "bold")

    ax.set_yticks(range(n))
    ax.set_yticklabels([e.name for e in emp_list], fontsize=8)
    ax.set_xticks(range(len(slots)))
    ax.set_xticklabels(_slot_axis_labels(), fontsize=6)
    ax.set_title("Schedule (blue = working; top row = filled/required)", fontsize=10)
    fig.tight_layout()
    return fig