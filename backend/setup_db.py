"""Database taiyaar karta hai. Baar baar chalana safe hai.

    python setup_db.py

1. users/query_history aur 8 business tables banata hai
2. Sample data daalta hai (sirf khaali tables mein)
3. READONLY_DB_PASSWORD set ho toh read-only role 'bi_readonly' banata hai
"""
import os
import random
import runpy
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import text

from app import models  # noqa: F401  (tables register karne ke liye)
from app.database import Base, engine
from app.services.schema_catalog import ALL_TABLES

HERE = Path(__file__).parent
READONLY_ROLE = "bi_readonly"


def run_sql_file(conn, name: str):
    conn.exec_driver_sql((HERE / name).read_text(encoding="utf-8"))


def is_empty(conn, table: str) -> bool:
    return conn.execute(text(f"SELECT 1 FROM {table} LIMIT 1")).first() is None


def seed_extra(conn):
    """Naye tables ka data. Fixed seed, isliye har baar same."""
    rng = random.Random(7)
    orders = conn.execute(text("SELECT id, total_amount, order_date FROM orders ORDER BY id")).all()
    products = [r[0] for r in conn.execute(text("SELECT id FROM products ORDER BY id"))]
    customers = [r[0] for r in conn.execute(text("SELECT id FROM customers ORDER BY id"))]

    if is_empty(conn, "suppliers"):
        for name, city in [("Apex Traders", "Mumbai"), ("Bharat Supplies", "Delhi"),
                           ("Crescent Wholesale", "Pune"), ("Deccan Distributors", "Hyderabad"),
                           ("Eastern Mart", "Kolkata")]:
            conn.execute(text("INSERT INTO suppliers (name, city) VALUES (:n, :c)"), {"n": name, "c": city})

    if is_empty(conn, "inventory"):
        suppliers = [r[0] for r in conn.execute(text("SELECT id FROM suppliers ORDER BY id"))]
        for product in products:
            conn.execute(
                text("INSERT INTO inventory (product_id, supplier_id, stock_quantity, reorder_level) "
                     "VALUES (:p, :s, :q, :r)"),
                {"p": product, "s": rng.choice(suppliers), "q": rng.randint(0, 120), "r": rng.choice([10, 20, 30])},
            )

    if is_empty(conn, "payments"):
        for order_id, amount, order_date in orders:
            conn.execute(
                text("INSERT INTO payments (order_id, method, status, amount, paid_at) "
                     "VALUES (:o, :m, :s, :a, :d)"),
                {"o": order_id,
                 "m": rng.choices(["UPI", "Card", "NetBanking", "COD"], [45, 30, 15, 10])[0],
                 "s": rng.choices(["paid", "failed", "pending"], [88, 7, 5])[0],
                 "a": amount, "d": order_date},
            )

    if is_empty(conn, "returns"):
        for order_id, amount, order_date in rng.sample(orders, k=max(1, len(orders) // 8)):
            conn.execute(
                text("INSERT INTO returns (order_id, reason, refund_amount, return_date) "
                     "VALUES (:o, :r, :a, :d)"),
                {"o": order_id,
                 "r": rng.choices(["Damaged", "Wrong item", "Not as described", "Changed mind"], [4, 2, 2, 3])[0],
                 "a": amount, "d": order_date + timedelta(days=rng.randint(2, 12))},
            )

    if is_empty(conn, "support_tickets"):
        for _ in range(60):
            conn.execute(
                text("INSERT INTO support_tickets (customer_id, category, priority, status, created_at) "
                     "VALUES (:c, :cat, :p, :s, :d)"),
                {"c": rng.choice(customers),
                 "cat": rng.choices(["Delivery", "Billing", "Product", "Account"], [5, 3, 4, 1])[0],
                 "p": rng.choices(["low", "medium", "high"], [4, 4, 2])[0],
                 "s": rng.choices(["open", "closed"], [3, 7])[0],
                 "d": datetime(2026, 6, 1) + timedelta(days=rng.randint(0, 183))},
            )


def create_readonly_role(password: str):
    with engine.begin() as conn:
        exists = conn.execute(text("SELECT 1 FROM pg_roles WHERE rolname = :r"), {"r": READONLY_ROLE}).first()
        verb = "ALTER" if exists else "CREATE"
        quoted = password.replace("'", "''")
        raw = conn.execution_options(no_parameters=True)
        raw.exec_driver_sql(f"{verb} ROLE {READONLY_ROLE} LOGIN PASSWORD '{quoted}'")
        database = conn.execute(text("SELECT current_database()")).scalar()
        raw.exec_driver_sql(f'GRANT CONNECT ON DATABASE "{database}" TO {READONLY_ROLE}')
        raw.exec_driver_sql(f"GRANT USAGE ON SCHEMA public TO {READONLY_ROLE}")
        # Sirf business tables. users aur query_history par koi access nahi.
        raw.exec_driver_sql(f"GRANT SELECT ON {', '.join(sorted(ALL_TABLES))} TO {READONLY_ROLE}")
        raw.exec_driver_sql(f"ALTER ROLE {READONLY_ROLE} SET default_transaction_read_only = on")
        raw.exec_driver_sql(f"ALTER ROLE {READONLY_ROLE} SET statement_timeout = '5s'")


def main():
    Base.metadata.create_all(bind=engine)

    with engine.begin() as conn:
        run_sql_file(conn, "schema.sql")
        fresh = is_empty(conn, "customers")
        if fresh:
            run_sql_file(conn, "sample_data.sql")

    runpy.run_path(str(HERE / "seed_data.py"))

    with engine.begin() as conn:
        seed_extra(conn)

    password = os.getenv("READONLY_DB_PASSWORD")
    if password:
        create_readonly_role(password)
        print(f"Read-only role '{READONLY_ROLE}' taiyaar hai.")
    else:
        print("READONLY_DB_PASSWORD set nahi hai, read-only role nahi banaya.")
    print("Database ready.")


if __name__ == "__main__":
    main()
