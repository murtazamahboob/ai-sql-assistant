# AI SQL Assistant

Ask a database a question in plain English and get **safe, explained SQL** — plus the answer.

```bash
sqlassist ask "What is the total revenue?"
# SQL: SELECT SUM(total) AS total_revenue FROM orders WHERE status <> 'cancelled'
#   1253.0
```

Offline, deterministic, standard library only — no model, no API key, no account. The parser is rule-based over a fixed schema, so the same question always produces the same SQL. The bundled demo database is a fictional shop (8 customers, 8 products, 12 orders), generated from Python data — no binary database file to commit.

## What makes it different

Most NL-to-SQL demos generate SQL and run it. This one treats generated SQL as **untrusted until checked**:

- **Safety gate** — every statement, generated or user-supplied, is validated before it may run: single `SELECT` only, no `INSERT`/`UPDATE`/`DELETE`/`DROP`, only allowlisted tables and columns, no `SELECT *`, and a 100-row limit. A refused statement is refused with a plain-English reason, never executed.
- **Plain-English explanations** — every answer comes with what the query reads, filters, groups and orders, plus the assumptions it made (for example, "revenue excludes cancelled orders").
- **Ambiguity is asked, not guessed** — "top customers" with no metric returns two ranked candidates (by total spend, by number of orders) instead of silently picking one.
- **Cost estimate** — each query is run through `EXPLAIN QUERY PLAN` and reports plan steps and full scans before the rows.

## Demo

```bash
python demo.py            # or: sqlassist demo
```

Over the fictional shop database:

- **Total revenue** — $1,253.00 (cancelled orders excluded)
- **Top 3 customers by spend** — Ayesha Khan $306.00, Sara Malik $292.00, Bilal Ahmed $207.00
- **Top 3 products by revenue** — Mechanical Keyboard $267.00, Running Shoes $237.00, Coffee Maker $177.00
- **Revenue by category** — electronics $417.00, home $403.00, apparel $313.00, stationery $120.00
- **Low stock** — Mechanical Keyboard (45), Coffee Maker (30)
- **Cancelled orders** — 1

Benchmark: **24/24 questions (100%)** — the parser's SQL matches the hand-written gold SQL on all 24 bundled questions.

## Install & use

```bash
pip install -e .
sqlassist ask "Top 3 products by revenue"
sqlassist ask "Top 3 products by revenue" --explain
sqlassist explain "List gold customers"
sqlassist schema
sqlassist benchmark
sqlassist check --sql "SELECT COUNT(*) FROM customers"
sqlassist check --sql "DELETE FROM customers"   # refused
```

Questions it can answer: counts, total revenue, average order value, top customers/products (by spend, orders, revenue, quantity, rating), revenue by category or month, and lists of customers, products and orders — with filters by city, tier, category, status, price, stock and date ranges (e.g. "total revenue in June 2026", "orders after 2026-09-01").

## How it works

- **Parsing** (`parser.py`) — the question is normalised, then matched against ordered question shapes: ambiguity first, then top-N, revenue-by, totals, counts, named-customer orders, and list queries. Filters (city, tier, category, status, price, stock, month/year and date ranges) are extracted before the shape is chosen.
- **SQL generation** (`parser.py:render`) — a structured `Query` (select / from / joins / where / group by / order by / limit) is rendered as one canonical SQL string, so the same question always yields the same text.
- **Safety** (`safety.py`) — `validate()` allowlists tables/columns and forbids write keywords, multiple statements and `SELECT *`; `ensure_limit()` caps rows at 100; `estimate_cost()` reads `EXPLAIN QUERY PLAN`.
- **Explanation** (`explain.py`) — renders the query back into plain English with its assumptions and a confidence score.
- **Benchmark** (`benchmark.py`) — 24 questions with hand-written gold SQL; score is the share of exact (normalised) SQL matches.
- **Database** (`schema.py`) — SQLite schema plus seed data; order totals are computed from the order items, so the two can never disagree.

## Honest limitations

- The parser only understands the bundled shop schema and the question shapes listed above — it is not a general NL-to-SQL model, and it says so instead of guessing.
- "Top customers by spend" and similar rankings use the bundled data; a real deployment would point the same parser at a real schema.
- Token counts and costs are not involved: the parser runs locally with no model call at all.

## Tech stack

Python 3.10+, standard library only (`sqlite3`, `argparse`, `re`, `dataclasses`). `pytest` is a test-only dependency.

## Project structure

```
.
├── demo.py                     # showcase demo (6 questions + benchmark)
├── examples/
│   └── sample_questions.txt    # the 24 benchmark questions
├── pyproject.toml
├── requirements.txt
├── src/sqlassist/
│   ├── __init__.py
│   ├── benchmark.py            # 24-question gold-SQL benchmark
│   ├── cli.py                  # ask / explain / schema / benchmark / check / demo
│   ├── explain.py              # plain-English explanations
│   ├── parser.py               # NL -> structured Query -> SQL
│   ├── safety.py               # read-only validation, row limit, cost estimate
│   └── schema.py               # demo shop schema + seed data
└── tests/
    ├── test_benchmark.py
    ├── test_cli.py
    ├── test_parser.py
    ├── test_safety.py
    └── test_schema.py
```

## License

MIT — see [LICENSE](LICENSE).
