# data/generator.py
# Demo-crew generator for Sentinel Scheduler.
#
# Generates sample employees and the shift slots (staff positions) for a
# 4-week (28-day) roster. The same seed always produces identical data.

import random
from typing import List

from scheduler.models import Employee, ShiftSlot, ShiftType

# --- Constants ---

_NAMES = [
    "Alice", "Bob", "Carol", "Dave", "Eve",
    "Frank", "Grace", "Hank", "Ivy", "Jake",
    "Kara", "Leo", "Mia", "Ned", "Olivia",
]

_CONTRACTED_HOURS = [24, 32, 40]   # part-time and full-time options
_WEEKS = 4
_DAYS  = _WEEKS * 7  # 28-day planning horizon

# Staff required per shift by demand level
_DEMAND_STAFF = {"low": 1, "medium": 2, "high": 3}


# --- Employee generation ---

def generate_employees(n: int, seed: int = 42,
                       with_preferences: bool = False) -> List[Employee]:
    """
    Generate n employees with unique 8-digit IDs, contracted hours, and day-off requests.
    Same seed always produces the same employees.

    with_preferences=True also gives each employee a preferred shift
    (Opening / Closing / no preference). It draws from a SEPARATE random stream,
    so IDs, hours and day-offs are identical either way.
    """
    rng      = random.Random(seed)
    used_ids = set()
    employees = []
    for i in range(n):
        # Generate a unique 8-digit employee ID
        while True:
            emp_id = rng.randint(10000000, 99999999)
            if emp_id not in used_ids:
                used_ids.add(emp_id)
                break
        contracted = rng.choice(_CONTRACTED_HOURS)
        n_requests = rng.randint(2, 4)
        days_off   = sorted(rng.sample(range(_DAYS), n_requests))
        employees.append(Employee(
            id=emp_id,
            name=_NAMES[i % len(_NAMES)],
            contracted_hours_per_week=contracted,
            days_off_requests=days_off,
        ))
    if with_preferences:
        pref_rng = random.Random(seed + 200)
        choices  = [ShiftType.OPENING, ShiftType.CLOSING, None]
        for e in employees:
            e.preferred_shift = pref_rng.choice(choices)
    return employees


# --- Shift slot generation ---

def generate_shift_slots(employees: List[Employee],
                         demand: str = "medium",
                         seed: int = 42) -> List[ShiftSlot]:
    """
    Generate shift slots for 28 days × 3 shifts.
    Staff per slot varies by ±1 around the demand base to simulate
    realistic day-to-day fluctuation.
    Seed is offset by 100 to be statistically independent from employee generation.
    """
    rng          = random.Random(seed + 100)
    base         = _DEMAND_STAFF.get(demand, 2)
    # Cap at floor(employees/3) so instances don't become trivially infeasible
    max_per_slot = max(1, len(employees) // 3)

    slots:   List[ShiftSlot] = []
    slot_id: int             = 0

    for day in range(_DAYS):
        for shift_type in ShiftType:
            needed = max(1, min(base + rng.randint(-1, 1), max_per_slot))
            for pos in range(needed):
                slots.append(ShiftSlot(id=slot_id, day=day,
                                       shift_type=shift_type, position=pos))
                slot_id += 1
    return slots
