from sqlassist.parser import parse, render


def test_count_customers():
    assert parse("How many customers are there?").sql == \
        "SELECT COUNT(*) AS n FROM customers"


def test_count_orders():
    assert parse("How many orders are there?").sql == \
        "SELECT COUNT(*) AS n FROM orders"


def test_cancelled_count():
    assert parse("How many orders were cancelled?").sql == \
        "SELECT COUNT(*) AS n FROM orders WHERE status = 'cancelled'"


def test_total_revenue_excludes_cancelled():
    r = parse("What is the total revenue?")
    assert r.sql == ("SELECT SUM(total) AS total_revenue FROM orders "
                     "WHERE status <> 'cancelled'")
    assert "cancelled" in r.assumptions[0]


def test_revenue_in_june_2026():
    r = parse("What is the total revenue in June 2026?")
    assert "order_date >= '2026-06-01'" in r.sql
    assert "order_date < '2026-07-01'" in r.sql


def test_average_order_value():
    assert parse("What is the average order value?").sql == \
        ("SELECT AVG(total) AS average_order_value FROM orders "
         "WHERE status <> 'cancelled'")


def test_top_customers_by_spend():
    r = parse("Top 3 customers by total spend")
    assert "SUM(orders.total) AS total_spent" in r.sql
    assert r.sql.endswith("LIMIT 3")
    assert r.confidence >= 0.9


def test_top_customers_by_orders():
    r = parse("Top 5 customers by number of orders")
    assert "COUNT(orders.id) AS order_count" in r.sql
    assert r.sql.endswith("LIMIT 5")


def test_top_products_by_revenue_and_quantity():
    assert "SUM(order_items.quantity * order_items.unit_price) AS revenue" \
        in parse("Top 3 products by revenue").sql
    assert "SUM(order_items.quantity) AS quantity_sold" \
        in parse("Top 3 products by quantity sold").sql


def test_top_products_by_rating():
    assert "AVG(reviews.rating) AS average_rating" \
        in parse("Top 3 products by average rating").sql


def test_ambiguous_top_customers_returns_candidates():
    r = parse("Who are the top customers?")
    assert r.sql is None
    assert len(r.candidates) == 2
    assert "total_spent" in render(r.candidates[0])
    assert "order_count" in render(r.candidates[1])


def test_ambiguous_best_products_returns_candidates():
    r = parse("What are the best products?")
    assert r.sql is None
    assert len(r.candidates) == 2


def test_list_electronics_and_under_30():
    assert parse("List all electronics products").sql == \
        "SELECT id, name, price, stock FROM products WHERE category = 'electronics'"
    assert parse("List products under $30").sql == \
        "SELECT id, name, price, stock FROM products WHERE price < 30"


def test_most_expensive_and_low_stock():
    assert parse("List the most expensive product").sql.endswith(
        "ORDER BY price DESC LIMIT 1")
    assert "stock < 50" in parse("List low stock products").sql


def test_customers_by_city_and_tier():
    assert "city = 'Lahore'" in parse("List customers from Lahore").sql
    assert "tier = 'gold'" in parse("List gold customers").sql


def test_orders_by_customer_and_status():
    r = parse("List orders by Ayesha Khan")
    assert "customers.name = 'Ayesha Khan'" in r.sql
    assert "status = 'delivered'" in parse("List delivered orders").sql


def test_revenue_by_category_and_month():
    r = parse("Revenue by category")
    assert "GROUP BY products.category" in r.sql
    assert "ORDER BY revenue DESC" in r.sql
    r = parse("Revenue by month")
    assert "strftime('%Y-%m', order_date) AS month" in r.sql


def test_average_rating_of_product():
    r = parse("What is the average rating of the Wireless Mouse?")
    assert "AVG(reviews.rating) AS average_rating" in r.sql
    assert "products.name = 'Wireless Mouse'" in r.sql


def test_orders_after_date():
    assert "order_date > '2026-09-01'" in \
        parse("List orders after 2026-09-01").sql


def test_unknown_question_has_no_sql():
    r = parse("What is the meaning of life?")
    assert r.sql is None
    assert r.confidence == 0.0
    assert "total revenue" in r.message
