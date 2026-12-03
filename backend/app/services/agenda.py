import uuid
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from app.core.errors import NotFound
from app.models.agenda import AgendaItem
from app.models.enums import AgendaPriority, AgendaStatus
from app.schemas.agenda import (
    AgendaFilter,
    AgendaIn,
    AgendaListOut,
    AgendaOut,
    AgendaPatch,
    AgendaPriorityKey,
    AgendaStatusKey,
    priority_of,
    status_of,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

_OPEN = (AgendaStatus.PENDING, AgendaStatus.IN_PROGRESS, AgendaStatus.WAITING)
_CLOSED = {AgendaStatus.DONE, AgendaStatus.CANCELLED}
_STATUS_FILTERS = {
    "pending": AgendaStatus.PENDING,
    "in_progress": AgendaStatus.IN_PROGRESS,
    "waiting": AgendaStatus.WAITING,
    "done": AgendaStatus.DONE,
    "cancelled": AgendaStatus.CANCELLED,
}


def studio_today() -> date:
    return datetime.now(ZoneInfo("America/Mexico_City")).date()


async def list_items(
    session: AsyncSession,
    *,
    q: str | None,
    artist: str | None,
    status: AgendaFilter,
) -> AgendaListOut:
    today = studio_today()
    rows = list(await session.scalars(select(AgendaItem).where(AgendaItem.deleted_at.is_(None))))
    artists = sorted({row.artist_name for row in rows}, key=str.casefold)
    needle = (q or "").strip().casefold()
    artist_name = (artist or "").strip().casefold()
    visible = [row for row in rows if _matches(row, needle, artist_name, status, today)]
    visible.sort(key=lambda row: _order(row, today))
    return AgendaListOut(
        items=[_out(row, today) for row in visible],
        artists=artists,
    )


async def create_item(session: AsyncSession, body: AgendaIn) -> uuid.UUID:
    row = AgendaItem(
        artist_name=body.artist_name,
        title=body.title,
        notes=_blank(body.notes),
        due_on=body.due_on,
        priority=priority_of(body.priority),
        status=status_of(body.status),
    )
    session.add(row)
    await session.commit()
    return row.id


async def update_item(session: AsyncSession, item_id: uuid.UUID, body: AgendaPatch) -> None:
    row = await _live(session, item_id)
    data = body.model_dump(exclude_unset=True)
    if "artist_name" in data and isinstance(data["artist_name"], str):
        row.artist_name = data["artist_name"]
    if "title" in data and isinstance(data["title"], str):
        row.title = data["title"]
    if "notes" in data:
        notes = data["notes"]
        row.notes = _blank(notes) if isinstance(notes, str) or notes is None else None
    if "due_on" in data:
        due_on = data["due_on"]
        row.due_on = due_on if isinstance(due_on, date) or due_on is None else None
    if "priority" in data and data["priority"] is not None:
        row.priority = priority_of(data["priority"])
    if "status" in data and data["status"] is not None:
        row.status = status_of(data["status"])
    await session.commit()


async def delete_item(session: AsyncSession, item_id: uuid.UUID) -> None:
    row = await _live(session, item_id)
    row.deleted_at = datetime.now(UTC)
    await session.commit()


async def _live(session: AsyncSession, item_id: uuid.UUID) -> AgendaItem:
    row = await session.get(AgendaItem, item_id)
    if row is None or row.deleted_at is not None:
        raise NotFound("No encontramos ese pendiente.")
    return row


def _blank(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    return value


def _matches(
    row: AgendaItem,
    needle: str,
    artist_name: str,
    status: AgendaFilter,
    today: date,
) -> bool:
    if artist_name and row.artist_name.casefold() != artist_name:
        return False
    if needle:
        haystack = " ".join(
            part for part in (row.artist_name, row.title, row.notes or "") if part
        ).casefold()
        if needle not in haystack:
            return False
    if status == "all":
        return True
    if status == "open":
        return row.status in _OPEN
    if status == "overdue":
        return _is_overdue(row, today)
    return row.status is _STATUS_FILTERS[status]


def _is_overdue(row: AgendaItem, today: date) -> bool:
    return row.due_on is not None and row.due_on < today and row.status not in _CLOSED


def _order(row: AgendaItem, today: date) -> tuple[int, int, date, str, str]:
    closed = 1 if row.status in _CLOSED else 0
    late = 0 if _is_overdue(row, today) else 1
    due = row.due_on or date.max
    return (closed, late, due, row.artist_name.casefold(), row.title.casefold())


def _out(row: AgendaItem, today: date) -> AgendaOut:
    return AgendaOut(
        id=row.id,
        artist_name=row.artist_name,
        title=row.title,
        notes=row.notes,
        due_on=row.due_on,
        priority=_priority_key(row.priority),
        status=_status_key(row.status),
        overdue=_is_overdue(row, today),
    )


def _priority_key(value: AgendaPriority) -> AgendaPriorityKey:
    if value is AgendaPriority.HIGH:
        return "high"
    if value is AgendaPriority.LOW:
        return "low"
    return "medium"


def _status_key(value: AgendaStatus) -> AgendaStatusKey:
    if value is AgendaStatus.IN_PROGRESS:
        return "in_progress"
    if value is AgendaStatus.WAITING:
        return "waiting"
    if value is AgendaStatus.DONE:
        return "done"
    if value is AgendaStatus.CANCELLED:
        return "cancelled"
    return "pending"
