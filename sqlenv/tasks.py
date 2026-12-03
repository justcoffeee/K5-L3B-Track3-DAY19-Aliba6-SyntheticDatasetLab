"""Các mẫu câu hỏi (template) và cách sinh task từ seed.

Mỗi task có: câu hỏi tiếng Việt, câu SQL chuẩn (gold), có cần đúng thứ tự không,
và (với task có LIMIT / "nhiều nhất") một câu SQL xếp hạng để kiểm tra có hoà điểm không.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Callable

from .db import CATEGORIES, CITIES, STATUSES, YEARS


@dataclass
class Task:
    task_id: str
    template: str
    question: str
    gold_sql: str
    order_matters: bool = False
    # Câu SQL trả về toàn bộ bảng xếp hạng, cột cuối là điểm. Dùng để loại DB có hoà ở vị trí cắt.
    rank_sql: str | None = None
    limit: int | None = None
    params: dict = field(default_factory=dict)


@dataclass
class Template:
    name: str
    sample: Callable[[random.Random], dict]
    question: str
    gold: str
    order_matters: bool = False
    rank: str | None = None
    limit_key: str | None = None


DELIVERED_SPEND = """
SELECT c.name, ROUND(SUM(p.price * oi.quantity), 2) AS spend
FROM customers c
JOIN orders o ON o.customer_id = c.id
JOIN order_items oi ON oi.order_id = o.id
JOIN products p ON p.id = oi.product_id
WHERE o.status = 'delivered'
GROUP BY c.id
ORDER BY spend DESC
"""

TEMPLATES: list[Template] = [
    Template(
        "count_city",
        lambda r: {"city": r.choice(CITIES)},
        "Có bao nhiêu khách hàng ở thành phố '{city}'?",
        "SELECT COUNT(*) FROM customers WHERE city = '{city}'",
    ),
    Template(
        "cheap_products",
        lambda r: {"cat": r.choice(CATEGORIES), "price": r.choice([30, 50, 70, 90])},
        "Liệt kê tên các sản phẩm thuộc danh mục '{cat}' có giá dưới {price}.",
        "SELECT name FROM products WHERE category = '{cat}' AND price < {price}",
    ),
    Template(
        "revenue_status_year",
        lambda r: {"status": r.choice(STATUSES), "year": r.choice(YEARS)},
        "Tổng doanh thu (giá x số lượng) của các đơn hàng có trạng thái '{status}' "
        "đặt trong năm {year} là bao nhiêu? Làm tròn 2 chữ số thập phân.",
        """SELECT ROUND(SUM(p.price * oi.quantity), 2)
FROM orders o JOIN order_items oi ON oi.order_id = o.id
JOIN products p ON p.id = oi.product_id
WHERE o.status = '{status}' AND substr(o.order_date, 1, 4) = '{year}'""",
    ),
    Template(
        "top_customers",
        lambda r: {"n": r.choice([3, 5])},
        "Cho biết tên và tổng chi tiêu (giá x số lượng, chỉ tính đơn 'delivered', làm tròn 2 chữ số) "
        "của {n} khách hàng chi tiêu nhiều nhất, sắp xếp giảm dần theo chi tiêu.",
        DELIVERED_SPEND.strip() + "\nLIMIT {n}",
        order_matters=True,
        rank=DELIVERED_SPEND.strip(),
        limit_key="n",
    ),
    Template(
        "no_orders",
        lambda r: {},
        "Liệt kê tên các khách hàng chưa từng đặt đơn hàng nào.",
        "SELECT name FROM customers WHERE id NOT IN (SELECT customer_id FROM orders)",
    ),
    Template(
        "orders_per_city",
        lambda r: {"status": r.choice(STATUSES)},
        "Với mỗi thành phố có ít nhất một đơn hàng trạng thái '{status}', đếm số đơn hàng "
        "trạng thái đó của khách ở thành phố này. Trả về tên thành phố và số đơn.",
        """SELECT c.city, COUNT(*) FROM orders o JOIN customers c ON c.id = o.customer_id
