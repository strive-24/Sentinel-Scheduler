# Sentinel Scheduler — AI Shift Rostering: Code Documentation

Project by **Strive Mandigora**

---

## Project Overview

Sentinel Scheduler is a Streamlit web application that generates a 4-week (28-day) employee shift roster for a coffee shop with two daily shifts, **Opening (06:00–14:00)** and **Closing (14:00–22:00)**. Users enter their own employees, including each person's **preferred working time**, and they are stored in an internal SQLite database. Two AI solvers are implemented and compared side by side: a **CSP (Constraint Satisfaction Problem) backtracking solver** and a **greedy baseline**.

---

## Project Structure

```
AI_Shift_Rostering/
│
├── app.py                    # Streamlit entry point
├── config.py                 # App-wide constants, crew sources, SolverConfig dataclass
├── services.py               # Thin solver-dispatch layer
│
├── scheduler/                # Core AI scheduling logic
│   ├── models.py             # Data structures (Employee, ShiftSlot, Schedule, ShiftType)
│   ├── constraints.py        # Hard & soft constraint checks, mismatch lower bound
│   ├── heuristics.py         # MRV, degree, forward checking, value ordering
│   ├── csp_solver.py         # CSP backtracking solver with branch-and-bound
│   ├── greedy.py             # Greedy baseline solver
│   └── validator.py          # Post-solve schedule validator and metrics
│
├── data/
│   ├── database.py           # SQLite employee store (data/sentinel.db)
│   └── generator.py          # Demo crew & shift-slot generation
│
├── .streamlit/config.toml    # Streamlit theme (dark, matches the design tokens)
│
├── ui/                       # Presentation layer (pure HTML/CSS)
│   ├── styles.py             # Design system: tokens, widget overrides, animations
│   ├── components.py         # Animated HTML builders (hero, rings, stat cards, bars…)
│   └── roster.py             # Calendar roster grid, CSV export, hours per employee
│
└── views/                    # One file per tab
    ├── run_tab.py            # "Roster" tab
    ├── compare_tab.py        # "Compare methods" tab
    └── employees_tab.py      # "Crew" tab
```

---

## `config.py` — App-Wide Constants

| Name | Type | Purpose |
|---|---|---|
| `ROSTER_WEEKS` | `int` | Number of weeks in the planning horizon (4) |
| `ROSTER_DAYS` | `int` | Total days in the roster (28) |
| `SHIFT_TIMES` | `dict` | Human-readable time labels for Opening and Closing shifts |
| `STATE_RUN` | `str` | Session-state key for the last solver result |
| `STATE_CMP` | `str` | Session-state key for the Compare tab results |
| `STATE_CUSTOM` | `str` | Session-state key for an edited **demo** crew (Database mode writes to SQLite instead) |
| `STATE_SCENE` | `str` | Session-state key for the current crew/demand signature |
| `SOURCE_DB`, `SOURCE_DEMO` | `str` | The two crew sources offered in the sidebar: `"Database"` and `"Demo"` |

### `SolverConfig` dataclass

Bundles every solver parameter into one object.

| Field | Type | Default | Meaning |
|---|---|---|---|
| `use_csp` | `bool` | `True` | Use CSP backtracking; `False` = greedy only |
| `use_fc` | `bool` | `True` | Enable forward checking inside the CSP |
| `use_deg` | `bool` | `True` | Enable the degree heuristic inside the CSP |
| `time_limit` | `float` | `30.0` | Hard wall-clock stop for the CSP in seconds |

**`method_name`** returns `"CSP"` or `"Greedy"`. **`label`** returns a detailed label such as `"CSP (FC, Deg)"`.

---

## `scheduler/models.py` — Core Data Structures

### `ShiftType` (Enum)

- `OPENING` = `"opening"` (06:00–14:00)
- `CLOSING` = `"closing"` (14:00–22:00)

`SHIFT_HOURS` maps each type to `(start_hour, end_hour)`. `SHIFT_DURATION` is `8`.

### `Employee` dataclass

| Field | Type | Meaning |
|---|---|---|
| `id` | `int` | Unique 8-digit employee ID |
| `name` | `str` | Display name |
| `contracted_hours_per_week` | `int` | 24, 32 or 40 |
| `days_off_requests` | `List[int]` | 0-indexed roster days the employee would like off |
| `preferred_shift` | `Optional[ShiftType]` | Preferred working time. `None` = no preference. Defaults to `None`, so all older code and data keep working. |

**`contracted_hours_total(weeks=4)`** returns the total contracted hours over the roster.

