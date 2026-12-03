from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.core.deps import current_user, require_csrf
from app.schemas.agenda import AgendaFilter, AgendaIn, AgendaListOut, AgendaPatch, IdOut
from app.services import agenda as agenda_service

router = APIRouter(
    prefix="/api/v1/admin/agenda",
    tags=["admin-agenda"],
    dependencies=[Depends(current_user), Depends(require_csrf)],
)

SessionDep = Annotated[AsyncSession, Depends(get_session)]


@router.get("", response_model=AgendaListOut)
async def list_agenda(
    session: SessionDep,
    q: str | None = None,
    artist: str | None = None,
    status: Annotated[AgendaFilter, Query()] = "open",
) -> AgendaListOut:
    return await agenda_service.list_items(session, q=q, artist=artist, status=status)


@router.post("", response_model=IdOut, status_code=201)
async def create_agenda_item(body: AgendaIn, session: SessionDep) -> IdOut:
    return IdOut(id=await agenda_service.create_item(session, body))


@router.patch("/{item_id}", status_code=204)
async def update_agenda_item(item_id: UUID, body: AgendaPatch, session: SessionDep) -> None:
    await agenda_service.update_item(session, item_id, body)


@router.delete("/{item_id}", status_code=204)
async def delete_agenda_item(item_id: UUID, session: SessionDep) -> None:
    await agenda_service.delete_item(session, item_id)
