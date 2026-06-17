"""
app/db/queries.py — All SQL queries in one place.

Why here and not inline in routes?
- Table/column names are defined ONCE. Renaming a column = one edit here,
  not hunting across 10 route files.
- Queries are testable in isolation.
- When you move from the sample SQLite DB to your real MSSQL schema,
  you update this file only.

Each constant is a plain SQL string. The app/database.py layer handles
the SQLite↔MSSQL dialect translation automatically (TOP, GETDATE, etc.).

TODO: search for "# SCHEMA:" comments and update the referenced
table/column names to match your real database schema.
"""

# ─────────────────────────────────────────────────────────────────
# ERP — Inventory
# ─────────────────────────────────────────────────────────────────

# SCHEMA: Products(ID, Category, PriceRange), Inventory(ProductID, CurrentStock, ReorderLevel)  # noqa: E501
#         OrderItems(ProductID, Quantity), PurchaseOrders(ProductID, OrderDate, OrderQuantity)  # noqa: E501
INVENTORY_LOW_STOCK = """
    SELECT
        p.Category,
        i.CurrentStock,
        i.ReorderLevel
    FROM Products p
    JOIN Inventory i ON p.ID = i.ProductID
    WHERE i.CurrentStock < ?
    ORDER BY i.CurrentStock ASC
"""

INVENTORY_REORDER_BASE = """
    SELECT
        p.Category,
        p.PriceRange,
        i.CurrentStock,
        ISNULL(AVG(oi.Quantity), 0)                 AS AvgMonthlySales,
        DATEDIFF(day, MAX(po.OrderDate), GETDATE())  AS LastReorderDaysAgo
    FROM Products p
    JOIN Inventory i ON p.ID = i.ProductID
    LEFT JOIN OrderItems oi ON p.ID = oi.ProductID
    LEFT JOIN PurchaseOrders po ON p.ID = po.ProductID
    WHERE i.CurrentStock < ?
"""
# Append " AND p.Category = ?" when filtering by category
INVENTORY_REORDER_SUFFIX = " GROUP BY p.Category, p.PriceRange, i.CurrentStock"

# ─────────────────────────────────────────────────────────────────
# ERP — Invoice
# ─────────────────────────────────────────────────────────────────

# SCHEMA: Orders(ID, OrderDate, PaymentTerms, GSTRate, OrderType)
#         OrderItems(OrderID, ID, Quantity, UnitPrice)
INVOICE_ORDER_DETAIL = """
    SELECT
        o.OrderDate,
        o.PaymentTerms,
        o.GSTRate,
        o.OrderType,
        COUNT(oi.ID)                    AS ItemCount,
        SUM(oi.Quantity * oi.UnitPrice) AS SubTotal
    FROM Orders o
    JOIN OrderItems oi ON o.ID = oi.OrderID
    WHERE o.ID = ?
    GROUP BY o.OrderDate, o.PaymentTerms, o.GSTRate, o.OrderType
"""

# ─────────────────────────────────────────────────────────────────
# ERP — Purchase Orders
# ─────────────────────────────────────────────────────────────────

# SCHEMA: PurchaseOrders(ProductID, OrderDate, Status, ExpectedDelivery, OrderQuantity)
#         Products(ID, Category)
PURCHASE_ORDERS_LIST = """
    SELECT TOP (?)
        po.OrderDate,
        po.Status,
        po.ExpectedDelivery,
        p.Category,
        po.OrderQuantity
    FROM PurchaseOrders po
    JOIN Products p ON po.ProductID = p.ID
    ORDER BY po.OrderDate DESC
"""

PURCHASE_ORDERS_LOW_STOCK = """
    SELECT
        p.Category,
        i.CurrentStock,
        ISNULL(AVG(oi.Quantity), 0) AS AvgMonthlySales,
        MAX(po.OrderQuantity)       AS LastOrderQty
    FROM Products p
    JOIN Inventory i ON p.ID = i.ProductID
    LEFT JOIN OrderItems oi ON p.ID = oi.ProductID
    LEFT JOIN PurchaseOrders po ON p.ID = po.ProductID
    WHERE i.CurrentStock < ?
    GROUP BY p.Category, i.CurrentStock
"""

# ─────────────────────────────────────────────────────────────────
# ERP — Sales Forecast
# ─────────────────────────────────────────────────────────────────

# SCHEMA: Orders(ID, OrderDate), OrderItems(OrderID, ProductID, Quantity)
#         Products(ID, Category)
SALES_FORECAST_TRENDS_6M = """
    SELECT
        p.Category,
        MONTH(o.OrderDate) AS Month,
        YEAR(o.OrderDate)  AS Year,
        COUNT(o.ID)        AS OrderCount,
        SUM(oi.Quantity)   AS TotalQty
    FROM Orders o
    JOIN OrderItems oi ON o.ID = oi.OrderID
    JOIN Products p ON oi.ProductID = p.ID
    WHERE o.OrderDate >= DATEADD(month, -6, GETDATE())
    GROUP BY p.Category, MONTH(o.OrderDate), YEAR(o.OrderDate)
    ORDER BY Year, Month
"""