**`prefers(shift_type)`** returns `True` if `shift_type` matches the employee's preference, or if they have none. Every solver, the validator and the UI use this one method.

### `ShiftSlot` dataclass

One staff position inside one shift. A shift needing 2 people becomes two slots (positions 0 and 1). In CSP terms each slot is a **variable** whose **domain** is the set of employees who can legally fill it.

| Field | Type | Meaning |
|---|---|---|
| `id` | `int` | Unique sequential slot ID |
| `day` | `int` | 0-indexed day |
| `shift_type` | `ShiftType` | Opening or Closing |
| `position` | `int` | Staff position within the shift (0-based) |

### `Schedule` dataclass

The roster, a dict `slot_id → employee_id`, with `assign()` and `unassign()` (used constantly while backtracking).

---

## `scheduler/constraints.py` — Constraint Checks

**Hard constraints** (never violated):
1. **No overlap**: one shift per employee per day
2. **Contracted hours ceiling**: an employee may not exceed their contracted total plus one shift of tolerance

**Soft constraints**, in priority order:
1. **Day-off requests**: minimise assignments on requested days off
2. **Preferred shift**: minimise assignments to the shift the employee did not choose

| Function | Purpose |
|---|---|
| `violates_overlap(employee_id, slot, schedule, slots)` | `True` if the employee already works that calendar day |
| `violates_contracted_hours(employee_id, schedule, employees, total_weeks=4)` | `True` if one more shift would exceed `contracted_total + 8h` |
| `contracted_min_shifts(employee, total_weeks=4)` | Minimum shifts needed to meet the contracted lower bound; used by forward checking |
| `is_hard_violated(...)` | Either hard check fails. Both solvers call this. |
| `compute_penalty(schedule, slots, employees)` | Number of assignments on requested days off (soft constraint 1) |
| `compute_shift_mismatches(schedule, slots, employees)` | Number of assignments to a non-preferred shift (soft constraint 2) |
| `shift_mismatch_lower_bound(slots, employees)` | Provable minimum number of mismatches for **any** full-coverage roster (see below) |

### The preferred-shift lower bound

For each day, the employees are split into Opening-preferrers (*p_o*), Closing-preferrers (*p_c*) and no-preference staff (*p_any*). Each person works at most once a day. The function tries every split *x* of the no-preference staff between the two shifts and takes the largest number of slots that can be filled without a mismatch:

```
matched(day) = max over x in 0..p_any of  min(n_open, p_o + x) + min(n_close, p_c + p_any − x)
bound        = Σ_days (n_open + n_close − matched(day))
```

Contracted hours are ignored, which makes this a **relaxation**, so the bound can never be higher than the true optimum (for a single day it is exactly optimal). The CSP solver uses it to recognise a provably optimal roster and stop.

---

## `scheduler/heuristics.py` — Solver Heuristics

| Function | Purpose |
|---|---|
| `initial_domains(slots, employees)` | Every slot starts with every employee as a candidate |
| `mrv_select(unassigned, domains, use_degree=True)` | **MRV**: pick the slot with the fewest remaining candidates ("fail first"). Ties are broken by the **degree heuristic**: the slot sharing a day with the most unassigned peers. |
| `order_values(slot, domain, employees, schedule)` | Value ordering. Candidates are sorted by (1) not requesting this day off, (2) **this is their preferred shift** (or they have no preference), (3) most remaining contracted capacity. |
| `forward_check(...)` | After an assignment, removes that employee from every remaining domain where they would now break a hard constraint, and returns `None` on a domain wipe-out. Also applies a **minimum floor** check: returns `None` if some employee can no longer reach their contracted minimum. Always works on a copy, so undoing costs nothing. |

---

## `scheduler/csp_solver.py` — CSP Backtracking Solver

### Algorithm

1. Choose the next slot with `mrv_select`; order its candidates with `order_values`.
2. For each candidate: check the hard constraints, assign, optionally forward-check, recurse, and undo on return.
3. At a complete roster, keep it if it is the best so far. Rosters are ranked lexicographically by **(slots filled ↑, day-off violations ↓, shift mismatches ↓)**.
4. **Optimisation phase.** Once a complete roster exists the search continues, with two controls:
   - **Branch and bound**: the soft-constraint cost of the current partial roster is tracked incrementally (`cost = [day-off, mismatches]`). Costs only grow as shifts are added, so any partial whose cost already reaches the best complete roster's is pruned.
   - **Improvement budget** (`IMPROVE_PATIENCE = 1500` nodes): if that many nodes pass without improvement, the solver keeps the best roster found. This is node-based rather than time-based, so results are reproducible.
