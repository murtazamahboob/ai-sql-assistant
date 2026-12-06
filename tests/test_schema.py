from sqlassist.schema import build_db, describe_schema


def test_tables_and_row_counts():
    conn = build_db()
    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("customers", "products", "orders",
                        "order_items", "reviews")}
    assert counts == {"customers": 8, "products": 8, "orders": 12,
                      "order_items": 24, "reviews": 10}


def test_order_totals_match_items():
    conn = build_db()
    rows = conn.execute(
        "SELECT o.id, o.total, SUM(oi.quantity * oi.unit_price) "
        "FROM orders o JOIN order_items oi ON oi.order_id = o.id "
        "GROUP BY o.id").fetchall()
    for _oid, total, items_total in rows:
        assert abs(total - items_total) < 0.005


def test_revenue_excludes_cancelled():
    conn = build_db()
    total = conn.execute(
        "SELECT SUM(total) FROM orders WHERE status <> 'cancelled'"
        ).fetchone()[0]
    assert total == 1253.0


def test_describe_schema_lists_tables():
    text = describe_schema()
    for table in ("customers", "products", "orders", "order_items", "reviews"):
        assert table in text
