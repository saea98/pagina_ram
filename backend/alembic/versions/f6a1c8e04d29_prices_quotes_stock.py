"""price list, quotes, and studio stock

Revision ID: f6a1c8e04d29
Revises: e5f9c2d73b18
Create Date: 2026-12-08 08:00:00

"""

import uuid
from collections.abc import Sequence
from datetime import UTC, date, datetime

import sqlalchemy as sa
from alembic import op
from app.seed.price_list import PRICE_LIST

revision: str = "f6a1c8e04d29"
down_revision: str | Sequence[str] | None = "e5f9c2d73b18"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_CLIENTS = (
    ("Alän Säräs", 3),
    ("Alessia Luca", 3),
    ("Zorte", 3),
    ("Enrique Robles Rojas", 2),
    ("Carlos G. Mora", 1),
)

_QUOTES = (
    {
        "number": "COT-0001",
        "client": "Zorte",
        "project": "No ves",
        "level": 3,
        "issued_on": date(2026, 10, 27),
        "notes": (
            "Arreglo musical (sencillo) x1. "
            "https://drive.google.com/file/d/1FgzBSc7IGJyqPi3RvzrhZFoGUp3UqOOt/view"
        ),
        "service": ("Música", "Arreglo — sencillo"),
        "unit_pesos": 1700,
    },
    {
        "number": "COT-0002",
        "client": "Carlos G. Mora",
        "project": "Maqueta",
        "level": 1,
        "issued_on": date(2026, 11, 27),
        "notes": (
            "Arreglo musical (medio) x1. Cliente nuevo, no estaba en la base. "
            "https://drive.google.com/file/d/1XydEnqsvKvnJFM1DY-U4ieH_lC10CjmU/view"
        ),
        "service": ("Música", "Arreglo — medio"),
        "unit_pesos": 3000,
    },
    {
        "number": "COT-0003",
        "client": "Enrique Robles Rojas",
        "project": "Quique",
        "level": 2,
        "issued_on": date(2026, 12, 4),
        "notes": (
            "Paquete Producción Completa (single) x1. "
            "https://drive.google.com/file/d/1tieRufifcIXsUrMZbWG1iu3t9g2x525k/view"
        ),
        "service": ("Música", "Paquete – Producción Completa (single)"),  # noqa: RUF001
        "unit_pesos": 12365,
    },
)


def upgrade() -> None:
    _create_tables()
    _seed()


def downgrade() -> None:
    op.drop_table("quote_lines")
    op.drop_table("quotes")
    op.drop_table("quote_clients")
    op.drop_table("price_adjustments")
    op.drop_table("stock_items")
    op.drop_table("catalog_services")


