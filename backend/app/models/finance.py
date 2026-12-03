import uuid
from datetime import date

from sqlalchemy import BigInteger, CheckConstraint, Date, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import LEDGER_KIND, STUDIO_PARTNER, LedgerKind, StudioPartner
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class StudioProject(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "studio_projects"

    name: Mapped[str] = mapped_column(Text, nullable=False)
    client_name: Mapped[str | None] = mapped_column(Text)


class LedgerEntry(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "ledger_entries"
    __table_args__ = (CheckConstraint("amount_cents > 0", name="amount_positive"),)

    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("studio_projects.id"),
        nullable=False,
        index=True,
    )
    kind: Mapped[LedgerKind] = mapped_column(LEDGER_KIND, nullable=False)
    amount_cents: Mapped[int] = mapped_column(BigInteger, nullable=False)
    occurred_on: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    partner: Mapped[StudioPartner] = mapped_column(STUDIO_PARTNER, nullable=False)
    concept: Mapped[str] = mapped_column(Text, nullable=False)
