"""
views/employees_tab.py — "Crew" tab: team cards, crew management,
dataset overview and per-employee timelines.

In Database mode every add / edit / remove is written to the internal
SQLite database (data/sentinel.db). In Demo mode changes live only in
the session.
"""
import datetime
import random
from collections import Counter
from html import escape
from typing import List, Optional

import streamlit as st

from config import ROSTER_DAYS, SHIFT_TIMES, SOURCE_DB, STATE_CUSTOM, STATE_RUN
from data import database as db
from scheduler.models import SHIFT_DURATION, Employee, ShiftSlot, ShiftType
from ui.components import (
    count_up, day_label, emp_card, hue_map, icon, render, section, stat_card,
)
from ui.roster import hours_by_employee

_HOUR_OPTS = [24, 32, 40]

# Preferred working time: widget option -> model value
_PREF_OPTS = ["opening", "closing", "none"]
_PREF_LABEL = {
    "opening": f"Opening · {SHIFT_TIMES['Opening']}",
    "closing": f"Closing · {SHIFT_TIMES['Closing']}",
    "none":    "No preference",
}
_PREF_HELP = ("The solver tries to give this employee their preferred shift. It's a soft "
              "constraint: covering every shift and honouring day-off requests come first.")


def _pref_to_model(opt: Optional[str]) -> Optional[ShiftType]:
    return ShiftType(opt) if opt in ("opening", "closing") else None


def _pref_to_opt(pref: Optional[ShiftType]) -> str:
    return pref.value if pref is not None else "none"


def _commit(employees: List[Employee]) -> None:
    """Demo mode: keep the edited crew in the session only."""
    st.session_state[STATE_CUSTOM] = employees
    st.session_state.pop(STATE_RUN, None)
    st.rerun()


def _saved(msg: str) -> None:
    """Database mode: the write already happened, just refresh."""
    st.session_state.pop(STATE_RUN, None)
    st.toast(msg, icon=":material/database:")
    st.rerun()


