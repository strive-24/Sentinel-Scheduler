# scheduler/csp_solver.py
# CSP backtracking solver with optional heuristics.
#
# Algorithm (recursive backtracking):
#   1. All slots assigned? Save this solution if it's the best seen.
#      "Best" = most slots filled, then fewest day-off violations, then
#      fewest preferred-shift mismatches (lexicographic).
#   2. Choose the next slot using MRV + (optional) degree heuristic.
#   3. Order candidate employees using least-constraining value.
#   4. For each candidate:
#        a. Skip if any hard constraint is violated.
#        b. Assign the employee to the slot.
#        c. Optionally run forward checking — backtrack on domain wipe-out.
#        d. Recurse.
#        e. Undo (backtrack) and try the next candidate.
#
# The solver records the best partial solution seen so far, so even if
# the time limit is hit before all slots are filled, it returns something useful.

import time
from typing import List, Dict, Tuple

from .models import Employee, ShiftSlot, Schedule
from .constraints import (
    is_hard_violated, compute_penalty, compute_shift_mismatches,
    contracted_min_shifts, shift_mismatch_lower_bound,
)
from .heuristics import initial_domains, mrv_select, order_values, forward_check, Domains

# After the first complete roster is found the solver keeps searching for a
# better one (fewer day-off violations / shift mismatches), but gives up once
# this many search nodes pass without an improvement. Node-based rather than
# time-based so results are reproducible across machines.
IMPROVE_PATIENCE = 1500


