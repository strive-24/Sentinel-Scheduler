# Sentinel Scheduler

**AI-based employee shift rostering** 
**Author:** Strive Mandigora 

---

## Overview

**Sentinel Scheduler** builds a **4-week (28-day)** staff roster for a coffee shop with two daily shifts, **Opening (06:00–14:00)** and **Closing (14:00–22:00)**. It respects each employee's contract, the days they asked off and the shift they prefer to work.

You enter your own employees in the app. They are saved to an internal SQLite database (`data/sentinel.db`), so your crew is still there the next time you open the app. A built-in demo crew lets you try it without entering anyone.

Two AI solvers are included and can be compared side by side:

| Solver | Description |
|--------|-------------|
| **CSP** | Backtracking search with MRV, the degree heuristic, forward checking and a branch-and-bound optimisation phase |
| **Greedy** | Most-constrained-shift-first baseline, no backtracking |

---

## Getting Started

Requires **Python 3.10+**.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```

Then open the URL Streamlit prints (default `http://localhost:8501`).

| Package | Version | Purpose |
|---------|---------|---------|
| `streamlit` | ≥ 1.45 | Web interface |
| `pandas` | ≥ 2.0 | CSV export and the comparison table |

The database uses Python's built-in `sqlite3`, so there is nothing else to install. `data/sentinel.db` is created automatically the first time you add an employee.

---

## Using the App

### 1. Add your crew

Open the **Crew** tab and expand **Add employee**:

- **Name**
- **Contracted hours per week**: 24, 32 or 40
- **Preferred working time**: *Opening · 06:00–14:00*, *Closing · 14:00–22:00* or *No preference*. You must choose one.
- **Day-off requests** (optional)

Each employee is saved to the database immediately. **Edit employee** and **Remove employee** (which asks for confirmation) also save straight away.

### 2. Generate a roster

In the sidebar, choose the **Crew source** (*Database* for your employees, *Demo* for a sample crew of 5 / 10 / 15), the demand level and a start date. Then click **Generate roster**.

### 3. Explore

| Area | What you can do |
|------|-----------------|
| **Sidebar** | Crew source, demand (low / medium / high), start date, solver toggles (CSP, forward checking, degree heuristic), time limit and a summary of the last result |
| **Roster tab** | Validity banner; gauges for coverage, day-off requests and preferred shifts; search statistics; a 4-week calendar (filter by week, highlight employees); workload balance; CSV export |
| **Compare methods tab** | Runs all four solver variants on the same crew and compares coverage, day-offs, preferred shifts, search effort and time, with a "best overall" pick and CSV export |
| **Crew tab** | Add, edit and remove employees; cards showing each person's preferred shift and workload; a dataset overview; a 28-day timeline for each person |

**Visual cues:** cyan = Opening shift, violet = Closing shift. In the calendar, a rose chip means someone is working a day they asked off, an amber outline means it isn't their preferred shift, and a pulsing dashed chip is an unfilled slot.

---

## How Scheduling Works

**Hard constraints (never broken)**

| # | Constraint |
|---|-----------|
| 1 | **No overlap**: an employee works at most one shift per day |
| 2 | **Contracted hours ceiling**: assigned hours may not exceed the 4-week contract by more than one shift (8 h) |

The contract is also treated as a **minimum**: forward checking abandons any branch in which an employee could no longer reach it.

**Soft constraints (minimised, in priority order)**

| # | Constraint |
|---|-----------|
| 1 | **Day-off requests**: avoid scheduling people on days they asked off |
| 2 | **Preferred shift**: give people their chosen shift (*No preference* never counts against the roster) |

Rosters are ranked by **coverage first**, then **fewest day-off violations**, then **fewest preferred-shift mismatches**. A preference never leaves a shift unfilled.

**The CSP solver** fills the hardest-to-staff slot first (MRV, ties broken by the degree heuristic). It tries employees in order: those who didn't ask for that day off, then those who prefer that shift, then those with the most spare hours. Forward checking prunes impossible choices early. Once a complete roster exists, the solver keeps improving it:

- **Branch and bound** discards any partial roster that is already no better than the best one found.
- A **provable lower bound** on preference mismatches lets it stop the moment it reaches the best possible roster for your crew.
- An **improvement budget** of 1,500 search steps without progress stops the search, so it never stalls.

---

## Project Structure

```
AI_Shift_Rostering/
├── app.py                     Streamlit entry point
├── config.py                  Constants, crew sources, SolverConfig
├── services.py                Runs the chosen solver and validates the result
├── requirements.txt
├── .streamlit/config.toml     Theme
├── scheduler/
│   ├── models.py              Employee, ShiftSlot, Schedule, ShiftType
│   ├── constraints.py         Hard & soft constraints, preference lower bound
│   ├── heuristics.py          MRV, degree heuristic, forward checking, value ordering
│   ├── csp_solver.py          Backtracking CSP solver with branch and bound
│   ├── greedy.py              Greedy baseline
│   └── validator.py           Independent roster validation & metrics
├── data/
│   ├── database.py            SQLite employee store (data/sentinel.db, not committed)
│   └── generator.py           Demo crew and shift-slot generation
├── ui/
│   ├── styles.py              Design system and CSS animations
│   ├── components.py          HTML building blocks
│   └── roster.py              Calendar grid and CSV export
└── views/
    ├── run_tab.py             Roster tab
    ├── compare_tab.py         Compare methods tab
    └── employees_tab.py       Crew tab
```

See **[DOCUMENTATION.md](DOCUMENTATION.md)** for module-level documentation.

---

## Privacy

`data/sentinel.db` holds the employee details you enter and is listed in `.gitignore`, so it is never committed or pushed.

---

## Author

**Strive Mandigora**: design and implementation of the data model, constraint model, both solvers and their heuristics, validation, the employee database and the web app.
