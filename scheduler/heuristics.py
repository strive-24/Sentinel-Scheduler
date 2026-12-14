# scheduler/heuristics.py
# Three heuristics that make the CSP solver smarter:
#
#   MRV (Minimum Remaining Values)
#       Pick the slot with the smallest domain first.
#       Fail fast — if a slot is going to run out of candidates, find out early.
#
#   Degree heuristic (tiebreaker for MRV)
#       When two slots tie on domain size, pick the one that shares a day
#       with the most other unassigned slots.  Assigning it first propagates
#       the most information.
#
#   Forward Checking
#       After each assignment, scan remaining slots and remove the assigned
#       employee from any domain where they would now violate a hard constraint.
#       If any domain becomes empty, backtrack immediately — no point going deeper.

from typing import List, Dict, Set, Optional
from .models import Employee, ShiftSlot, Schedule
from .constraints import is_hard_violated, contracted_min_shifts

# Type alias: slot_id → set of candidate employee IDs
Domains = Dict[int, Set[int]]


def initial_domains(slots: List[ShiftSlot], employees: List[Employee]) -> Domains:
    """Give every slot a full domain (all employees) to start with."""
    return {s.id: {e.id for e in employees} for s in slots}


# --- MRV + Degree variable selection ---

def mrv_select(unassigned: List[ShiftSlot], domains: Domains,
               use_degree: bool = True) -> ShiftSlot:
    """Pick the next slot to assign using MRV, with degree as a tiebreaker."""
    min_size   = min(len(domains[s.id]) for s in unassigned)
    candidates = [s for s in unassigned if len(domains[s.id]) == min_size]

    if len(candidates) == 1 or not use_degree:
        return candidates[0]

    # Degree = number of unassigned peers sharing the same calendar day
    def degree(s: ShiftSlot) -> int:
        return sum(1 for other in unassigned if other.id != s.id and other.day == s.day)

    return max(candidates, key=degree)


# --- Value ordering: least-constraining value ---

def order_values(slot: ShiftSlot, domain: Set[int],
                 employees: List[Employee], schedule: Schedule) -> List[int]:
    """
    Sort candidate employees so the best choice is tried first.
    Priority: (1) not asking for this day off,
              (2) this is their preferred shift (or they have no preference),
              (3) most remaining capacity.
    """
    emp_map        = {e.id: e for e in employees}
    assigned_count = {}
    for eid in schedule.assignments.values():
        assigned_count[eid] = assigned_count.get(eid, 0) + 1

    def score(eid: int):
        emp        = emp_map[eid]
        off_flag   = 1 if slot.day in emp.days_off_requests else 0
        pref_flag  = 0 if emp.prefers(slot.shift_type) else 1
        hours_used = assigned_count.get(eid, 0) * 8
        slack      = emp.contracted_hours_total() - hours_used
        return (off_flag, pref_flag, -slack)  # lower is better

    return sorted(domain, key=score)


# --- Forward Checking ---

def forward_check(slot: ShiftSlot, assigned_eid: int,
                  unassigned: List[ShiftSlot], domains: Domains,
                  schedule: Schedule, slots: List[ShiftSlot],
                  employees: List[Employee],
                  check_min_floor: bool = True) -> Optional[Domains]:
    """
    After assigning assigned_eid to slot, remove them from any remaining
    slot domain where they would now cause a hard-constraint violation.
    Returns updated domains, or None if any domain is wiped out (backtrack signal).
    Always copies domains so undoing an assignment just discards the new copy.
    """
    new_domains: Domains = {sid: set(d) for sid, d in domains.items()}

    # MAX ceiling: remove assigned_eid from any remaining slot where adding
    # them would exceed their contracted upper bound.
    for other in unassigned:
        if other.id == slot.id or assigned_eid not in new_domains[other.id]:
            continue
        if is_hard_violated(assigned_eid, other, schedule, slots, employees):
            new_domains[other.id].discard(assigned_eid)
            if not new_domains[other.id]:
                return None  # domain wipe-out → backtrack

    # MIN floor: for every employee, count how many unassigned slots they still
    # appear in after the pruning above.  If current_shifts + remaining_eligible
    # is already below their contracted minimum, this branch can never produce a
    # valid schedule — backtrack immediately.
    # Guard: skip when total minimum shifts exceed total slots — the floor is
    # globally infeasible and the check would cause exhaustive backtracking
    # without any valid solution to find.
    if check_min_floor:
        for emp in employees:
            min_needed = contracted_min_shifts(emp)
            current    = sum(1 for eid in schedule.assignments.values() if eid == emp.id)
            if current >= min_needed:
                continue  # minimum already satisfied
            remaining_eligible = sum(1 for s in unassigned if emp.id in new_domains[s.id])
            if current + remaining_eligible < min_needed:
                return None  # floor violation — can't reach contracted minimum

    return new_domains