def _manage(employees: List[Employee], start: datetime.date, use_db: bool) -> None:
    day_fmt = lambda d: day_label(d - 1, start)
    col_add, col_edit, col_rem = st.columns(3)

    with col_add:
        with st.expander("Add employee", icon=":material/person_add:", expanded=use_db and not employees):
            with st.form("form_add_emp", clear_on_submit=True, border=False):
                name  = st.text_input("Name")
                hours = st.segmented_control("Contracted h/wk", _HOUR_OPTS, default=32)
                pref  = st.radio("Preferred working time", _PREF_OPTS, index=None,
                                 format_func=_PREF_LABEL.get, help=_PREF_HELP)
                days  = st.multiselect("Day-off requests", list(range(1, ROSTER_DAYS + 1)), format_func=day_fmt)
                if st.form_submit_button("Add employee", type="primary", use_container_width=True):
                    name = name.strip()
                    if not name:
                        st.error("Name cannot be empty.")
                    elif any(e.name.lower() == name.lower() for e in employees):
                        st.error(f"'{name}' already exists.")
                    elif pref is None:
                        st.error("Choose a preferred working time (Opening, Closing or No preference).")
                    elif use_db:
                        db.add_employee(name, hours or 32, [d - 1 for d in days],
                                        preferred_shift=_pref_to_model(pref))
                        _saved(f"{name} saved to the database")
                    else:
                        taken = {e.id for e in employees}
                        new_id = next(i for i in iter(lambda: random.randint(10_000_000, 99_999_999), None)
                                      if i not in taken)
                        _commit(list(employees) + [Employee(
                            id=new_id, name=name, contracted_hours_per_week=hours or 32,
                            days_off_requests=sorted(d - 1 for d in days),
                            preferred_shift=_pref_to_model(pref),
                        )])

    if not employees:
        return

    with col_edit:
        with st.expander("Edit employee", icon=":material/edit:"):
            sel = st.selectbox("Employee", [e.name for e in employees], key="edit_emp_sel")
            emp = next(e for e in employees if e.name == sel)
            new_name  = st.text_input("Name", value=emp.name, key=f"edit_name_{emp.id}")
            new_hours = st.segmented_control(
                "Contracted h/wk", _HOUR_OPTS, default=emp.contracted_hours_per_week,
                key=f"edit_hours_{emp.id}",
            ) or emp.contracted_hours_per_week
            new_pref = st.radio(
                "Preferred working time", _PREF_OPTS,
                index=_PREF_OPTS.index(_pref_to_opt(emp.preferred_shift)),
                format_func=_PREF_LABEL.get, help=_PREF_HELP, key=f"edit_pref_{emp.id}",
            )
            new_off = st.multiselect(
                "Day-off requests", list(range(1, ROSTER_DAYS + 1)),
                default=[d + 1 for d in emp.days_off_requests], format_func=day_fmt,
                key=f"edit_days_{emp.id}",
            )
            if st.button("Save changes", key="btn_save_edit", type="primary", use_container_width=True):
                stripped = new_name.strip()
                if not stripped:
                    st.error("Name cannot be empty.")
                elif any(e.name.lower() == stripped.lower() and e.id != emp.id for e in employees):
                    st.error(f"'{stripped}' is already taken.")
                else:
                    for k in (f"edit_name_{emp.id}", f"edit_hours_{emp.id}",
                              f"edit_days_{emp.id}", f"edit_pref_{emp.id}"):
                        st.session_state.pop(k, None)
                    if use_db:
                        db.update_employee(emp.id, stripped, new_hours, [d - 1 for d in new_off],
                                           preferred_shift=_pref_to_model(new_pref))
                        _saved(f"{stripped} updated")
                    updated = [
                        Employee(
                            id=e.id,
                            name=stripped if e.id == emp.id else e.name,
                            contracted_hours_per_week=new_hours if e.id == emp.id else e.contracted_hours_per_week,
                            days_off_requests=(sorted(d - 1 for d in new_off) if e.id == emp.id
                                               else list(e.days_off_requests)),
                            preferred_shift=(_pref_to_model(new_pref) if e.id == emp.id
                                             else e.preferred_shift),
                        )
                        for e in employees
                    ]
                    _commit(updated)

    with col_rem:
        with st.expander("Remove employee", icon=":material/person_remove:"):
            if len(employees) <= 1 and not use_db:
                st.warning("At least one employee is required.")
            else:
                rem = st.selectbox("Employee to remove", [e.name for e in employees], key="rem_emp_sel")
                confirm = st.checkbox(f"Yes, delete {rem}", key="rem_emp_confirm") if use_db else True
                if st.button("Remove", key="btn_rem_emp", use_container_width=True, disabled=not confirm):
                    if use_db:
                        target = next(e for e in employees if e.name == rem)
                        db.delete_employee(target.id)
                        st.session_state.pop("rem_emp_confirm", None)
                        _saved(f"{rem} removed from the database")
                    _commit([e for e in employees if e.name != rem])


