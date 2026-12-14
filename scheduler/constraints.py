# scheduler/constraints.py
# Hard and soft constraint checks for the Sentinel Scheduler shift roster.
#
# Contracted hours semantics
# ──────────────────────────
# Contracted hours are treated as a RANGE, not an exact number:
#
#   minimum  =  contracted_hours_total           (employee must work AT LEAST this)
#   maximum  =  contracted_hours_total + 8 h     (one-shift tolerance for rounding)
#
# They are not exact because total slot demand rarely divides perfectly across
# employees, so requiring an exact match would make many instances infeasible.
# The lower bound (minimum) is enforced by forward checking in heuristics.py —
# once an employee can no longer reach their minimum from the remaining slots,
# the current branch is abandoned immediately.
#
# Hard constraints (must NEVER be violated):
#   1. No overlap       — one shift per employee per day
#   2. Contracted hours — ceiling: don't exceed contracted_total + one shift
#
# Soft constraints (preferred but not required), in priority order:
#   1. Day-off requests     — minimise assignments on days the employee asked off
#   2. Preferred shift      — minimise assignments to the shift (Opening/Closing)
#                             the employee did NOT choose as their preferred time

from collections import defaultdict
from typing import Dict, List, Tuple
from .models import Employee, ShiftSlot, Schedule, ShiftType, SHIFT_DURATION


# --- Hard constraint 1: one shift per day ---

def violates_overlap(employee_id: int, slot: ShiftSlot,
                     schedule: Schedule, slots: List[ShiftSlot]) -> bool:
    """Return True if the employee is already working on the same day as slot."""
    slot_map = {s.id: s for s in slots}
    return any(
        eid == employee_id and slot_map[sid].day == slot.day
        for sid, eid in schedule.assignments.items()
    )


# --- Hard constraint 2: contracted hours ceiling (upper bound of the range) ---

def violates_contracted_hours(employee_id: int, schedule: Schedule,
                               employees: List[Employee],
                               total_weeks: int = 4) -> bool:
    """
    Return True if adding one more shift would push the employee above their
    contracted maximum (contracted_total + one-shift rounding tolerance).
    Used at assignment time by both solvers to enforce the upper bound.
    The lower bound (minimum) is enforced separately by forward checking.
    """
    emp = next(e for e in employees if e.id == employee_id)
    current_shifts = sum(1 for eid in schedule.assignments.values() if eid == employee_id)
    hours_if_added  = (current_shifts + 1) * SHIFT_DURATION
    ceiling         = emp.contracted_hours_total(total_weeks) + SHIFT_DURATION
    return hours_if_added > ceiling


def contracted_min_shifts(employee: Employee, total_weeks: int = 4) -> int:
    """Minimum number of shifts required to meet the contracted lower bound."""
    return employee.contracted_hours_total(total_weeks) // SHIFT_DURATION


# --- Combined hard-constraint check (used by both solvers) ---

def is_hard_violated(employee_id: int, slot: ShiftSlot,
                     schedule: Schedule, slots: List[ShiftSlot],
                     employees: List[Employee]) -> bool:
    """Return True if assigning employee_id to slot breaks any hard constraint."""
    return (
        violates_overlap(employee_id, slot, schedule, slots)
        or violates_contracted_hours(employee_id, schedule, employees)
    )


# --- Soft constraint: day-off request penalty ---

def compute_penalty(schedule: Schedule, slots: List[ShiftSlot],
                    employees: List[Employee]) -> int:
    """
    Count assignments that fall on a day the employee requested off.
    Score of 0 means every request was honoured.
    The CSP solver tries to minimise this score.
    """
    slot_map = {s.id: s for s in slots}
    emp_map  = {e.id: e for e in employees}
    return sum(
        1
        for sid, eid in schedule.assignments.items()
        if slot_map[sid].day in emp_map[eid].days_off_requests
    )


# --- Soft constraint 2: preferred shift (Opening / Closing) ---

def compute_shift_mismatches(schedule: Schedule, slots: List[ShiftSlot],
                             employees: List[Employee]) -> int:
    """
    Count assignments where the employee works a shift other than their
    preferred one. Employees with no preference never count.
    Ranked BELOW day-off requests: a solver only trades shift matches
    against each other once day-off violations are already minimal.
    """
    slot_map = {s.id: s for s in slots}
    emp_map  = {e.id: e for e in employees}
    return sum(
        1
        for sid, eid in schedule.assignments.items()
        if sid in slot_map and eid in emp_map
        and not emp_map[eid].prefers(slot_map[sid].shift_type)
    )


def shift_mismatch_lower_bound(slots: List[ShiftSlot], employees: List[Employee]) -> int:
    """
    A provable lower bound on compute_shift_mismatches for ANY full-coverage roster.

    Each day is solved independently, ignoring contracted hours (a relaxation,
    so the bound is never too high): employees who prefer Opening can only fill
    Opening slots without a mismatch, Closing-preferrers likewise, and
    no-preference staff can fill either - but each person works at most once
    a day. Whatever slots cannot be matched that way must be a mismatch.

    The CSP solver uses this to stop early: once a roster has zero day-off
    violations and exactly this many mismatches, no better roster exists.
    """
    need: Dict[Tuple[int, ShiftType], int] = defaultdict(int)
    for s in slots:
        need[(s.day, s.shift_type)] += 1

    p_open  = sum(1 for e in employees if e.preferred_shift == ShiftType.OPENING)
    p_close = sum(1 for e in employees if e.preferred_shift == ShiftType.CLOSING)
    p_any   = len(employees) - p_open - p_close

    bound = 0
    for day in {s.day for s in slots}:
        n_o = need[(day, ShiftType.OPENING)]
        n_c = need[(day, ShiftType.CLOSING)]
        best_matched = max(
            min(n_o, p_open + x) + min(n_c, p_close + (p_any - x))
            for x in range(p_any + 1)
        )
        bound += n_o + n_c - best_matched
    return bound
