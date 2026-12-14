"""
ui/components.py — Reusable, animated HTML building blocks.

Every builder returns an HTML string; `render()` pushes it to Streamlit.
User-supplied text (employee names) is always escaped.
"""
import datetime
from html import escape
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import streamlit as st

from scheduler.models import Employee

# Distinct, dark-UI friendly hues used for employee avatars
# Cyan ↔ violet ↔ signal family, all light enough for dark initials
AVATAR_HUES: List[str] = [
    "#67E8F9", "#C4B5FD", "#5EEAD4", "#A5B4FC", "#7DD3FC",
    "#F0ABFC", "#86EFAC", "#93C5FD", "#FDE68A", "#99F6E4",
    "#D8B4FE", "#BAE6FD", "#FCA5A5", "#A7F3D0", "#E9D5FF",
]


# ── Core helpers ──────────────────────────────────────────────────────────────

def render(html: str, target=None) -> None:
    """
    Render an HTML snippet. Lines are stripped and joined so Markdown never
    mistakes indented HTML for a code block or breaks on blank lines.
    """
    squashed = " ".join(line.strip() for line in html.splitlines() if line.strip())
    (target or st).markdown(squashed, unsafe_allow_html=True)


def icon(name: str, cls: str = "") -> str:
    return f'<span class="ms {cls}">{name}</span>'


def hue_map(employees: Sequence[Employee]) -> Dict[int, str]:
    """Stable colour per employee (by list position)."""
    return {e.id: AVATAR_HUES[i % len(AVATAR_HUES)] for i, e in enumerate(employees)}


def initials(name: str) -> str:
    parts = name.split()
    return escape((parts[0][0] + (parts[1][0] if len(parts) > 1 else "")).upper()) if parts else "?"


def day_label(day_0: int, start: datetime.date) -> str:
    """'Mon 27 Oct' for a 0-indexed roster day."""
    return (start + datetime.timedelta(days=day_0)).strftime("%a %d %b")


def count_up(value: float, decimals: int = 0, suffix: str = "") -> str:
    """
    A number that animates from 0 to `value` (CSS @property counter).
    The real value is kept in a screen-reader span for accessibility.
    """
    if decimals:
        to = int(round(value * 10))
        num = f'<span class="cu1" style="--to:{to}" aria-hidden="true"></span>'
    else:
        num = f'<span class="cu" style="--to:{int(round(value))}" aria-hidden="true"></span>'
    sr = f"{value:.{decimals}f}{suffix}"
    suf = f"<small>{suffix}</small>" if suffix else ""
    return f'{num}{suf}<span class="sr">{sr}</span>'


# ── Sidebar ───────────────────────────────────────────────────────────────────

def brand() -> str:
    return """
    <div class="brand">
      <div class="brand-logo" aria-hidden="true">
        <span class="bot-antenna"></span>
        <div class="bot-head"><span class="bot-eye"></span><span class="bot-eye"></span></div>
      </div>
      <div>
        <div class="brand-name">Sentinel<br><span>Scheduler</span></div>
        <div class="brand-tag">// AI shift rostering · CSP</div>
      </div>
    </div>"""


def side_label(icon_name: str, text: str) -> str:
    return f'<div class="side-label">{icon(icon_name)}{text}</div>'


def side_result(rows: Iterable[Tuple[str, str]]) -> str:
    inner = "".join(f'<div class="side-row"><span>{k}</span><span>{v}</span></div>' for k, v in rows)
    return f'<div class="side-result">{inner}</div>'


# ── Page furniture ────────────────────────────────────────────────────────────

def _hero_viz() -> str:
    """Decorative sentinel robot: blinking beacon, scanning visor eye, talking grille."""
    return """
    <div class="hero-viz" aria-hidden="true">
      <span class="hv-antenna"></span>
      <div class="hv-head">
        <div class="hv-visor"><span class="hv-eye"></span></div>
        <div class="hv-grille"><i></i><i></i><i></i><i></i><i></i></div>
      </div>
      <div class="hv-neck"></div>
      <div class="hv-base"></div>
    </div>"""