def _overview(employees: List[Employee], slots: List[ShiftSlot]) -> str:
    # Slots by shift type
    tc = Counter(s.shift_type for s in slots)
    o, c = tc.get(ShiftType.OPENING, 0), tc.get(ShiftType.CLOSING, 0)
    tot = max(o + c, 1)
    pc = Counter(e.preferred_shift for e in employees)
    split = f"""
    <div class="card mini" style="--k:0;--c:var(--accent)">
      <div class="mini-h">Slots by shift</div>
      <div class="split">
        <div style="flex:{o};background:linear-gradient(90deg,var(--accent-deep),var(--accent))"></div>
        <div style="flex:{c};background:linear-gradient(90deg,var(--navy-2),var(--navy));animation-delay:.4s"></div>
      </div>
      <div class="split-legend">
        <span>{icon("wb_sunny")} Opening <b>{o}</b> · {o / tot:.0%}</span>
        <span>{icon("dark_mode")} Closing <b>{c}</b> · {c / tot:.0%}</span>
      </div>
      <div class="mini-h" style="margin:1rem 0 .5rem">Crew preference</div>
      <div class="split-legend">
        <span>{icon("wb_sunny")} Opening <b>{pc.get(ShiftType.OPENING, 0)}</b></span>
        <span>{icon("dark_mode")} Closing <b>{pc.get(ShiftType.CLOSING, 0)}</b></span>
        <span>{icon("swap_horiz")} Either <b>{pc.get(None, 0)}</b></span>
      </div>
    </div>"""

    # Contracted hours distribution
    hc = Counter(e.contracted_hours_per_week for e in employees)
    peak = max(hc.values() or [1])
    hbars = "".join(
        f"""<div class="bar-row" style="--k:{k};grid-template-columns:60px 1fr 30px">
              <div class="bar-name">{h}h/wk</div>
              <div class="bar-track"><div class="bar-fill" style="--w:{hc[h] / peak * 100:.0f}%;--c1:var(--accent);--c2:var(--navy)"></div></div>
              <div class="bar-val"><b>{hc[h]}</b></div>
            </div>"""
        for k, h in enumerate(sorted(hc))
    )
    hours = f"""
    <div class="card mini" style="--k:1;--c:var(--navy)">
      <div class="mini-h">Contracted hours</div>
      <div class="bars">{hbars}</div>
    </div>"""

    # Day-off request heat strip
    dc = Counter(d for e in employees for d in e.days_off_requests)
    dpeak = max(dc.values() or [1])
    cells = "".join(
        f'<div style="--k:{d};--a:{0.06 + 0.8 * dc.get(d, 0) / dpeak:.2f}" '
        f'title="Day {d + 1}: {dc.get(d, 0)} request(s)">{d + 1}</div>'
        for d in range(ROSTER_DAYS)
    )
    heat = f"""
    <div class="card mini" style="--k:2;--c:var(--rose)">
      <div class="mini-h">Day-off request density</div>
      <div class="heat">{cells}</div>
    </div>"""
    return f'<div class="mini-grid">{split}{hours}{heat}</div>'


def _timeline(emp: Employee, slots: List[ShiftSlot], sched, start: datetime.date) -> str:
    slot_map = {s.id: s for s in slots}
    worked = {}
    for sid, eid in sched.assignments.items():
        if eid == emp.id and sid in slot_map:
            s = slot_map[sid]
            worked[s.day] = s.shift_type
    req = set(emp.days_off_requests)
    cells = []
    for d in range(ROSTER_DAYS):
        date = start + datetime.timedelta(days=d)
        st_ = worked.get(d)
        cls = "open" if st_ == ShiftType.OPENING else "close" if st_ == ShiftType.CLOSING else ""
        ic = "wb_sunny" if st_ == ShiftType.OPENING else "dark_mode" if st_ == ShiftType.CLOSING else "remove"
        if d in req:
            cls += " req"
        if st_ is not None and not emp.prefers(st_):
            cls += " offpref"
        label = (f"{st_.value.title()} {SHIFT_TIMES[st_.value.title()]}" if st_ else "Off")
        if d in req:
            label += " · day-off requested"
        if st_ is not None and not emp.prefers(st_):
            label += f" · prefers {emp.preferred_shift.value}"
        cells.append(
            f'<div class="tl-day {cls}" style="--k:{d}" title="{day_label(d, start)} — {label}">'
            f'<div class="d">{date.strftime("%a")}</div><div class="n">{date.day}</div>{icon(ic)}</div>'
        )
    legend = """
    <div class="legend">
      <span><i style="background:rgba(34,211,238,.6)"></i>Opening</span>
      <span><i style="background:rgba(167,139,250,.55)"></i>Closing</span>
      <span><i style="box-shadow:inset 0 0 0 1px #34D399"></i>Requested off &amp; honoured</span>
      <span><i style="box-shadow:inset 0 0 0 2px #FB7185"></i>Requested off but scheduled</span>
      <span><i style="border:1px dashed #FBBF24"></i>Not their preferred shift</span>
    </div>"""
    return f'<div class="tl">{"".join(cells)}</div>{legend}'