WHERE o.status = '{status}' GROUP BY c.city""",
    ),
    Template(
        "best_category_qty",
        lambda r: {"year": r.choice(YEARS)},
        "Danh mục sản phẩm nào có tổng số lượng bán ra (mọi trạng thái đơn) nhiều nhất trong năm {year}? "
        "Chỉ trả về tên danh mục.",
        """SELECT p.category FROM order_items oi
JOIN orders o ON o.id = oi.order_id JOIN products p ON p.id = oi.product_id
WHERE substr(o.order_date, 1, 4) = '{year}'
GROUP BY p.category ORDER BY SUM(oi.quantity) DESC LIMIT 1""",
        rank="""SELECT p.category, SUM(oi.quantity) AS q FROM order_items oi
JOIN orders o ON o.id = oi.order_id JOIN products p ON p.id = oi.product_id
WHERE substr(o.order_date, 1, 4) = '{year}'
GROUP BY p.category ORDER BY q DESC""",
        limit_key="_one",
    ),
    Template(
        "avg_price_cat",
        lambda r: {"cat": r.choice(CATEGORIES)},
        "Giá trung bình của các sản phẩm trong danh mục '{cat}' là bao nhiêu? Làm tròn 2 chữ số thập phân.",
        "SELECT ROUND(AVG(price), 2) FROM products WHERE category = '{cat}'",
    ),
    Template(
        "multi_category_customers",
        lambda r: {"k": r.choice([3, 4])},
        "Liệt kê tên các khách hàng đã mua sản phẩm thuộc ít nhất {k} danh mục khác nhau "
        "(tính mọi trạng thái đơn).",
        """SELECT c.name FROM customers c
JOIN orders o ON o.customer_id = c.id
JOIN order_items oi ON oi.order_id = o.id
JOIN products p ON p.id = oi.product_id
GROUP BY c.id HAVING COUNT(DISTINCT p.category) >= {k}""",
    ),
    Template(
        "month_orders",
        lambda r: {"m": r.randint(1, 12), "year": r.choice(YEARS)},
        "Có bao nhiêu đơn hàng được đặt trong tháng {m} năm {year}?",
        "SELECT COUNT(*) FROM orders WHERE order_date LIKE '{year}-' || printf('%02d', {m}) || '-%'",
    ),
    Template(
        "most_cancelled_city",
        lambda r: {},
        "Thành phố nào có nhiều đơn hàng bị huỷ (status 'cancelled') nhất? "
        "Trả về tên thành phố và số đơn bị huỷ.",
        """SELECT c.city, COUNT(*) AS n FROM orders o JOIN customers c ON c.id = o.customer_id
WHERE o.status = 'cancelled' GROUP BY c.city ORDER BY n DESC LIMIT 1""",
        rank="""SELECT c.city, COUNT(*) AS n FROM orders o JOIN customers c ON c.id = o.customer_id
WHERE o.status = 'cancelled' GROUP BY c.city ORDER BY n DESC""",
        limit_key="_one",
    ),
    Template(
        "signup_year_buyers",
        lambda r: {"year": r.choice(YEARS)},
        "Có bao nhiêu khách hàng đăng ký năm {year} đã có ít nhất một đơn hàng 'delivered'?",
        """SELECT COUNT(DISTINCT c.id) FROM customers c JOIN orders o ON o.customer_id = c.id
WHERE c.signup_year = {year} AND o.status = 'delivered'""",
    ),
]

TEMPLATE_BY_NAME = {t.name: t for t in TEMPLATES}


def make_task(seed: int) -> Task:
    """reset(seed) phía task: cùng seed -> cùng template và tham số."""
    rng = random.Random(seed)
    tpl = TEMPLATES[seed % len(TEMPLATES)]  # chia đều các template
    params = tpl.sample(rng)
    limit = None
    if tpl.limit_key == "_one":
        limit = 1
    elif tpl.limit_key:
        limit = params[tpl.limit_key]
    return Task(
        task_id=f"{tpl.name}-{seed}",
        template=tpl.name,
        question=tpl.question.format(**params),
        gold_sql=tpl.gold.format(**params),
        order_matters=tpl.order_matters,
        rank_sql=tpl.rank.format(**params) if tpl.rank else None,
        limit=limit,
        params=params,
    )
