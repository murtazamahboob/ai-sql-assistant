"""Natural language -> SQL for the bundled shop database.

Rule-based and deterministic: the parser recognises a fixed set of
question shapes over a fixed schema, builds a structured ``Query``,
and the SQL generator renders it. Nothing is guessed silently —
an ambiguous question (``top customers`` with no metric, ``best
products`` with no metric) returns ranked candidates instead of a
single SQL statement, and an unrecognised question returns no SQL
with a list of things it can answer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .schema import (
    CATEGORIES,
    CITIES,
    CUSTOMER_NAMES,
    PRODUCT_NAMES,
    STATUSES,
    TIERS,
)

MONTHS = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5,
    "june": 6, "july": 7, "august": 8, "september": 9, "october": 10,
    "november": 11, "december": 12,
}


@dataclass
class Query:
    select: list[tuple[str, str]]  # (expression, alias)
    from_clause: str
    joins: list[str] = field(default_factory=list)
    where: list[str] = field(default_factory=list)
    group_by: list[str] = field(default_factory=list)
    order_by: str = ""
    order_dir: str = ""
    limit: int | None = None


@dataclass
class ParseResult:
    sql: str | None
    query: Query | None
    confidence: float
    assumptions: list[str] = field(default_factory=list)
    candidates: list[Query] = field(default_factory=list)
    message: str = ""


def render(query: Query) -> str:
    """Render a Query as one canonical SQL string."""
    parts = ["SELECT " + ", ".join(
        expr if expr == alias else f"{expr} AS {alias}"
        for expr, alias in query.select)]
    parts.append("FROM " + query.from_clause)
    parts.extend(query.joins)
    if query.where:
        parts.append("WHERE " + " AND ".join(query.where))
    if query.group_by:
        parts.append("GROUP BY " + ", ".join(query.group_by))
    if query.order_by:
        parts.append("ORDER BY " + query.order_by +
                     (f" {query.order_dir}" if query.order_dir else ""))
    if query.limit is not None:
        parts.append(f"LIMIT {query.limit}")
    return " ".join(parts)


def _month_range(text: str) -> tuple[str, str] | None:
    m = re.search(r"(january|february|march|april|may|june|july|august|"
                  r"september|october|november|december)\s+(\d{4})", text)
    if not m:
        return None
    month, year = MONTHS[m.group(1)], int(m.group(2))
    start = f"{year:04d}-{month:02d}-01"
    end_month, end_year = (month + 1, year) if month < 12 else (1, year + 1)
    return start, f"{end_year:04d}-{end_month:02d}-01"


def _date_filters(text: str, column: str) -> list[str]:
    filters: list[str] = []
    m = re.search(r"between\s+(\d{4}-\d{2}-\d{2})\s+and\s+(\d{4}-\d{2}-\d{2})", text)
    if m:
        return [f"{column} >= '{m.group(1)}'", f"{column} <= '{m.group(2)}'"]
    rng = _month_range(text)
    if rng:
        return [f"{column} >= '{rng[0]}'", f"{column} < '{rng[1]}'"]
    m = re.search(r"after\s+(\d{4}-\d{2}-\d{2})", text)
    if m:
        filters.append(f"{column} > '{m.group(1)}'")
    m = re.search(r"before\s+(\d{4}-\d{2}-\d{2})", text)
    if m:
        filters.append(f"{column} < '{m.group(1)}'")
    m = re.search(r"\bin\s+(\d{4})\b", text)
    if m and not rng:
        y = m.group(1)
        filters += [f"{column} >= '{y}-01-01'", f"{column} < '{int(y) + 1}-01-01'"]
    return filters


def _top_n(text: str, default: int = 5) -> int:
    m = re.search(r"top\s+(\d+)", text)
    return int(m.group(1)) if m else default


def _find(haystack: str, options: list[str]) -> str | None:
    for opt in options:
        if opt.lower() in haystack:
            return opt
    return None


def _customer(text: str) -> str | None:
    for low, proper in CUSTOMER_NAMES.items():
        if low in text:
            return proper
    return None


def _product(text: str) -> str | None:
    for low, proper in PRODUCT_NAMES.items():
        if low in text:
            return proper
    return None


def _revenue_query(where: list[str], group_by: list[str] | None = None,
                   select_extra: list[tuple[str, str]] | None = None) -> Query:
    select = select_extra or [("SUM(total)", "total_revenue")]
    return Query(select=select, from_clause="orders",
                 where=["status <> 'cancelled'"] + where,
                 group_by=group_by or [])


def parse(question: str) -> ParseResult:
    """Parse one question. Returns SQL, or candidates / no SQL."""
    text = re.sub(r"\s+", " ", question.strip().lower().rstrip("?"))
    assumptions: list[str] = []

    # --- ambiguous questions: never guess the metric silently ---
    if re.search(r"\btop\s+customers\b", text) and "by" not in text:
        return ParseResult(
            sql=None, query=None, confidence=0.5,
            candidates=[_top_customers("spend", 3), _top_customers("orders", 3)],
            message="Ambiguous: 'top customers' could mean by total spend "
                    "or by number of orders. Two candidates below — pick one.")
    if re.search(r"\bbest\s+products\b", text) and "by" not in text:
        return ParseResult(
            sql=None, query=None, confidence=0.5,
            candidates=[_top_products("revenue", 3), _top_products("rating", 3)],
            message="Ambiguous: 'best products' could mean by revenue or by "
                    "average rating. Two candidates below — pick one.")

    # --- top customers / products ---
    if "top" in text and "customer" in text:
        metric = "spend" if "spend" in text or "spent" in text or "revenue" in text \
            else "orders"
        return ParseResult(sql=render(_top_customers(metric, _top_n(text))),
                           query=_top_customers(metric, _top_n(text)),
                           confidence=0.95)
    if "top" in text and "product" in text:
        metric = ("rating" if "rating" in text else
                  "quantity" if "quantity" in text or "sold" in text else "revenue")
        return ParseResult(sql=render(_top_products(metric, _top_n(text))),
                           query=_top_products(metric, _top_n(text)),
                           confidence=0.95)

    # --- revenue by ... ---
    if "revenue by" in text or "sales by" in text:
        if "category" in text:
            q = Query(
                select=[("products.category", "category"),
                        ("SUM(order_items.quantity * order_items.unit_price)", "revenue")],
                from_clause="products",
                joins=["JOIN order_items ON order_items.product_id = products.id",
                       "JOIN orders ON orders.id = order_items.order_id"],
                where=["orders.status <> 'cancelled'"],
                group_by=["products.category"],
                order_by="revenue", order_dir="DESC")
            return ParseResult(sql=render(q), query=q, confidence=0.95,
                               assumptions=["Revenue excludes cancelled orders."])
        if "month" in text:
            q = Query(
                select=[("strftime('%Y-%m', order_date)", "month"),
                        ("SUM(total)", "total_revenue")],
                from_clause="orders",
                where=["status <> 'cancelled'"],
                group_by=["month"], order_by="month")
            return ParseResult(sql=render(q), query=q, confidence=0.95,
                               assumptions=["Revenue excludes cancelled orders."])

    # --- totals / averages ---
    if "total revenue" in text or "total sales" in text:
        where = _date_filters(text, "order_date")
        q = _revenue_query(where)
        return ParseResult(sql=render(q), query=q, confidence=0.95,
                           assumptions=["Revenue excludes cancelled orders."])
    if "average order value" in text or "average order total" in text:
        q = Query(select=[("AVG(total)", "average_order_value")],
                  from_clause="orders", where=["status <> 'cancelled'"])
        return ParseResult(sql=render(q), query=q, confidence=0.95,
                           assumptions=["Average excludes cancelled orders."])
    if "average rating" in text:
        product = _product(text)
        if product:
            q = Query(
                select=[("AVG(reviews.rating)", "average_rating")],
                from_clause="reviews",
                joins=["JOIN products ON products.id = reviews.product_id"],
                where=[f"products.name = '{product}'"])
            return ParseResult(sql=render(q), query=q, confidence=0.95)

    # --- counts ---
    if text.startswith("how many") or "how many" in text:
        if "cancelled" in text:
            q = Query(select=[("COUNT(*)", "n")], from_clause="orders",
                      where=["status = 'cancelled'"])
            return ParseResult(sql=render(q), query=q, confidence=0.95)
        table = ("customers" if "customer" in text else
                 "orders" if "order" in text else
                 "products" if "product" in text else None)
        if table:
            return ParseResult(sql=render(Query(select=[("COUNT(*)", "n")],
                                                from_clause=table)),
                               query=Query(select=[("COUNT(*)", "n")],
                                           from_clause=table), confidence=0.95)

    # --- orders by a named customer ---
    customer = _customer(text)
    if customer and "order" in text:
        q = Query(
            select=[("orders.id", "id"), ("orders.order_date", "order_date"),
                    ("orders.status", "status"), ("orders.total", "total")],
            from_clause="orders",
            joins=["JOIN customers ON customers.id = orders.customer_id"],
            where=[f"customers.name = '{customer}'"])
        return ParseResult(sql=render(q), query=q, confidence=0.95)

    # --- list products ---
    if "product" in text:
        category = _find(text, [c.lower() for c in CATEGORIES])
        price = re.search(r"(?:under|below|less than|cheaper than)\s*\$?(\d+(?:\.\d+)?)", text)
        over = re.search(r"(?:over|above|more than)\s*\$?(\d+(?:\.\d+)?)", text)
        where: list[str] = []
        if category:
            where.append(f"category = '{category}'")
        if price:
            where.append(f"price < {price.group(1)}")
        if over:
            where.append(f"price > {over.group(1)}")
        if "low stock" in text:
            where.append("stock < 50")
        if "most expensive" in text or "cheapest" in text:
            direction = "DESC" if "most expensive" in text else "ASC"
            q = Query(select=[("id", "id"), ("name", "name"),
                              ("price", "price"), ("stock", "stock")],
                      from_clause="products", where=where,
                      order_by="price", order_dir=direction, limit=1)
            return ParseResult(sql=render(q), query=q, confidence=0.95)
        q = Query(select=[("id", "id"), ("name", "name"),
                          ("price", "price"), ("stock", "stock")],
                  from_clause="products", where=where)
        return ParseResult(sql=render(q), query=q, confidence=0.9)

    # --- list customers ---
    if "customer" in text:
        city = _find(text, [c.lower() for c in CITIES])
        tier = _find(text, [t.lower() for t in TIERS])
        where = []
        if city:
            where.append(f"city = '{city.title()}'")
        if tier:
            where.append(f"tier = '{tier}'")
        q = Query(select=[("id", "id"), ("name", "name"),
                          ("city", "city"), ("tier", "tier")],
                  from_clause="customers", where=where)
        return ParseResult(sql=render(q), query=q, confidence=0.9)

    # --- list orders ---
    if "order" in text:
        status = _find(text, [s.lower() for s in STATUSES])
        where = _date_filters(text, "order_date")
        if status:
            where.append(f"status = '{status}'")
        q = Query(select=[("id", "id"), ("customer_id", "customer_id"),
                          ("order_date", "order_date"), ("total", "total")],
                  from_clause="orders", where=where)
        return ParseResult(sql=render(q), query=q, confidence=0.9)

    return ParseResult(
        sql=None, query=None, confidence=0.0,
        message="I can't answer that yet. I can answer counts, totals, "
                "top customers/products, revenue by category or month, "
                "and lists of customers, products and orders — try "
                "'What is the total revenue?' or 'Top 3 products by revenue'.")


def _top_customers(metric: str, n: int) -> Query:
    if metric == "spend":
        return Query(
            select=[("customers.name", "customer"),
                    ("SUM(orders.total)", "total_spent")],
            from_clause="customers",
            joins=["JOIN orders ON orders.customer_id = customers.id"],
            where=["orders.status <> 'cancelled'"],
            group_by=["customers.id", "customers.name"],
            order_by="total_spent", order_dir="DESC", limit=n)
    return Query(
        select=[("customers.name", "customer"),
                ("COUNT(orders.id)", "order_count")],
        from_clause="customers",
        joins=["JOIN orders ON orders.customer_id = customers.id"],
        group_by=["customers.id", "customers.name"],
        order_by="order_count", order_dir="DESC", limit=n)


def _top_products(metric: str, n: int) -> Query:
    if metric == "rating":
        return Query(
            select=[("products.name", "product"),
                    ("AVG(reviews.rating)", "average_rating")],
            from_clause="products",
            joins=["JOIN reviews ON reviews.product_id = products.id"],
            group_by=["products.id", "products.name"],
            order_by="average_rating", order_dir="DESC", limit=n)
    if metric == "quantity":
        return Query(
            select=[("products.name", "product"),
                    ("SUM(order_items.quantity)", "quantity_sold")],
            from_clause="products",
            joins=["JOIN order_items ON order_items.product_id = products.id",
                   "JOIN orders ON orders.id = order_items.order_id"],
            where=["orders.status <> 'cancelled'"],
            group_by=["products.id", "products.name"],
            order_by="quantity_sold", order_dir="DESC", limit=n)
    return Query(
        select=[("products.name", "product"),
                ("SUM(order_items.quantity * order_items.unit_price)", "revenue")],
        from_clause="products",
        joins=["JOIN order_items ON order_items.product_id = products.id",
               "JOIN orders ON orders.id = order_items.order_id"],
        where=["orders.status <> 'cancelled'"],
        group_by=["products.id", "products.name"],
        order_by="revenue", order_dir="DESC", limit=n)
