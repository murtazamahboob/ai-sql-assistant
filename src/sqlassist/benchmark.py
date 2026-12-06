"""Benchmark: 24 fixed questions with hand-written gold SQL.

Score = share of questions where the parser's SQL matches the gold
SQL after normalising whitespace and case. The benchmark is the
honest test of the parser — a question is only in the set if the
parser is supposed to handle it.
"""

from __future__ import annotations

import re

from .parser import parse

QUESTIONS: list[tuple[str, str]] = [
    ("How many customers are there?",
     "SELECT COUNT(*) AS n FROM customers"),
    ("How many orders are there?",
     "SELECT COUNT(*) AS n FROM orders"),
    ("How many products are there?",
     "SELECT COUNT(*) AS n FROM products"),
    ("How many orders were cancelled?",
     "SELECT COUNT(*) AS n FROM orders WHERE status = 'cancelled'"),
    ("What is the total revenue?",
     "SELECT SUM(total) AS total_revenue FROM orders WHERE status <> 'cancelled'"),
    ("What is the average order value?",
     "SELECT AVG(total) AS average_order_value FROM orders WHERE status <> 'cancelled'"),
    ("What is the total revenue in June 2026?",
     "SELECT SUM(total) AS total_revenue FROM orders WHERE status <> 'cancelled' "
     "AND order_date >= '2026-06-01' AND order_date < '2026-07-01'"),
    ("Top 3 customers by total spend",
     "SELECT customers.name AS customer, SUM(orders.total) AS total_spent "
     "FROM customers JOIN orders ON orders.customer_id = customers.id "
     "WHERE orders.status <> 'cancelled' GROUP BY customers.id, customers.name "
     "ORDER BY total_spent DESC LIMIT 3"),
    ("Top 3 customers by number of orders",
     "SELECT customers.name AS customer, COUNT(orders.id) AS order_count "
     "FROM customers JOIN orders ON orders.customer_id = customers.id "
     "GROUP BY customers.id, customers.name ORDER BY order_count DESC LIMIT 3"),
    ("Top 3 products by revenue",
     "SELECT products.name AS product, "
     "SUM(order_items.quantity * order_items.unit_price) AS revenue "
     "FROM products JOIN order_items ON order_items.product_id = products.id "
     "JOIN orders ON orders.id = order_items.order_id "
     "WHERE orders.status <> 'cancelled' GROUP BY products.id, products.name "
     "ORDER BY revenue DESC LIMIT 3"),
    ("Top 3 products by quantity sold",
     "SELECT products.name AS product, SUM(order_items.quantity) AS quantity_sold "
     "FROM products JOIN order_items ON order_items.product_id = products.id "
     "JOIN orders ON orders.id = order_items.order_id "
     "WHERE orders.status <> 'cancelled' GROUP BY products.id, products.name "
     "ORDER BY quantity_sold DESC LIMIT 3"),
    ("Top 3 products by average rating",
     "SELECT products.name AS product, AVG(reviews.rating) AS average_rating "
     "FROM products JOIN reviews ON reviews.product_id = products.id "
     "GROUP BY products.id, products.name ORDER BY average_rating DESC LIMIT 3"),
    ("List all electronics products",
     "SELECT id, name, price, stock FROM products WHERE category = 'electronics'"),
    ("List products under $30",
     "SELECT id, name, price, stock FROM products WHERE price < 30"),
    ("List the most expensive product",
     "SELECT id, name, price, stock FROM products ORDER BY price DESC LIMIT 1"),
    ("List customers from Lahore",
     "SELECT id, name, city, tier FROM customers WHERE city = 'Lahore'"),
    ("List gold customers",
     "SELECT id, name, city, tier FROM customers WHERE tier = 'gold'"),
    ("List delivered orders",
     "SELECT id, customer_id, order_date, total FROM orders WHERE status = 'delivered'"),
    ("Revenue by category",
     "SELECT products.category AS category, "
     "SUM(order_items.quantity * order_items.unit_price) AS revenue "
     "FROM products JOIN order_items ON order_items.product_id = products.id "
     "JOIN orders ON orders.id = order_items.order_id "
     "WHERE orders.status <> 'cancelled' GROUP BY products.category "
     "ORDER BY revenue DESC"),
    ("Revenue by month",
     "SELECT strftime('%Y-%m', order_date) AS month, SUM(total) AS total_revenue "
     "FROM orders WHERE status <> 'cancelled' GROUP BY month ORDER BY month"),
    ("List orders by Ayesha Khan",
     "SELECT orders.id AS id, orders.order_date AS order_date, "
     "orders.status AS status, orders.total AS total FROM orders "
     "JOIN customers ON customers.id = orders.customer_id "
     "WHERE customers.name = 'Ayesha Khan'"),
    ("What is the average rating of the Wireless Mouse?",
     "SELECT AVG(reviews.rating) AS average_rating FROM reviews "
     "JOIN products ON products.id = reviews.product_id "
     "WHERE products.name = 'Wireless Mouse'"),
    ("List low stock products",
     "SELECT id, name, price, stock FROM products WHERE stock < 50"),
    ("List orders after 2026-09-01",
     "SELECT id, customer_id, order_date, total FROM orders "
     "WHERE order_date > '2026-09-01'"),
]


def normalise(sql: str) -> str:
    return re.sub(r"\s+", " ", sql.strip()).upper()


def run_benchmark() -> dict:
    results = []
    for question, gold in QUESTIONS:
        got = parse(question).sql
        ok = got is not None and normalise(got) == normalise(gold)
        results.append({"question": question, "gold": gold, "got": got, "pass": ok})
    passed = sum(r["pass"] for r in results)
    return {"total": len(results), "passed": passed,
            "score": passed / len(results), "results": results}
