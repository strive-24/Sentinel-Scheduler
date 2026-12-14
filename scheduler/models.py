# scheduler/models.py
# Core data structures used by every part of the system.

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Optional


# Two shifts per day — store is open 06:00 to 22:00
class ShiftType(Enum):
    OPENING = "opening"  # 06:00 – 14:00
    CLOSING = "closing"  # 14:00 – 22:00


SHIFT_HOURS = {
    ShiftType.OPENING: (6,  14),
    ShiftType.CLOSING: (14, 22),
}

SHIFT_DURATION = 8  # hours per shift


@dataclass
class Employee:
    id: int
    name: str
    contracted_hours_per_week: int   # 24, 32, or 40
    days_off_requests: List[int]     # 0-indexed days the employee prefers off
    # Preferred working time (soft constraint). None = no preference.
    preferred_shift: Optional[ShiftType] = None

    def contracted_hours_total(self, weeks: int = 4) -> int:
        """Total contracted hours over the full 4-week roster."""
        return self.contracted_hours_per_week * weeks

    def prefers(self, shift_type: ShiftType) -> bool:
        """True if this shift matches the employee's preference (or they have none)."""
        return self.preferred_shift is None or self.preferred_shift == shift_type


@dataclass
class ShiftSlot:
    """
    One staff position inside a shift.
    If a shift needs 2 people it becomes two ShiftSlot objects
    (same day + shift_type, position 0 and 1).
    In CSP terms: each ShiftSlot is a variable whose domain is the
    set of employees who can legally fill it.
    """
    id: int
    day: int          # 0 = day 1 of the roster, 27 = day 28
    shift_type: ShiftType
    position: int     # which staff slot within the shift (0-based)


@dataclass
class Schedule:
    """
    The roster: a dictionary mapping slot_id → employee_id.
    Using a dict makes it easy to add and undo individual assignments
    during backtracking without rebuilding the whole structure.
    """
    assignments: Dict[int, int] = field(default_factory=dict)

    def assign(self, slot_id: int, employee_id: int) -> None:
        self.assignments[slot_id] = employee_id

    def unassign(self, slot_id: int) -> None:
        """Undo one assignment — called during CSP backtracking."""
        self.assignments.pop(slot_id, None)
