from sqlassist.safety import ensure_limit, estimate_cost, validate
from sqlassist.schema import build_db


def test_safe_select_passes():
    ok, reason = validate("SELECT COUNT(*) AS n FROM customers")
    assert ok
    assert "Safe" in reason


def test_delete_update_drop_refused():
    for sql in ("DELETE FROM customers",
                "UPDATE products SET price = 1",
                "DROP TABLE orders",
                "INSERT INTO customers VALUES (9, 'X', 'Y', 'Z', '2026-01-01', 'gold')"):
        ok, reason = validate(sql)
        assert not ok, sql
        assert "Forbidden" in reason or "Only SELECT" in reason


def test_multiple_statements_refused():
    ok, _ = validate("SELECT COUNT(*) FROM customers; DELETE FROM orders")
    assert not ok


def test_unknown_table_refused():
    ok, reason = validate("SELECT * FROM secrets")
    assert not ok
    assert "secrets" in reason


def test_select_star_refused_but_count_star_ok():
    ok, _ = validate("SELECT * FROM products")
    assert not ok
    ok, _ = validate("SELECT COUNT(*) AS n FROM products")
    assert ok


def test_ensure_limit_adds_limit_only_when_missing():
    assert ensure_limit("SELECT id FROM products").endswith("LIMIT 100")
    assert ensure_limit("SELECT id FROM products LIMIT 5").endswith("LIMIT 5")


def test_estimate_cost_runs():
    conn = build_db()
    cost = estimate_cost(conn, "SELECT COUNT(*) AS n FROM customers")
    assert cost["steps"] >= 1
    assert cost["full_scans"] >= 0
