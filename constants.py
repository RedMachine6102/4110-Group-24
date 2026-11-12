"""Shared constants for ShiftSmart."""
from __future__ import annotations

DAYS: tuple[str, ...] = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
BLOCKS: tuple[str, ...] = ("morning", "afternoon", "evening")
SHIFT_HOURS: float = 7.0
BLOCK_START_HOURS: dict[str, int] = {"morning": 8, "afternoon": 15, "evening": 22}


def all_slots() -> list[tuple[str, str]]:
    """Chronological list of (day, block) pairs for a one-week horizon."""
    return [(d, b) for d in DAYS for b in BLOCKS]