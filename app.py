"""
app.py — Sentinel Scheduler  |  Streamlit entry point.

Responsibilities:
  - Page config + design-system injection
  - Employee source: the internal SQLite database (default) or demo data
  - Sidebar: scenario params, solver config, run button, last-result preview
  - Scenario state reset when parameters or the roster of employees change
  - Hero banner + tab dispatch to the view modules
"""
import datetime
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).parent))

from config import (
    SOURCE_DB, SOURCE_DEMO, STATE_CMP, STATE_CUSTOM, STATE_RUN, STATE_SCENE, SolverConfig,
)
from data.database import list_employees
from data.generator import generate_employees, generate_shift_slots
from ui.components import brand, empty_state, hero, render, side_label, side_result
from ui.styles import inject_css
from views.compare_tab import render_compare_tab
from views.employees_tab import render_employees_tab
from views.run_tab import render_run_tab


st.set_page_config(
    page_title="Sentinel Scheduler",
    page_icon=":material/smart_toy:",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_css()


@st.cache_data(show_spinner=False)
def get_demo_employees(n: int, seed: int):
    return generate_employees(n, seed=seed, with_preferences=True)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    render(brand())

    render(side_label("database", "Crew source"))
    source = st.segmented_control(
        "Employees from", [SOURCE_DB, SOURCE_DEMO], default=SOURCE_DB, key="sc_source",
        help="Database = the employees you saved yourself · Demo = generated sample crew",
    ) or SOURCE_DB

    if source == SOURCE_DEMO:
        n_employees = st.segmented_control(
            "Demo crew size", [5, 10, 15], default=10, key="sc_emp",
        ) or 10
        if st.session_state.get(STATE_CUSTOM) is not None:
            st.caption(f"Active: **{len(st.session_state[STATE_CUSTOM])}** employees (customised)")

    st.divider()
    render(side_label("tune", "Scenario"))
    demand = st.segmented_control(
        "Demand level", ["low", "medium", "high"], default="medium", key="sc_demand",
        format_func=str.title,
        help="Staff required per shift — low≈1, medium≈2, high≈3",
    ) or "medium"
    start_date = st.date_input(
        "Roster start date", value=datetime.date.today(),
        help="Day 1 of the 4-week schedule",
    )

    st.divider()
    render(side_label("memory", "Solver core"))
    use_csp = st.toggle("CSP backtracking", value=True, help="Off = greedy baseline only")
    use_fc  = st.toggle("Forward checking", value=True, disabled=not use_csp,
                        help="Prune domains after each assignment")
    use_deg = st.toggle("Degree heuristic", value=True, disabled=not use_csp,
                        help="Break MRV ties by shared-day peer count")
    time_limit = st.slider("Time limit (s)", 5, 60, 30, disabled=not use_csp)

    solver_cfg = SolverConfig(
        use_csp=use_csp, use_fc=use_fc, use_deg=use_deg, time_limit=float(time_limit)
    )

    st.write("")
    # Filled once employees are known (the button is disabled with no crew)
    run_box = st.empty()

    # Filled at the end of the script so it reflects a run made on this rerun
    last_result_box = st.container()


# ── Data ──────────────────────────────────────────────────────────────────────
if source == SOURCE_DB:
    employees = list_employees()
else:
    employees = get_demo_employees(n_employees, 42)
    if st.session_state.get(STATE_CUSTOM) is not None:
        employees = st.session_state[STATE_CUSTOM]

# Any change to source, demand or the crew itself invalidates earlier results
_crew_sig = tuple((e.id, e.name, e.contracted_hours_per_week, tuple(e.days_off_requests))
                  for e in employees)
_scene_key = (source, demand, _crew_sig if source == SOURCE_DB else n_employees)
if st.session_state.get(STATE_SCENE) != _scene_key:
    prev = st.session_state.get(STATE_SCENE)
    st.session_state[STATE_SCENE] = _scene_key
    st.session_state.pop(STATE_RUN, None)
    st.session_state.pop(STATE_CMP, None)
    # Demo customisations only survive while the demo crew size stays the same
    if prev is None or prev[0] != source or (source == SOURCE_DEMO and prev[2] != n_employees):
        st.session_state.pop(STATE_CUSTOM, None)
        if source == SOURCE_DEMO:
            employees = get_demo_employees(n_employees, 42)

slots = generate_shift_slots(employees, demand=demand, seed=42) if employees else []

with run_box:
    run_btn = st.button("Generate roster", type="primary", icon=":material/play_arrow:",
                        use_container_width=True, disabled=not employees)


# ── Hero ──────────────────────────────────────────────────────────────────────
render(hero(
    len(employees), len(slots), demand, solver_cfg.label,
    fc=use_fc if use_csp else None,
    deg=use_deg if use_csp else None,
))


# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_run, tab_cmp, tab_emp = st.tabs([
    ":material/calendar_month: Roster",
    ":material/leaderboard: Compare methods",
    ":material/precision_manufacturing: Crew",
])

_no_crew = empty_state(
    "smart_toy",
    "No crew in the database",
    "Open the <b>Crew</b> tab and add your employees. They're saved to the internal "
    "database and will be here next time you start the app.",
    steps=["Open Crew tab", "Add employees", "Generate roster"],
)

with tab_run:
    if employees:
        render_run_tab(employees, slots, start_date, solver_cfg, run_btn)
    else:
        render(_no_crew)

with tab_cmp:
    if employees:
        render_compare_tab(employees, slots, time_limit)
    else:
        render(_no_crew)

with tab_emp:
    render_employees_tab(employees, slots, start_date, source)


# ── Sidebar: last result ──────────────────────────────────────────────────────
if STATE_RUN in st.session_state:
    _, run_stats, run_report = st.session_state[STATE_RUN]
    with last_result_box:
        st.divider()
        render(side_label("history", "Last result"))
        render(side_result([
            ("Coverage",   f"{run_report['coverage_pct']:.1f}%"),
            ("Preference", f"{run_report['requests_honored_pct']:.1f}%"),
            ("Method",     run_stats["method"][:18]),
            ("Time",       f"{run_stats['elapsed_sec']:.3f}s"),
        ]))
