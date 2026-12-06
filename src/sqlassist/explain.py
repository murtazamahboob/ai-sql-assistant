"""Plain-English explanations of a generated query.

Every explanation says what table the answer comes from, what was
filtered out, how it was grouped and ordered, and what was assumed —
so the user can spot a wrong reading before trusting the number.
"""

from __future__ import annotations

from .parser import ParseResult


def explain(result: ParseResult, question: str) -> str:
    if result.sql is None:
        return result.message or "No SQL was generated for that question."
    q = result.query
    lines = [f"Question: {question}", "", "What I will run:", f"  {result.sql}", ""]
    lines.append("In plain English:")
    lines.append(f"  - Read from {q.from_clause}"
                 + (f" joined to {', '.join(j.split()[1] for j in q.joins)}"
                    if q.joins else "") + ".")
    if q.where:
        lines.append(f"  - Keep only rows where {' and '.join(q.where)}.")
    if q.group_by:
        lines.append(f"  - Group the kept rows by {', '.join(q.group_by)}.")
    if q.order_by:
        lines.append(f"  - Order by {q.order_by} "
                     f"{q.order_dir or 'ASC'}".rstrip() + ".")
    if q.limit is not None:
        lines.append(f"  - Return at most {q.limit} row(s).")
    if result.assumptions:
        lines.append("Assumptions:")
        for a in result.assumptions:
            lines.append(f"  - {a}")
    lines.append(f"Confidence: {result.confidence:.2f}")
    return "\n".join(lines)
