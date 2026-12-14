# scheduler/greedy.py
# Greedy baseline solver — Most-Constrained Shift First (MCS-First).
#
# How it works (no backtracking):
#   1. Find the shift slot with the fewest eligible employees (most constrained).
#   2. From those eligible employees pick the one who:
#        a) is NOT asking for this day off       (soft constraint 1)
#        b) prefers this shift / has no pref     (soft constraint 2)
#        c) has the fewest shifts so far         (spread the workload)
#   3. Assign and repeat until all slots are processed.
#
# The sort is re-run every iteration because assigning someone to slot A
# can reduce their eligibility for slot B, changing the constraint levels.
#
# Complexity: O(n² log n) where n = number of slots.

import time
from typing import List, Tuple, Dict

from .models import Employee, ShiftSlot, Schedule
from .constraints import is_hard_violated, compute_penalty, compute_shift_mismatches


def _eligible(slot: ShiftSlot, schedule: Schedule,
              employees: List[Employee], slots: List[ShiftSlot]) -> List[Employee]:
    """Return employees who can fill this slot without breaking a hard constraint."""
    return [e for e in employees if not is_hard_violated(e.id, slot, schedule, slots, employees)]


def greedy_solve(slots: List[ShiftSlot],
                 employees: List[Employee],
                 verbose: bool = False) -> Tuple[Schedule, Dict]:
    """
    Run the greedy solver and return (Schedule, stats).
    Fast but may leave some slots uncovered — no backtracking means
    a bad early choice can't be undone.
    """
    start      = time.perf_counter()
    schedule   = Schedule()
    unassigned = list(slots)
    nodes      = 0   # one node = one slot processed

    while unassigned:
        # Re-sort every loop so the most constrained slot is always first
        unassigned.sort(key=lambda s: len(_eligible(s, schedule, employees, slots)))
        slot  = unassigned.pop(0)
        nodes += 1

        available = _eligible(slot, schedule, employees, slots)
        if not available:
            # No one can fill this slot — skip it (greedy can't go back)
            if verbose:
                print(f"  [greedy] slot {slot.id} day {slot.day} "
                      f"{slot.shift_type.value} — no eligible employee, skipped")
            continue

        # Prefer employees who are NOT asking for this day off
        preferred = [e for e in available if slot.day not in e.days_off_requests]
        pool      = preferred if preferred else available

        # Then those who prefer this shift; tiebreaker: fewest shifts so far
        pool.sort(key=lambda e: (
            0 if e.prefers(slot.shift_type) else 1,
            sum(1 for eid in schedule.assignments.values() if eid == e.id),
        ))
        schedule.assign(slot.id, pool[0].id)

    elapsed = time.perf_counter() - start
    return schedule, {
        "method":         "greedy",
        "nodes_explored": nodes,
        "elapsed_sec":    round(elapsed, 6),
        "assigned":       len(schedule.assignments),
        "total_slots":    len(slots),
        "penalty":        compute_penalty(schedule, slots, employees),
        "shift_mismatches": compute_shift_mismatches(schedule, slots, employees),
        "timed_out":      False,
    }
