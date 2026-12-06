"""Command line interface.

Usage:
    sqlassist ask "What is the total revenue?"
    sqlassist ask "Top 3 products by revenue" --explain
    sqlassist explain "List gold customers"
    sqlassist schema
    sqlassist benchmark
    sqlassist check --sql "SELECT COUNT(*) FROM customers"
    sqlassist demo
"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .benchmark import run_benchmark
from .explain import explain
from .parser import parse, render
from .safety import ensure_limit, estimate_cost, validate
from .schema import build_db, describe_schema

SHOWCASE = [
    "What is the total revenue?",
    "Top 3 customers by total spend",
    "Top 3 products by revenue",
    "Revenue by category",
    "List low stock products",
    "How many orders were cancelled?",
]


def _run(conn, sql: str) -> list[tuple]:
    ok, reason = validate(sql)
    if not ok:
        raise ValueError(reason)
    return conn.execute(ensure_limit(sql)).fetchall()


def _print_rows(rows: list[tuple]) -> None:
    if not rows:
        print("  (no rows)")
        return
    for row in rows:
        print("  " + " | ".join(str(v) for v in row))


def cmd_ask(args) -> int:
    conn = build_db()
    result = parse(args.question)
    if result.sql is None:
        print(result.message)
        if result.candidates:
            for cand in result.candidates:
                print(f"  - {render(cand)}")
        return 1
    if args.explain:
        print(explain(result, args.question))
        print()
    print(f"SQL: {result.sql}")
    cost = estimate_cost(conn, result.sql)
    print(f"Cost: {cost['steps']} plan step(s), "
          f"{cost['full_scans']} full scan(s).")
    _print_rows(_run(conn, result.sql))
    return 0


def cmd_explain(args) -> int:
    print(explain(parse(args.question), args.question))
    return 0


def cmd_schema(_args) -> int:
    print(describe_schema())
    return 0


def cmd_benchmark(_args) -> int:
    report = run_benchmark()
    print(f"Benchmark: {report['passed']}/{report['total']} "
          f"({report['score']:.0%})")
    for r in report["results"]:
        mark = "PASS" if r["pass"] else "FAIL"
        print(f"  [{mark}] {r['question']}")
        if not r["pass"]:
            print(f"        expected: {r['gold']}")
            print(f"        got:      {r['got']}")
    return 0 if report["score"] == 1.0 else 1


def cmd_check(args) -> int:
    ok, reason = validate(args.sql)
    print(("SAFE — " if ok else "REFUSED — ") + reason)
    return 0 if ok else 1


def cmd_demo(_args) -> int:
    conn = build_db()
    print("AI SQL Assistant — demo over the fictional shop database\n")
    for question in SHOWCASE:
        result = parse(question)
        print(f"Q: {question}")
        print(f"SQL: {result.sql}")
        _print_rows(_run(conn, result.sql))
        print()
    report = run_benchmark()
    print(f"Benchmark: {report['passed']}/{report['total']} "
          f"({report['score']:.0%})")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sqlassist",
                                     description=__doc__)
    parser.add_argument("--version", action="version",
                        version=f"sqlassist {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("ask", help="Ask a question, get SQL + answer")
    p.add_argument("question")
    p.add_argument("--explain", action="store_true")
    p.set_defaults(func=cmd_ask)

    p = sub.add_parser("explain", help="Explain the SQL for a question")
    p.add_argument("question")
    p.set_defaults(func=cmd_explain)

    p = sub.add_parser("schema", help="Show the demo database schema")
    p.set_defaults(func=cmd_schema)

    p = sub.add_parser("benchmark", help="Run the 24-question benchmark")
    p.set_defaults(func=cmd_benchmark)

    p = sub.add_parser("check", help="Safety-check a SQL statement")
    p.add_argument("--sql", required=True)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("demo", help="Run the showcase demo")
    p.set_defaults(func=cmd_demo)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
