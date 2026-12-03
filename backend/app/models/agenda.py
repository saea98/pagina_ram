from datetime import date

from sqlalchemy import Date, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.enums import (
    AGENDA_PRIORITY,
    AGENDA_STATUS,
    AgendaPriority,
    AgendaStatus,
)
from app.models.mixins import SoftDeleteMixin, TimestampMixin, UUIDPrimaryKeyMixin


class AgendaItem(UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin, Base):
    __tablename__ = "agenda_items"

    artist_name: Mapped[str] = mapped_column(Text, nullable=False, index=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text)
    due_on: Mapped[date | None] = mapped_column(Date, index=True)
    priority: Mapped[AgendaPriority] = mapped_column(
        AGENDA_PRIORITY, nullable=False, server_default="medium"
    )
    status: Mapped[AgendaStatus] = mapped_column(
        AGENDA_STATUS, nullable=False, server_default="pending"
    )