def render_employees_tab(
    employees:  List[Employee],
    slots:      List[ShiftSlot],
    start_date: datetime.date,
    source:     str = SOURCE_DB,
) -> None:
    use_db = source == SOURCE_DB
    hues = hue_map(employees)
    run = st.session_state.get(STATE_RUN)
    hours = hours_by_employee(run[0], slots) if run else None

    render(section("precision_manufacturing", f"Crew manifest · {len(employees)} staff",
                   "saved to the internal database" if use_db
                   else "demo crew · changes are not saved"))

    if use_db:
        st.caption(f"Database file: `{db.DB_PATH.name}` · add, edit and remove employees below — "
                   "changes are saved immediately.")
    elif st.session_state.get(STATE_CUSTOM) is not None:
        c1, c2 = st.columns([3, 1], vertical_alignment="center")
        c1.caption("Using a custom employee list — it overrides the generated scenario.")
        if c2.button("Reset to generated", key="btn_reset_emp", icon=":material/restart_alt:",
                     use_container_width=True):
            st.session_state.pop(STATE_CUSTOM, None)
            st.session_state.pop(STATE_RUN, None)
            st.rerun()

    _manage(employees, start_date, use_db)
    st.write("")

    if not employees:
        return

    cards = "".join(
        emp_card(e, hues[e.id], start_date, k, hours.get(e.id, 0) if hours is not None else None)
        for k, e in enumerate(employees)
    )
    render(f'<div class="emp-grid">{cards}</div>')

    render(section("insights", "Dataset overview"))
    render(_overview(employees, slots))

    if not run:
        return

    sched = run[0]
    render(section("person_search", "Individual schedule"))
    selected = st.selectbox("Employee", [e.name for e in employees], key="indiv_sel",
                            label_visibility="collapsed")
    emp = next(e for e in employees if e.name == selected)
    h = hours.get(emp.id, 0)
    contracted = emp.contracted_hours_total()
    honoured = sum(1 for d in emp.days_off_requests
                   if not any(sched.assignments.get(s.id) == emp.id for s in slots if s.day == d))
    my_shifts = [s for s in slots if sched.assignments.get(s.id) == emp.id]
    on_pref   = sum(1 for s in my_shifts if emp.prefers(s.shift_type))
    pref_name = emp.preferred_shift.value.title() if emp.preferred_shift else "No preference"

    render(f"""
    <div class="metrics" style="margin-bottom:14px;grid-template-columns:repeat(auto-fit,minmax(220px,1fr))">
      {stat_card("work_history", "Shifts", count_up(h // SHIFT_DURATION), f"{escape(emp.name)}'s assignments", hues[emp.id], 0)}
      {stat_card("schedule", "Hours", count_up(h) + "<small>h</small>",
                 f"of {contracted}h contracted ({h - contracted:+}h)",
                 "var(--rose)" if h > contracted else "var(--teal)", 1)}
      {stat_card("beach_access", "Days off honoured", count_up(honoured) + f"<small>/{len(emp.days_off_requests)}</small>",
                 "requested days kept free", "var(--accent-2)", 2)}
      {stat_card("wb_sunny" if emp.preferred_shift != ShiftType.CLOSING else "dark_mode",
                 "Preferred shift", count_up(on_pref) + f"<small>/{len(my_shifts)}</small>",
                 f"{pref_name} · shifts on preference", "var(--navy)", 3)}
    </div>""")
    render(_timeline(emp, slots, sched, start_date))
