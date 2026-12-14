"""
views/run_tab.py — "Roster" tab: run the solver, show metrics + calendar.
"""
import datetime
from html import escape
from typing import List

import streamlit as st

from config import STATE_RUN, SolverConfig
from scheduler.models import Employee, ShiftSlot
from services import run_solver
from ui.components import (
    avatar, bar_row, count_up, empty_state, hue_map, loading, render,
    ring_card, section, stat_card, status_banner, violation_grid,
)
from ui.roster import build_roster_df, hours_by_employee, roster_calendar

_WEEK_OPTS = ["All", "Week 1", "Week 2", "Week 3", "Week 4"]


def render_run_tab(
    employees:  List[Employee],
    slots:      List[ShiftSlot],
    start_date: datetime.date,
    solver_cfg: SolverConfig,
    run_btn:    bool,
) -> None:
    # ── Trigger ───────────────────────────────────────────────────────────────
    if run_btn:
        placeholder = st.empty()
        render(loading(f"Searching with {solver_cfg.label}…"), placeholder)
        st.session_state[STATE_RUN] = run_solver(slots, employees, solver_cfg)
        placeholder.empty()

    if STATE_RUN not in st.session_state:
        render(empty_state(
            "auto_awesome",
            "Ready when you are",
            "Pick a scenario and tune the solver in the sidebar, then hit "
            "<b>Generate roster</b> to build a 28-day schedule.",
            steps=["Choose staff &amp; demand", "Toggle heuristics", "Generate roster"],
        ))
        return

    sched, stats, report = st.session_state[STATE_RUN]
    hues = hue_map(employees)

    # ── Status banner ─────────────────────────────────────────────────────────
    sv_list    = report.get("structured_violations", [])
    hard_count = len(report["violations"])
    soft_count = sum(1 for sv in sv_list if sv["type"] == "Day-Off Ignored")
    pref_miss  = sum(1 for sv in sv_list if sv["type"] == "Shift Preference Missed")
    if report["valid"] and soft_count == 0 and pref_miss == 0:
        render(status_banner("", "verified", "Perfect roster",
                             "Every hard constraint, day-off request and preferred shift is satisfied."))
    elif report["valid"]:
        parts = []
        if soft_count:
            parts.append(f"{soft_count} day-off request(s) could not be honoured")
        if pref_miss:
            floor = stats.get("shift_mismatch_floor")
            note = (" — the fewest possible with this crew" if floor is not None and pref_miss <= floor
                    else "")
            parts.append(f"{pref_miss} shift(s) went to someone who prefers the other shift{note}")
        render(status_banner("warn", "rule", "Valid roster with trade-offs",
                             "All hard constraints hold, but " + " and ".join(parts) + "."))
    else:
        render(status_banner("bad", "gpp_maybe", f"{hard_count} hard constraint violation(s)",
                             "Review the issues below — the roster is not deployable as-is."))
    if stats.get("timed_out"):
        render(status_banner("warn", "timer_off", "Time limit reached",
                             "Showing the best partial solution found before the cut-off."))

    # ── Metrics ───────────────────────────────────────────────────────────────
    cov, pref = report["coverage_pct"], report["requests_honored_pct"]
    cov_c  = "var(--accent)" if cov >= 99.9 else "var(--warn)"
    pref_c = "var(--navy)"  if pref >= 90   else "var(--rose)"
    render(section("monitoring", "Performance", f"{stats['method']}"))
    spref   = report.get("shift_pref_pct", 100.0)
    spref_c = "var(--teal)" if spref >= 90 else "var(--warn)"
    spref_big = (f"{report['shift_pref_matched']} / {report['shift_pref_shifts']} shifts"
                 if report.get("shift_pref_shifts") else "No preferences set")
    render(f"""
    <div class="metrics m3">
      {ring_card(cov, "Coverage", f"{report['assigned_slots']} / {report['total_slots']} slots",
                 "Shift positions filled", cov_c, 0)}
      {ring_card(pref, "Day-off requests", f"{report['requests_honored']} / {report['day_off_requests']} requests",
                 "Requested days kept free", pref_c, 1)}
      {ring_card(spref, "Preferred shift", spref_big,
                 "Shifts matching the employee's preferred time", spref_c, 2)}
      {stat_card("account_tree", "Nodes explored", count_up(stats["nodes_explored"]),
                 "search effort", "var(--accent-2)", 3)}
      {stat_card("bolt", "Runtime", f"{stats['elapsed_sec']:.3f}<small>s</small>",
                 "timed out" if stats.get("timed_out") else "completed", "var(--navy)", 4)}
      {stat_card("rule", "Hard violations", count_up(hard_count),
                 "must be zero", "var(--rose)" if hard_count else "var(--teal)", 5)}
      {stat_card("event_busy", "Soft violations", count_up(soft_count + pref_miss),
                 f"{soft_count} day-off · {pref_miss} shift pref",
                 "var(--warn)" if soft_count + pref_miss else "var(--teal)", 6)}
    </div>""")

    if sv_list:
        with st.expander(f"Issues ({len(sv_list)})", icon=":material/report:", expanded=hard_count > 0):
            render(violation_grid(sv_list, start_date))

    # ── Calendar ──────────────────────────────────────────────────────────────
    render(section("calendar_month", "Roster", "Hover a day for details · names glow when highlighted"))
    c1, c2 = st.columns([2, 3], vertical_alignment="bottom")
    with c1:
        week = st.segmented_control("Weeks", _WEEK_OPTS, default="All", key="roster_week") or "All"
    with c2:
        name_to_id = {e.name: e.id for e in employees}
        picked = st.multiselect("Highlight employees", list(name_to_id),
                                placeholder="Everyone", key="roster_hl")

    weeks = range(4) if week == "All" else [int(week.split()[1]) - 1]
    highlight = {name_to_id[n] for n in picked} or None
    render(roster_calendar(sched, slots, employees, hues, start_date, weeks, highlight))

    # ── Workload ──────────────────────────────────────────────────────────────
    render(section("balance", "Workload balance", "assigned hours vs 4-week contract (marker)"))
    hours = hours_by_employee(sched, slots)
    peak = max([e.contracted_hours_total() for e in employees] + list(hours.values()) + [1])
    rows = []
    for k, e in enumerate(sorted(employees, key=lambda x: -hours.get(x.id, 0))):
        h, total = hours.get(e.id, 0), e.contracted_hours_total()
        over = h > total
        rows.append(bar_row(
            f"{avatar(e, hues[e.id])}<span>{escape(e.name)}</span>",
            h / peak, f"<b>{h}h</b> / {total}h", k,
            c1="var(--rose)" if over else hues[e.id],
            c2="#F07A93" if over else hues[e.id],
            cap=total / peak,
        ))
    render(f'<div class="card panel" style="--k:0"><div class="bars">{"".join(rows)}</div></div>')

    st.write("")
    st.download_button(
        "Download roster CSV",
        data=build_roster_df(sched, slots, employees, start_date).to_csv(),
        file_name=f"roster_{solver_cfg.method_name.lower()}.csv",
        mime="text/csv",
        icon=":material/download:",
    )
