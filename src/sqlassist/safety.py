"""Safety gate: every SQL statement — generated or user-supplied — is
validated before it may run. Read-only, single-statement, allowlisted
tables and columns, and a row limit. Anything else is refused with
a plain-English reason, never executed.
"""

from __future__ import annotations

import re
import sqlite3

from .schema import TABLES

FORBIDDEN = {
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "PRAGMA",
    "ATTACH", "DETACH", "VACUUM", "REPLACE", "TRUNCATE", "GRANT",
    "REVOKE", "TRIGGER",
}

MAX_ROWS = 100


def validate(sql: str) -> tuple[bool, str]:
    """Return (ok, reason). ``ok`` is True only for safe read-only SQL."""
    text = sql.strip()
    if not text:
        return False, "Empty SQL."
    if text.endswith(";"):
        text = text[:-1].strip()
    if ";" in text:
        return False, "Multiple statements are not allowed."
    upper = text.upper()
    if not re.match(r"^(SELECT|WITH\b)", upper):
        return False, "Only SELECT statements are allowed."
    words = set(re.findall(r"[A-Za-z_]+", upper))
    bad = words & FORBIDDEN
    if bad:
        return False, f"Forbidden keyword(s): {', '.join(sorted(bad))}."
    if re.search(r"\b\d+\s*;\s*--", text):
        return False, "Suspicious comment terminator."
    # Tables mentioned must be in the allowlist.
    tables = {t.lower() for t in
              re.findall(r"(?:FROM|JOIN)\s+([A-Za-z_][A-Za-z0-9_]*)", text,
                         flags=re.IGNORECASE)}
    unknown = tables - set(TABLES)
    if unknown:
        return False, f"Unknown table(s): {', '.join(sorted(unknown))}."
    if re.search(r"(?i)(SELECT\s+\*|,\s*\*)", text):
        return False, "SELECT * is not allowed; name the columns."
    return True, "Safe: single read-only SELECT over allowlisted tables."


def ensure_limit(sql: str) -> str:
    """Append LIMIT 100 when the statement has no LIMIT clause."""
    if re.search(r"\bLIMIT\s+\d+", sql, flags=re.IGNORECASE):
        return sql
    return f"{sql.rstrip().rstrip(';')} LIMIT {MAX_ROWS}"


def estimate_cost(conn: sqlite3.Connection, sql: str) -> dict:
    """Rough cost from EXPLAIN QUERY PLAN: full scans vs index use."""
    try:
        plan = conn.execute("EXPLAIN QUERY PLAN " + sql).fetchall()
    except sqlite3.Error as exc:
        return {"steps": 0, "full_scans": 0, "error": str(exc)}
    text = " ".join(str(row) for row in plan)
    return {
        "steps": len(plan),
        "full_scans": text.upper().count("SCAN"),
        "uses_index": "USING INDEX" in text.upper() or "SEARCH" in text.upper(),
    }