def _create_tables() -> None:
    op.create_table(
        "catalog_services",
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("duration", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("price_n1_cents", sa.BigInteger(), nullable=True),
        sa.Column("price_n2_cents", sa.BigInteger(), nullable=True),
        sa.Column("price_n3_cents", sa.BigInteger(), nullable=True),
        sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "price_n1_cents IS NULL OR price_n1_cents >= 0",
            name=op.f("ck_catalog_services_n1_nonneg"),
        ),
        sa.CheckConstraint(
            "price_n2_cents IS NULL OR price_n2_cents >= 0",
            name=op.f("ck_catalog_services_n2_nonneg"),
        ),
        sa.CheckConstraint(
            "price_n3_cents IS NULL OR price_n3_cents >= 0",
            name=op.f("ck_catalog_services_n3_nonneg"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_catalog_services")),
    )
    op.create_table(
        "price_adjustments",
        sa.Column("percent_hundredths", sa.Integer(), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.CheckConstraint(
            "percent_hundredths > 0",
            name=op.f("ck_price_adjustments_percent_positive"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_price_adjustments")),
    )
    op.create_table(
        "quote_clients",
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("level", sa.Integer(), server_default="2", nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("level BETWEEN 1 AND 3", name=op.f("ck_quote_clients_level_range")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quote_clients")),
    )
    op.create_table(
        "quotes",
        sa.Column("number", sa.Text(), nullable=False),
        sa.Column("client_id", sa.Uuid(), nullable=True),
        sa.Column("client_name", sa.Text(), nullable=False),
        sa.Column("project_name", sa.Text(), nullable=False),
        sa.Column("level", sa.Integer(), nullable=False),
        sa.Column("discount_hundredths", sa.Integer(), server_default="0", nullable=False),
        sa.Column("issued_on", sa.Date(), nullable=False),
        sa.Column("valid_days", sa.Integer(), server_default="15", nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("level BETWEEN 1 AND 3", name=op.f("ck_quotes_level_range")),
        sa.CheckConstraint(
            "discount_hundredths BETWEEN 0 AND 10000",
            name=op.f("ck_quotes_discount_range"),
        ),
        sa.CheckConstraint(
            "valid_days BETWEEN 1 AND 365",
            name=op.f("ck_quotes_valid_days_range"),
        ),
        sa.ForeignKeyConstraint(
            ["client_id"],
            ["quote_clients.id"],
            name=op.f("fk_quotes_client_id_quote_clients"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quotes")),
        sa.UniqueConstraint("number", name=op.f("uq_quotes_number")),
    )
    op.create_table(
        "quote_lines",
        sa.Column("quote_id", sa.Uuid(), nullable=False),
        sa.Column("service_id", sa.Uuid(), nullable=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_cents", sa.BigInteger(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("sort_order", sa.Integer(), server_default="0", nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.CheckConstraint("quantity > 0", name=op.f("ck_quote_lines_quantity_positive")),
        sa.CheckConstraint("unit_cents >= 0", name=op.f("ck_quote_lines_unit_nonneg")),
        sa.ForeignKeyConstraint(
            ["quote_id"],
            ["quotes.id"],
            name=op.f("fk_quote_lines_quote_id_quotes"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["service_id"],
            ["catalog_services.id"],
            name=op.f("fk_quote_lines_service_id_catalog_services"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_quote_lines")),
    )
    op.create_index(op.f("ix_quote_lines_quote_id"), "quote_lines", ["quote_id"], unique=False)
    op.create_table(
        "stock_items",
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("quantity", sa.Integer(), server_default="0", nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("id", sa.Uuid(), nullable=False),
        *_timestamps(),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("quantity >= 0", name=op.f("ck_stock_items_quantity_nonneg")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_stock_items")),
    )


def _timestamps() -> tuple[sa.Column[datetime], sa.Column[datetime]]:
    return (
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
    )


def _seed() -> None:
    now = datetime.now(UTC)
    services = sa.table(
        "catalog_services",
        sa.column("id", sa.Uuid()),
        sa.column("category", sa.Text()),
        sa.column("name", sa.Text()),
        sa.column("duration", sa.Text()),
        sa.column("notes", sa.Text()),
        sa.column("price_n1_cents", sa.BigInteger()),
        sa.column("price_n2_cents", sa.BigInteger()),
        sa.column("price_n3_cents", sa.BigInteger()),
        sa.column("sort_order", sa.Integer()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    by_key: dict[tuple[str, str], uuid.UUID] = {}
    rows = []
    for index, item in enumerate(PRICE_LIST):
        item_id = uuid.uuid4()
        by_key[(item["category"], item["name"])] = item_id
        rows.append(
            {
                "id": item_id,
                "category": item["category"],
                "name": item["name"],
                "duration": item["duration"],
                "notes": item["notes"],
                "price_n1_cents": None if item["n1"] is None else item["n1"] * 100,
                "price_n2_cents": None if item["n2"] is None else item["n2"] * 100,
                "price_n3_cents": None if item["n3"] is None else item["n3"] * 100,
                "sort_order": index,
                "created_at": now,
                "updated_at": now,
            }
        )
    op.bulk_insert(services, rows)

    clients = sa.table(
        "quote_clients",
        sa.column("id", sa.Uuid()),
        sa.column("name", sa.Text()),
        sa.column("level", sa.Integer()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    client_ids: dict[str, uuid.UUID] = {}
    client_rows = []
    for name, level in _CLIENTS:
        client_id = uuid.uuid4()
        client_ids[name] = client_id
        client_rows.append(
            {
                "id": client_id,
                "name": name,
                "level": level,
                "created_at": now,
                "updated_at": now,
            }
        )
    op.bulk_insert(clients, client_rows)

    quotes = sa.table(
        "quotes",
        sa.column("id", sa.Uuid()),
        sa.column("number", sa.Text()),
        sa.column("client_id", sa.Uuid()),
        sa.column("client_name", sa.Text()),
        sa.column("project_name", sa.Text()),
        sa.column("level", sa.Integer()),
        sa.column("discount_hundredths", sa.Integer()),
        sa.column("issued_on", sa.Date()),
        sa.column("valid_days", sa.Integer()),
        sa.column("notes", sa.Text()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    lines = sa.table(
        "quote_lines",
        sa.column("id", sa.Uuid()),
        sa.column("quote_id", sa.Uuid()),
        sa.column("service_id", sa.Uuid()),
        sa.column("name", sa.Text()),
        sa.column("quantity", sa.Integer()),
        sa.column("unit_cents", sa.BigInteger()),
        sa.column("notes", sa.Text()),
        sa.column("sort_order", sa.Integer()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    quote_rows = []
    line_rows = []
    for item in _QUOTES:
        quote_id = uuid.uuid4()
        quote_rows.append(
            {
                "id": quote_id,
                "number": item["number"],
                "client_id": client_ids[item["client"]],
                "client_name": item["client"],
                "project_name": item["project"],
                "level": item["level"],
                "discount_hundredths": 0,
                "issued_on": item["issued_on"],
                "valid_days": 15,
                "notes": item["notes"],
                "created_at": now,
                "updated_at": now,
            }
        )
        category, service_name = item["service"]
        line_rows.append(
            {
                "id": uuid.uuid4(),
                "quote_id": quote_id,
                "service_id": by_key.get((category, service_name)),
                "name": service_name,
                "quantity": 1,
                "unit_cents": item["unit_pesos"] * 100,
                "notes": None,
                "sort_order": 0,
                "created_at": now,
                "updated_at": now,
            }
        )
    op.bulk_insert(quotes, quote_rows)
    op.bulk_insert(lines, line_rows)