def hero(n_emp: int, n_slots: int, demand: str, method: str, fc: Optional[bool], deg: Optional[bool]) -> str:
    def chip(k: int, ic: str, text: str, color: str = "var(--accent-2)", cls: str = "") -> str:
        return f'<span class="chip {cls}" style="--k:{k};--c:{color}">{icon(ic)}{text}</span>'

    chips = [
        chip(0, "group", f"{n_emp} employees", "var(--accent-2)"),
        chip(1, "event_available", f"{n_slots} shift slots", "var(--navy)"),
        chip(2, "local_fire_department", f"{escape(demand.title())} demand", "var(--accent-2)"),
        chip(3, "psychology", escape(method), "var(--navy)"),
    ]
    if fc is not None:
        chips.append(chip(4, "bolt" if fc else "block", "Forward checking", "var(--teal)", "on" if fc else "off"))
    if deg is not None:
        chips.append(chip(5, "hub" if deg else "block", "Degree heuristic", "var(--teal)", "on" if deg else "off"))

    return f"""
    <div class="hero">
      <div class="hero-blob b1"></div><div class="hero-blob b2"></div><div class="hero-blob b3"></div>
      <div class="hero-grid"></div>
      <div class="hero-row">
        <div>
          <span class="hero-kicker"><span class="live-dot"></span>SENTINEL ONLINE · 4-week roster · Opening &amp; Closing shifts</span>
          <h1>Sentinel Scheduler<br><span class="grad-text">rosters, computed.</span></h1>
          <p class="hero-sub">A constraint-satisfaction engine (MRV, degree heuristic, forward checking) builds a
          conflict-free roster for your crew that honours contracts, day-off requests and preferred shifts.</p>
          <div class="hero-chips">{"".join(chips)}</div>
        </div>
        {_hero_viz()}
      </div>
    </div>"""


def section(icon_name: str, title: str, hint: str = "") -> str:
    hint_html = f'<span class="sec-hint">{hint}</span>' if hint else ""
    return f"""
    <div class="sec">
      <div class="sec-title"><div class="sec-icon">{icon(icon_name)}</div><h3>{title}</h3></div>
      {hint_html}
    </div>"""


def status_banner(kind: str, icon_name: str, title: str, body: str) -> str:
    return f"""
    <div class="status {kind}">
      <div class="status-icon">{icon(icon_name)}</div>
      <div><b>{title}</b><small>{body}</small></div>
    </div>"""


def empty_state(icon_name: str, title: str, body: str, steps: Sequence[str] = ()) -> str:
    steps_html = "".join(
        f'<div class="step" style="--k:{i}"><b>{i + 1}</b>{s}</div>' for i, s in enumerate(steps)
    )
    return f"""
    <div class="empty">
      <div class="empty-art"><div class="orb"></div><div class="core">{icon(icon_name)}</div></div>
      <h4>{title}</h4>
      <p>{body}</p>
      <div class="steps">{steps_html}</div>
    </div>"""


def loading(title: str) -> str:
    cells = "".join(f'<div class="skel" style="--k:{i}"></div>' for i in range(14))
    return f"""
    <div class="loading">
      <div class="loading-h"><div class="spinner"></div>{title}</div>
      <div class="skel-grid">{cells}</div>
    </div>"""


# ── Metric cards ──────────────────────────────────────────────────────────────

_CIRC = 326.73  # 2π·52


def ring_card(pct: float, label: str, big: str, sub: str, color: str, k: int = 0) -> str:
    pct = max(0.0, min(100.0, pct))
    offset = _CIRC * (1 - pct / 100)
    return f"""
    <div class="card ring-card" style="--c:{color};--k:{k}">
      <div class="ring">
        <svg viewBox="0 0 120 120">
          <circle class="track" cx="60" cy="60" r="52" fill="none" stroke-width="10"></circle>
          <circle class="bar" cx="60" cy="60" r="52" fill="none" stroke-width="10"
            style="--circ:{_CIRC};stroke-dasharray:{_CIRC};stroke-dashoffset:{offset:.2f}"></circle>
        </svg>
        <div class="ring-val"><div class="num">{count_up(pct, 1, "%")}</div></div>
      </div>
      <div class="ring-meta">
        <div class="lbl">{label}</div>
        <div class="big">{big}</div>
        <div class="sub">{sub}</div>
      </div>
    </div>"""


def stat_card(icon_name: str, label: str, value_html: str, sub: str, color: str, k: int = 0) -> str:
    return f"""
    <div class="card stat" style="--c:{color};--k:{k}">
      <div class="stat-icon">{icon(icon_name)}</div>
      <div>
        <div class="lbl">{label}</div>
        <div class="val">{value_html}</div>
        <div class="sub">{sub}</div>
      </div>
    </div>"""


# ── Violations ────────────────────────────────────────────────────────────────