5. The search stops immediately when the best roster has zero day-off violations **and** mismatches equal to `shift_mismatch_lower_bound`. No better roster can exist.

### `csp_solve(slots, employees, use_forward_checking=True, use_degree_heuristic=True, time_limit=30.0, verbose=False)`

Returns `(Schedule, stats)`. `stats` contains:

| Key | Meaning |
|---|---|
| `method` | e.g. `csp_fc=on_deg=on` |
| `forward_checking`, `degree_heuristic` | Flags used |
| `nodes_explored` | Search nodes expanded |
| `elapsed_sec` | Wall-clock time |
| `assigned`, `total_slots` | Coverage counts |
| `penalty` | Day-off violations of the returned roster |
| `shift_mismatches` | Preferred-shift mismatches of the returned roster |
| `shift_mismatch_floor` | The lower bound; equal to `shift_mismatches` means provably optimal |
| `improvement_budget_spent` | `True` if the search stopped on the improvement budget |
| `timed_out` | `True` if the time limit was hit |

If the time limit is reached before a complete roster is found, the deepest partial roster seen is returned.

---

## `scheduler/greedy.py` — Greedy Baseline Solver

**Most-Constrained Shift First**, with no backtracking:

1. Re-sort the unassigned slots by number of eligible employees (fewest first) and take the first.
2. From its eligible employees, prefer those not requesting the day off; among those, prefer employees whose **preferred shift** this is; break ties by fewest shifts so far.
3. Assign, or skip the slot if nobody is eligible.

`greedy_solve(slots, employees, verbose=False)` returns `(Schedule, stats)` with the same keys as the CSP, including `penalty` and `shift_mismatches`. Complexity: O(n² log n) in the number of slots.

---

## `scheduler/validator.py` — Post-Solve Validator

Re-checks the finished schedule from scratch, independent of the solver's internal state.

### `validate(schedule, slots, employees, total_weeks=4)`

1. **Slot unassigned**: every slot must be filled *(hard)*
2. **Double booking**: at most one shift per employee per day *(hard)*
3. **Hours exceeded**: no more than `contracted_total + 8h` *(hard)*
4. **Day-off ignored**: an assignment on a requested day off *(soft)*
5. **Shift preference missed**: an assignment to the non-preferred shift *(soft)*

Soft violations never make `is_valid` false. Returns `(is_valid, plain_strings, structured_violations)`. Each structured violation carries `type`, `employee`, `day`, `shift1`, `shift2`, `assigned_h`, `contracted_h`, `over_by_h` and `detail`.

### `validate_and_report(schedule, slots, employees, total_weeks=4)`

Combines `validate()` with metrics. Returned keys: `valid`, `violations`, `structured_violations`, `total_slots`, `assigned_slots`, `coverage_pct`, `day_off_requests`, `requests_honored`, `requests_honored_pct`, `shift_pref_shifts` (shifts worked by employees who have a preference), `shift_pref_matched`, `shift_pref_pct`.

---

## `data/database.py` — Employee Database

SQLite storage for the employees entered in the app, in `data/sentinel.db`. The file is created on first use and listed in `.gitignore`.

### Schema

| Column | Type | Notes |
|---|---|---|
| `id` | `INTEGER PRIMARY KEY` | Random unique 8-digit ID |
| `name` | `TEXT NOT NULL UNIQUE COLLATE NOCASE` | Case-insensitive uniqueness |
| `contracted_hours_per_week` | `INTEGER NOT NULL` | |
| `days_off_requests` | `TEXT` | JSON list of 0-indexed days |
| `preferred_shift` | `TEXT` | `'opening'`, `'closing'` or `NULL` (no preference), enforced by a `CHECK` constraint |
| `created_at` | `TEXT` | Millisecond timestamp, used for stable display order |

### Functions

| Function | Purpose |
|---|---|
| `_connect(path)` | Context manager: opens a connection, ensures the schema, runs migrations, **commits on success, rolls back on error, and always closes**. Python's own `with conn:` only manages the transaction and never closes, which would leak handles and lock the file on Windows. |
| `_migrate(conn)` | Adds the `preferred_shift` column to databases created by earlier versions; existing employees get "no preference" |
| `list_employees(path)` | All employees in insertion order, as `Employee` objects |
| `name_taken(name, exclude_id=None, path)` | Case-insensitive duplicate check |
| `add_employee(name, hours_per_week, days_off, preferred_shift=None, path)` | Inserts with a fresh unique ID and returns the `Employee` |
| `update_employee(emp_id, name, hours_per_week, days_off, preferred_shift=None, path)` | Updates every field |
| `delete_employee(emp_id, path)` | Removes one employee |