SALES_TRENDS_BY_MONTHS = """
    SELECT
        p.Category,
        MONTH(o.OrderDate) AS Month,
        COUNT(o.ID)        AS OrderCount,
        SUM(oi.Quantity)   AS TotalQty
    FROM Orders o
    JOIN OrderItems oi ON o.ID = oi.OrderID
    JOIN Products p ON oi.ProductID = p.ID
    WHERE o.OrderDate >= DATEADD(month, -?, GETDATE())
    GROUP BY p.Category, MONTH(o.OrderDate)
    ORDER BY Month DESC
"""

# ─────────────────────────────────────────────────────────────────
# POS — Autofill
# ─────────────────────────────────────────────────────────────────

# SCHEMA: FormPatterns(FormType, FieldName, CommonValue, Frequency)
AUTOFILL_PATTERNS = """
    SELECT TOP 20
        FormType,
        FieldName,
        CommonValue,
        Frequency
    FROM FormPatterns
    WHERE FormType = ?
    ORDER BY Frequency DESC
"""

# ─────────────────────────────────────────────────────────────────
# POS — Billing History
# ─────────────────────────────────────────────────────────────────

# SCHEMA: Orders(ID, CustomerID, OrderDate), OrderItems(OrderID, ID, Quantity)
#         Products(ID, Category)
BILLING_HISTORY_LIST = """
    SELECT TOP (?)
        o.OrderDate,
        COUNT(oi.ID)     AS ItemCount,
        p.Category,
        SUM(oi.Quantity) AS TotalQty
    FROM Orders o
    JOIN OrderItems oi ON o.ID = oi.OrderID
    JOIN Products p ON oi.ProductID = p.ID
    WHERE o.CustomerID = ?
    GROUP BY o.OrderDate, p.Category
    ORDER BY o.OrderDate DESC
"""

BILLING_HISTORY_SUMMARY = """
    SELECT
        p.Category,
        COUNT(*)         AS OrderCount,
        SUM(oi.Quantity) AS TotalQty,
        MONTH(o.OrderDate) AS Month
    FROM Orders o
    JOIN OrderItems oi ON o.ID = oi.OrderID
    JOIN Products p ON oi.ProductID = p.ID
    WHERE o.CustomerID = ?
      AND o.OrderDate >= DATEADD(month, -?, GETDATE())
    GROUP BY p.Category, MONTH(o.OrderDate)
    ORDER BY OrderCount DESC
"""

# ─────────────────────────────────────────────────────────────────
# POS — Customer Insights
# ─────────────────────────────────────────────────────────────────

# SCHEMA: Customers(ID, Segment, Region), Orders(ID, CustomerID, OrderDate, TotalAmount)
CUSTOMER_PROFILE = """
    SELECT
        c.Segment,
        c.Region,
        COUNT(DISTINCT o.ID)                         AS TotalOrders,
        AVG(o.TotalAmount)                           AS AvgOrderValue,
        DATEDIFF(day, MAX(o.OrderDate), GETDATE())   AS DaysSinceLastOrder
    FROM Customers c
    JOIN Orders o ON c.ID = o.CustomerID
    WHERE c.ID = ?
    GROUP BY c.Segment, c.Region
"""

CUSTOMER_SEGMENT_ANALYSIS = """
    SELECT
        p.Category,
        COUNT(*)           AS PurchaseCount,
        AVG(oi.Quantity)   AS AvgQty,
        MONTH(o.OrderDate) AS Month
    FROM Orders o
    JOIN Customers c ON o.CustomerID = c.ID
    JOIN OrderItems oi ON o.ID = oi.OrderID
    JOIN Products p ON oi.ProductID = p.ID
    WHERE c.Segment = ?
    GROUP BY p.Category, MONTH(o.OrderDate)
    ORDER BY PurchaseCount DESC
"""

# ─────────────────────────────────────────────────────────────────
# POS — Product Suggestions
# ─────────────────────────────────────────────────────────────────

# SCHEMA: OrderItems(OrderID, ProductID, Quantity), Products(ID, Category, PriceRange)
#         Orders(ID, CustomerID)
PRODUCT_SUGGESTIONS_HISTORY = """
    SELECT TOP 20
        p.Category,
        p.PriceRange,
        COUNT(*)         AS PurchaseCount,
        SUM(oi.Quantity) AS TotalQty
    FROM OrderItems oi
    JOIN Products p ON oi.ProductID = p.ID
    JOIN Orders o ON oi.OrderID = o.ID
    WHERE o.CustomerID = ?
    GROUP BY p.Category, p.PriceRange
    ORDER BY PurchaseCount DESC
"""

# For the IN-clause, build at runtime:
#   placeholders = ",".join("?" * len(ids))
#   PRODUCT_CART_CATEGORIES.format(placeholders=placeholders)
PRODUCT_CART_CATEGORIES = (
    "SELECT Category, PriceRange FROM Products WHERE ID IN ({placeholders})"
)