_VIOL_ICONS = {
    "Double Booking":  "content_copy",
    "Slot Unassigned": "person_off",
    "Hours Exceeded":  "hourglass_top",
    "Day-Off Ignored": "event_busy",
    "Shift Preference Missed": "swap_horiz",
}
_SOFT_TYPES = {"Day-Off Ignored", "Shift Preference Missed"}


def pref_badge(e: Employee) -> str:
    """Small chip showing the employee's preferred working time."""
    if e.preferred_shift is None:
        return f'<span class="pref any">{icon("swap_horiz")}Any shift</span>'
    if e.preferred_shift.value == "opening":
        return f'<span class="pref open">{icon("wb_sunny")}Prefers opening</span>'
    return f'<span class="pref close">{icon("dark_mode")}Prefers closing</span>'



def violation_grid(sv_list: List[dict], start: datetime.date) -> str:
    cards = []
    for k, sv in enumerate(sv_list):
        parts = []
        if sv.get("employee"):
            parts.append(escape(str(sv["employee"])))
        if sv.get("day") is not None:
            parts.append(day_label(sv["day"], start))
        if sv.get("shift1"):
            parts.append(escape(sv["shift1"].split(" (")[0]))
        main = " · ".join(parts) or "Schedule"
        extra = ""
        if sv.get("assigned_h") is not None:
            extra = f' — {sv["assigned_h"]}h vs {sv["contracted_h"]}h contracted (+{sv["over_by_h"]}h)'
        soft = " soft" if sv["type"] in _SOFT_TYPES else ""
        cards.append(f"""
        <div class="viol{soft}" style="--k:{min(k, 20)}">
          <div class="viol-type">{icon(_VIOL_ICONS.get(sv["type"], "error"))}{escape(sv["type"])}</div>
          <div class="viol-main">{main}</div>
          <div class="viol-detail">{escape(sv["detail"])}{escape(extra)}</div>
        </div>""")
    return f'<div class="viol-grid">{"".join(cards)}</div>'


# ── Bars ──────────────────────────────────────────────────────────────────────

def bar_row(
    name_html: str, frac: float, value_html: str, k: int,
    c1: str = "var(--accent)", c2: str = "var(--accent-2)",
    cap: Optional[float] = None, cls: str = "",
) -> str:
    w = max(0.0, min(1.0, frac)) * 100
    cap_html = f'<div class="bar-cap" style="--cap:{min(cap, 1) * 100:.1f}%"></div>' if cap is not None else ""
    return f"""
    <div class="bar-row {cls}" style="--k:{k}">
      <div class="bar-name">{name_html}</div>
      <div class="bar-track"><div class="bar-fill" style="--w:{w:.1f}%;--c1:{c1};--c2:{c2}"></div>{cap_html}</div>
      <div class="bar-val">{value_html}</div>
    </div>"""


def avatar(e: Employee, hue: str) -> str:
    return f'<span class="av" style="--h:{hue}">{initials(e.name)}</span>'


# ── Employee card ─────────────────────────────────────────────────────────────

def emp_card(
    e: Employee, hue: str, start: datetime.date, k: int,
    assigned_h: Optional[int] = None,
) -> str:
    tags = "".join(
        f'<span class="tag" style="--j:{j}">{icon("event_busy")}{day_label(d, start)}</span>'
        for j, d in enumerate(e.days_off_requests)
    ) or '<span class="emp-id">No day-off requests</span>'

    total = e.contracted_hours_total()
    load = ""
    if assigned_h is not None:
        frac = assigned_h / total if total else 0
        c1, c2 = ("var(--rose)", "#F07A93") if assigned_h > total else (hue, hue)
        load = f"""
        <div>
          <div class="emp-load"><span>Workload</span><b>{assigned_h}h / {total}h</b></div>
          <div class="bar-track"><div class="bar-fill" style="--w:{min(frac, 1) * 100:.1f}%;--c1:{c1};--c2:{c2};--k:{k}"></div></div>
        </div>"""

    return f"""
    <div class="card emp" style="--h:{hue};--k:{min(k, 15)}">
      <div class="emp-top">
        <div class="emp-av">{initials(e.name)}</div>
        <div>
          <div class="emp-name">{escape(e.name)}</div>
          <div class="emp-id">#{e.id}</div>
          {pref_badge(e)}
        </div>
        <div class="emp-hours"><b>{e.contracted_hours_per_week}h</b><small>per week · max {total // 8} shifts</small></div>
      </div>
      <div class="tags">{tags}</div>
      {load}
    </div>"""
