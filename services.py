"""
services.py — Thin solver-dispatch layer shared by run_tab and compare_tab.
"""
from typing import Dict, List, Tuple

from config import SolverConfig
from scheduler.csp_solver import csp_solve
from scheduler.greedy import greedy_solve
from scheduler.models import Employee, Schedule, ShiftSlot
from scheduler.validator import validate_and_report


def run_solver(
    slots: List[ShiftSlot],
    employees: List[Employee],
    cfg: SolverConfig,
) -> Tuple[Schedule, Dict, Dict]:
    """Dispatch to the chosen solver and return (schedule, stats, report)."""
    if cfg.use_csp:
        sched, stats = csp_solve(
            slots,
            employees,
            use_forward_checking=cfg.use_fc,
            use_degree_heuristic=cfg.use_deg,
            time_limit=float(cfg.time_limit),
        )
    else:
        sched, stats = greedy_solve(slots, employees)

    report = validate_and_report(sched, slots, employees)
    return sched, stats, report
