# scheduler/validator.py
# Independent post-solve schedule validator.
# Re-checks every hard constraint from scratch (does not trust the solver's
# internal state) and collects metrics for reporting.

from typing import List, Dict, Tuple
from .models import Employee, ShiftSlot, Schedule, ShiftType, SHIFT_DURATION, SHIFT_HOURS


def _fmt_shift(shift_type: ShiftType) -> str:
    """Return a human-readable shift label with its time window."""
    start, end = SHIFT_HOURS[shift_type]
    return f"{shift_type.value.capitalize()} ({start:02d}:00–{end:02d}:00)"


def validate(schedule: Schedule, slots: List[ShiftSlot],
             employees: List[Employee], total_weeks: int = 4,
             ) -> Tuple[bool, List[str], List[Dict]]:
    """
    Re-verify all hard constraints on the finished schedule.
    Returns (is_valid, plain_strings, structured_violations).
    structured_violations is a list of dicts with keys:
        type       — violation category label
        employee   — employee name, or None
        day        — 0-indexed roster day, or None
        shift      — formatted shift string, or None
        detail     — one-line description
    """
    violations:  List[str]  = []
    structured:  List[Dict] = []
    slot_map = {s.id: s for s in slots}

    # Check 1: every slot must be assigned
    for s in slots:
        if s.id not in schedule.assignments:
            shift_str = _fmt_shift(s.shift_type)
            violations.append(
                f"Slot {s.id} (day {s.day + 1}, {shift_str}, "
                f"pos {s.position}) unassigned"
            )
            structured.append({
                "type":       "Slot Unassigned",
                "employee":   None,
                "day":        s.day,
                "shift1":     shift_str,
                "shift2":     None,
                "assigned_h": None,
                "contracted_h": None,
                "over_by_h":  None,
                "detail":     f"Staff position {s.position} was not filled",
            })

    # Build a per-employee shift list for the remaining checks
    emp_shifts: Dict[int, List[ShiftSlot]] = {e.id: [] for e in employees}
    for sid, eid in schedule.assignments.items():
        if sid in slot_map:
            emp_shifts.setdefault(eid, []).append(slot_map[sid])

    for emp in employees:
        shifts  = sorted(emp_shifts.get(emp.id, []),
                         key=lambda s: (s.day, s.shift_type.value))
        day_map: Dict[int, ShiftSlot] = {}

        # Check 2: no two shifts on the same day
        for s in shifts:
            if s.day in day_map:
                s1_str = _fmt_shift(day_map[s.day].shift_type)
                s2_str = _fmt_shift(s.shift_type)
                violations.append(
                    f"{emp.name}: double-booked on day {s.day + 1} — "
                    f"{s1_str} and {s2_str}"
                )
                structured.append({
                    "type":         "Double Booking",
                    "employee":     emp.name,
                    "day":          s.day,
                    "shift1":       s1_str,
                    "shift2":       s2_str,
                    "assigned_h":   None,
                    "contracted_h": None,
                    "over_by_h":    None,
                    "detail":       "Employee assigned to two shifts on the same day",
                })
            else:
                day_map[s.day] = s

        # Check 3: contracted hours ceiling (one-shift tolerance allowed)
        total_hours = len(shifts) * SHIFT_DURATION
        contracted  = emp.contracted_hours_total(total_weeks)
        if total_hours > contracted + SHIFT_DURATION:
            over = total_hours - contracted
            violations.append(
                f"{emp.name}: assigned {total_hours}h vs contracted "
                f"{contracted}h (over by {over}h)"
            )
            structured.append({
                "type":         "Hours Exceeded",
                "employee":     emp.name,
                "day":          None,
                "shift1":       None,
                "shift2":       None,
                "assigned_h":   total_hours,
                "contracted_h": contracted,
                "over_by_h":    over,
                "detail":       f"Assigned {total_hours}h vs contracted {contracted}h",
            })

    # Check 4: soft constraints — day-off requests and preferred shift.
    # These never affect is_valid.
    emp_map_v = {e.id: e for e in employees}
    for sid, eid in schedule.assignments.items():
        if sid not in slot_map:
            continue
        s   = slot_map[sid]
        emp = emp_map_v.get(eid)
        if emp and s.day in emp.days_off_requests:
            shift_str = _fmt_shift(s.shift_type)
            structured.append({
                "type":         "Day-Off Ignored",
                "employee":     emp.name,
                "day":          s.day,
                "shift1":       shift_str,
                "shift2":       None,
                "assigned_h":   None,
                "contracted_h": None,
                "over_by_h":    None,
                "detail":       "Employee was assigned on a day they requested off",
            })
        if emp and not emp.prefers(s.shift_type):
            pref = emp.preferred_shift.value.capitalize()
            structured.append({
                "type":         "Shift Preference Missed",
                "employee":     emp.name,
                "day":          s.day,
                "shift1":       _fmt_shift(s.shift_type),
                "shift2":       None,
                "assigned_h":   None,
                "contracted_h": None,
                "over_by_h":    None,
                "detail":       f"Prefers {pref} but was given the {s.shift_type.value.capitalize()} shift",
            })

    return len(violations) == 0, violations, structured


def validate_and_report(schedule: Schedule, slots: List[ShiftSlot],
                        employees: List[Employee], total_weeks: int = 4) -> Dict:
    """
    Run validate() and combine the result with coverage and preference metrics
    into a single flat dict ready for display or export.
    """
    is_valid, violations, structured = validate(schedule, slots, employees, total_weeks)
    slot_map = {s.id: s for s in slots}

    total_requests = sum(len(e.days_off_requests) for e in employees)
    violated_requests = sum(
        1
        for sid, eid in schedule.assignments.items()
        if slot_map[sid].day in next(e for e in employees if e.id == eid).days_off_requests
    )
    requests_honored = total_requests - violated_requests

    coverage_pct = (len(schedule.assignments) / len(slots) * 100) if slots else 0.0
    honored_pct  = (requests_honored / total_requests * 100) if total_requests > 0 else 100.0

    # Preferred-shift satisfaction: only shifts worked by employees who HAVE a preference count
    emp_map = {e.id: e for e in employees}
    pref_shifts = [
        (emp_map[eid], slot_map[sid])
        for sid, eid in schedule.assignments.items()
        if sid in slot_map and eid in emp_map and emp_map[eid].preferred_shift is not None
    ]
    pref_matched = sum(1 for e, s in pref_shifts if e.prefers(s.shift_type))
    pref_pct     = (pref_matched / len(pref_shifts) * 100) if pref_shifts else 100.0

    return {
        "valid":                is_valid,
        "violations":           violations,
        "structured_violations": structured,
        "total_slots":          len(slots),
        "assigned_slots":       len(schedule.assignments),
        "coverage_pct":         round(coverage_pct, 2),
        "day_off_requests":     total_requests,
        "requests_honored":     requests_honored,
        "requests_honored_pct": round(honored_pct, 2),
        "shift_pref_shifts":    len(pref_shifts),
        "shift_pref_matched":   pref_matched,
        "shift_pref_pct":       round(pref_pct, 2),
    }
