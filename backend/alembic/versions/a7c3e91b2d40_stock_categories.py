"""stock categories

Revision ID: a7c3e91b2d40
Revises: f6a1c8e04d29
Create Date: 2026-12-10 15:40:00

"""

import uuid
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a7c3e91b2d40"
down_revision: str | Sequence[str] | None = "f6a1c8e04d29"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "stock_categories",
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_categories")),
    )
    op.add_column("stock_items", sa.Column("category_id", sa.Uuid(), nullable=True))
    connection = op.get_bind()
    pending = connection.execute(
        sa.text("SELECT count(*) FROM stock_items WHERE category_id IS NULL")
    ).scalar_one()
    if pending:
        category_id = uuid.uuid4()
        categories = sa.table(
            "stock_categories",
            sa.column("id", sa.Uuid()),
            sa.column("name", sa.Text()),
        )
        items = sa.table("stock_items", sa.column("category_id", sa.Uuid()))
        connection.execute(categories.insert().values(id=category_id, name="General"))
        connection.execute(
            items.update().where(items.c.category_id.is_(None)).values(category_id=category_id)
        )
    op.alter_column("stock_items", "category_id", nullable=False)
    op.create_foreign_key(
        op.f("fk_stock_items_category_id_stock_categories"),
        "stock_items",
        "stock_categories",
        ["category_id"],
        ["id"],
    )
    op.create_index(
        op.f("ix_stock_items_category_id"),
        "stock_items",
        ["category_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_stock_items_category_id"), table_name="stock_items")
    op.drop_constraint(
        op.f("fk_stock_items_category_id_stock_categories"),
        "stock_items",
        type_="foreignkey",
    )
    op.drop_column("stock_items", "category_id")
    op.drop_table("stock_categories")
