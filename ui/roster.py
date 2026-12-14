"""
ui/roster.py — Roster views: animated calendar grid (HTML) and a flat
DataFrame used for CSV export.
"""
import datetime
from collections import defaultdict
from html import escape
from typing import Dict, Iterable, List, Optional, Set, Tuple

import pandas as pd

from config import ROSTER_DAYS
from scheduler.models import SHIFT_DURATION, Employee, Schedule, ShiftSlot, ShiftType
from ui.components import avatar, icon

_LANES = [
    (ShiftType.OPENING, "open",  "wb_sunny",    "Opening"),
    (ShiftType.CLOSING, "close", "dark_mode",   "Closing"),
]


def _index(schedule: Schedule, slots: List[ShiftSlot]):
    """Return (needed[(day, shift)], assigned[(day, shift)] -> [emp_id])."""
    slot_map = {s.id: s for s in slots}
    needed: Dict[Tuple[int, ShiftType], int] = defaultdict(int)
    for s in slots:
        needed[(s.day, s.shift_type)] += 1
    assigned: Dict[Tuple[int, ShiftType], List[int]] = defaultdict(list)
    for sid, eid in schedule.assignments.items():
        s = slot_map.get(sid)
        if s is not None:
            assigned[(s.day, s.shift_type)].append(eid)
    return needed, assigned


def roster_calendar(
    schedule:  Schedule,
    slots:     List[ShiftSlot],
    employees: List[Employee],
    hues:      Dict[int, str],
    start:     datetime.date,
    weeks:     Iterable[int] = range(4),
    highlight: Optional[Set[int]] = None,
) -> str:
    """4-week calendar: one row per week, one card per day, two shift lanes."""
    emp_map = {e.id: e for e in employees}
    needed, assigned = _index(schedule, slots)
    weeks = list(weeks)

    heads = '<div class="cal-head"></div>' + "".join(
        f'<div class="cal-head">{(start + datetime.timedelta(days=i)).strftime("%A")}</div>'
        for i in range(7)
    )

    cells: List[str] = [heads]
    k = 0
    for w in weeks:
        cells.append(f'<div class="cal-week" style="--k:{k}">Week<b>{w + 1}</b></div>')
        for dow in range(7):
            day = w * 7 + dow
            date = start + datetime.timedelta(days=day)
            lanes, gap = [], False
            for stype, cls, ic, label in _LANES:
                need = needed.get((day, stype), 0)
                people = sorted(assigned.get((day, stype), []),
                                key=lambda eid: emp_map[eid].name if eid in emp_map else "")
                chips = []
                for eid in people:
                    e = emp_map.get(eid)
                    if e is None:
                        continue
                    hue = hues.get(eid, "#A9BADB")
                    state = ""
                    if day in e.days_off_requests:
                        state = " viol"
                    elif not e.prefers(stype):
                        state = " offpref"
                    if highlight:
                        state += " hl" if eid in highlight else " dim"
                    title = f"{e.name} (#{e.id})" + (" — requested this day off" if day in e.days_off_requests else "")
                    if not e.prefers(stype):
                        title += f" — prefers {e.preferred_shift.value}"
                    chips.append(
                        f'<div class="person{state}" style="--h:{hue}" title="{escape(title)}">'
                        f'{avatar(e, hue)}<span>{escape(e.name)}</span></div>'
                    )
                missing = max(0, need - len(people))
                if missing:
                    gap = True
                    chips.append(
                        f'<div class="person empty">{icon("person_add")}'
                        f'<span>{missing} open slot{"s" if missing > 1 else ""}</span></div>'
                    )
                if need == 0 and not people:
                    chips.append('<div class="person" style="opacity:.35"><span>—</span></div>')
                lanes.append(
                    f'<div class="lane {cls}"><div class="lane-h">{icon(ic)}{label}</div>{"".join(chips)}</div>'
                )
            classes = "day" + (" gap" if gap else "") + (" weekend" if date.weekday() >= 5 else "")
            cells.append(f"""
            <div class="{classes}" style="--k:{k}">
              <div class="day-top">
                <div class="day-num">{date.day}<small>{date.strftime("%b · %a")}</small></div>
                <span class="day-dot" title="{"Has open slots" if gap else "Fully staffed"}"></span>
              </div>
              {"".join(lanes)}
            </div>""")
            k += 1

    legend = """
    <div class="legend">
      <span><i style="background:rgba(34,211,238,.6)"></i>Opening 06:00–14:00</span>
      <span><i style="background:rgba(167,139,250,.55)"></i>Closing 14:00–22:00</span>
      <span><i style="background:rgba(251,113,133,.6)"></i>Worked a requested day off</span>
      <span><i style="border:1px dashed #FBBF24;background:rgba(251,191,36,.15)"></i>Unfilled slot</span>
      <span><i style="box-shadow:inset 0 0 0 1px rgba(251,191,36,.7)"></i>Not their preferred shift</span>
    </div>"""
    return f'<div class="cal-wrap"><div class="cal">{"".join(cells)}</div></div>{legend}'


def build_roster_df(
    schedule:  Schedule,
    slots:     List[ShiftSlot],
    employees: List[Employee],
    start:     datetime.date,
) -> pd.DataFrame:
    """Flat (date × shift) table of assigned names — used for CSV export."""
    emp_map = {e.id: e for e in employees}
    needed, assigned = _index(schedule, slots)
    rows = []
    for day in range(ROSTER_DAYS):
        row = {"Date": (start + datetime.timedelta(days=day)).isoformat()}
        for stype, _, _, label in _LANES:
            names = sorted(emp_map[eid].name for eid in assigned.get((day, stype), []) if eid in emp_map)
            missing = max(0, needed.get((day, stype), 0) - len(names))
            names += ["UNFILLED"] * missing
            row[label] = "; ".join(names) or "—"
        rows.append(row)
    return pd.DataFrame(rows).set_index("Date")


def hours_by_employee(schedule: Schedule, slots: List[ShiftSlot]) -> Dict[int, int]:
    """Assigned hours keyed by employee id."""
    valid = {s.id for s in slots}
    out: Dict[int, int] = defaultdict(int)
    for sid, eid in schedule.assignments.items():
        if sid in valid:
            out[eid] += SHIFT_DURATION
    return out
