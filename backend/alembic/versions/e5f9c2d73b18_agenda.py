"""agenda of artist tasks

Revision ID: e5f9c2d73b18
Revises: d4e8b1c62a07
Create Date: 2026-12-02 19:30:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e5f9c2d73b18"
down_revision: str | Sequence[str] | None = "d4e8b1c62a07"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "agenda_items",
        sa.Column("artist_name", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("due_on", sa.Date(), nullable=True),
        sa.Column(
            "priority",
            sa.Enum(
                "high",
                "medium",
                "low",
                name="agenda_priority",
                native_enum=False,
                length=32,
            ),
            server_default="medium",
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.Enum(
                "pending",
                "in_progress",
                "waiting",
                "done",
                "cancelled",
                name="agenda_status",
                native_enum=False,
                length=32,
            ),
            server_default="pending",
            nullable=False,
        ),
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
        sa.PrimaryKeyConstraint("id", name=op.f("pk_agenda_items")),
    )
    op.create_index(
        op.f("ix_agenda_items_artist_name"), "agenda_items", ["artist_name"], unique=False
    )
    op.create_index(op.f("ix_agenda_items_due_on"), "agenda_items", ["due_on"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_agenda_items_due_on"), table_name="agenda_items")
    op.drop_index(op.f("ix_agenda_items_artist_name"), table_name="agenda_items")
    op.drop_table("agenda_items")
