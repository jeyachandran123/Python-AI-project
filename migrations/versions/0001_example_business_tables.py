"""example business tables

Revision ID: 0001_example_business_tables
Revises:
Create Date: 2026-06-15
"""

from alembic import op
import sqlalchemy as sa


revision = "0001_example_business_tables"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "FormPatterns",
        sa.Column("ID", sa.Integer(), primary_key=True),
        sa.Column("FormType", sa.String(length=80), nullable=False),
        sa.Column("FieldName", sa.String(length=120), nullable=False),
        sa.Column("CommonValue", sa.String(length=500), nullable=False),
        sa.Column("Frequency", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_table("FormPatterns")
