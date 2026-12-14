"""
data/database.py — Sentinel Scheduler's internal employee database (SQLite).

The database is a single file, data/sentinel.db, created on first use.
Day-off requests are stored as a JSON list of 0-indexed roster days.
preferred_shift is 'opening', 'closing' or NULL (no preference).
Databases created before preferred_shift existed are migrated automatically.
"""
import json
import random
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, List, Optional

from scheduler.models import Employee, ShiftType

DB_PATH = Path(__file__).parent / "sentinel.db"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS employees (
    id                        INTEGER PRIMARY KEY,
    name                      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    contracted_hours_per_week INTEGER NOT NULL,
    days_off_requests         TEXT    NOT NULL DEFAULT '[]',
    preferred_shift           TEXT    CHECK (preferred_shift IN ('opening', 'closing')),
    created_at                TEXT    NOT NULL DEFAULT (strftime('%Y-%m-%d %H:%M:%f', 'now'))
)
"""


@contextmanager
def _connect(path: Path = DB_PATH) -> Iterator[sqlite3.Connection]:
    """
    Open a connection, commit on success / roll back on error, and ALWAYS close.
    (sqlite3's own `with conn:` only manages the transaction — it never closes,
    which leaks file handles and locks the DB file on Windows.)
    """
    conn = sqlite3.connect(path)
    try:
        conn.execute(_SCHEMA)
        _migrate(conn)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _migrate(conn: sqlite3.Connection) -> None:
    """Bring databases created by older versions up to the current schema."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(employees)")}
    if "preferred_shift" not in cols:
        conn.execute("ALTER TABLE employees ADD COLUMN preferred_shift TEXT "
                     "CHECK (preferred_shift IN ('opening', 'closing'))")


def _shift_value(pref: Optional[ShiftType]) -> Optional[str]:
    return pref.value if pref is not None else None


def _row_to_employee(row) -> Employee:
    return Employee(
        id=row[0],
        name=row[1],
        contracted_hours_per_week=row[2],
        days_off_requests=sorted(json.loads(row[3] or "[]")),
        preferred_shift=ShiftType(row[4]) if row[4] else None,
    )


def list_employees(path: Path = DB_PATH) -> List[Employee]:
    """All saved employees, in the order they were added."""
    with _connect(path) as conn:
        rows = conn.execute(
            "SELECT id, name, contracted_hours_per_week, days_off_requests, preferred_shift "
            "FROM employees ORDER BY created_at, id"
        ).fetchall()
    return [_row_to_employee(r) for r in rows]


def name_taken(name: str, exclude_id: Optional[int] = None, path: Path = DB_PATH) -> bool:
    with _connect(path) as conn:
        row = conn.execute(
            "SELECT id FROM employees WHERE name = ? COLLATE NOCASE AND id IS NOT ?",
            (name.strip(), exclude_id),
        ).fetchone()
    return row is not None


def add_employee(name: str, hours_per_week: int, days_off: List[int],
                 preferred_shift: Optional[ShiftType] = None,
                 path: Path = DB_PATH) -> Employee:
    """Insert a new employee with a unique 8-digit ID and return it."""
    with _connect(path) as conn:
        taken = {r[0] for r in conn.execute("SELECT id FROM employees")}
        new_id = random.randint(10_000_000, 99_999_999)
        while new_id in taken:
            new_id = random.randint(10_000_000, 99_999_999)
        conn.execute(
            "INSERT INTO employees "
            "(id, name, contracted_hours_per_week, days_off_requests, preferred_shift) "
            "VALUES (?, ?, ?, ?, ?)",
            (new_id, name.strip(), int(hours_per_week), json.dumps(sorted(days_off)),
             _shift_value(preferred_shift)),
        )
    return Employee(new_id, name.strip(), int(hours_per_week), sorted(days_off), preferred_shift)


def update_employee(emp_id: int, name: str, hours_per_week: int, days_off: List[int],
                    preferred_shift: Optional[ShiftType] = None,
                    path: Path = DB_PATH) -> None:
    with _connect(path) as conn:
        conn.execute(
            "UPDATE employees SET name = ?, contracted_hours_per_week = ?, "
            "days_off_requests = ?, preferred_shift = ? WHERE id = ?",
            (name.strip(), int(hours_per_week), json.dumps(sorted(days_off)),
             _shift_value(preferred_shift), emp_id),
        )


def delete_employee(emp_id: int, path: Path = DB_PATH) -> None:
    with _connect(path) as conn:
        conn.execute("DELETE FROM employees WHERE id = ?", (emp_id,))