def csp_solve(
    slots: List[ShiftSlot],
    employees: List[Employee],
    use_forward_checking: bool = True,
    use_degree_heuristic: bool = True,
    time_limit: float = 30.0,
    verbose: bool = False,
) -> Tuple[Schedule, Dict]:
    """
    Solve the shift rostering CSP.
    Returns (best schedule found, stats dict).
    """
    start     = time.perf_counter()
    nodes     = [0]
    timed_out = [False]

    # Track the best solution seen (deepest assignment, fewest soft violations)
    best: Dict = {"assignment": {}, "penalty": float("inf"),
                  "mismatches": float("inf"), "depth": 0}

    # No roster can beat this many shift mismatches - reaching it with zero
    # day-off violations means the solution is optimal and search can stop.
    mismatch_floor = shift_mismatch_lower_bound(slots, employees)

    domains = initial_domains(slots, employees)

    # Min-floor check is only meaningful when total capacity can satisfy all minimums.
    # If total_min_shifts > len(slots) the floor is globally infeasible and the check
    # would cause exhaustive backtracking with no valid solution to find.
    total_min_shifts = sum(contracted_min_shifts(e) for e in employees)
    _check_min_floor = total_min_shifts <= len(slots)

    def _elapsed() -> float:
        return time.perf_counter() - start

    def _save_if_better(assignment: Dict[int, int]) -> None:
        """Keep the deepest solution; break ties by day-off penalty, then shift mismatches."""
        sched      = Schedule(assignments=assignment)
        penalty    = compute_penalty(sched, slots, employees)
        mismatches = compute_shift_mismatches(sched, slots, employees)
        depth      = len(assignment)
        if (depth, -penalty, -mismatches) > (best["depth"], -best["penalty"], -best["mismatches"]):
            best["assignment"] = dict(assignment)
            best["penalty"]    = penalty
            best["mismatches"] = mismatches
            best["depth"]      = depth

    def _is_optimal() -> bool:
        return best["penalty"] == 0 and best["mismatches"] <= mismatch_floor

    # ── Optimisation phase (after the first complete roster) ────────────────
    # Soft-constraint cost of the CURRENT partial assignment, kept incrementally.
    # Costs only grow as shifts are added, so a partial that already costs as
    # much as the best complete roster can never beat it (branch and bound).
    emp_map   = {e.id: e for e in employees}
    cost      = [0, 0]                  # [day-off violations, shift mismatches]
    n_slots   = len(slots)
    last_gain = [0]                     # node count when best complete roster last improved
    halted    = [False]

    def _cost_of(slot: ShiftSlot, eid: int) -> Tuple[int, int]:
        e = emp_map[eid]
        return (1 if slot.day in e.days_off_requests else 0,
                0 if e.prefers(slot.shift_type) else 1)

    def _have_complete() -> bool:
        return best["depth"] == n_slots

    def _cannot_improve() -> bool:
        return _have_complete() and (cost[0], cost[1]) >= (best["penalty"], best["mismatches"])

    def backtrack(assignment: Dict[int, int],
                  unassigned: List[ShiftSlot],
                  domains: Domains) -> bool:
        """
        Try to extend the current assignment to cover all remaining slots.
        Returns True when a provably optimal complete solution is found
        (no day-off violations and shift mismatches at the lower bound).
        """
        if _elapsed() > time_limit:
            timed_out[0] = True
            return False

        if not unassigned:
            before = (best["penalty"], best["mismatches"])
            _save_if_better(assignment)
            if (best["penalty"], best["mismatches"]) != before:
                last_gain[0] = nodes[0]
            return _is_optimal()  # stop early only if nothing better can exist

        # Improvement budget: a complete roster exists and the last
        # IMPROVE_PATIENCE nodes found nothing better — keep what we have.
        if _have_complete() and nodes[0] - last_gain[0] > IMPROVE_PATIENCE:
            halted[0] = True
            return True

        nodes[0] += 1

        # Pick the hardest-to-fill slot first (MRV + optional degree)
        slot      = mrv_select(unassigned, domains, use_degree=use_degree_heuristic)
        remaining = [s for s in unassigned if s.id != slot.id]

        temp_schedule = Schedule(assignments=dict(assignment))
        ordered       = order_values(slot, domains[slot.id], employees, temp_schedule)

        for eid in ordered:
            if is_hard_violated(eid, slot, temp_schedule, slots, employees):
                continue  # hard constraint broken — skip this candidate

            # Tentative assignment
            d_off, d_pref = _cost_of(slot, eid)
            assignment[slot.id] = eid
            temp_schedule.assign(slot.id, eid)
            cost[0] += d_off
            cost[1] += d_pref

            def _undo() -> None:
                del assignment[slot.id]
                temp_schedule.unassign(slot.id)
                cost[0] -= d_off
                cost[1] -= d_pref

            # Branch and bound: this branch can't beat the best complete roster
            if _cannot_improve():
                _undo()
                continue

            # Forward checking: prune domains of remaining slots
            if use_forward_checking:
                new_domains = forward_check(slot, eid, remaining, domains,
                                            temp_schedule, slots, employees,
                                            check_min_floor=_check_min_floor)
                if new_domains is None:
                    # Domain wipe-out — undo and try next candidate
                    _undo()
                    continue
            else:
                new_domains = domains

            if backtrack(assignment, remaining, new_domains):
                return True  # optimal solution found (or budget spent) — propagate up

            # Undo (backtrack)
            _undo()

            if timed_out[0]:
                return False

        # All candidates exhausted — save partial result before backtracking
        _save_if_better(assignment)
        return False

    backtrack({}, list(slots), domains)

    elapsed = _elapsed()
    final   = Schedule(assignments=best["assignment"])
    label   = (f"csp_fc={'on' if use_forward_checking else 'off'}"
               f"_deg={'on' if use_degree_heuristic else 'off'}")

    stats = {
        "method":           label,
        "forward_checking": use_forward_checking,
        "degree_heuristic": use_degree_heuristic,
        "nodes_explored":   nodes[0],
        "elapsed_sec":      round(elapsed, 6),
        "assigned":         len(final.assignments),
        "total_slots":      len(slots),
        "penalty":          best["penalty"] if best["penalty"] != float("inf") else -1,
        "shift_mismatches": best["mismatches"] if best["mismatches"] != float("inf") else -1,
        "shift_mismatch_floor": mismatch_floor,
        "improvement_budget_spent": halted[0],
        "timed_out":        timed_out[0],
    }

    if verbose:
        status = "TIMEOUT" if timed_out[0] else "done"
        print(f"  [{label}] {status} — nodes={nodes[0]}, "
              f"time={elapsed:.3f}s, covered={stats['assigned']}/{len(slots)}, "
              f"penalty={stats['penalty']}")

    return final, stats
