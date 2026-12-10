import uuid
from datetime import date

from sqlalchemy import BigInteger, CheckConstraint, Date, ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class CatalogService(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Un servicio de la lista de precios, con tarifa por nivel."""

    __tablename__ = "catalog_services"
    __table_args__ = (
        CheckConstraint(
            "price_n1_cents IS NULL OR price_n1_cents >= 0",
            name="n1_nonneg",
        ),
        CheckConstraint(
            "price_n2_cents IS NULL OR price_n2_cents >= 0",
            name="n2_nonneg",
        ),
        CheckConstraint(
            "price_n3_cents IS NULL OR price_n3_cents >= 0",
            name="n3_nonneg",
        ),
    )

    category: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    duration: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    price_n1_cents: Mapped[int | None] = mapped_column(BigInteger)
    price_n2_cents: Mapped[int | None] = mapped_column(BigInteger)
    price_n3_cents: Mapped[int | None] = mapped_column(BigInteger)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")


class PriceAdjustment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Cada vez que se aplica inflación a la lista vigente."""

    __tablename__ = "price_adjustments"
    __table_args__ = (CheckConstraint("percent_hundredths > 0", name="percent_positive"),)

    percent_hundredths: Mapped[int] = mapped_column(Integer, nullable=False)
    note: Mapped[str | None] = mapped_column(Text)


class QuoteClient(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "quote_clients"
    __table_args__ = (CheckConstraint("level BETWEEN 1 AND 3", name="level_range"),)

    name: Mapped[str] = mapped_column(Text, nullable=False)
    level: Mapped[int] = mapped_column(Integer, nullable=False, server_default="2")


class Quote(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "quotes"
    __table_args__ = (
        CheckConstraint("level BETWEEN 1 AND 3", name="level_range"),
        CheckConstraint("discount_hundredths BETWEEN 0 AND 10000", name="discount_range"),
        CheckConstraint("valid_days BETWEEN 1 AND 365", name="valid_days_range"),
    )

    number: Mapped[str] = mapped_column(Text, nullable=False, unique=True)
    client_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("quote_clients.id"))
    client_name: Mapped[str] = mapped_column(Text, nullable=False)
    project_name: Mapped[str] = mapped_column(Text, nullable=False)
    level: Mapped[int] = mapped_column(Integer, nullable=False)
    discount_hundredths: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    issued_on: Mapped[date] = mapped_column(Date, nullable=False)
    valid_days: Mapped[int] = mapped_column(Integer, nullable=False, server_default="15")
    notes: Mapped[str | None] = mapped_column(Text)


class QuoteLine(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "quote_lines"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("unit_cents >= 0", name="unit_nonneg"),
    )

    quote_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("quotes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    service_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("catalog_services.id"))
    name: Mapped[str] = mapped_column(Text, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_cents: Mapped[int] = mapped_column(BigInteger, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")


class StockCategory(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Un grupo del almacén, aunque todavía no tenga artículos."""

    __tablename__ = "stock_categories"

    name: Mapped[str] = mapped_column(Text, nullable=False)


class StockItem(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    """Algo que está en el estudio: cantidad a la mano."""

    __tablename__ = "stock_items"
    __table_args__ = (CheckConstraint("quantity >= 0", name="quantity_nonneg"),)

    category_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("stock_categories.id"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, server_default="0")
    notes: Mapped[str | None] = mapped_column(Text)
