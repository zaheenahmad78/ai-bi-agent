import random
from datetime import datetime, timedelta
from sqlalchemy import text
from app.database import SessionLocal

random.seed(42)

NEW_PRODUCTS = [
    ("Tablet", "Electronics", 25000),
    ("Headphones", "Accessories", 3000),
    ("Smartwatch", "Electronics", 12000),
    ("Office Chair", "Furniture", 8000),
    ("Standing Desk", "Furniture", 18000),
    ("Keyboard", "Accessories", 2500),
    ("Monitor", "Electronics", 15000),
    ("Backpack", "Accessories", 1800),
    ("Bookshelf", "Furniture", 6500),
    ("Webcam", "Electronics", 4000),
]

NEW_CUSTOMERS = [
    ("Ananya Iyer", "Chennai"), ("Rohan Gupta", "Pune"),
    ("Kavya Nair", "Hyderabad"), ("Arjun Verma", "Lucknow"),
    ("Ishita Das", "Kolkata"), ("Manish Joshi", "Jaipur"),
    ("Neha Kapoor", "Delhi"), ("Siddharth Rao", "Bangalore"),
    ("Pooja Mishra", "Mumbai"), ("Aditya Singh", "Pune"),
    ("Meera Pillai", "Chennai"), ("Karan Malhotra", "Delhi"),
    ("Divya Reddy", "Hyderabad"), ("Varun Saxena", "Lucknow"),
    ("Tanvi Shah", "Mumbai"), ("Rahul Bose", "Kolkata"),
    ("Simran Kaur", "Delhi"), ("Nikhil Jain", "Jaipur"),
    ("Aarti Menon", "Bangalore"), ("Deepak Yadav", "Lucknow"),
    ("Sneha Patil", "Pune"), ("Harsh Agarwal", "Mumbai"),
    ("Riya Sen", "Kolkata"), ("Amit Chawla", "Delhi"),
    ("Lakshmi Iyer", "Chennai"),
]

db = SessionLocal()
try:
    already = db.execute(
        text("SELECT 1 FROM customers WHERE name = 'Ananya Iyer'")
    ).first()
    if already:
        print("Seed data pehle se maujood hai. Dobara nahi daal raha.")
        raise SystemExit

    # Products
    for name, category, price in NEW_PRODUCTS:
        exists = db.execute(
            text("SELECT 1 FROM products WHERE name = :n"), {"n": name}
        ).first()
        if not exists:
            db.execute(
                text("INSERT INTO products (name, category, price) VALUES (:n, :c, :p)"),
                {"n": name, "c": category, "p": price},
            )

    # Customers
    start = datetime(2026, 6, 1)
    end = datetime(2026, 12, 2)
    span_days = (end - start).days

    for name, city in NEW_CUSTOMERS:
        created = start + timedelta(days=random.randint(0, 60))
        db.execute(
            text("INSERT INTO customers (name, city, created_at) VALUES (:n, :c, :d)"),
            {"n": name, "c": city, "d": created},
        )
    db.flush()

    customer_ids = [r[0] for r in db.execute(text("SELECT id FROM customers"))]
    products = [
        (r[0], float(r[1]))
        for r in db.execute(text("SELECT id, price FROM products"))
    ]

    # Orders (kuch customers zyada kharidte hain, kuch kam)
    weights = [random.choice([1, 1, 2, 3, 5]) for _ in customer_ids]

    for _ in range(150):
        cust = random.choices(customer_ids, weights=weights, k=1)[0]
        prod_id, price = random.choice(products)
        qty = random.randint(1, 3)
        order_date = start + timedelta(
            days=random.randint(0, span_days), hours=random.randint(8, 21)
        )
        db.execute(
            text(
                "INSERT INTO orders (customer_id, product_id, quantity, total_amount, order_date) "
                "VALUES (:c, :p, :q, :t, :d)"
            ),
            {"c": cust, "p": prod_id, "q": qty, "t": price * qty, "d": order_date},
        )

    db.commit()
    print("Done! 25 customers, 10 products aur 150 orders add ho gaye.")
except SystemExit:
    pass
except Exception as e:
    db.rollback()
    print("Error:", e)
finally:
    db.close()