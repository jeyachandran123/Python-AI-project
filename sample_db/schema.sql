-- Sample database schema (SQLite)
-- Mirrors the table/column names referenced by the MSSQL queries in
-- app/erp and app/pos route files, so the API runs end-to-end out of
-- the box without any external database. Switch DB_TYPE=mssql in .env
-- and point this same schema (via Alembic migrations) at SQL Server
-- for production.

CREATE TABLE IF NOT EXISTS Customers (
    ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Name TEXT NOT NULL,
    Segment TEXT NOT NULL DEFAULT 'retail',      -- retail / wholesale / corporate
    Region TEXT NOT NULL DEFAULT 'unknown',
    Phone TEXT,
    Email TEXT
);

CREATE TABLE IF NOT EXISTS Products (
    ID INTEGER PRIMARY KEY AUTOINCREMENT,
    Name TEXT NOT NULL,
    Category TEXT NOT NULL,
    PriceRange TEXT NOT NULL DEFAULT 'under ₹1K',
    UnitPrice REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS Inventory (
    ProductID INTEGER PRIMARY KEY REFERENCES Products(ID),
    CurrentStock INTEGER NOT NULL DEFAULT 0,
    ReorderLevel INTEGER NOT NULL DEFAULT 10
);

CREATE TABLE IF NOT EXISTS Orders (
    ID INTEGER PRIMARY KEY AUTOINCREMENT,
    CustomerID INTEGER NOT NULL REFERENCES Customers(ID),
    OrderDate TEXT NOT NULL DEFAULT (date('now')),
    PaymentTerms TEXT NOT NULL DEFAULT '30 days',
    GSTRate INTEGER NOT NULL DEFAULT 18,
    OrderType TEXT NOT NULL DEFAULT 'standard',
    TotalAmount REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS OrderItems (
    ID INTEGER PRIMARY KEY AUTOINCREMENT,
    OrderID INTEGER NOT NULL REFERENCES Orders(ID),
    ProductID INTEGER NOT NULL REFERENCES Products(ID),
    Quantity INTEGER NOT NULL DEFAULT 1,
    UnitPrice REAL NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS PurchaseOrders (
    ID INTEGER PRIMARY KEY AUTOINCREMENT,
    ProductID INTEGER NOT NULL REFERENCES Products(ID),
    OrderDate TEXT NOT NULL DEFAULT (date('now')),
    Status TEXT NOT NULL DEFAULT 'pending',
    ExpectedDelivery TEXT,
    OrderQuantity INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS FormPatterns (
    ID INTEGER PRIMARY KEY AUTOINCREMENT,
    FormType TEXT NOT NULL,
    FieldName TEXT NOT NULL,
    CommonValue TEXT NOT NULL,
    Frequency INTEGER NOT NULL DEFAULT 1
);
