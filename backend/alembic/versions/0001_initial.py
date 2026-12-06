# -*- coding: utf-8 -*-
"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-06

Espeja el esquema que `Base.metadata.create_all` generaba a partir de los
modelos ORM (`src/models`), incluidos los índices `index=True` y las
constraints nombradas. La columna `type` de `operations`/`categories` es un
`SQLEnum(OperationType)`: almacena los member names
(`expense`/`income`/`transfer`).
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

OPERATION_TYPE = ("expense", "income", "transfer")
TIMESTAMP_DEFAULT = sa.text("CURRENT_TIMESTAMP")


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="1", nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=TIMESTAMP_DEFAULT, nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=TIMESTAMP_DEFAULT, nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_id"), "users", ["id"])
    op.create_index(op.f("ix_users_name"), "users", ["name"], unique=True)
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("type", sa.Enum(*OPERATION_TYPE, name="operationtype"), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default="1", nullable=False),
        sa.Column("is_budget_source", sa.Boolean(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=TIMESTAMP_DEFAULT, nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=TIMESTAMP_DEFAULT, nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_categories_id"), "categories", ["id"])
    op.create_index(op.f("ix_categories_name"), "categories", ["name"])

    op.create_table(
        "accounts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("balance", sa.Numeric(precision=14, scale=2), server_default="0", nullable=False),
        sa.Column("bank", sa.String(length=100), nullable=False),
        sa.Column(
            "accumulated_base_balance",
            sa.Numeric(precision=12, scale=2),
            server_default="0",
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), server_default="1", nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=TIMESTAMP_DEFAULT, nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=TIMESTAMP_DEFAULT, nullable=False),
        sa.CheckConstraint("balance >= 0", name="ck_accounts_balance_non_negative"),
        sa.CheckConstraint(
            "accumulated_base_balance >= 0",
            name="ck_accounts_accumulated_base_non_negative",
        ),
        sa.CheckConstraint("length(currency) = 3", name="ck_accounts_currency_len3"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE", onupdate="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "name", name="uq_accounts_user_name"),
    )
    op.create_index(op.f("ix_accounts_id"), "accounts", ["id"])
    op.create_index(op.f("ix_accounts_user_id"), "accounts", ["user_id"])

    op.create_table(
        "operations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("concept", sa.String(length=250), nullable=False),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("type", sa.Enum(*OPERATION_TYPE, name="operationtype"), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("date", sa.DateTime(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=250), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=TIMESTAMP_DEFAULT, nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=TIMESTAMP_DEFAULT, nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_operations_amount_positive"),
        sa.ForeignKeyConstraint(
            ["account_id"], ["accounts.id"], ondelete="CASCADE", onupdate="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["category_id"], ["categories.id"], ondelete="RESTRICT", onupdate="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_operations_id"), "operations", ["id"])
    op.create_index(op.f("ix_operations_concept"), "operations", ["concept"])
    op.create_index(op.f("ix_operations_type"), "operations", ["type"])
    op.create_index(op.f("ix_operations_date"), "operations", ["date"])
    op.create_index(op.f("ix_operations_account_id"), "operations", ["account_id"])
    op.create_index(op.f("ix_operations_category_id"), "operations", ["category_id"])

    op.create_table(
        "budget_limits",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("account_id", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), nullable=True),
        sa.Column("amount", sa.Numeric(precision=12, scale=2), nullable=False),
        sa.Column("month", sa.Integer(), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), server_default=TIMESTAMP_DEFAULT, nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=TIMESTAMP_DEFAULT, nullable=False),
        sa.CheckConstraint("amount > 0", name="ck_budget_limits_amount_positive"),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], ondelete="CASCADE", onupdate="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["account_id"], ["accounts.id"], ondelete="CASCADE", onupdate="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["category_id"], ["categories.id"], ondelete="RESTRICT", onupdate="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id",
            "account_id",
            "year",
            "month",
            "category_id",
            name="uq_budget_limits_user_account_period_category",
        ),
    )
    op.create_index(op.f("ix_budget_limits_id"), "budget_limits", ["id"])
    op.create_index(op.f("ix_budget_limits_user_id"), "budget_limits", ["user_id"])
    op.create_index(op.f("ix_budget_limits_account_id"), "budget_limits", ["account_id"])
    op.create_index(op.f("ix_budget_limits_category_id"), "budget_limits", ["category_id"])


def downgrade() -> None:
    op.drop_index(op.f("ix_budget_limits_category_id"), table_name="budget_limits")
    op.drop_index(op.f("ix_budget_limits_account_id"), table_name="budget_limits")
    op.drop_index(op.f("ix_budget_limits_user_id"), table_name="budget_limits")
    op.drop_index(op.f("ix_budget_limits_id"), table_name="budget_limits")
    op.drop_table("budget_limits")

    op.drop_index(op.f("ix_operations_category_id"), table_name="operations")
    op.drop_index(op.f("ix_operations_account_id"), table_name="operations")
    op.drop_index(op.f("ix_operations_date"), table_name="operations")
    op.drop_index(op.f("ix_operations_type"), table_name="operations")
    op.drop_index(op.f("ix_operations_concept"), table_name="operations")
    op.drop_index(op.f("ix_operations_id"), table_name="operations")
    op.drop_table("operations")

    op.drop_index(op.f("ix_accounts_user_id"), table_name="accounts")
    op.drop_index(op.f("ix_accounts_id"), table_name="accounts")
    op.drop_table("accounts")

    op.drop_index(op.f("ix_categories_name"), table_name="categories")
    op.drop_index(op.f("ix_categories_id"), table_name="categories")
    op.drop_table("categories")

    op.drop_index(op.f("ix_users_email"), table_name="users")
    op.drop_index(op.f("ix_users_name"), table_name="users")
    op.drop_index(op.f("ix_users_id"), table_name="users")
    op.drop_table("users")

    # PostgreSQL crea un tipo nativo para la columna enum; queda huérfano tras
    # soltar las tablas y debe eliminarse explícitamente (no aplica a
    # SQLite/MySQL, que almacenan el enum inline).
    if op.get_bind().dialect.name == "postgresql":
        sa.Enum(name="operationtype").drop(op.get_bind(), checkfirst=True)
