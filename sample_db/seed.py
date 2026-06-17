"""
Seed the bundled sample SQLite database with demo data.

Run from the repo root:

    python sample_db/seed.py

This creates sample_db/sample.db (if it doesn't exist), applies
schema.sql, and inserts a small set of realistic demo rows so every
endpoint in the API has data to work with — no MSSQL setup required.

Re-running this script wipes and recreates the sample database.
"""

import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "sample.db"
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


def seed() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA_PATH.read_text())

    cur = conn.cursor()

    # ── Customers ───────────────────────────────────────────
    customers = [
        ("Anita Rao", "retail", "South", "9000000001", "anita@example.com"),
        ("Suresh Traders", "wholesale", "West", "9000000002", "suresh@example.com"),
        ("Global Corp Pvt Ltd", "corporate", "North", "9000000003", "accounts@globalcorp.example"),
        ("Meena Stores", "retail", "South", "9000000004", "meena@example.com"),
        ("Kumar & Sons", "wholesale", "East", "9000000005", "kumar@example.com"),
    ]
    cur.executemany(
        "INSERT INTO Customers (Name, Segment, Region, Phone, Email) VALUES (?, ?, ?, ?, ?)",
        customers,
    )

    # ── Products ────────────────────────────────────────────
    products = [
        ("Basmati Rice 5kg", "Groceries", "₹1K–₹5K", 650.0),
        ("Toned Milk 1L", "Dairy", "under ₹1K", 60.0),
        ("Sunflower Oil 1L", "Groceries", "under ₹1K", 180.0),
        ("Wheat Flour 5kg", "Groceries", "under ₹1K", 280.0),
        ("LED Bulb 9W", "Electricals", "under ₹1K", 120.0),
        ("Office Chair", "Furniture", "₹5K–₹10K", 6500.0),
        ("A4 Paper Ream", "Stationery", "under ₹1K", 320.0),
        ("Printer Toner Cartridge", "Stationery", "₹1K–₹5K", 3200.0),
        ("Steel Almirah", "Furniture", "₹10K–₹50K", 18000.0),
        ("Desktop Computer", "Electronics", "₹50K–₹1L", 55000.0),
    ]
    cur.executemany(
        "INSERT INTO Products (Name, Category, PriceRange, UnitPrice) VALUES (?, ?, ?, ?)",
        products,
    )

    # ── Inventory ───────────────────────────────────────────
    # ProductID 1..10 (matches insertion order above)
    inventory = [
        (1, 45, 20),
        (2, 120, 50),
        (3, 8, 15),    # low stock
        (4, 5, 10),    # low stock
        (5, 200, 50),
        (6, 12, 5),
        (7, 30, 20),
        (8, 3, 10),    # low stock
        (9, 7, 5),
        (10, 2, 5),    # low stock
    ]
    cur.executemany(
        "INSERT INTO Inventory (ProductID, CurrentStock, ReorderLevel) VALUES (?, ?, ?)",
        inventory,
    )

    # ── Orders + OrderItems ─────────────────────────────────
    today = date.today()
    orders = []
    order_items = []

    # (customer_id, months_ago, [(product_id, qty), ...], terms, gst, order_type)
    sample_plan = [
        (1, 0, [(1, 2), (2, 4)], "Cash", 18, "standard"),
        (1, 1, [(3, 1), (4, 2)], "Cash", 18, "standard"),
        (1, 2, [(1, 1), (5, 3)], "Cash", 18, "standard"),
        (2, 0, [(1, 10), (4, 10), (3, 5)], "Net 30", 18, "wholesale"),
        (2, 1, [(1, 8), (4, 8)], "Net 30", 18, "wholesale"),
        (2, 3, [(1, 12), (3, 6)], "Net 30", 18, "wholesale"),
        (3, 0, [(9, 1), (10, 2), (8, 5)], "Net 45", 18, "corporate"),
        (3, 2, [(6, 4), (7, 10)], "Net 45", 18, "corporate"),
        (3, 4, [(10, 1), (8, 3)], "Net 45", 18, "corporate"),
        (4, 0, [(2, 6), (3, 2)], "Cash", 18, "standard"),
        (4, 1, [(2, 5), (4, 1)], "Cash", 18, "standard"),
        (5, 0, [(1, 20), (3, 10), (4, 10)], "Net 30", 18, "wholesale"),
        (5, 2, [(1, 15), (3, 8)], "Net 30", 18, "wholesale"),
        (5, 5, [(1, 10)], "Net 30", 18, "wholesale"),
    ]

    product_price = {i + 1: p[3] for i, p in enumerate(products)}

    for customer_id, months_ago, items, terms, gst, order_type in sample_plan:
        order_date = (today - timedelta(days=30 * months_ago)).isoformat()
        total = sum(product_price[pid] * qty for pid, qty in items)
        orders.append((customer_id, order_date, terms, gst, order_type, total))

    cur.executemany(
        "INSERT INTO Orders (CustomerID, OrderDate, PaymentTerms, GSTRate, OrderType, TotalAmount) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        orders,
    )

    # Map order rows back to their IDs (autoincrement starts at 1, in insertion order)
    order_ids = [row[0] for row in cur.execute("SELECT ID FROM Orders ORDER BY ID")]

    for order_id, plan in zip(order_ids, sample_plan):
        _, _, items, _, _, _ = plan
        for product_id, qty in items:
            order_items.append((order_id, product_id, qty, product_price[product_id]))

    cur.executemany(
        "INSERT INTO OrderItems (OrderID, ProductID, Quantity, UnitPrice) VALUES (?, ?, ?, ?)",
        order_items,
    )

    # ── Purchase Orders ─────────────────────────────────────
    purchase_orders = [
        (3, (today - timedelta(days=20)).isoformat(), "delivered", (today - timedelta(days=10)).isoformat(), 50),
        (4, (today - timedelta(days=15)).isoformat(), "pending", (today + timedelta(days=5)).isoformat(), 30),
        (8, (today - timedelta(days=10)).isoformat(), "pending", (today + timedelta(days=7)).isoformat(), 20),
        (10, (today - timedelta(days=5)).isoformat(), "ordered", (today + timedelta(days=14)).isoformat(), 5),
    ]
    cur.executemany(
        "INSERT INTO PurchaseOrders (ProductID, OrderDate, Status, ExpectedDelivery, OrderQuantity) "
        "VALUES (?, ?, ?, ?, ?)",
        purchase_orders,
    )

    # ── Form Patterns (for POS autofill) ───────────────────
    form_patterns = [
        ("customer", "payment_terms", "30 days", 25),
        ("customer", "gst_rate", "18%", 40),
        ("order", "order_type", "standard", 30),
        ("order", "payment_terms", "Cash", 18),
        ("product", "category", "Groceries", 22),
    ]
    cur.executemany(
        "INSERT INTO FormPatterns (FormType, FieldName, CommonValue, Frequency) VALUES (?, ?, ?, ?)",
        form_patterns,
    )

    conn.commit()
    conn.close()
    print(f"Seeded sample database at {DB_PATH}")


if __name__ == "__main__":
    seed()
