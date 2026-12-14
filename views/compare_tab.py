"""
views/compare_tab.py — "Compare methods" tab: benchmark all four solver
variants on the same scenario and visualise them as animated bar races.
"""
from typing import List

import pandas as pd
import streamlit as st

from config import STATE_CMP, SolverConfig
from scheduler.models import Employee, ShiftSlot
from services import run_solver
from ui.components import bar_row, icon, loading, render, section

_CONFIGS = [
    ("Greedy",          SolverConfig(use_csp=False, use_fc=False, use_deg=False)),
    ("CSP · FC + Deg",  SolverConfig(use_csp=True,  use_fc=True,  use_deg=True)),
    ("CSP · Deg only",  SolverConfig(use_csp=True,  use_fc=False, use_deg=True)),
    ("CSP · FC only",   SolverConfig(use_csp=True,  use_fc=True,  use_deg=False)),
]

_METHOD_COLORS = {
    "Greedy":         ("#475569", "#64748B"),   # gunmetal
    "CSP · FC + Deg": ("#0891B2", "#22D3EE"),   # sentinel cyan
    "CSP · Deg only": ("#7C5CE0", "#A78BFA"),   # plasma violet
    "CSP · FC only":  ("#0D9488", "#5EEAD4"),   # circuit teal
}

# (column, title, unit, higher_is_better, formatter)
_METRICS = [
    ("Coverage %",     "Coverage",          "higher is better", True,  lambda v: f"{v:.1f}%"),
    ("Preference %",   "Day-offs honoured", "higher is better", True,  lambda v: f"{v:.1f}%"),
    ("Shift pref %",   "Preferred shift",   "higher is better", True,  lambda v: f"{v:.1f}%"),
    ("Nodes explored", "Nodes explored",    "lower is better",  False, lambda v: f"{int(v):,}"),
    ("Time (s)",       "Execution time",    "lower is better",  False, lambda v: f"{v:.3f}s"),
]


def _race(df: pd.DataFrame, col: str, title: str, hint: str, higher: bool, fmt, k0: int) -> str:
    vals = df[col].astype(float)
    best = vals.max() if higher else vals.min()
    peak = vals.max() or 1.0
    rows = []
    for k, (method, v) in enumerate(vals.items()):
        c1, c2 = _METHOD_COLORS.get(method, ("#0891B2", "#22D3EE"))
        is_best = v == best
        name = (icon("emoji_events", "trophy") if is_best else "") + f"<span>{method}</span>"
        # Keep a visible sliver for zero values so every bar animates
        rows.append(bar_row(name, max(v / peak, 0.02), f"<b>{fmt(v)}</b>", k0 + k,
                            c1=c1, c2=c2, cls="best" if is_best else ""))
    return f"""
    <div class="card race" style="--k:{k0 // 4}">
      <div class="race-h"><b>{title}</b><small>{hint}</small></div>
      <div class="bars">{"".join(rows)}</div>
    </div>"""


def _winner(df: pd.DataFrame) -> str:
    ranked = df.sort_values(
        ["Coverage %", "Preference %", "Shift pref %", "Time (s)"], ascending=[False, False, False, True]
    )
    name, row = ranked.index[0], ranked.iloc[0]
    return f"""
    <div class="card winner" style="--k:0">
      <div class="winner-medal">{icon("military_tech")}</div>
      <div>
        <div class="lbl">Best overall</div>
        <div class="big">{name}</div>
        <div class="sub">{row["Coverage %"]:.1f}% coverage · {row["Preference %"]:.1f}% day-offs ·
        {row["Shift pref %"]:.1f}% preferred shift ·
        {int(row["Nodes explored"]):,} nodes · {row["Time (s)"]:.3f}s</div>
      </div>
    </div>"""


def render_compare_tab(
    employees:  List[Employee],
    slots:      List[ShiftSlot],
    time_limit: float,
) -> None:
    render(section("leaderboard", "Head-to-head",
                   "all four solver variants on the same scenario"))

    c1, c2 = st.columns([1, 3], vertical_alignment="center")
    with c1:
        go = st.button("Run all 4 methods", type="primary", icon=":material/rocket_launch:",
                       use_container_width=True)
    with c2:
        st.caption("Isolates the contribution of forward checking and the degree heuristic "
                   f"against a greedy baseline. CSP runs are capped at {int(time_limit)}s each.")

    if go:
        box = st.empty()
        results = []
        for i, (lbl, base_cfg) in enumerate(_CONFIGS):
            render(loading(f"Running {lbl} ({i + 1}/{len(_CONFIGS)})…"), box)
            cfg = SolverConfig(base_cfg.use_csp, base_cfg.use_fc, base_cfg.use_deg, float(time_limit))
            _, stats, report = run_solver(slots, employees, cfg)
            results.append({
                "Method":         lbl,
                "Coverage %":     round(report["coverage_pct"], 1),
                "Preference %":   round(report["requests_honored_pct"], 1),
                "Shift pref %":   round(report["shift_pref_pct"], 1),
                "Nodes explored": stats["nodes_explored"],
                "Time (s)":       round(stats["elapsed_sec"], 4),
                "Valid":          "Yes" if report["valid"] else "No",
                "Timed out":      "Yes" if stats.get("timed_out") else "No",
            })
        box.empty()
        st.session_state[STATE_CMP] = results

    if STATE_CMP not in st.session_state:
        render(f"""
        <div class="empty" style="padding:2.4rem 1.5rem">
          <div class="empty-art"><div class="orb"></div><div class="core">{icon("leaderboard")}</div></div>
          <h4>No benchmark yet</h4>
          <p>Run all four methods to see coverage, day-off and shift preferences, search effort
          and runtime side by side.</p>
        </div>""")
        return

    df = pd.DataFrame(st.session_state[STATE_CMP]).set_index("Method")

    render(_winner(df))
    races = "".join(
        _race(df, col, title, hint, higher, fmt, i * 4)
        for i, (col, title, hint, higher, fmt) in enumerate(_METRICS)
    )
    render(f'<div class="race-grid">{races}</div>')

    st.write("")
    with st.expander("Raw numbers", icon=":material/table_chart:"):
        st.dataframe(df, width="stretch")
    st.download_button(
        "Download comparison CSV", data=df.to_csv(), file_name="comparison.csv",
        mime="text/csv", icon=":material/download:",
    )
