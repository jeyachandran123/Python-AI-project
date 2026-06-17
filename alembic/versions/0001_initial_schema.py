"""Initial schema — Customers, Products, Inventory, Orders, OrderItems,
PurchaseOrders, FormPatterns

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-06-15

This mirrors sample_db/schema.sql. Run `alembic upgrade head` against
a real MSSQL instance (DB_TYPE=mssql in .env) to create these tables
in production. For local development, sample_db/seed.py already
creates and seeds the SQLite sample database and does not require
Alembic.
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "Customers",
        sa.Column("ID", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("Name", sa.String(255), nullable=False),
        sa.Column("Segment", sa.String(50), nullable=False, server_default="retail"),
        sa.Column("Region", sa.String(50), nullable=False, server_default="unknown"),
        sa.Column("Phone", sa.String(50)),
        sa.Column("Email", sa.String(255)),
    )

    op.create_table(
        "Products",
        sa.Column("ID", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("Name", sa.String(255), nullable=False),
        sa.Column("Category", sa.String(100), nullable=False),
        sa.Column(
            "PriceRange", sa.String(50), nullable=False, server_default="under 1K"
        ),
        sa.Column("UnitPrice", sa.Float, nullable=False, server_default="0"),
    )

    op.create_table(
        "Inventory",
        sa.Column(
            "ProductID", sa.Integer, sa.ForeignKey("Products.ID"), primary_key=True
        ),
        sa.Column("CurrentStock", sa.Integer, nullable=False, server_default="0"),
        sa.Column("ReorderLevel", sa.Integer, nullable=False, server_default="10"),
    )

    op.create_table(
        "Orders",
        sa.Column("ID", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "CustomerID", sa.Integer, sa.ForeignKey("Customers.ID"), nullable=False
        ),
        sa.Column("OrderDate", sa.Date, nullable=False),
        sa.Column(
            "PaymentTerms", sa.String(50), nullable=False, server_default="30 days"
        ),
        sa.Column("GSTRate", sa.Integer, nullable=False, server_default="18"),
        sa.Column(
            "OrderType", sa.String(50), nullable=False, server_default="standard"
        ),
        sa.Column("TotalAmount", sa.Float, nullable=False, server_default="0"),
    )

    op.create_table(
        "OrderItems",
        sa.Column("ID", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("OrderID", sa.Integer, sa.ForeignKey("Orders.ID"), nullable=False),
        sa.Column(
            "ProductID", sa.Integer, sa.ForeignKey("Products.ID"), nullable=False
        ),
        sa.Column("Quantity", sa.Integer, nullable=False, server_default="1"),
        sa.Column("UnitPrice", sa.Float, nullable=False, server_default="0"),
    )

    op.create_table(
        "PurchaseOrders",
        sa.Column("ID", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column(
            "ProductID", sa.Integer, sa.ForeignKey("Products.ID"), nullable=False
        ),
        sa.Column("OrderDate", sa.Date, nullable=False),
        sa.Column("Status", sa.String(50), nullable=False, server_default="pending"),
        sa.Column("ExpectedDelivery", sa.Date),
        sa.Column("OrderQuantity", sa.Integer, nullable=False, server_default="0"),
    )

    op.create_table(
        "FormPatterns",
        sa.Column("ID", sa.Integer, primary_key=True, autoincrement=True),
        sa.Column("FormType", sa.String(50), nullable=False),
        sa.Column("FieldName", sa.String(100), nullable=False),
        sa.Column("CommonValue", sa.String(255), nullable=False),
        sa.Column("Frequency", sa.Integer, nullable=False, server_default="1"),
    )


def downgrade() -> None:
    op.drop_table("FormPatterns")
    op.drop_table("PurchaseOrders")
    op.drop_table("OrderItems")
    op.drop_table("Orders")
    op.drop_table("Inventory")
    op.drop_table("Products")
    op.drop_table("Customers")
