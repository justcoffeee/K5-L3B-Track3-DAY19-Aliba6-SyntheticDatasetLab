"""Sinh DB SQLite nhỏ (shop) từ seed. Cùng seed -> cùng dữ liệu.

Verifier dùng nhiều bản DB cùng schema nhưng khác dữ liệu để bắt câu SQL hardcode đáp án.
"""
from __future__ import annotations

import random
import sqlite3

SCHEMA = """
CREATE TABLE customers (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    city TEXT NOT NULL,
    signup_year INTEGER NOT NULL
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_date TEXT NOT NULL,          -- 'YYYY-MM-DD'
    status TEXT NOT NULL               -- 'delivered' | 'cancelled' | 'pending'
);
CREATE TABLE order_items (
    order_id INTEGER NOT NULL REFERENCES orders(id),
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL
);
""".strip()

CITIES = ["Ha Noi", "Hai Phong", "Da Nang", "Hue", "Can Tho", "Ho Chi Minh"]
CATEGORIES = ["book", "electronics", "toy", "food", "clothing"]
STATUSES = ["delivered", "cancelled", "pending"]
YEARS = [2022, 2023, 2024]
FIRST = ["An", "Binh", "Chi", "Dung", "Giang", "Hoa", "Khanh", "Linh", "Minh", "Nam",
         "Oanh", "Phuc", "Quang", "Son", "Trang", "Uyen", "Vy", "Yen"]
LAST = ["Nguyen", "Tran", "Le", "Pham", "Hoang", "Vu", "Dang", "Bui"]
PRODUCT_WORDS = {
    "book": ["Notebook", "Novel", "Atlas", "Dictionary", "Comic"],
    "electronics": ["Phone", "Headset", "Charger", "Speaker", "Mouse"],
    "toy": ["Puzzle", "Robot", "Ball", "Kite", "Lego"],
    "food": ["Coffee", "Tea", "Rice", "Candy", "Noodle"],
    "clothing": ["Shirt", "Hat", "Jacket", "Scarf", "Socks"],
}


def build_db(seed: int) -> sqlite3.Connection:
    """Tạo DB trong RAM. Số dòng cũng thay đổi theo seed."""
    rng = random.Random(seed)
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA)

    n_cust = rng.randint(28, 40)
    # tên khách là duy nhất, để câu hỏi "liệt kê tên" không mơ hồ giữa có/không DISTINCT
    names = rng.sample([f"{l} {f}" for l in LAST for f in FIRST], k=n_cust)
    for cid, name in enumerate(names, start=1):
        conn.execute("INSERT INTO customers VALUES (?,?,?,?)",
                     (cid, name, rng.choice(CITIES), rng.choice(YEARS)))

    pid = 0
    for cat in CATEGORIES:
        for word in rng.sample(PRODUCT_WORDS[cat], k=rng.randint(3, 5)):
            pid += 1
            price = round(rng.uniform(2, 120), 2)
            conn.execute("INSERT INTO products VALUES (?,?,?,?)",
                         (pid, f"{word} {pid}", cat, price))
    n_prod = pid

    n_orders = rng.randint(70, 110)
    for oid in range(1, n_orders + 1):
        # vài khách không bao giờ đặt hàng, để task "khách chưa mua" có đáp án
        cust = rng.randint(1, n_cust - 3)
        date = f"{rng.choice(YEARS)}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        status = rng.choices(STATUSES, weights=[6, 2, 2])[0]
        conn.execute("INSERT INTO orders VALUES (?,?,?,?)", (oid, cust, date, status))
        for prod in rng.sample(range(1, n_prod + 1), k=rng.randint(1, 4)):
            conn.execute("INSERT INTO order_items VALUES (?,?,?)",
                         (oid, prod, rng.randint(1, 5)))
    conn.commit()
    return conn