Every function takes an optional `path` (default `data/sentinel.db`), so a different database file can be used.

---

## `data/generator.py` — Demo Crew Generator

### `generate_employees(n, seed=42, with_preferences=False)`

Generates `n` sample employees with unique 8-digit IDs, names from a 15-name pool, contracted hours from `[24, 32, 40]` and 2–4 day-off requests. With `with_preferences=True` (used by the app's demo crew) each employee also gets a preferred shift (Opening, Closing or none), drawn from a separate random stream (`seed + 200`) so the other fields are identical either way.

### `generate_shift_slots(employees, demand="medium", seed=42)`

Creates the roster's variables: 28 days × 2 shifts, with staff per shift varying by ±1 around the demand base (`low=1, medium=2, high=3`) and capped at `floor(employees / 3)`. Used for both the database crew and the demo crew. Uses `seed + 100`.

---

## `services.py` — Solver Dispatch

### `run_solver(slots, employees, cfg)`

Calls `csp_solve()` or `greedy_solve()` according to the `SolverConfig`, then always runs `validate_and_report()`. Returns `(Schedule, stats, report)`.

---

## `app.py` — Streamlit Entry Point

1. `st.set_page_config` (title *Sentinel Scheduler*, icon `:material/smart_toy:`, wide layout), then `inject_css()`.
2. **Sidebar**:
   - **Crew source**: *Database* (default) or *Demo*. Demo shows a crew-size control (5 / 10 / 15).
   - **Scenario**: demand level and roster start date.
   - **Solver core**: CSP / forward checking / degree toggles and a time-limit slider.
   - **Generate roster**: rendered into a placeholder after the crew is loaded, so it can be disabled when the crew is empty.
   - **Last result**: filled at the end of the script so it reflects the current run.
3. **Data**: Database mode reads `list_employees()`; Demo mode uses the cached `get_demo_employees(n, seed)` (with preferences), or the edited demo crew in `STATE_CUSTOM`. Slots are generated from the crew.
4. **Invalidation**: a scene key of (source, demand, crew signature) clears old results whenever the crew or parameters change. The crew signature includes every employee field, including the preferred shift.
5. Renders the hero and the three tabs. With an empty crew, the Roster and Compare tabs show a "No crew in the database" empty state.

---

## `ui/styles.py` — Design System & Animations

`inject_css()` loads **Orbitron** (brand), **Chakra Petch** (display headings), **Inter** (body) and **JetBrains Mono** (numbers) from Google Fonts, then injects the `_CSS` design system. `st.markdown` strips `<script>`, so every animation is pure CSS, and a `prefers-reduced-motion` query turns them all off.

### Colour tokens (dark "machine-room" palette)

| Token | Value | Used for |
|---|---|---|
| `--bg`, `--bg-2` | `#070B10`, `#0C121A` | Page background |
| `--panel` | dark gradient | Cards, calendar days |
| `--surface`, `--surface-2`, `--surface-3` | translucent blue-white | Controls, in increasing emphasis |
| `--line`, `--line-2` | translucent cyan | Borders |
| `--text`, `--muted`, `--faint` | `#E6EDF5`, `#9FB0C3`, `#6E8096` | Text hierarchy |
| `--accent` / `--accent-2` / `--accent-deep` | `#22D3EE` / `#67E8F9` / `#0891B2` | **Sentinel cyan**: primary accent and **Opening shift** |
| `--navy` / `--navy-2` | `#A78BFA` / `#7C5CE0` | **Plasma violet**: **Closing shift** and secondary series (the token name is historical) |
| `--on-accent` | `#031318` | Text on cyan buttons |
| `--teal`, `--warn`, `--rose` | `#34D399`, `#FBBF24`, `#FB7185` | Status: success, warnings / soft violations, hard violations |

`.streamlit/config.toml` uses the same palette with `base = "dark"`.

### Notable rules

- **Robot motifs**: `.brand-logo` (`.bot-antenna`, `.bot-head`, blinking `.bot-eye`) and the hero robot `.hero-viz` (`.hv-visor` with a sweeping `.hv-eye`, `.hv-grille`), animated with the `blink`, `sweep` and `beacon` keyframes.
- **Backdrop**: `.stApp::after` adds faint CRT scanlines and a circuit grid.
- **Primary buttons**: the display font and uppercase apply to the label `<p>` only. `[data-testid="stIconMaterial"]` is pinned to the Material Symbols font with `text-transform: none`, because icons are font ligatures and would otherwise print as text (such as `play_arrow`). Disabled buttons get a muted style.
- **Metrics**: `.metrics.m3` is a 12-column grid with three ring gauges (span 4) above four stat tiles (span 3), falling back to 2 columns and then 1.
- **Preferences**: `.pref` badges (`.open`, `.close`, `.any`), `.person.offpref` (amber outline in the calendar) and `.tl-day.offpref` (dashed outline in the timeline).
- **Compare grid**: an odd last race card spans the full width.

---

## `ui/components.py` — Animated HTML Building Blocks

Every builder returns an HTML string. Employee names always pass through `html.escape`.

| Function | Renders |
|---|---|
| `render(html, target=None)` | Squashes the HTML onto one line and calls `st.markdown(..., unsafe_allow_html=True)` |
| `icon`, `hue_map`, `initials`, `day_label`, `count_up`, `avatar` | Small helpers (Material icon span, stable avatar colours, initials, `"Mon 27 Oct"` dates, CSS count-up numbers) |
| `brand()` | Sidebar robot-head logo with "Sentinel Scheduler" wordmark |
| `hero(...)` | Hero banner with headline, scenario chips and the animated robot |
| `section`, `status_banner`, `empty_state`, `loading` | Page furniture |
| `ring_card`, `stat_card` | Metric gauges and tiles |
| `violation_grid(sv_list, start)` | Violation cards. *Day-Off Ignored* and *Shift Preference Missed* use the softer amber style. |
| `bar_row(...)` | Animated horizontal bar with an optional contract marker |
| `pref_badge(e)` | "Prefers opening" / "Prefers closing" / "Any shift" chip |
| `emp_card(e, hue, start, k, assigned_h=None)` | Employee card: avatar, ID, **preference badge**, weekly hours, day-off tags and an optional workload bar |

---

## `ui/roster.py` — Roster Calendar & Export

- `roster_calendar(...)`: a 4-week grid with an Opening and a Closing lane per day. Chips get `.viol` (worked a requested day off), `.offpref` (not their preferred shift, with a tooltip naming the preference), `.empty` (unfilled slot), and `.hl` / `.dim` for highlighting. A legend is appended.
- `build_roster_df(...)`: date × shift table for CSV export.
- `hours_by_employee(...)`: assigned hours per employee.

---

## `views/run_tab.py` — Roster Tab

`render_run_tab(employees, slots, start_date, solver_cfg, run_btn)`:

1. Runs the solver when **Generate roster** was clicked.
2. **Status banner**: *Perfect roster* only when there are no hard violations, no day-off violations and no shift mismatches. *Valid roster with trade-offs* lists the day-off and shift-preference counts; when the mismatches equal the solver's lower bound, it notes they are "the fewest possible with this crew".
3. **Performance**: three gauges (Coverage, Day-off requests, Preferred shift) and four tiles (Nodes explored, Runtime, Hard violations, Soft violations split into day-off and shift-preference counts).
4. Issues expander, the calendar (week filter and highlight), workload balance bars and CSV export.

---

## `views/compare_tab.py` — Compare Methods Tab

Runs the four variants with a fresh `SolverConfig` each. Metrics are Coverage %, Day-offs honoured (`Preference %`), **Preferred shift** (`Shift pref %`), Nodes explored and Time. The winner is ranked by Coverage, then Day-offs, then Preferred shift, then Time. Also includes a raw-numbers table and CSV export.

---

## `views/employees_tab.py` — Crew Tab

`render_employees_tab(employees, slots, start_date, source)`:

1. **Crew manifest** with three expanders:
   - **Add employee**: name, contracted hours, **preferred working time** (a radio with *Opening · 06:00–14:00*, *Closing · 14:00–22:00* and *No preference*, with no default, so the user must choose), and day-off requests. It rejects empty names, duplicate names (case-insensitive) and a missing preference.
   - **Edit employee**: the same fields, pre-filled, including the current preference.
   - **Remove employee**: requires a confirmation tick in Database mode.

   In **Database** mode every change goes to `data/database.py`, followed by a toast and a rerun. In **Demo** mode changes are kept in `STATE_CUSTOM` for the session only.
2. **Employee cards** with preference badges.
3. **Dataset overview**: slots by shift plus **crew preference counts** (Opening / Closing / Either), the contracted-hours tiers and the day-off heat strip.
4. **Individual schedule** (after a run): stat cards for shifts, hours, days off honoured and **shifts on the preferred time**, plus a 28-day timeline that outlines any day worked on the non-preferred shift.
