"""AI SQL Assistant — natural language to safe, explained SQL.

Offline, deterministic, standard library only (sqlite3). Ask a
question in plain English, get the SQL, a plain-English explanation
of what it does, and the answer — with a safety gate that only ever
runs a single read-only SELECT over the allowlisted demo schema.
"""

__version__ = "1.0.0"
