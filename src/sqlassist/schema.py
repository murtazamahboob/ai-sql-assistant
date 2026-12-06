"""Bundled demo database: a small fictional shop.

The database is generated from Python data every time it is needed
(``build_db``), so no binary ``.db`` file has to be committed — the web
editor cannot paste binary files, and a generated database is always
in sync with the schema. All people, products and dates are fictional.
"""

from __future__ import annotations

import sqlite3

SCHEMA = """
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    country TEXT NOT NULL,
    signup_date TEXT NOT NULL,
    tier TEXT NOT NULL
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL,
    stock INTEGER NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_date TEXT NOT NULL,
    status TEXT NOT NULL,
    total REAL NOT NULL
);
CREATE TABLE order_items (
    id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL,
    unit_price REAL NOT NULL
);
CREATE TABLE reviews (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id),
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    rating INTEGER NOT NULL,
    review_date TEXT NOT NULL
);
"""

CUSTOMERS = [
    (1, "Ayesha Khan", "Lahore", "Pakistan", "2026-01-15", "gold"),
    (2, "Bilal Ahmed", "Karachi", "Pakistan", "2026-02-03", "silver"),
    (3, "Sara Malik", "Islamabad", "Pakistan", "2026-01-28", "gold"),
    (4, "Chen Wei", "Shanghai", "China", "2026-03-10", "bronze"),
    (5, "Omar Farooq", "Lahore", "Pakistan", "2026-04-02", "silver"),
    (6, "Emma Novak", "Berlin", "Germany", "2026-02-20", "bronze"),
    (7, "Danial Raza", "Karachi", "Pakistan", "2026-05-11", "gold"),
    (8, "Hina Tariq", "Faisalabad", "Pakistan", "2026-03-22", "silver"),
]

PRODUCTS = [
    (1, "Wireless Mouse", "electronics", 25.00, 120),
    (2, "Mechanical Keyboard", "electronics", 89.00, 45),
    (3, "Cotton T-Shirt", "apparel", 19.00, 200),
    (4, "Running Shoes", "apparel", 79.00, 60),
    (5, "Coffee Maker", "home", 59.00, 30),
    (6, "Desk Lamp", "home", 34.00, 80),
    (7, "Notebook Set", "stationery", 12.00, 300),
    (8, "Water Bottle", "home", 15.00, 150),
]

# (order_id, customer_id, order_date, status)
ORDERS = [
    (101, 1, "2026-06-05", "delivered"),
    (102, 2, "2026-06-12", "delivered"),
    (103, 1, "2026-07-02", "shipped"),
    (104, 3, "2026-06-20", "delivered"),
    (105, 4, "2026-07-15", "delivered"),
    (106, 5, "2026-08-01", "cancelled"),
    (107, 2, "2026-08-10", "delivered"),
    (108, 6, "2026-08-22", "delivered"),
    (109, 7, "2026-09-03", "delivered"),
    (110, 3, "2026-09-14", "delivered"),
    (111, 8, "2026-10-02", "shipped"),
    (112, 1, "2026-10-19", "delivered"),
]

# (order_id, product_id, quantity) — unit_price is taken from PRODUCTS.
ITEMS = [
    (101, 1, 2), (101, 7, 3),
    (102, 2, 1), (102, 1, 1),
    (103, 4, 1), (103, 3, 2),
    (104, 5, 1), (104, 6, 1),
    (105, 2, 1), (105, 8, 2),
    (106, 3, 3),
    (107, 1, 1), (107, 6, 2),
    (108, 4, 1), (108, 8, 1),
    (109, 5, 2),
    (110, 2, 1), (110, 1, 2), (110, 7, 5),
    (111, 3, 2), (111, 4, 1),
    (112, 6, 1), (112, 8, 3), (112, 7, 2),
]

REVIEWS = [
    (1, 1, 1, 5, "2026-06-10"),
    (2, 1, 2, 4, "2026-06-15"),
    (3, 2, 3, 5, "2026-06-25"),
    (4, 2, 1, 5, "2026-09-20"),
    (5, 3, 5, 3, "2026-07-10"),
    (6, 4, 6, 4, "2026-08-25"),
    (7, 5, 7, 5, "2026-09-05"),
    (8, 5, 3, 4, "2026-06-22"),
    (9, 6, 2, 4, "2026-08-12"),
    (10, 8, 8, 5, "2026-10-05"),
]

TABLES = {
    "customers": ["id", "name", "city", "country", "signup_date", "tier"],
    "products": ["id", "name", "category", "price", "stock"],
    "orders": ["id", "customer_id", "order_date", "status", "total"],
    "order_items": ["id", "order_id", "product_id", "quantity", "unit_price"],
    "reviews": ["id", "product_id", "customer_id", "rating", "review_date"],
}

CITIES = sorted({c[2] for c in CUSTOMERS})
CATEGORIES = sorted({p[2] for p in PRODUCTS})
TIERS = sorted({c[5] for c in CUSTOMERS})
STATUSES = sorted({o[3] for o in ORDERS})
CUSTOMER_NAMES = {c[1].lower(): c[1] for c in CUSTOMERS}
PRODUCT_NAMES = {p[1].lower(): p[1] for p in PRODUCTS}


def build_db(path: str | None = None) -> sqlite3.Connection:
    """Create the demo database (in memory when ``path`` is None)."""
    conn = sqlite3.connect(path or ":memory:")
    conn.executescript(SCHEMA)
    conn.executemany("INSERT INTO customers VALUES (?,?,?,?,?,?)", CUSTOMERS)
    conn.executemany("INSERT INTO products VALUES (?,?,?,?,?)", PRODUCTS)
    price = {p[0]: p[3] for p in PRODUCTS}
    totals: dict[int, float] = {}
    for order_id, product_id, qty in ITEMS:
        totals[order_id] = totals.get(order_id, 0.0) + qty * price[product_id]
    conn.executemany(
        "INSERT INTO orders VALUES (?,?,?,?,?)",
        [(oid, cid, date, status, round(totals[oid], 2))
         for oid, cid, date, status in ORDERS],
    )
    conn.executemany(
        "INSERT INTO order_items VALUES (?,?,?,?,?)",
        [(i + 1, oid, pid, qty, price[pid])
         for i, (oid, pid, qty) in enumerate(ITEMS)],
    )
    conn.executemany("INSERT INTO reviews VALUES (?,?,?,?,?)", REVIEWS)
    conn.commit()
    return conn


def describe_schema() -> str:
    lines = ["Demo database — fictional shop (8 customers, 8 products, "
             "12 orders, 24 order items, 10 reviews):"]
    for table, cols in TABLES.items():
        lines.append(f"  {table}({', '.join(cols)})")
    return "\n".join(lines)
