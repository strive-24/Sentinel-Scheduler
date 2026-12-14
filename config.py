"""
config.py — Application-wide constants and configuration types.
"""
from dataclasses import dataclass
from typing import Dict


# ── Roster constants ──────────────────────────────────────────────────────────
ROSTER_WEEKS: int = 4
ROSTER_DAYS:  int = ROSTER_WEEKS * 7

# Human-readable shift windows (key == ShiftType.value.capitalize())
SHIFT_TIMES: Dict[str, str] = {
    "Opening": "06:00–14:00",
    "Closing":  "14:00–22:00",
}


# ── Session-state keys ────────────────────────────────────────────────────────
STATE_RUN    = "run"
STATE_CMP    = "cmp"
STATE_CUSTOM = "custom_employees"
STATE_SCENE  = "_scenario_key"

# Employee sources (sidebar)
SOURCE_DB   = "Database"
SOURCE_DEMO = "Demo"


@dataclass
class SolverConfig:
    """Encapsulates every solver hyper-parameter collected from the sidebar."""
    use_csp:    bool  = True
    use_fc:     bool  = True
    use_deg:    bool  = True
    time_limit: float = 30.0

    @property
    def method_name(self) -> str:
        return "CSP" if self.use_csp else "Greedy"

    @property
    def label(self) -> str:
        if not self.use_csp:
            return "Greedy"
        flags = []
        if self.use_fc:
            flags.append("FC")
        if self.use_deg:
            flags.append("Deg")
        suffix = f" ({', '.join(flags)})" if flags else ""
        return f"CSP{suffix}"
